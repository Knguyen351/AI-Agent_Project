"""Verified email previews and per-recipient scheduled alerts."""
from datetime import datetime, timezone, time as wall_time
import hashlib
import hmac
import json
import os
import secrets
import time
from zoneinfo import ZoneInfo

import career
import database
from enhancements import subscription_matches
from job_sources import contains, canonical

SCHEMA = """
CREATE TABLE IF NOT EXISTS subscriptions (
 email TEXT PRIMARY KEY, options TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS subscription_deliveries (
 email TEXT NOT NULL, day TEXT NOT NULL, status TEXT NOT NULL, urls TEXT NOT NULL,
 PRIMARY KEY(email, day)
);
CREATE TABLE IF NOT EXISTS alert_runs (
 email TEXT NOT NULL, run_id TEXT NOT NULL, status TEXT NOT NULL, urls TEXT NOT NULL,
 PRIMARY KEY(email, run_id)
);
"""

def initialize(db):
    db.executescript(SCHEMA)

def email_ready():
    return career.email_ready()

def history(db, email):
    seen = set()
    for table in ('subscription_deliveries', 'alert_runs'):
        for row in db.execute(f"SELECT urls FROM {table} WHERE email=? AND status IN ('reserved','sent','uncertain')", (email,)):
            for url in json.loads(row['urls']):
                try:
                    seen.add(canonical(url))
                except (TypeError, ValueError):
                    pass
    return seen

def with_skills(options, resume, consent):
    return dict(options, match_skills=[skill for skill in career.CONFIG['skill_terms'] if contains(resume, skill)] if consent else [])

def reason(job, profile):
    if job.get('matched_skills'):
        return 'Why it fits: the posting mentions résumé skill keywords: ' + ', '.join(job['matched_skills']) + '.'
    if profile.get('match_skills'):
        return 'Matches your search filters; no shared résumé skill keywords found.'
    return 'Matches your selected job search filters.'

def body_for(jobs, warnings, profile):
    body = 'Career Launch Agent — new job matches\n\n'
    body += '\n\n'.join(f"{j['title']} — {j['company']}\n{j['location']}\n{reason(j, profile)}\nApply: {j['url']}" for j in jobs)
    if warnings:
        body += '\n\nSome sources unavailable: ' + ', '.join(warnings)
    body += '\n\nTo pause scheduled alerts, verify your email in the Email alerts page and select Pause alerts.'
    if os.getenv('CAREER_APP_URL'):
        body += '\n' + os.environ['CAREER_APP_URL']
    return body

def preview(email, profile):
    employers = profile.get('employers', [])
    jobs, warnings = career.search(states=profile.get('locations', []), employers=employers)
    if len(warnings) >= sum(not employers or b['company'] in employers for b in career.CONFIG['boards']):
        raise RuntimeError('All employer sources unavailable. No email sent.')
    with database.connect() as db:
        initialize(db)
        selected = subscription_matches(jobs, profile, history(db, email))
    return selected, warnings

def send_reserved(email, jobs, warnings, profile, run_id, *, scheduled=False, expected_options=None):
    """Atomically reserve unseen URLs; never retry ambiguous Resend delivery."""
    with database.connect() as db:
        initialize(db)
        db.execute('BEGIN IMMEDIATE')
        if scheduled:
            current = db.execute('SELECT active,options FROM subscriptions WHERE email=?', (email,)).fetchone()
            if not current or not current['active'] or (expected_options is not None and current['options'] != expected_options):
                return 'skipped'
            day = run_id.removeprefix('scheduled:')
            if db.execute('SELECT 1 FROM subscription_deliveries WHERE email=? AND day=?', (email, day)).fetchone():
                return 'skipped'
        seen = history(db, email)
        jobs = [job for job in jobs if job['url'] not in seen][:3]
        if not jobs and not scheduled:
            return 'no new matches'
        reserved = db.execute('INSERT OR IGNORE INTO alert_runs VALUES (?,?,?,?)',
            (email, run_id, 'reserved' if jobs else 'empty', json.dumps([j['url'] for j in jobs])))
        if not reserved.rowcount:
            return 'skipped'
        if not jobs:
            return 'no new matches'
    try:
        career.send_email(email, body_for(jobs, warnings, profile))
        status = 'sent'
    except Exception:
        status = 'uncertain'
    with database.connect() as db:
        db.execute('UPDATE alert_runs SET status=? WHERE email=? AND run_id=?', (status, email, run_id))
    return status

def due(profile, now):
    if profile.get('cadence') == 'Interval':
        minutes = int(profile['interval_minutes'])
        if minutes not in (1,2,3,4,5,10,15,30,60,120,360):
            raise ValueError('Invalid interval')
        start = int(profile['interval_start'])
        elapsed = int(now.timestamp()) - start
        if elapsed < minutes * 60:
            return None
        return f'interval:{start}:{elapsed // (minutes * 60)}'
    local = now.astimezone(ZoneInfo(profile.get('timezone', os.getenv('CAREER_TZ', 'America/New_York'))))
    if profile.get('cadence', 'Weekdays') == 'Weekdays' and local.weekday() >= 5:
        return None
    if local.time() < wall_time.fromisoformat(profile.get('send_at', os.getenv('CAREER_SEND_AT', '08:00'))):
        return None
    return local.date().isoformat()

def deliver(send=False):
    if send and not email_ready():
        raise ValueError('Configure Resend credentials before sending.')
    with database.connect() as db:
        initialize(db)
        rows = db.execute('SELECT email,options FROM subscriptions WHERE active=1').fetchall()
        eligible = []
        for row in rows:
            profile = json.loads(row['options'])
            try:
                day = due(profile, datetime.now(timezone.utc))
            except (ValueError, KeyError, TypeError):
                continue
            if send and (not day or db.execute('SELECT 1 FROM alert_runs WHERE email=? AND run_id=?', (row['email'], 'scheduled:'+day)).fetchone() or db.execute('SELECT 1 FROM subscription_deliveries WHERE email=? AND day=?', (row['email'], day)).fetchone()):
                continue
            eligible.append((row, profile, day))
    # Group by locations to avoid fetching the same boards for every recipient.
    fetched = {}
    for row, profile, day in eligible:
        states = tuple(profile.get('locations', []))
        employers = tuple(sorted(profile.get('employers', [])))
        fetch_key = (states, employers)
        if fetch_key not in fetched:
            fetched[fetch_key] = career.search(states=list(states), employers=list(employers))
        jobs, warnings = fetched[fetch_key]
        if len(warnings) >= sum(not employers or b['company'] in employers for b in career.CONFIG['boards']):
            print('All employer sources failed; will retry on the next worker check.')
            continue
        with database.connect() as db:
            selected = subscription_matches(jobs, profile, history(db, row['email']))
        if send:
            print('Subscription delivery ' + send_reserved(row['email'], selected, warnings, profile,
                'scheduled:'+day, scheduled=True, expected_options=row['options']))
        else:
            print(body_for(selected, warnings, profile) if selected else 'No new matching postings.')


def panel(options, resume='', mode=None, prefix='alerts'):
    import streamlit as st
    key = lambda name: prefix + '_' + name
    st.subheader('Email alert preferences')
    if options is None:
        st.info('Run a live search in Find jobs before saving a new subscription. Demo searches cannot create alerts.')
    if not email_ready():
        st.info('Email delivery needs Resend settings. Scheduled alerts also need the worker running. See README → Daily email setup.')
        return
    if not st.session_state.get('verified_email'):
        email = st.text_input('Email for job alerts', value=os.getenv('ALERT_EMAIL', ''), key=key('email'), max_chars=254)
        if st.button('Send verification code', key=key('code_send')):
            try:
                normalized = database.normalize_email(email)
                previous = st.session_state.get('email_verification', {})
                if time.time() - previous.get('sent', 0) < 60:
                    st.warning('Please wait one minute before requesting another code.')
                else:
                    code = str(secrets.randbelow(900000) + 100000)
                    career.send_email(normalized, 'Your Career Launch verification code is ' + code + '. It expires in 10 minutes.')
                    st.session_state.email_verification = dict(email=normalized, digest=hashlib.sha256(code.encode()).hexdigest(), sent=time.time(), attempts=0)
                    st.success('Code sent. Check your inbox.')
            except (ValueError, OSError):
                st.error('Could not send the code. Check the address and sender configuration.')
        code = st.text_input('Verification code', max_chars=6, key=key('code'))
        if st.button('Verify email', key=key('verify')):
            pending = st.session_state.get('email_verification')
            if not pending or time.time() - pending['sent'] > 600 or pending['attempts'] >= 5:
                st.error('Request a new code.')
            else:
                pending['attempts'] += 1
                if hmac.compare_digest(pending['digest'], hashlib.sha256(code.encode()).hexdigest()):
                    st.session_state.verified_email = pending['email']
                    st.session_state.pop('email_verification', None)
                    st.rerun()
                else:
                    st.error('Incorrect code.')
        return
    verified = st.session_state.verified_email
    st.caption('Managing alerts for ' + verified)
    if st.button('Switch email', key=key('switch')):
        st.session_state.pop('verified_email', None)
        st.session_state.pop('alert_preview', None)
        st.rerun()
    with database.connect() as db:
        initialize(db)
        row = db.execute('SELECT options,active FROM subscriptions WHERE email=?', (verified,)).fetchone()
    existing = json.loads(row['options']) if row else {}
    if row:
        st.caption(('Active' if row['active'] else 'Paused') + ' schedule · ' + (f"Every {existing.get('interval_minutes', 5)} minutes" if existing.get('cadence') == 'Interval' else existing.get('cadence', 'Weekdays') + ' · ' + existing.get('send_at', os.getenv('CAREER_SEND_AT', '08:00')) + ' · ' + existing.get('timezone', os.getenv('CAREER_TZ', 'America/New_York'))))
    base = options if options is not None else existing or None
    if base is not None:
        opt = st.checkbox('Use résumé skill matching in emails', value=bool(existing.get('match_skills')), key=key('skills'))
        st.caption('Opt-in stores only matched vocabulary keywords, never your full résumé. Keyword overlap is not proof of qualification.')
        if opt and not resume.strip() and not existing.get('match_skills'):
            st.warning('Add a résumé on Find jobs to enable skill matching.')
        profile = with_skills(base, resume, opt)
        if opt and not resume.strip():
            profile['match_skills'] = existing.get('match_skills', [])
        if mode in (None, 'now'):
            if st.button('Preview up to 3 new matches', key=key('preview')):
                st.session_state.pop('alert_preview', None)
                try:
                    with st.spinner('Checking live employer listings…'):
                        jobs, warnings = preview(verified, profile)
                    st.session_state.alert_preview = dict(email=verified, profile=profile, jobs=jobs, warnings=warnings, id=secrets.token_urlsafe(18))
                except (ValueError, RuntimeError, OSError) as exc:
                    st.error(str(exc))
            pending = st.session_state.get('alert_preview')
            if pending and pending['email'] == verified and pending['profile'] == profile:
                if pending['warnings']:
                    st.warning('Some employer sources unavailable; matches may be incomplete.')
                for job in pending['jobs']:
                    st.write(f"**{job['title']} — {job['company']}** · {job['location']}")
                    st.caption(reason(job, profile))
                    st.link_button('Apply on company site', job['url'])
                if not pending['jobs']:
                    st.info('No new matching jobs to send.')
                elif st.button('Confirm and send email', key=key('send'), type='primary'):
                    status = send_reserved(verified, pending['jobs'], pending['warnings'], profile, 'manual:'+pending['id'])
                    st.session_state.pop('alert_preview', None)
                    if status == 'sent':
                        st.success('Email sent.')
                    elif status == 'uncertain':
                        st.warning('Delivery uncertain. Check your inbox; these jobs will not be resent automatically.')
                    else:
                        st.info('No new jobs sent; matches may already have been delivered.')
        if mode in (None, 'schedule'):
            st.caption('Schedule uses a copy of these search filters. Save the schedule again to apply changed filters.')
            cadence = st.selectbox('Frequency', ['Daily', 'Weekdays', 'Interval'], index=['Daily', 'Weekdays', 'Interval'].index(existing.get('cadence', 'Weekdays')), key=key('cadence'))
            interval = 5
            if cadence == 'Interval':
                choices = [1,2,3,4,5,10,15,30,60,120,360]
                interval = st.selectbox('Check every (minutes)', choices, index=choices.index(existing.get('interval_minutes', 5)), key=key('interval'))
                st.caption('Checks for unseen jobs only; no email if there are no new matches. Sources may take longer than your interval.')
            send_at = st.time_input('Local delivery time', value=wall_time.fromisoformat(existing.get('send_at', os.getenv('CAREER_SEND_AT', '08:00'))), step=60, disabled=cadence == 'Interval', key=key('time'))
            zones = ['America/New_York','America/Chicago','America/Denver','America/Los_Angeles','America/Phoenix','America/Anchorage','Pacific/Honolulu','UTC']
            old_zone = existing.get('timezone', os.getenv('CAREER_TZ', zones[0]))
            if old_zone not in zones:
                zones.append(old_zone)
            zone = st.selectbox('Time zone', zones, index=zones.index(old_zone), disabled=cadence == 'Interval', key=key('zone'))
            consent = st.checkbox('I want scheduled job alerts at this time.', key=key('consent'))
            if st.button('Save schedule / resume alerts', disabled=not consent, key=key('save')):
                schedule = dict(profile, cadence=cadence, send_at=send_at.strftime('%H:%M'), timezone=zone)
                if cadence == 'Interval':
                    schedule.update(interval_minutes=interval, interval_start=int(time.time()))
                with database.connect() as db:
                    initialize(db)
                    db.execute('INSERT INTO subscriptions VALUES (?,?,1) ON CONFLICT(email) DO UPDATE SET options=excluded.options,active=1', (verified, json.dumps(schedule)))
                st.success('Schedule saved. Delivery requires the configured worker to be running.')
    if row and st.button('Pause alerts', disabled=not row['active'], key=key('pause')):
        with database.connect() as db:
            db.execute('UPDATE subscriptions SET active=0 WHERE email=?', (verified,))
        st.success('Scheduled alerts paused.')
