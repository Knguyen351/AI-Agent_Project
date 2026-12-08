"""Resume evidence, listing metadata, and common dashboard/digest filters."""
from datetime import datetime, timezone
from io import BytesIO
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from filters import career_level
from job_sources import contains, canonical
from filters import us_location

def extract_resume(name, content):
    if len(content) > 5_000_000:
        raise ValueError('Use a resume under 5 MB.')
    extension = name.lower().rsplit('.', 1)[-1]
    if extension == 'pdf':
        from pypdf import PdfReader
        text = '\n'.join(page.extract_text() or '' for page in PdfReader(BytesIO(content)).pages)
    elif extension == 'docx':
        from docx import Document
        document = Document(BytesIO(content))
        text = '\n'.join([paragraph.text for paragraph in document.paragraphs] +
                         [cell.text for table in document.tables for row in table.rows for cell in row.cells])
    elif extension == 'txt':
        text = content.decode('utf-8-sig')
    else:
        raise ValueError('Use PDF, DOCX, or UTF-8 TXT.')
    if not text.strip():
        raise ValueError('No readable text found. Paste text or use a text-based PDF.')
    return text[:30000]

def resume_evidence(job, resume, vocabulary):
    matched = [skill for skill in vocabulary if contains(resume, skill) and contains(job['description'], skill)]
    gaps = [skill for skill in vocabulary if not contains(resume, skill) and contains(job['description'], skill)]
    return matched, gaps

def age_days(job):
    value = job.get('published')
    if not value:
        return None
    try:
        posted = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if posted.tzinfo is None:
            posted = posted.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - posted).days)
    except ValueError:
        return None

def employment(job):
    value = job.get('employment_type', '')
    text = value or job['description']
    for label, pattern in [
        ('Part-time', r'\bpart[ -]time\b'), ('Contract', r'\bcontract(?:or)?\b'),
        ('Full-time', r'\bfull[ -]time\b'), ('Temporary', r'\btemporary\b')]:
        if re.search(pattern, text, re.I):
            return label
    return 'Unspecified'

def salary(job):
    """Only accept a numeric USD annual range explicitly returned by the source."""
    value = job.get('salary')
    if not value or value.get('currency', '').upper() != 'USD' or value.get('interval', '').lower() not in ('year', 'yearly', 'annual'):
        return None
    minimum, maximum = value.get('min'), value.get('max')
    if not isinstance(minimum, (int, float)) or not isinstance(maximum, (int, float)):
        return None
    if not 0 < minimum <= maximum:
        return None
    return minimum, maximum

def extra_filter(job, options):
    if options.get('levels') and career_level(job) not in options['levels']:
        return False
    kind = employment(job)
    if options.get('employment') and kind not in options['employment']:
        return False
    age = age_days(job)
    if options.get('max_age') and (age is None and not options.get('include_unknown_age', True) or
                                   age is not None and age > options['max_age']):
        return False
    pay = salary(job)
    if options.get('minimum_salary'):
        if pay is None:
            return options.get('include_unknown_salary', True)
        if pay[1] < options['minimum_salary']:
            return False
    return True

def check_link(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': 'CareerLaunch/1.0'}), timeout=10) as response:
            return f'Reachable (HTTP {response.status}). Review the page to confirm applications are open.'
    except HTTPError as exc:
        if exc.code in (404, 410):
            return 'This posting may have closed (HTTP ' + str(exc.code) + ').'
        return 'Unable to verify. The employer may restrict automated requests.'
    except OSError:
        return 'Unable to verify the link right now.'

def subscription_matches(jobs, profile, seen):
    titles = profile['titles']
    selected = {}
    for job in jobs:
        location = job['location']
        remote = contains(location, 'remote')
        mode = profile['location_type']
        if remote and mode == 'Site-based' or not remote and mode == 'US remote only':
            continue
        if not us_location(location, [] if remote else profile['locations']):
            continue
        if not any(contains(job['title'], term) for term in titles):
            continue
        if profile['keyword'] and profile['keyword'].casefold() not in ' '.join(
                str(job.get(key, '')) for key in ('title', 'description', 'company', 'location')).casefold():
            continue
        if profile['employers'] and job['company'] not in profile['employers']:
            continue
        try:
            url = canonical(job['url'])
        except (ValueError, TypeError):
            continue
        if url in seen or not extra_filter(job, profile):
            continue
        selected[url] = dict(job, url=url)
    skills = profile.get('match_skills', [])
    def evidence(job):
        return [skill for skill in skills if contains(job['description'], skill)]
    return [dict(job, matched_skills=evidence(job)) for job in sorted(selected.values(),
        key=lambda job: (-len(evidence(job)), age_days(job) if age_days(job) is not None else float('inf'), job['title'], job['company'], job['url']))[:3]]
