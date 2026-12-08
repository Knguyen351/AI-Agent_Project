import html
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
import re
import time
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(value):
    parser = TextOnly(); parser.feed(html.unescape(html.unescape(value or '')))
    return ' '.join(parser.parts)

def contains(text, term):
    return bool(re.search(r'(?<!\w)' + re.escape(term.lower()) + r'(?!\w)', text.lower()))

def canonical(url):
    p = urlsplit(url)
    if p.scheme != 'https' or not p.hostname or p.username or p.password:
        raise ValueError('Job link must be an HTTPS URL')
    # Preserve query parameters: some employers use them to identify a job.
    return urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip('/'), p.query, ''))

def get_json(url):
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'PersonalJobMatch/1.0', 'Accept': 'application/json'}), timeout=10) as response:
                return json.load(response)
        except (OSError, ValueError) as exc:
            if attempt == 1 or isinstance(exc, HTTPError) and 400 <= exc.code < 500 and exc.code != 429:
                raise
            time.sleep(attempt + 1)

def fetch(board):
    token = quote(board['token'], safe='')
    company = board['company']
    if board['provider'] == 'greenhouse':
        data = get_json(f'https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true')
        return [dict(title=j['title'], company=company, location=j['location']['name'],
                     description=plain(j.get('content', '')), url=f'https://job-boards.greenhouse.io/{token}/jobs/{int(j["id"])}',
                     published=j.get('first_published'), employment_type='')
                for j in data['jobs'] if j.get('internal_job_id') is not None]
    if board['provider'] == 'lever':
        rows = []; offset = 0
        while True:
            page = get_json(f'https://api.lever.co/v0/postings/{token}?mode=json&limit=100&skip={offset}')
            rows.extend(dict(title=j['text'], company=company,
                location=j.get('categories', {}).get('location', ''),
                description=plain(j.get('description', '') + ' ' + ' '.join(x.get('content', '') for x in j.get('lists', [])) + ' ' + j.get('additional', '')),
                url=j.get('applyUrl') or j['hostedUrl'],
                published=datetime.fromtimestamp(j['createdAt']/1000, timezone.utc).isoformat() if j.get('createdAt') else None,
                employment_type=j.get('categories', {}).get('commitment', ''), salary=j.get('salaryRange')) for j in page)
            if len(page) < 100: break
            offset += 100
        return rows
    if board['provider'] == 'apple':
        return apple_jobs(board.get("states"))
    if board['provider'] == 'amazon':
        return amazon_jobs(board.get("states"))
    if board['provider'] == 'smartrecruiters':
        return smartrecruiters(board)
    raise ValueError('Unknown job-board provider')

def location_matches(location, config):
    # Only location metadata is used: a description might mention an unrelated state.
    names = {'NC': 'North Carolina', 'SC': 'South Carolina'}
    if contains(location, 'remote'):
        return config['include_remote'] and any(contains(location, term) for term in ('USA', 'US', 'United States', *config['locations']))
    return any(contains(location, s) or contains(location, names.get(s, s)) for s in config['locations'])

def rank(job, config, resume):
    title = job['title']; body = job['description']
    if not location_matches(job['location'], config): return None
    if any(contains(title, t) for t in config['exclude_title_terms']): return None
    if re.search(r'\b(?:engineer|technician|specialist|associate)\s+(?:iii|iv|v)\b', title, re.I):
        return None
    roles = [t for t in config['target_titles'] if contains(title, t)]
    if not roles: return None
    if re.search(r'\b(?:[4-9]|[1-9][0-9])\s*(?:\+|or more)?\s+years?\s+of\b',
                 job.get('minimum_qualifications', ''), re.I):
        return None
    matched = [s for s in config['skill_terms'] if contains(resume, s) and contains(body, s)]
    missing = [s for s in config['skill_terms'] if contains(body, s) and not contains(resume, s)]
    score = min(100, 40 + 8 * len(matched))
    if score < config['minimum_score']: return None
    result = dict(job, score=score, matched_skills=matched, unverified_skills=missing)
    result['url'] = canonical(job['url'])
    # These are review flags, not assertions that the candidate is unqualified.
    result['review_flags'] = [s.strip() for s in re.split(r'[\n.!?]+', body)
        if re.search(r'\b(require[ds]?|must|minimum|years?|certification|clearance)\b', s, re.I)][:5]
    return result


def smartrecruiters(board):
    token = quote(board['token'], safe='')
    endpoint = f'https://api.smartrecruiters.com/v1/companies/{token}/postings'
    jobs = []
    offset = 0
    while True:
        data = get_json(f'{endpoint}?limit=100&offset={offset}&country=us')
        rows = data['content']
        for row in rows:
            place = row['location']
            location = place.get('fullLocation') or ', '.join(
                place.get(key, '') for key in ('city', 'region', 'country'))
            from filters import us_location
            if not us_location(location, board.get('states') or []):
                continue
            if place.get('remote'):
                location += ' (Remote, US)'
            if not any(contains(row['name'], word) for word in
                       ('support', 'technician', 'analyst', 'network', 'service desk', 'help desk', 'systems', 'cloud', 'security', 'IT', 'information technology')):
                continue
            details = get_json(f"{endpoint}/{quote(row['id'], safe='')}")
            sections = details.get('jobAd', {}).get('sections', {})
            apply_url = details['applyUrl']
            parsed = urlsplit(canonical(apply_url))
            if parsed.hostname not in ('jobs.smartrecruiters.com', 'careers.smartrecruiters.com') or board['token'].casefold() not in [part.casefold() for part in parsed.path.split('/')]:
                continue
            jobs.append({
                'title': row['name'], 'company': board['company'], 'location': location,
                'description': ' '.join(plain(section.get('text')) for section in sections.values()),
                'url': apply_url, 'published': row.get('releasedDate'),
                'experience_level': row.get('experienceLevel', {}).get('label', ''),
                'employment_type': row.get('typeOfEmployment', {}).get('label', ''),
            })
        offset += len(rows)
        if not rows or offset >= data['totalFound']:
            return jobs

def amazon_jobs(states=None):
    from filters import STATES
    jobs = []
    for state in ([STATES[code] for code in states] if states else ['']):
        for term in ('IT Support', 'Data Center Technician', 'IT Intern', 'Network Engineer'):
            params = urlencode({
                'base_query': term,
                'normalized_country_code[]': 'USA',
                'normalized_state_name[]': state,
                'result_limit': 50,
            })
            response = get_json('https://www.amazon.jobs/en/search.json?' + params)
            for item in response['jobs']:
                path = item['job_path']
                if not path.startswith('/en/jobs/'):
                    continue
                minimum = plain(item.get('basic_qualifications'))
                jobs.append({
                    'title': item['title'], 'company': 'Amazon', 'location': item['location'],
                    'description': ' '.join((plain(item.get('description')), minimum,
                                             plain(item.get('preferred_qualifications')))),
                    'minimum_qualifications': minimum,
                    'url': 'https://www.amazon.jobs' + path,
                })
    return jobs

class ApplePage(HTMLParser):
    """Read public HTML only; no login, private API or search aggregator."""
    def __init__(self):
        super().__init__()
        self.links = []
        self.blocks = []
        self.capture = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            href = attrs.get('href', '')
            if href.startswith('https://jobs.apple.com/'):
                href = href.removeprefix('https://jobs.apple.com')
            if re.match(r'^/en-us/details/[0-9-]+(?:/|$)', href):
                self.links.append(href)
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.capture = True
            self.blocks.append('')
    def handle_endtag(self, tag):
        if tag == 'script':
            self.capture = False
    def handle_data(self, data):
        if self.capture:
            self.blocks[-1] += data

def apple_page(url):
    with urlopen(Request(url, headers={'User-Agent':'CareerLaunchAgent/1.0'}), timeout=12) as response:
        if urlsplit(response.geturl()).hostname != 'jobs.apple.com':
            raise ValueError('Unexpected Apple redirect')
        parser = ApplePage()
        parser.feed(response.read(5_000_000).decode('utf-8'))
        return parser

def apple_jobs(states=None):
    from filters import us_location
    root = 'https://jobs.apple.com'
    links = set()
    for term in ('IT support', 'technical support', 'data center technician', 'network engineer', 'systems administrator'):
        params = urlencode({'location':'united-states-USA','search':term})
        links.update(apple_page(root+'/en-us/search?'+params).links)
    if not links:
        raise ValueError('Apple search HTML unavailable or changed')
    jobs = []
    parsed_count = 0
    for link in sorted(links)[:30]:
        url = root + link
        for raw in apple_page(url).blocks:
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            nodes = data if isinstance(data,list) else data.get('@graph',[data]) if isinstance(data,dict) else []
            for job in nodes:
                if not isinstance(job,dict) or job.get('@type') != 'JobPosting':
                    continue
                parsed_count += 1
                locations = job.get('jobLocation',[])
                if isinstance(locations,dict): locations = [locations]
                for location in locations:
                    address = location.get('address',{})
                    if not isinstance(address,dict): continue
                    country = address.get('addressCountry','')
                    if isinstance(country,dict): country = country.get('name','')
                    if country not in ('US','USA','United States'): continue
                    place = ', '.join(str(address.get(k,'')) for k in ('addressLocality','addressRegion') if address.get(k)) + ', US'
                    if not us_location(place, states or []): continue
                    jobs.append(dict(title=job['title'],company='Apple',location=place,
                        description=plain(job.get('description','')),url=url,published=job.get('datePosted')))
    if not parsed_count:
        raise ValueError('Apple job details unavailable or changed')
    return jobs
