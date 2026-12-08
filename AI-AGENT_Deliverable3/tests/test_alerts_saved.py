"""Offline regressions for saved searches, email evidence and delivery reservation."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import database
import saved_searches
import subscriptions as alerts
from enhancements import subscription_matches

ROOT = Path(__file__).resolve().parents[1]
EMAIL = 'test@example.com'
PROFILE = dict(titles=['IT Support','Desktop Support'], location_type='Site-based', locations=['NC'],
               levels=[], employment=[], keyword='', employers=[], max_age=0, minimum_salary=0)

class AlertTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.env = patch.dict(os.environ, {'CAREER_DB': str(Path(self.temp.name) / 'test.sqlite')})
        self.env.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.env.stop)
        self.jobs = json.loads((ROOT/'sample_jobs.json').read_text())

    def test_saved_search_persists_and_marks_only_new_urls(self):
        token = saved_searches.save(PROFILE, 'NC support')
        self.assertEqual(saved_searches.load(token)['settings'], PROFILE)
        self.assertEqual(saved_searches.mark_seen(token, ['a','b']), {'a','b'})
        self.assertEqual(saved_searches.mark_seen(token, ['b','c']), {'c'})
        self.assertEqual(saved_searches.load('invalid'), None)
        saved_searches.save(dict(PROFILE, keyword='new'), 'Updated', token)
        self.assertEqual(saved_searches.load(token)['seen'], [])

    def test_opt_in_stores_only_vocabulary_and_ranks_matches(self):
        profile = alerts.with_skills(PROFILE, 'Windows imaging hardware troubleshooting private name', True)
        self.assertIn('Windows', profile['match_skills'])
        self.assertNotIn('private name', str(profile))
        self.assertEqual(alerts.with_skills(PROFILE, 'Windows', False)['match_skills'], [])
        jobs = subscription_matches(self.jobs, profile, set())
        self.assertTrue(jobs)
        self.assertTrue(jobs[0]['matched_skills'])
        self.assertIn('posting mentions', alerts.reason(jobs[0], profile))

    def test_canonical_dedup_and_shared_history(self):
        jobs = subscription_matches(self.jobs, PROFILE, set())
        self.assertTrue(jobs)
        with patch('career.send_email') as send:
            self.assertEqual(alerts.send_reserved(EMAIL, jobs, [], PROFILE, 'manual:one'), 'sent')
            self.assertEqual(alerts.send_reserved(EMAIL, jobs, [], PROFILE, 'manual:two'), 'no new matches')
            send.assert_called_once()
        with database.connect() as db:
            alerts.initialize(db)
            self.assertEqual(alerts.history(db, EMAIL), {j['url'] for j in jobs})
        duplicate = dict(jobs[0], url=jobs[0]['url']+'/#details')
        self.assertEqual(len(subscription_matches([jobs[0], duplicate], PROFILE, set())), 1)

    def test_schedule_timezone_weekends_and_time(self):
        profile = dict(PROFILE, timezone='America/New_York', send_at='08:00', cadence='Weekdays')
        self.assertIsNone(alerts.due(profile, datetime(2026,12,2,12,59,tzinfo=timezone.utc)))
        self.assertEqual(alerts.due(profile, datetime(2026,12,2,13,0,tzinfo=timezone.utc)), '2026-12-02')
        saturday = datetime(2026,12,5,13,0,tzinfo=timezone.utc)
        self.assertIsNone(alerts.due(profile, saturday))
        self.assertEqual(alerts.due(dict(profile, cadence='Daily'), saturday), '2026-12-05')

    def test_paused_or_changed_schedule_never_sends(self):
        jobs = subscription_matches(self.jobs, PROFILE, set())
        payload = json.dumps(PROFILE)
        with database.connect() as db:
            alerts.initialize(db)
            db.execute('INSERT INTO subscriptions VALUES (?,?,0)', (EMAIL,payload))
        with patch('career.send_email') as send:
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'scheduled:2026-12-02',scheduled=True,expected_options=payload), 'skipped')
            with database.connect() as db:
                db.execute('UPDATE subscriptions SET active=1 WHERE email=?',(EMAIL,))
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'scheduled:2026-12-02',scheduled=True,expected_options='changed'), 'skipped')
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'scheduled:2026-12-02',scheduled=True,expected_options=payload), 'sent')
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'scheduled:2026-12-02',scheduled=True,expected_options=payload), 'skipped')
            send.assert_called_once()

    def test_uncertain_delivery_is_not_resent(self):
        jobs = subscription_matches(self.jobs, PROFILE, set())
        with patch('career.send_email', side_effect=OSError('timeout')) as send:
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'manual:a'), 'uncertain')
            self.assertEqual(alerts.send_reserved(EMAIL,jobs,[],PROFILE,'manual:b'), 'no new matches')
            send.assert_called_once()

    def test_legacy_history_is_preserved(self):
        jobs = subscription_matches(self.jobs, PROFILE, set())
        with database.connect() as db:
            alerts.initialize(db)
            db.execute('INSERT INTO subscription_deliveries VALUES (?,?,?,?)', (EMAIL,'2026-12-01','sent',json.dumps([jobs[0]['url']])))
            self.assertIn(jobs[0]['url'], alerts.history(db,EMAIL))

if __name__ == '__main__':
    unittest.main()
