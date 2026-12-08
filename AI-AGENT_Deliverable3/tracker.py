"""Session-local job tracker with portable JSON backup."""
import json

import streamlit as st
from job_sources import canonical

STATUSES = ['Saved', 'Applied', 'Interview', 'Rejected', 'Offer', 'Accepted']

def panel():
    st.subheader('Application tracker')
    st.caption('Stored in this browser session. Download a backup before closing and import it on your next visit.')
    records = st.session_state.setdefault('tracked_jobs', {})
    with st.expander('Restore a tracker backup', expanded=False):
        uploaded = st.file_uploader('Import tracker backup', type=['json'], max_upload_size=5)
    if uploaded and st.button('Import backup'):
        try:
            content = json.loads(uploaded.getvalue())
            if not isinstance(content, list) or len(content) > 500:
                raise ValueError()
            imported = {}
            for record in content:
                url = canonical(record['url'])
                if record['status'] not in STATUSES:
                    raise ValueError()
                imported[url] = dict(url=url, title=str(record['title'])[:300],
                                     company=str(record['company'])[:200], status=record['status'],
                                     notes=str(record.get('notes', ''))[:3000], demo=bool(record.get('demo', False)))
            records.update(imported)
            st.success('Backup imported.')
        except (ValueError, TypeError, KeyError):
            st.error('Use a valid Career Launch tracker JSON backup.')
    if records:
        st.caption(f'{len(records)} saved opportunities')
        selected = st.selectbox('Tracked job', list(records),
                                format_func=lambda url: records[url]['title'] + ' · ' + records[url]['company'])
        record = records[selected]
        if record.get('demo'):
            st.info('Fictional sample job from demo mode.')
        else:
            st.link_button('Employer posting', record['url'])
        with st.form('tracker_edit_' + selected):
            status = st.selectbox('Application status', STATUSES, index=STATUSES.index(record['status']))
            notes = st.text_area('Notes', record.get('notes', ''), max_chars=3000)
            if st.form_submit_button('Save changes'):
                record.update(status=status, notes=notes)
                st.success('Tracker updated.')
        st.download_button('Download tracker backup', json.dumps(list(records.values()), indent=2),
                           'career_tracker.json', mime='application/json')
    else:
        st.info('Save jobs from your search results to begin tracking.')
