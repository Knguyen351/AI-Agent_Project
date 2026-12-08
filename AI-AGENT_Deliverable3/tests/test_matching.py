"""Behavior checks for search relevance, incomplete metadata and digest selection."""
import unittest
from io import BytesIO

from app import CONFIG, ROLE_GROUPS, filter_jobs, sample_jobs
from enhancements import extra_filter, extract_resume, resume_evidence, subscription_matches
from filters import career_level


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.jobs = sample_jobs()

    def search(self, jobs=None, **changes):
        options = dict(states=[], groups=list(ROLE_GROUPS), location_type='Include US remote',
                       employers=[], keyword='', levels=[])
        options.update(changes)
        return filter_jobs(self.jobs if jobs is None else jobs, **options)

    def test_scopes_separate_state_site_based_and_us_remote(self):
        local = self.search(states=['NC', 'SC'], location_type='Site-based')
        self.assertEqual({j['location'] for j in local}, {'Charlotte, NC', 'Raleigh, NC', 'Greenville, SC'})
        remote = self.search(location_type='US remote only')
        self.assertEqual([j['title'] for j in remote], ['Junior Cloud Support Engineer'])
        foreign = dict(self.jobs[3], location='Remote, Canada', url='https://example.com/canada')
        self.assertEqual(self.search([foreign], location_type='US remote only'), [])

    def test_career_levels_allow_interns_and_senior_roles(self):
        self.assertEqual([j['title'] for j in self.search(levels=['Intern'])], ['IT Support Intern'])
        self.assertEqual([j['title'] for j in self.search(levels=['Senior'])], ['Senior Security Engineer'])
        self.assertEqual({career_level(j) for j in self.jobs}, {'Intern', 'Early', 'Mid', 'Senior', 'Unspecified'})

    def test_deduplication_and_invalid_links(self):
        job = self.jobs[0]
        copies = [job, dict(job, url=job['url'] + '/#details'), dict(job, url='javascript:alert(1)')]
        self.assertEqual(len(self.search(copies)), 1)

    def test_optional_metadata_inclusion_is_explicit(self):
        unknown = dict(self.jobs[0], published=None, salary=None)
        strict = dict(max_age=7, include_unknown_age=False, minimum_salary=50000, include_unknown_salary=False)
        self.assertFalse(extra_filter(unknown, strict))
        self.assertTrue(extra_filter(unknown, dict(strict, include_unknown_age=True, include_unknown_salary=True)))
        self.assertTrue(extra_filter(self.jobs[0], dict(minimum_salary=50000)))
        self.assertFalse(extra_filter(self.jobs[0], dict(minimum_salary=60000)))

    def test_resume_extraction_and_inspectable_evidence(self):
        text = extract_resume('resume.txt', b'\xef\xbb\xbfWindows hardware troubleshooting')
        shared, gaps = resume_evidence(self.jobs[0], text, CONFIG['skill_terms'])
        self.assertIn('Windows', shared)
        self.assertIn('hardware', shared)
        self.assertIn('inventory', gaps)
        from docx import Document
        document = Document()
        document.add_paragraph('Python Linux')
        stream = BytesIO()
        document.save(stream)
        self.assertIn('Python Linux', extract_resume('resume.docx', stream.getvalue()))
        with self.assertRaises(ValueError):
            extract_resume('empty.txt', b'   ')

    def test_digest_reuses_filters_and_limits_unseen_jobs(self):
        profile = dict(titles=[term for terms in ROLE_GROUPS.values() for term in terms],
                       location_type='Include US remote', locations=[], levels=[], employment=[],
                       keyword='', employers=[], minimum_salary=0, max_age=0)
        first = subscription_matches(self.jobs, profile, set())
        self.assertEqual(len(first), 3)
        second = subscription_matches(self.jobs, profile, {j['url'] for j in first})
        self.assertEqual(len(second), 3)
        self.assertFalse({j['url'] for j in first} & {j['url'] for j in second})
        only_interns = subscription_matches(self.jobs, dict(profile, levels=['Intern'], locations=['NC'], location_type='Site-based'), set())
        self.assertEqual([j['title'] for j in only_interns], ['IT Support Intern'])


if __name__ == '__main__':
    unittest.main()
