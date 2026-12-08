"""Streamlit interaction checks with sample records and mocked employer retrieval."""
from pathlib import Path
import unittest
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from app import sample_jobs

ROOT = Path(__file__).resolve().parents[1]
SUBMIT = 'FormSubmitter:job_filters-Search jobs'


class DashboardTests(unittest.TestCase):
    def app(self):
        at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20).run()
        self.assertEqual(len(at.exception), 0)
        return at

    def search_demo(self, at):
        at.selectbox(key='data_source').set_value('Demo sample jobs')
        at.button(key=SUBMIT).click().run()
        self.assertEqual(len(at.exception), 0)
        return at

    def navigate(self, at, page):
        at.get('button_group')[0].set_value(page).run()
        self.assertEqual(len(at.exception), 0)

    def test_sample_mode_exposes_six_jobs_and_blocks_applications_alerts(self):
        at = self.search_demo(self.app())
        snapshot = at.session_state['search_snapshot']
        self.assertEqual(len(snapshot['results']), 6)
        self.assertTrue(snapshot['demo'])
        sample_buttons = [b for b in at.button if b.label == 'Sample posting']
        self.assertEqual(len(sample_buttons), 6)
        self.assertTrue(all(b.disabled for b in sample_buttons))
        self.assertEqual(len(at.get('link_button')), 0)
        self.assertNotIn('alert_options', at.session_state)
        self.navigate(at, 'Email alerts')
        self.assertTrue(any('Demo searches cannot create alerts' in message.value for message in at.info))

    def test_combined_filters_and_empty_state(self):
        at = self.app()
        at.selectbox(key='scope').set_value('Selected states')
        at.multiselect(key='states').set_value(['NC'])
        at.multiselect(key='levels').set_value(['Intern'])
        self.search_demo(at)
        self.assertEqual([j['title'] for j in at.session_state['search_snapshot']['results']], ['IT Support Intern'])
        at.text_input(key='keyword').set_value('no-such-job-phrase')
        at.button(key=SUBMIT).click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state['search_snapshot']['results'], [])
        self.assertFalse(any(b.label == 'Save job' for b in at.button))

    def test_resume_tracker_theme_and_navigation_preserve_work(self):
        at = self.app()
        resume = 'Windows hardware troubleshooting inventory support tickets'
        at.text_area(key='resume_draft').set_value(resume).run()
        self.search_demo(at)
        self.assertEqual(at.session_state['search_snapshot']['results'][0]['title'], 'Desktop Support Technician I')
        save = next(button for button in at.button if button.label == 'Save job')
        save.click().run()
        self.navigate(at, 'Saved jobs')
        status = next(element for element in at.selectbox if element.label == 'Application status')
        status.set_value('Applied')
        next(element for element in at.text_area if element.label == 'Notes').set_value('Ready for class.')
        next(button for button in at.button if button.label == 'Save changes').click().run()
        saved = next(iter(at.session_state['tracked_jobs'].values()))
        self.assertEqual(saved['status'], 'Applied')
        self.assertEqual(saved['notes'], 'Ready for class.')
        self.assertTrue(saved['demo'])
        at.selectbox(key='appearance').set_value('Dark').run()
        self.navigate(at, 'Project overview')
        self.assertTrue(any(item.value == 'Working search pipeline' for item in at.subheader))
        self.navigate(at, 'Find jobs')
        self.assertEqual(at.text_area(key='resume_draft').value, resume)
        self.assertEqual(at.selectbox(key='appearance').value, 'Dark')
        self.assertEqual(at.selectbox(key='data_source').value, 'Demo sample jobs')
        self.assertEqual(len(at.session_state['search_snapshot']['results']), 6)
        self.assertEqual(len(at.session_state['tracked_jobs']), 1)

    def test_live_source_failure_is_visible_and_demo_clears_alert_filters(self):
        st.cache_data.clear()
        at = self.app()
        with patch('career.search', return_value=(sample_jobs(), ['Unavailable employer (OSError)'])) as fetch:
            at.button(key=SUBMIT).click().run()
            fetch.assert_called_once_with(states=[])
        self.assertEqual(len(at.exception), 0)
        self.assertFalse(at.session_state['search_snapshot']['demo'])
        self.assertTrue(any('Results may be incomplete' in warning.value for warning in at.warning))
        self.assertIn('alert_options', at.session_state)
        self.search_demo(at)
        self.assertNotIn('alert_options', at.session_state)

    def test_empty_selected_states_produces_actionable_validation(self):
        at = self.app()
        at.selectbox(key='scope').set_value('Selected states')
        at.multiselect(key='states').set_value([])
        at.selectbox(key='data_source').set_value('Demo sample jobs')
        at.button(key=SUBMIT).click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertNotIn('search_snapshot', at.session_state)
        self.assertTrue(any('Choose at least one state' in message.value for message in at.warning))


if __name__ == '__main__':
    unittest.main()
