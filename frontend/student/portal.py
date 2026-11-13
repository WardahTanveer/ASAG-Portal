import streamlit as st

from frontend.student import dashboard
from frontend.student import courses
from frontend.student import assessments
from frontend.student import performance


def render(page):

    if page == "dashboard":
        dashboard.render()

    elif page == "courses":
        courses.render()

    elif page == "assessments":
        assessments.render()

    elif page == "performance":
        performance.render()

    else:
        st.error("Page not found.")