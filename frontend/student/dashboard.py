
import html
import streamlit as st

from backend.student_service import (
    get_student_dashboard_data,
    get_student_courses,
)


def render():

    user = st.session_state.get("user") or {}

    student_id = (
        user.get("id")
        if str(user.get("role", "")).lower() == "student"
        else None
    )

    student_name = html.escape(user.get("name") or "Student")

    if not student_id:
        st.error("Unable to identify the logged-in student.")
        return

    # -----------------------------------
    # FETCH DASHBOARD DATA
    # -----------------------------------

    try:
        data = get_student_dashboard_data(student_id)
        courses = get_student_courses(student_id)

    except Exception as e:
        st.error("Unable to load dashboard data.")
        st.exception(e)
        return

    stats = data["stats"]
    recent_attempts = data["recent_attempts"]

    # -----------------------------------
    # WELCOME BANNER
    # -----------------------------------

    st.markdown(
        f"""
        <div class="banner">
            <div>
                <h2>Welcome back, {student_name}!</h2>
                <p>
                    Continue your learning journey
                    and keep track of your progress.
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

    average = stats["average_score"]

    average_display = (
        f"{float(average):.1f}%"
        if average is not None
        else "—"
    )

    stat_items = [
        (
            "book",
            "Enrolled Courses",
            stats["enrolled_courses"],
        ),
        (
            "assignment_turned_in",
            "Completed Assessments",
            stats["completed_assessments"],
        ),
        (
            "trending_up",
            "Average Score",
            average_display,
        ),
    ]

    cols = st.columns(3)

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
    # MY COURSES
    # -----------------------------------

    st.markdown("### My Courses")

    if not courses:

        st.info(
            "You haven't enrolled in any courses yet. "
            "Your courses will appear here once you're enrolled."
        )

    else:

        cols = st.columns(3)

        for col, course in zip(cols, courses[:3]):

            with col:

                with st.container(
                    border=True,
                    key=f"student-course-card-{course['id']}",
                ):

                    st.markdown(f"**{html.escape(course['name'])}**")

                    if course.get("teacher"):
                        st.caption(
                            f"By {html.escape(course.get('teacher') or 'Instructor not assigned')}"
                        )
                    else:
                        st.caption("Course instructor")

                    description = course["description"]

                    if description:
                        description = str(description)
                        st.caption(
                            html.escape(
                                description[:75]
                                + ("…" if len(description) > 75 else "")
                            )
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
                                    menu_book
                                </span>
                                {course['materials']} materials
                            </span>
                            <span>
                                <span class="material-symbols-rounded"
                                    style="font-size:15px;
                                    vertical-align:middle;">
                                    assignment
                                </span>
                                {course['assessments']} assessments
                            </span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.write("")

                    if st.button(
                        "Open course",
                        icon=":material/arrow_forward:",
                        key=f"student_dashboard_course_{course['id']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        st.session_state.page = "courses"
                        st.session_state.selected_course_id = course["id"]
                        st.session_state.course_view = "details"
                        st.rerun()

        if len(courses) > 0:

            if st.button(
                "View all courses",
                icon=":material/arrow_forward:",
                key="student_dashboard_all_courses",
            ):
                st.session_state.page = "courses"
                st.session_state.course_view = "list"
                st.rerun()

    # -----------------------------------
    # RECENT ASSESSMENTS
    # -----------------------------------

    st.write("")
    st.markdown("### Recent Assessments")

    if not recent_attempts:

        st.info(
            "No assessments completed yet. "
            "Visit your courses to explore available assessments."
        )

    else:

        for attempt in recent_attempts:

            with st.container(
                border=True,
                key=f"student-attempt-{attempt['submission_id']}",
            ):

                left, right = st.columns([4, 1.2])

                with left:

                    st.markdown(
                        f"**{html.escape(attempt['assessment_name'])}**"
                    )

                    st.caption(
                        html.escape(attempt["course_name"])
                        + f" · Attempt {attempt['attempt_number']}"
                    )

                with right:

                    status = attempt["display_status"]

                    if status == "Reviewed":
                        st.markdown(
                            '<span style="color:#16a34a;'
                            'font-size:12px;font-weight:600;">'
                            'Reviewed</span>',
                            unsafe_allow_html=True,
                        )

                    elif status == "Graded":
                        st.markdown(
                            '<span style="color:#6555df;'
                            'font-size:12px;font-weight:600;">'
                            'Graded</span>',
                            unsafe_allow_html=True,
                        )

                    else:
                        st.markdown(
                            '<span style="color:#b7791f;'
                            'font-size:12px;font-weight:600;">'
                            'Submitted</span>',
                            unsafe_allow_html=True,
                        )

                score_col, date_col, action_col = st.columns(
                    [1.2, 2, 1.2]
                )

                with score_col:

                    percentage = attempt["percentage"]

                    if percentage is not None:
                        st.markdown(
                            f"**{percentage:.1f}%**"
                        )
                    else:
                        st.caption("Score pending")

                with date_col:

                    submitted_at = attempt["submitted_at"]

                    if submitted_at:
                        st.caption(
                            submitted_at.strftime("%d %b %Y, %I:%M %p")
                        )
                    else:
                        st.caption("Submission date unavailable")

                with action_col:

                    if st.button(
                        "View",
                        key=f"student_result_{attempt['submission_id']}",
                        use_container_width=True,
                    ):
                        st.session_state.page = "performance"
                        st.session_state.selected_submission_id = (
                            str(attempt["submission_id"])
                        )
                        st.rerun()
