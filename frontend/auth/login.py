
import streamlit as st

from backend.auth_service import authenticate_user


def render():
    """Render the ASAG Portal login page."""

    # Centered authentication layout
    _, center, _ = st.columns([1, 1.35, 1])

    with center:
        st.markdown(
            """
            <div class="auth-brand">
                <div class="auth-brand-mark">
                    <span class="material-symbols-rounded">school</span>
                </div>
                <div class="auth-brand-name">ASAG Portal</div>
                <div class="auth-brand-subtitle">
                    Learn. Practice. Improve.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="auth-heading">
                <h2>Welcome back</h2>
                <p>Sign in to continue to your learning space.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form"):
            email = st.text_input(
                "Email address",
                placeholder="you@example.com",
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
            )

            st.markdown(
                '<div class="auth-forgot-placeholder"></div>',
                unsafe_allow_html=True,
            )

            submitted = st.form_submit_button(
                "Sign in",
                use_container_width=True,
                type="primary",
            )

            if submitted:
                if not email.strip() or not password:
                    st.error("Please enter both your email and password.")

                else:
                    try:
                        user = authenticate_user(
                            email=email.strip(),
                            password=password,
                        )

                        if user:
                            st.session_state.authenticated = True
                            st.session_state.user = user
                            st.session_state.role = user["role"]
                            st.session_state.page = "dashboard"

                            st.rerun()

                        else:
                            st.error(
                                "Invalid email or password. Please try again."
                            )

                    except Exception:
                        st.error(
                            "Something went wrong while signing in. "
                            "Please try again."
                        )

        st.markdown(
            """
            <div class="auth-footer">
                Don't have an account?
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "Create an account",
            use_container_width=True,
            key="go_to_register",
        ):
            st.session_state.auth_page = "register"
            st.rerun()