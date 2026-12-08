"""Shared visual design for the Streamlit pages."""
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent


def apply_theme(mode):
    palettes = {
        'Light': {
            'background': '#f6f8fc', 'surface': '#ffffff', 'field': '#f7f9fc',
            'text': '#172b46', 'muted': '#64748b', 'border': '#dce4f0',
            'accent': '#4338ca', 'tint': '#eef0ff', 'shadow': '0 8px 30px #263b6210',
        },
        'Dark': {
            'background': '#0e1625', 'surface': '#162237', 'field': '#1c2b43',
            'text': '#eaf0fb', 'muted': '#a6b6cd', 'border': '#30415c',
            'accent': '#b8b1ff', 'tint': '#2a2e51', 'shadow': '0 8px 30px #00000020',
        },
    }
    palette = palettes[mode]
    variables = ';'.join('--cl-' + name + ':' + value for name, value in palette.items())
    stylesheet = (ROOT / 'styles.css').read_text(encoding='utf-8')
    st.html('<style>:root{' + variables + ';color-scheme:' + mode.lower() + ';}' + stylesheet + '</style>')


def brand():
    st.html('''<div class="brand"><span class="brand-mark">C</span>
    <div><div class="brand-name">Career Launch<span>Agent</span></div>
    <div class="brand-subtitle">Your IT career, moving forward</div></div></div>''')


def intro(title, description):
    import html
    st.html('<section class="page-intro"><h1>' + html.escape(title) + '</h1><p>' +
            html.escape(description) + '</p></section>')
