
import html

import pandas as pd
import streamlit as st

from backend.teacher_service import (
    get_dashboard_data,
    get_teacher_courses,
)


def render():

    user = st.session_state.get("user") or {}

    teacher_id = user.get("id")
    teacher_name = html.escape(user.get("name") or "Teacher")

    if not teacher_id:
        st.error("Unable to identify the logged-in teacher.")
        return

    # -----------------------------------
    # FETCH DASHBOARD DATA
    # -----------------------------------

    try:
        data = get_dashboard_data(teacher_id)
        recent_courses = get_teacher_courses(teacher_id)[:3]

    except Exception as e:
        st.error("Unable to load dashboard data.")
        st.exception(e)
        return

    stats = data["stats"]
    distribution = data["distribution"]
    needs_review = data["needs_review"]

    # -----------------------------------
    # WELCOME BANNER
    # -----------------------------------

    st.markdown(
        f"""
        <div class="banner">
            <div>
                <h2>Welcome back, {teacher_name}!</h2>
                <p>
                    Create assessments, manage questions
                    and review AI-graded submissions.
                </p>
            </div>
            <div class="big">
                <span class="material-symbols-rounded"
                    style="font-size:54px;">
                    school
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -----------------------------------
    # STATISTICS
    # -----------------------------------

    average = stats["class_average"]

    average_display = (
        f"{average:.1f}%"
        if average is not None
        else "—"
    )

    stat_items = [
        ("book", "Courses", stats["courses"]),
        ("assignment", "Assessments", stats["assessments"]),
        ("inbox", "Submissions", stats["submissions"]),
        ("trending_up", "Class Average", average_display),
    ]

    cols = st.columns(4)

    for col, (icon, label, value) in zip(cols, stat_items):

        with col:
            st.markdown(
                f"""
                <div class="stat">
                    <div class="ic">
                        <span class="material-symbols-rounded"
                            style="font-size:25px;">
                            {icon}
                        </span>
                    </div>
                    <div>
                        <div class="lb">{label}</div>
                        <div class="vl">{value}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")

    # -----------------------------------
    # SCORE DISTRIBUTION
    # -----------------------------------

    left, right = st.columns([1.65, 1])

    with left:

        st.markdown("### Score distribution")

        total_scored = sum(distribution.values())

        if total_scored == 0:

            st.info(
                "Score distribution will appear here "
                "once students complete graded assessments."
            )

        else:

            chart_data = pd.DataFrame(
                {
                    "Submissions": list(distribution.values())
                },
                index=list(distribution.keys()),
            )

            st.bar_chart(
                chart_data,
                use_container_width=True,
                height=280,
            )

            st.caption(
                f"Based on {total_scored} graded submission(s)."
            )

    # -----------------------------------
    # NEEDS REVIEW
    # -----------------------------------

    with right:

        st.markdown("### Needs review")

        with st.container(
            border=True,
        ):

            st.markdown(
                """
                <div style="display:flex; align-items:center; gap:10px;">
                    <span class="material-symbols-rounded"
                        style="font-size:27px; color:#6555df;">
                        rate_review
                    </span>
                    <span style="font-weight:600;">
                        Pending teacher reviews
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div style="
                    font-family:'Manrope',sans-serif;
                    font-size:36px;
                    font-weight:800;
                    color:#20213b;
                    margin:14px 0 4px;
                ">
                    {needs_review}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if needs_review:
                st.warning(
                    f"{needs_review} submission(s) have answers "
                    "awaiting teacher review."
                )
            else:
                st.success("You're all caught up!")

            if st.button(
                "View submissions",
                icon=":material/arrow_forward:",
                use_container_width=True,
                key="dashboard_view_submissions",
            ):
                st.session_state.page = "submissions"
                st.rerun()


    # -----------------------------------
    # RECENT COURSES
    # -----------------------------------

    st.write("")
    st.markdown("### Recent courses")

    if not recent_courses:

        st.info(
            "Your recently created courses will appear here."
        )

    else:

        cols = st.columns(3)

        for col, course in zip(cols, recent_courses):

            with col:

                with st.container(
                    border=True,
                    key=f"course-card-{course['id']}"
                ): 

                    st.markdown(f"**{course['name']}**")

                    description = course["description"]

                    if description:
                        st.caption(
                            description[:75]
                            + ("…" if len(description) > 75 else "")
                        )
                    else:
                        st.caption("No description available.")

                    st.write("")

                    st.markdown(
                        f"""
                        <div style="display:flex;gap:14px;
                            color:#85859a;font-size:12px;">
                            <span>
                                <span class="material-symbols-rounded"
                                    style="font-size:15px;
                                    vertical-align:middle;">
                                    group
                                </span>
                                {course['students']}
                            </span>
                            <span>
                                <span class="material-symbols-rounded"
                                    style="font-size:15px;
                                    vertical-align:middle;">
                                    assignment
                                </span>
                                {course['assessments']}
                            </span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.write("")

                    if st.button(
                        "Open course",
                        icon=":material/arrow_forward:",
                        key=f"dashboard_course_{course['id']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        st.session_state.page = "courses"
                        st.session_state.selected_course_id = course["id"]
                        st.session_state.course_view = "details"
                        st.rerun()

        if len(recent_courses) == 3 or len(recent_courses) > 0:

            if st.button(
                "View all courses",
                icon=":material/arrow_forward:",
                key="dashboard_all_courses",
            ):
                st.session_state.page = "courses"
                st.session_state.course_view = "list"
                st.rerun()


    # -----------------------------------
    # EMPTY STATE
    # -----------------------------------

    if stats["courses"] == 0:

        st.write("")

        st.info(
            "You haven't created any courses yet. "
            "Head over to Courses to get started."
        )

