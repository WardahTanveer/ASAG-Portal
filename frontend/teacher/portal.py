import streamlit as st

from frontend.teacher import dashboard
from frontend.teacher import courses
from frontend.teacher import assessments
from frontend.teacher import question_bank
from frontend.teacher import submissions


def render(page):

    if page == "dashboard":
        dashboard.render()

    elif page == "courses":
        courses.render()

    elif page == "assessments":
        assessments.render()

    elif page == "question_bank":
        question_bank.render()

    elif page == "submissions":
        submissions.render()

    else:
        st.error("Page not found.")