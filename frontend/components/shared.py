import html
import streamlit as st

LABEL_COLOR = {
    "correct": "#16a34a",
    "partially correct": "#d97706",
    "incorrect": "#dc2626",
    "not graded": "#6b7280",
}

def esc(value):
    """Escape text before inserting it into HTML."""
    return html.escape(str(value))

def banner(title, subtitle, emoji="📖"):
    st.markdown(
        f"""
        <div class="banner">
            <div>
                <h2>{esc(title)}</h2>
                <p>{esc(subtitle)}</p>
            </div>
            <div class="big">{emoji}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def stat(col, icon, label, value):
    col.markdown(
        f"""
        <div class="stat">
            <div class="ic">{icon}</div>
            <div>
                <div class="lb">{esc(label)}</div>
                <div class="vl">{esc(value)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def pill(text, color="#5b4fd6"):
    return (
        f'<span class="pill" '
        f'style="background:{color}1f;color:{color}">'
        f'{esc(text)}</span>'
    )

def label_pill(label):
    normalized = str(label).strip().lower()
    color = LABEL_COLOR.get(normalized, "#6b7280")
    return pill(str(label).title(), color)

def bar(pct):
    value = max(0, min(100, pct or 0))
    return (
        f'<div class="bar">'
        f'<div style="width:{value}%"></div>'
        f'</div>'
    )