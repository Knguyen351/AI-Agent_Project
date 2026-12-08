"""Career Launch Agent. Run with python -m streamlit run app.py."""
from datetime import datetime, timedelta, timezone
import hashlib
import html
import json
from pathlib import Path

import streamlit as st

from career import CONFIG, search
from enhancements import age_days, check_link, employment, extra_filter, extract_resume, resume_evidence, salary
from filters import LEVELS, STATES, career_level
from job_sources import canonical, contains
from filters import us_location
from presentation import apply_theme, brand, intro
from settings import load_env
from subscriptions import panel as subscription_panel
import saved_searches
from tracker import panel as tracker_panel

ROOT = Path(__file__).resolve().parent
PAGES = ['Find jobs', 'Saved jobs', 'Email alerts', 'Project overview']
EMPLOYMENT_TYPES = ['Full-time', 'Part-time', 'Contract', 'Temporary', 'Unspecified']
ROLE_GROUPS = {
    'Help desk and desktop support': (
        'help desk', 'helpdesk', 'service desk', 'desktop support', 'desktop technician',
        'IT support', 'IT technician', 'IT field technician', 'IT specialist',
        'technical support', 'computer technician', 'PC technician', 'support technician',
        'field support', 'instructional support technician', 'end user support',
        'deployment technician',
    ),
    'Networking': ('network technician', 'network support', 'network engineer', 'network administrator', 'NOC'),
    'Data center': ('data center technician', 'datacenter technician', 'data center operations', 'datacenter operations'),
    'Systems and cloud': ('systems support', 'systems administrator', 'system administrator',
                          'systems engineer', 'cloud support', 'cloud engineer', 'IT operations', 'IT analyst'),
    'Cybersecurity': ('cybersecurity', 'cyber security', 'information security', 'SOC analyst', 'security engineer'),
}

@st.cache_data(ttl=900, show_spinner=False)
def public_jobs(states, employers=()):
    jobs, warnings = search(states=list(states), employers=list(employers)) if employers else search(states=list(states))
    return jobs, warnings, datetime.now(timezone.utc).isoformat()

def filter_jobs(jobs, states, groups, location_type, employers, keyword, levels=None):
    titles = tuple(term for group in groups for term in ROLE_GROUPS[group])
    results = {}
    for job in jobs:
        if employers and job['company'] not in employers:
            continue
        location = job['location']
        remote = contains(location, 'remote')
        if location_type == 'US remote only' and not remote:
            continue
        if remote and location_type == 'Site-based':
            continue
        if not us_location(location, [] if remote else states):
            continue
        if levels and career_level(job) not in levels:
            continue
        if not any(contains(job['title'], title) for title in titles):
            continue
        searchable = ' '.join(job[key] for key in ('title', 'company', 'location', 'description'))
        if keyword and keyword.casefold() not in searchable.casefold():
            continue
        try:
            url = canonical(job['url'])
        except (TypeError, ValueError):
            continue
        results.setdefault(url, dict(job, url=url))
    return sorted(results.values(), key=lambda job: (job['title'].casefold(), job['company'].casefold(), job['url']))


def sample_jobs():
    """Clearly fictional data for classroom and offline interaction tests."""
    jobs = json.loads((ROOT / 'sample_jobs.json').read_text(encoding='utf-8'))
    for job in jobs:
        age = job.pop('sample_age_days', 1)
        job['published'] = (datetime.now(timezone.utc) - timedelta(days=age)).isoformat()
    return jobs


def match_resume_panel():
    # Widget keys are discarded when navigation hides a page. Keep the text in
    # a separate session value so returning to search does not lose the résumé.
    if 'resume_draft' not in st.session_state:
        st.session_state.resume_draft = st.session_state.get('resume_text', '')

    def remember_resume():
        st.session_state.resume_text = st.session_state.resume_draft

    with st.expander('Match jobs to your résumé', expanded=False):
        st.caption('Optional. Add a résumé to sort results by shared skill keywords. Text stays in this session.')
        uploaded = st.file_uploader('Upload a résumé', type=['pdf', 'docx', 'txt'], key='resume_upload', max_upload_size=5)
        if uploaded:
            fingerprint = hashlib.sha256(uploaded.getvalue()).hexdigest()
            if fingerprint != st.session_state.get('resume_file_digest'):
                try:
                    st.session_state.resume_draft = extract_resume(uploaded.name, uploaded.getvalue())
                    remember_resume()
                    st.session_state.resume_file_digest = fingerprint
                except Exception:
                    st.error('This file could not be read. Use a text-based PDF, DOCX, TXT, or paste your text.')
        st.text_area('Or paste résumé text', key='resume_draft', max_chars=30000, height=120,
                     on_change=remember_resume)


def search_form():
    previous = st.session_state.get('search_settings', {})
    with st.container(key='search_panel'):
        with st.form('job_filters', border=False):
            keyword_col, location_col, employer_col, level_col, action_col = st.columns([1.4, 1.15, 1.3, 1.2, .85], vertical_alignment='bottom')
            with keyword_col:
                keyword = st.text_input('Keyword or city', previous.get('keyword', ''),
                                        placeholder='e.g. help desk, Charlotte', key='keyword')
            with location_col:
                scopes = ['Anywhere in the US', 'Selected states', 'US remote only']
                scope = st.selectbox('Location', scopes, index=scopes.index(previous.get('scope', scopes[0])), key='scope')
            with employer_col:
                employers = st.multiselect('Employers', sorted({board['company'] for board in CONFIG['boards']}),
                                           default=previous.get('employers', []), placeholder='All employers', key='employers')
            with level_col:
                levels = st.multiselect('Career level', LEVELS + ['Unspecified'],
                                        default=previous.get('levels', []), placeholder='All career levels', key='levels')
            with action_col:
                submitted = st.form_submit_button('Search jobs', type='primary', width='stretch')
            with st.expander('More filters', expanded=False):
                first, second = st.columns(2)
                with first:
                    states = st.multiselect('States', list(STATES), default=previous.get('states', ['NC', 'SC']),
                                            format_func=lambda code: f'{STATES[code]} ({code})', key='states',
                                            help='Used when Location is Selected states.')
                    groups = st.multiselect('IT fields', list(ROLE_GROUPS), default=previous.get('groups', []),
                                            placeholder='All IT fields', key='groups')
                    work_modes = ['Include US remote', 'Site-based']
                    work_mode = st.selectbox('Work arrangement', work_modes,
                                             index=work_modes.index(previous.get('work_mode', work_modes[0])), key='work_mode',
                                             help='Remote listings must identify US eligibility. Site-based may include hybrid jobs.')
                    employment_types = st.multiselect('Employment type', EMPLOYMENT_TYPES,
                                                      default=previous.get('employment', []), placeholder='Any employment type', key='employment')
                with second:
                    ages = [0, 7, 14, 30]
                    max_age = st.selectbox('Posted within', ages, index=ages.index(previous.get('max_age', 0)), key='max_age',
                                          format_func=lambda days: 'Any time' if days == 0 else f'{days} days')
                    unknown_age = st.checkbox('Include jobs with unknown posting dates', previous.get('include_unknown_age', True), key='unknown_age')
                    minimum_salary = st.number_input('Minimum annual salary (USD)', min_value=0, max_value=500000,
                                                     value=previous.get('minimum_salary', 0), step=5000, key='minimum_salary')
                    unknown_salary = st.checkbox('Include jobs with undisclosed salary', previous.get('include_unknown_salary', True), key='unknown_salary')
                    sources = ['Live employer feeds', 'Demo sample jobs']
                    data_source = st.selectbox('Listing source', sources,
                                              index=sources.index(previous.get('data_source', sources[0])), key='data_source',
                                              help='Demo sample jobs are fictional listings for testing and class demonstrations.')
            st.caption('Leave optional filters blank to search all. Career levels are estimates from the posting.')
    if not submitted:
        return
    chosen_groups = groups or list(ROLE_GROUPS)
    if scope == 'Selected states' and not states:
        st.warning('Choose at least one state in More filters, or select Anywhere in the US.')
        return
    selected_states = states if scope == 'Selected states' else []
    location_type = 'US remote only' if scope == 'US remote only' else work_mode
    options = dict(locations=selected_states, levels=levels, employment=employment_types,
                   max_age=max_age, include_unknown_age=unknown_age, minimum_salary=minimum_salary,
                   include_unknown_salary=unknown_salary, location_type=location_type,
                   employers=employers, keyword=keyword.strip(),
                   titles=[term for group in chosen_groups for term in ROLE_GROUPS[group]])
    settings = dict(options, states=states, groups=groups, scope=scope, work_mode=work_mode, data_source=data_source)
    run_search(settings)


def run_search(settings, *, force=False):
    options = {key: value for key, value in settings.items() if key not in ('states', 'groups', 'scope', 'work_mode', 'data_source')}
    selected_states = options['locations']
    demo = settings['data_source'] == 'Demo sample jobs'
    employer_keys = tuple(sorted(options.get("employers", [])))
    if force and not demo:
        public_jobs.clear(tuple(selected_states), employer_keys)
    with st.spinner('Searching employer boards…' if not demo else 'Loading sample postings…'):
        jobs, warnings, checked = (sample_jobs(), [], datetime.now(timezone.utc).isoformat()) if demo else public_jobs(tuple(selected_states), employer_keys)
        results = filter_jobs(jobs, selected_states, settings['groups'] or list(ROLE_GROUPS), options['location_type'], options['employers'], options['keyword'], options['levels'])
        results = [job for job in results if extra_filter(job, options)]
        resume = st.session_state.get('resume_text', '')
        if resume.strip():
            results.sort(key=lambda job: -len(resume_evidence(job, resume, CONFIG['skill_terms'])[0]))
    new_urls = set()
    token = st.session_state.get('saved_token')
    saved = saved_searches.load(token) if token else None
    if saved and saved['settings'] == settings and not demo:
        new_urls = saved_searches.mark_seen(token, [job['url'] for job in results])
    st.session_state.search_settings = settings
    st.session_state.search_snapshot = dict(results=results, warnings=warnings, demo=demo,
        resume=resume, count=len(jobs), checked_at=checked, new_urls=new_urls)
    st.session_state.results_page = 1
    if demo:
        st.session_state.pop('alert_options', None)
    else:
        st.session_state.alert_options = options


def render_job(job, resume, demo):
    key = hashlib.sha256(job['url'].encode()).hexdigest()[:18]
    with st.container(key='job_card_' + key):
        age = age_days(job)
        pay = salary(job)
        posted = f'{age}d ago' if age is not None else 'Date unavailable'
        tags = [career_level(job), employment(job), posted]
        if job['url'] in st.session_state.get('search_snapshot', {}).get('new_urls', set()):
            st.caption('NEW MATCH · not seen in this saved search before')
        st.html('<div class="job-company">' + html.escape(job['company']) + '</div>'
                '<h3 class="job-title">' + html.escape(job['title']) + '</h3>'
                '<div class="job-place">' + html.escape(job['location']) + '</div>'
                '<div class="job-tags">' + ''.join('<span class="job-tag ' + ('level' if index == 0 else '') + '">' +
                html.escape(tag) + '</span>' for index, tag in enumerate(tags)) + '</div>'
                '<div class="job-pay">' + (f'&#36;{pay[0]:,.0f}–&#36;{pay[1]:,.0f} / year' if pay else 'Salary not listed') + '</div>')
        if resume.strip():
            shared, gaps = resume_evidence(job, resume, CONFIG['skill_terms'])
            st.html('<div class="job-match">' + str(len(shared)) + ' shared skill keywords with your résumé</div>')
        left, right = st.columns([1.5, 1])
        with left:
            if demo:
                st.button('Sample posting', key='apply_' + key, disabled=True, width='stretch')
            else:
                st.link_button('Apply on company site', job['url'], width='stretch')
        with right:
            records = st.session_state.setdefault('tracked_jobs', {})
            already_saved = job['url'] in records
            if st.button('Saved ✓' if already_saved else 'Save job', key='save_' + key,
                         disabled=already_saved, width='stretch'):
                records[job['url']] = dict(url=job['url'], title=job['title'], company=job['company'],
                                          status='Saved', notes='', demo=demo)
                st.rerun()
        with st.expander('Details & résumé fit'):
            if resume.strip():
                st.write('**Shared skills**')
                st.write(', '.join(shared) or 'No shared keywords found.')
                st.write('**Skills to verify**')
                st.write(', '.join(gaps) or 'Review the employer’s full requirements.')
            st.text(job['description'][:7000] or 'Read the employer posting for the full description.')
            if not demo and st.button('Check application link', key='check_' + key):
                with st.spinner('Checking link…'):
                    st.session_state.setdefault('link_checks', {})[key] = check_link(job['url'])
            if key in st.session_state.get('link_checks', {}):
                st.caption(st.session_state.link_checks[key])


def results_panel():
    snapshot = st.session_state.get('search_snapshot')
    if snapshot is None:
        st.html('<div class="job-empty"><h3>Your next opportunity starts here</h3>'
                '<div>Choose a location and career level, then select Search jobs.</div></div>')
        st.caption('Preparing for a class demo? Open More filters → Listing source → Demo sample jobs.')
        return
    if snapshot['demo']:
        st.info('Demo mode · Fictional sample postings. Employer applications and email alerts use live searches only.')
    if snapshot['warnings']:
        st.warning(f"{len(snapshot['warnings'])} employer sources could not be reached. Results may be incomplete.")
        with st.expander('Source details'):
            st.write(', '.join(snapshot['warnings']))
    jobs = snapshot['results']
    st.caption('Last refreshed: ' + datetime.fromisoformat(snapshot['checked_at']).strftime('%Y-%m-%d %H:%M UTC'))
    if snapshot.get('new_urls'):
        st.success(f"{len(snapshot['new_urls'])} new matches since your last saved search check.")
    if not jobs:
        st.html('<div class="job-empty"><h3>No matches for this search</h3>'
                '<div>Try a broader location, another career level, or fewer keywords.</div></div>')
        return
    title, sort_column = st.columns([2.5, 1])
    with title:
        st.subheader(f'{len(jobs)} matching jobs')
        st.caption(f"{'Sample data' if snapshot['demo'] else 'Employer feeds'} · {snapshot['count']:,} postings scanned")
    with sort_column:
        orders = ['Best résumé overlap', 'New matches first', 'Newest first', 'Job title'] if snapshot['resume'].strip() else ['New matches first', 'Job title', 'Newest first']
        order = st.selectbox('Sort results', orders, key='sort_order')
    if order == 'New matches first':
        jobs = sorted(jobs, key=lambda job: job['url'] not in snapshot.get('new_urls', set()))
    elif order == 'Newest first':
        jobs = sorted(jobs, key=lambda job: age_days(job) if age_days(job) is not None else float('inf'))
    elif order == 'Job title':
        jobs = sorted(jobs, key=lambda job: (job['title'].lower(), job['company'].lower()))
    page_count = max(1, (len(jobs) + 9) // 10)
    if page_count > 1:
        page_number = st.selectbox('Results page', list(range(1, page_count + 1)), key='results_page')
    else:
        page_number = 1
    start = (page_number - 1) * 10
    for offset in range(start, min(start + 10, len(jobs)), 2):
        columns = st.columns(2, gap='medium')
        for column, job in zip(columns, jobs[offset:min(offset + 2, start + 10)]):
            with column:
                render_job(job, snapshot['resume'], snapshot['demo'])


def restore_search():
    token = st.query_params.get('search')
    if not token or st.session_state.get('saved_token') == token:
        return
    saved = saved_searches.load(token)
    if saved is None:
        st.warning('Saved search not found. Run and save a new search.')
        return
    st.session_state.saved_token = token
    st.session_state.saved_name = saved['name']
    run_search(saved['settings'], force=True)


def saved_search_panel():
    snapshot = st.session_state.get('search_snapshot')
    if not snapshot or snapshot['demo']:
        return
    settings = st.session_state.search_settings
    token = st.session_state.get('saved_token')
    saved = saved_searches.load(token) if token else None
    if saved:
        st.caption('Saved search: ' + saved['name'] + ' · Bookmark this private URL to reopen it.')
    name_col, save_col, refresh_col = st.columns([2, 1, 1], vertical_alignment='bottom')
    with name_col:
        name = st.text_input('Search name', value=st.session_state.get('saved_name', 'My IT job search'), max_chars=100, key='search_name')
    with save_col:
        if st.button('Save this search', width='stretch'):
            token = saved_searches.save(settings, name.strip() or 'My IT job search', token)
            st.session_state.saved_token = token
            st.session_state.saved_name = name.strip() or 'My IT job search'
            st.query_params['search'] = token
            saved_searches.mark_seen(token, [job['url'] for job in snapshot['results']])
            st.success('Search saved. Bookmark this private URL to restore it later.')
    with refresh_col:
        if st.button('Refresh jobs', width='stretch'):
            run_search(settings, force=True)
            st.rerun()
    if saved and saved['settings'] != settings:
        st.caption('Your current filters differ from the saved search. Save again to update it.')


def result_alert_actions():
    options = st.session_state.get('alert_options')
    if options is None:
        return
    st.divider()
    st.subheader('Get new matches by email')
    left, right = st.columns(2)
    if left.button('Email me now', width='stretch'):
        st.session_state.alert_action = 'now'
    if right.button('Schedule alerts', width='stretch'):
        st.session_state.alert_action = 'schedule'
    if st.session_state.get('alert_action'):
        subscription_panel(options, resume=st.session_state.get('resume_text', ''),
                           mode=st.session_state.alert_action, prefix='inline')


def overview_panel():
    intro('How Career Launch works', 'The project goal, working data pipeline, and current development status.')
    with st.container(key='overview_panel'):
        st.subheader('Problem & users')
        st.write('Help graduating students and early-career IT job seekers find employer postings, compare skills, and organize applications.')
        st.subheader('Working search pipeline')
        st.image(str(ROOT / 'docs' / 'pipeline.png'), caption='Current search flow. The same diagram is embedded in README.md.')
        st.subheader('What you can demonstrate')
        st.markdown('- Filter jobs by US location, IT field, career level, age, pay, and employment type.\n'
                    '- Add a résumé and inspect shared skill keywords.\n'
                    '- Save a job, update its application status, and export a backup.\n'
                    '- Show the pipeline and source integration. Demo sample jobs support an offline class walkthrough.')
        st.subheader('Email & AI integration status')
        st.write('Email verification and scheduled digests need Resend API configuration, a worker, and a shared durable database. '
                 'The separate pilot includes optional AI coaching. Search results use deterministic filters and skill keywords.')
        st.subheader('Development status')
        st.write('Completed: navigation, saved searches, live refresh and new-match labels, résumé matching, tracker, email preview and per-user schedules.')
        st.write('Remaining: broader employer coverage, durable hosted storage, production email verification, and evaluation with real students.')


def main():
    st.set_page_config(page_title='Career Launch Agent', page_icon='🧭', layout='wide')
    load_env()
    current_theme = st.session_state.get('appearance', 'Light')
    apply_theme(current_theme)
    heading, appearance = st.columns([4, 1], vertical_alignment='center')
    with heading:
        brand()
    with appearance:
        st.selectbox('Appearance', ['Light', 'Dark'], key='appearance')
    page = st.segmented_control('Navigate', PAGES, default='Find jobs', key='workspace', required=True,
                                label_visibility='collapsed', width='stretch')
    if page == 'Saved jobs':
        intro('Keep your applications moving.', 'Save opportunities, update their status, and take a backup with you.')
        with st.container(key='tracker_panel'):
            tracker_panel()
    elif page == 'Email alerts':
        intro('Good opportunities, in your inbox.', 'Preview and send up to three new matches, or schedule daily or weekday alerts.')
        with st.container(key='email_panel'):
            subscription_panel(st.session_state.get('alert_options'), resume=st.session_state.get('resume_text', ''))
    elif page == 'Project overview':
        overview_panel()
    else:
        intro('Find your next step in IT.', 'Explore employer opportunities across the US, with filters built around your career.')
        restore_search()
        search_form()
        match_resume_panel()
        saved_search_panel()
        results_panel()
        result_alert_actions()
        if not st.session_state.get('search_snapshot', {}).get('demo'):
            with st.expander('More employers · direct career sites'):
                st.caption('These employers are not yet integrated into the live search or alerts.')
                st.link_button('Lenovo careers', 'https://jobs.lenovo.com/')
                st.link_button('UNC Health careers', 'https://jobs.unchealthcare.org/')


if __name__ == '__main__':
    main()
