"""Private bookmarked searches, independent of email or resume."""
import json
import secrets
import database

def save(settings, name, token=None):
    token = token or secrets.token_urlsafe(32)
    with database.connect() as db:
        db.execute('''INSERT INTO saved_searches(token,name,settings,seen) VALUES (?,?,?,'[]')
            ON CONFLICT(token) DO UPDATE SET name=excluded.name,settings=excluded.settings,
            seen=CASE WHEN saved_searches.settings=excluded.settings THEN saved_searches.seen ELSE '[]' END''',
            (token, name, json.dumps(settings, sort_keys=True)))
    return token

def load(token):
    if not token or len(token) > 100:
        return None
    with database.connect() as db:
        row = db.execute('SELECT * FROM saved_searches WHERE token=?', (token,)).fetchone()
    return dict(name=row['name'], settings=json.loads(row['settings']), seen=json.loads(row['seen'])) if row else None

def mark_seen(token, urls):
    with database.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT seen FROM saved_searches WHERE token=?', (token,)).fetchone()
        if row:
            seen = set(json.loads(row['seen']))
            new = set(urls) - seen
            db.execute('UPDATE saved_searches SET seen=? WHERE token=?', (json.dumps(sorted(seen | set(urls))), token))
            return new
    return set()
