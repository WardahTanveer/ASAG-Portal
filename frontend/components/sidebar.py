
import html
import streamlit as st

STUDENT_LINKS = [
    ("dashboard", "Dashboard", "dashboard"),
    ("courses", "Courses", "book"),
    ("assessments", "Assessments", "assignment_turned_in"),
    ("performance", "Performance", "bar_chart"),
]

TEACHER_LINKS = [
    ("dashboard", "Dashboard", "dashboard"),
    ("courses", "Courses", "book"),
    ("assessments", "Assessments", "assignment_turned_in"),
    ("question_bank", "Question Bank", "library_books"),
    ("submissions", "Submissions", "fact_check"),
]


def get_initials(name):
    parts = str(name).strip().split()
    return "".join(part[0] for part in parts[:2]).upper() or "U"


def logout():
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.role = None
    st.session_state.page = "dashboard"
    st.session_state.auth_page = "login"
    st.session_state.profile_open = False
    st.rerun()


def render_sidebar(user, role):
    links = STUDENT_LINKS if role == "Student" else TEACHER_LINKS
    valid_pages = [link[0] for link in links]

    if st.session_state.get("page") not in valid_pages:
        st.session_state.page = "dashboard"

    if "profile_open" not in st.session_state:
        st.session_state.profile_open = False

    with st.sidebar:

        # Brand
        st.markdown(
            """
            <div class="brand-header">
                <div class="brand-mark">
                    <span class="material-symbols-rounded">school</span>
                </div>
                <div class="brand-text">
                    <div class="brand-name">ASAG Portal</div>
                    <div class="brand-subtitle">Learn. Practice. Improve.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation
        st.markdown(
            '<div class="sidebar-caption">MENU</div>',
            unsafe_allow_html=True,
        )

        for page_id, label, icon in links:
            active = st.session_state.page == page_id

            if st.button(
                label,
                icon=f":material/{icon}:",
                key=f"nav_{page_id}",
                type="primary" if active else "secondary",
                use_container_width=True,
            ):
                st.session_state.page = page_id
                st.rerun()

        # Bottom section
        st.button(
            "Settings",
            icon=":material/settings:",
            key="settings_button",
            disabled=True,
            use_container_width=True,
        )

        st.divider()

        
        # Profile row + three-dot menu
        name = str(user.get("name") or role)
        email = str(user.get("email") or "")
        initials = get_initials(name)

        profile_col, menu_col = st.columns([5, 1], vertical_alignment="center")

        with profile_col:
            st.markdown(
                f"""
                <div class="profile">
                    <div class="avatar">{html.escape(initials)}</div>
                    <div class="profile-info">
                        <div class="profile-name">{html.escape(name)}</div>
                        <div class="profile-role">{html.escape(role)}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with menu_col:
            with st.popover(
                "",
                icon=":material/more_vert:",
                use_container_width=True,
                key="profile_menu",
            ):
                st.markdown(
                    f"""
                    <div class="profile-popover-email">
                        {html.escape(email)}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.divider()

                if st.button(
                    "Log out",
                    icon=":material/logout:",
                    key="sidebar_logout",
                    use_container_width=True,
                ):
                    logout()

    return st.session_state.page