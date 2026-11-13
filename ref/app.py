"""ASAG Portal: student view and teacher view. Run: streamlit run app.py"""
import streamlit as st

import core
import student
import teacher
from core import S_NAV, T_NAV

st.set_page_config(page_title="ASAG Portal", page_icon="🎓", layout="wide")
core.inject_css()
role = st.session_state.get("role", "Student")
with st.sidebar:
    st.markdown('<div class="logo">🎓 <b>ASAG Portal</b></div>', unsafe_allow_html=True)
    nav = st.radio("Menu", S_NAV if role == "Student" else T_NAV, key="nav_student" if role == "Student" else "nav_teacher",
                   label_visibility="collapsed", on_change=core.reset_view)
    st.divider()
    st.radio("View as", ["Student", "Teacher"], key="role", horizontal=True)
    core.grader_box()
    who = core.STUDENT if role == "Student" else {"name": "Teacher", "email": "teacher@uni.edu"}
    st.caption(f"👤 **{who['name']}**  \n{who['email']}")
(student if role == "Student" else teacher).render(nav)
