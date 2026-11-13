
import streamlit as st

st.set_page_config(
    page_title="ASAG Portal",
    page_icon="🎓",
    layout="wide",
)

from frontend.components.styles import inject_css
from frontend.components.sidebar import render_sidebar, logout
from frontend.auth import login, register
from frontend.student import portal as student_portal
from frontend.teacher import portal as teacher_portal


# -----------------------------------
# APPLICATION STYLING
# -----------------------------------

inject_css()


# -----------------------------------
# SESSION STATE INITIALIZATION
# -----------------------------------

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "auth_page" not in st.session_state:
    st.session_state.auth_page = "login"

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "dashboard"


# -----------------------------------
# AUTHENTICATION
# -----------------------------------

if not st.session_state.authenticated:

    # Clear stale user information
    st.session_state.user = None

    if st.session_state.auth_page == "register":
        register.render()
    else:
        login.render()


# -----------------------------------
# AUTHENTICATED APPLICATION
# -----------------------------------

else:

    user = st.session_state.user

    # Validate session user
    if not user or user.get("role") not in ("Student", "Teacher"):
        logout()

    role = user["role"]

    # Render sidebar and retrieve selected page
    page = render_sidebar(user, role)

    # Route to the appropriate portal
    if role == "Student":
        student_portal.render(page)

    elif role == "Teacher":
        teacher_portal.render(page)
