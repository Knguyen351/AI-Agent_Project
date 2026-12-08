import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import subscriptions
import job_sources

class NewFeatures(unittest.TestCase):
    def test_intervals(self):
        for minutes in (1,2,3,4,5,10,15,30,60,120,360):
            profile=dict(cadence='Interval',interval_minutes=minutes,interval_start=1000)
            self.assertIsNone(subscriptions.due(profile,datetime.fromtimestamp(999+minutes*60,timezone.utc)))
            self.assertEqual(subscriptions.due(profile,datetime.fromtimestamp(1000+minutes*60,timezone.utc)),'interval:1000:1')
    def test_greenhouse_direct(self):
        board=dict(company='SpaceX',provider='greenhouse',token='spacex')
        with patch('job_sources.get_json',return_value={'jobs':[dict(id=123,internal_job_id=3,title='IT Support',location={'name':'NC'},absolute_url='https://indeed.com/job')]}):
            self.assertEqual(job_sources.fetch(board)[0]['url'],'https://job-boards.greenhouse.io/spacex/jobs/123')
    def test_apple_public_html(self):
        search=job_sources.ApplePage(); search.feed('<a href="/en-us/details/1234/it-support">IT Support</a><a href="https://indeed.com/en-us/details/999">Other</a>')
        detail=job_sources.ApplePage(); detail.feed('<script type="application/ld+json">{"@type":"JobPosting","title":"IT Support","description":"Windows","jobLocation":{"address":{"addressCountry":"US","addressRegion":"NC","addressLocality":"Raleigh"}}}</script>')
        with patch('job_sources.apple_page',side_effect=lambda url: detail if '/details/' in url else search):
            jobs=job_sources.apple_jobs(['NC'])
            self.assertEqual(len(jobs),1)
            self.assertTrue(jobs[0]['url'].startswith('https://jobs.apple.com/'))
    def test_apple_fails_closed(self):
        with patch('job_sources.apple_page',return_value=job_sources.ApplePage()):
            with self.assertRaises(ValueError): job_sources.apple_jobs()
