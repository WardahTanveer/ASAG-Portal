
import streamlit as st

from backend.auth_service import register_user


def render():
    """Render the ASAG Portal registration page."""

    _, center, _ = st.columns([1, 1.4, 1])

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
                <h2>Create your account</h2>
                <p>Join ASAG Portal and get started.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("register_form"):
            name = st.text_input(
                "Full name",
                placeholder="Enter your full name",
            )

            email = st.text_input(
                "Email address",
                placeholder="you@example.com",
            )

            role = st.selectbox(
                "I want to register as",
                ["Student", "Teacher"],
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Create a password",
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                placeholder="Re-enter your password",
            )

            submitted = st.form_submit_button(
                "Create account",
                use_container_width=True,
                type="primary",
            )

            if submitted:
                if not all(
                    [name.strip(), email.strip(), password, confirm_password]
                ):
                    st.error("Please fill in all the fields.")

                elif "@" not in email or "." not in email.split("@")[-1]:
                    st.error("Please enter a valid email address.")

                elif len(password) < 8:
                    st.error("Password must contain at least 8 characters.")

                elif password != confirm_password:
                    st.error("The passwords do not match.")

                else:
                    try:
                        success, message = register_user(
                            name=name.strip(),
                            email=email.strip(),
                            password=password,
                            role=role,
                        )

                        if success:
                            st.success(message)
                            st.session_state.auth_page = "login"
                            st.rerun()

                        else:
                            st.error(message)

                    except Exception:
                        st.error(
                            "Something went wrong during registration. "
                            "Please try again."
                        )

        st.markdown(
            """
            <div class="auth-footer">
                Already have an account?
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "Sign in instead",
            use_container_width=True,
            key="go_to_login",
        ):
            st.session_state.auth_page = "login"
            st.rerun()
