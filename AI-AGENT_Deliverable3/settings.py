from datetime import datetime
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent

def load_env():
    # Streamlit Secrets are optional when running the CLI or VS Code.
    try:
        import streamlit as st
        for key in ('RESEND_API_KEY', 'ALERT_EMAIL',
                    'EMAIL_FROM', 'CAREER_APP_URL', 'OPENAI_API_KEY', 'OPENAI_MODEL',
                    'CAREER_DB', 'CAREER_TZ', 'CAREER_SEND_AT'):
            if key in st.secrets:
                os.environ.setdefault(key, str(st.secrets[key]))
    except (FileNotFoundError, ImportError):
        pass
    path = ROOT / '.env'
    if path.is_file():
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip() and not line.lstrip().startswith('#'):
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

def clock():
    return datetime.now(ZoneInfo(os.getenv('CAREER_TZ', 'America/New_York')))
