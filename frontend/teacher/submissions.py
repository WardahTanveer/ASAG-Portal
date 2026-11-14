import html
import streamlit as st

from backend.teacher_service import (
    get_teacher_submission_options,
    get_teacher_submissions,
    get_teacher_submission_details,
    save_teacher_review,
    retry_submission_grading,
)

def safe_html(value, fallback=""):
    return html.escape(str(value if value else fallback))

def inject_submission_styles():
    st.markdown("""
    <style>
    .submission-banner {
        background: linear-gradient(110deg, #F0EDFF, #F8F6FF);
        border: 1px solid #E9E4FF;
        border-radius: 15px;
        padding: 23px 26px;
        margin-bottom: 22px;
    }

    .submission-banner-title {
        font-family: 'Manrope', sans-serif;
        font-size: 23px;
        font-weight: 800;
        color: #292943;
    }

    .submission-banner-subtitle {
        color: #85839e;
        font-size: 13px;
        margin-top: 4px;
    }

    .submission-status {
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
    }

    .status-pending {
        background: #F0ECFF;
        color: #6555C8;
    }

    .status-progress {
        background: #F3F0FF;
        color: #897CCF;
    }

    .status-reviewed {
        background: #F1F0F5;
        color: #777487;
    }

    .status-awaiting {
        background: #FFF4E5;
        color: #A66A20;
    }

    /* In-progress arrow button */
    [class*="st-key-review-progress-"] button {
        background: #B9B0F2 !important;
        border: 1px solid #B9B0F2 !important;
        color: white !important;
    }

    [class*="st-key-review-progress-"] button:hover {
        background: #A69AE9 !important;
        border-color: #A69AE9 !important;
        color: white !important;
    }

    /* Reviewed arrow button */
    [class*="st-key-review-reviewed-"] button {
        background: #F7F6FA !important;
        border: 1px solid #EAE8F0 !important;
        color: #625F70 !important;
    }

    [class*="st-key-review-reviewed-"] button:hover {
        background: #EFEDF5 !important;
        border-color: #DEDCE8 !important;
        color: #514D63 !important;
    }

    /* Awaiting grading arrow button */
    [class*="st-key-review-awaiting-"] button {
        background: #F7F6FA !important;
        border: 1px solid #EAE8F0 !important;
        color: #777487 !important;
    }

    .submission-question {
        font-family: 'Manrope', sans-serif;
        font-size: 16px;
        font-weight: 750;
        color: #292943;
        margin-bottom: 5px;
    }

    .submission-section-label {
        color: #85839e;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: .5px;
        margin-bottom: 6px;
    }

    .answer-box {
        background: #F8F7FB;
        border: 1px solid #EEECF4;
        border-radius: 10px;
        padding: 13px 15px;
        color: #46445A;
        font-size: 13px;
        line-height: 1.6;
        white-space: pre-wrap;
    }

    .ai-box {
        background: #F4F1FF;
        border: 1px solid #E8E2FF;
        border-radius: 10px;
        padding: 13px 15px;
        color: #514B78;
        font-size: 13px;
        line-height: 1.6;
        white-space: pre-wrap;
    }
    </style>
    """, unsafe_allow_html=True)


def render_banner():
    st.markdown("""
    <div class="submission-banner">
        <div class="submission-banner-title">Submissions</div>
        <div class="submission-banner-subtitle">
            Review student submissions and manage AI grading results.
        </div>
    </div>
    """, unsafe_allow_html=True)


def format_datetime(value):
    if not value:
        return "—"

    return value.strftime("%d %b %Y, %I:%M %p")


def render_status(status):
    styles = {
        "Pending": "status-pending",
        "In progress": "status-progress",
        "Reviewed": "status-reviewed",
        "Awaiting grading": "status-awaiting",
    }

    css_class = styles.get(status, "status-reviewed")

    st.markdown(
        f'<span class="submission-status {css_class}">{status}</span>',
        unsafe_allow_html=True,
    )


def open_submission(submission_id):
    st.session_state["selected_submission_id"] = str(submission_id)
    st.session_state["submission_page_view"] = "details"


def render_submission_list(teacher_id):
    options = get_teacher_submission_options(teacher_id)

    courses = options["courses"]
    assessments = options["assessments"]

    st.markdown("### All submissions")
    st.caption("Browse, filter, and review student attempts.")

    # Filters
    filter_cols = st.columns([1.2, 1.2, 1.1, 1.5])

    with filter_cols[0]:
        course_options = {
            "All courses": None,
        }
        course_options.update({
            course["name"]: course["id"]
            for course in courses
        })

        selected_course_name = st.selectbox(
            "Course",
            list(course_options.keys()),
            key="submission_course_filter",
        )

        selected_course_id = course_options[selected_course_name]

    filtered_assessments = [
        assessment for assessment in assessments
        if (
            selected_course_id is None
            or assessment["course_id"] == selected_course_id
        )
    ]

    with filter_cols[1]:
        assessment_options = {
            "All assessments": None,
        }
        assessment_options.update({
            assessment["name"]: assessment["id"]
            for assessment in filtered_assessments
        })

        selected_assessment_name = st.selectbox(
            "Assessment",
            list(assessment_options.keys()),
            key="submission_assessment_filter",
        )

        selected_assessment_id = assessment_options[
            selected_assessment_name
        ]

    with filter_cols[2]:
        status_options = [
            "All statuses",
            "Pending",
            "In progress",
            "Reviewed",
            "Awaiting grading",
        ]

        selected_status = st.selectbox(
            "Review status",
            status_options,
            key="submission_status_filter",
        )

    with filter_cols[3]:
        search_query = st.text_input(
            "Search student",
            placeholder="Enter student name...",
            key="submission_student_search",
        )

    review_status = (
        None if selected_status == "All statuses"
        else selected_status
    )

    submissions = get_teacher_submissions(
        teacher_id=teacher_id,
        course_id=selected_course_id,
        assessment_id=selected_assessment_id,
        review_status=review_status,
        search_query=search_query,
    )

    st.markdown("")
    st.caption(f"{len(submissions)} submission(s) found")

    if not submissions:
        st.info("No submissions match the selected filters.")
        return

    # Table header
    header_cols = st.columns([1.5, 1.35, 1.55, 1.35, 1.15, 0.35])

    headers = [
        "Student",
        "Course",
        "Assessment",
        "Submitted",
        "Review status",
        "",
    ]

    for col, heading in zip(header_cols, headers):
        with col:
            if heading:
                st.markdown(
                    f"<div style='font-size:12px;font-weight:700;"
                    f"color:#85839e;padding:5px 0;'>{heading}</div>",
                    unsafe_allow_html=True,
                )

    st.divider()

    # Submission rows
    for submission in submissions:
        submission_id = str(submission["submission_id"])
        status = submission["review_status"]

        row_cols = st.columns([1.5, 1.35, 1.55, 1.35, 1.15, 0.35])

        with row_cols[0]:
            st.markdown(
                f"**{submission['student_name']}**"
            )
            st.caption(f"Attempt {submission['attempt_number']}")

        with row_cols[1]:
            st.markdown(submission["course_name"])

        with row_cols[2]:
            st.markdown(submission["assessment_name"])

        with row_cols[3]:
            st.markdown(format_datetime(submission["submitted_at"]))

        with row_cols[4]:
            render_status(status)

        with row_cols[5]:
            if status == "Pending":
                button_type = "primary"
                button_key = f"review-pending-{submission_id}"

            elif status == "In progress":
                button_type = "secondary"
                button_key = f"review-progress-{submission_id}"

            elif status == "Reviewed":
                button_type = "secondary"
                button_key = f"review-reviewed-{submission_id}"

            else:
                button_type = "secondary"
                button_key = f"review-awaiting-{submission_id}"

            if st.button(
                "→",
                key=button_key,
                type=button_type,
                help="Open submission",
                use_container_width=True,
            ):
                open_submission(submission_id)
                st.rerun()

        st.divider()

def retry_grading(teacher_id, submission_id):
    grading_status = st.status(
        "AI grading in progress...",
        expanded=True,
    )

    try:
        grading_status.write(
            "Processing answers that are still awaiting grading..."
        )

        result = retry_submission_grading(
            teacher_id,
            submission_id,
        )

        st.session_state[
            f"grading-notice-{submission_id}"
        ] = {
            "success": result.get("success", False),
            "message": result.get("message", "No response message."),
            "graded_count": result.get("graded_count"),
            "total_count": result.get("total_count"),
        }

        if result.get("success"):
            grading_status.update(
                label="AI grading completed!",
                state="complete",
                expanded=False,
            )
        else:
            grading_status.update(
                label="AI grading incomplete",
                state="error",
                expanded=True,
            )

    except Exception as e:
        st.session_state[
            f"grading-notice-{submission_id}"
        ] = {
            "success": False,
            "message": str(e),
        }

        grading_status.update(
            label="AI grading encountered an error",
            state="error",
            expanded=True,
        )

    st.rerun()

def render_submission_details(teacher_id, submission_id):
    data = get_teacher_submission_details(
        teacher_id,
        submission_id,
    )

    if not data:
        st.error("Submission not found or you do not have access to it.")

        if st.button("← Back to submissions"):
            st.session_state["submission_page_view"] = "list"
            st.rerun()

        return

    submission = data["submission"]
    answers = data["answers"]

    if st.button("← Back to submissions", type="secondary"):
        st.session_state["submission_page_view"] = "list"
        st.rerun()

    st.markdown("")

    st.markdown(f"## {submission['assessment_name']}")
    st.caption(
        f"{submission['student_name']}  ·  "
        f"{submission['course_name']}  ·  "
        f"Attempt {submission['attempt_number']}"
    )

    info_cols = st.columns(3)

    with info_cols[0]:
        st.markdown("**Submitted**")
        st.caption(format_datetime(submission["submitted_at"]))

    with info_cols[1]:
        st.markdown("**Student email**")
        st.caption(submission["student_email"])

    with info_cols[2]:
        st.markdown("**Submission status**")
        st.caption(submission["status"].capitalize())

    st.divider()

    st.markdown("### Answer review")
    st.caption(
        "Review the AI-generated grading and make changes where necessary. "
        "Each saved review is retained in the review history."
    )

    if not answers:
        st.info("This submission does not contain any answers.")
        return

    # -----------------------------------------------------
    # AI GRADING PROGRESS
    # -----------------------------------------------------

    total_questions = len(answers)

    graded_questions = sum(
        1
        for answer in answers
        if answer["model_score"] is not None
    )

    st.markdown("### AI grading progress")

    progress = (
        graded_questions / total_questions
        if total_questions > 0
        else 0
    )

    st.progress(
        progress,
        text=(
            f"{graded_questions}/{total_questions} "
            f"questions graded"
        ),
    )

    if graded_questions < total_questions:
        remaining = total_questions - graded_questions

        st.warning(
            f"{remaining} answer(s) are still awaiting AI grading."
        )

        if st.button(
            "Retry AI grading",
            icon=":material/refresh:",
            type="primary",
            use_container_width=True,
            key=f"retry-grading-{submission_id}",
        ):
            retry_grading(
                teacher_id,
                submission_id,
            )

    else:
        st.success("All answers have been graded.")

    st.divider()

    grading_notice = st.session_state.get(
        f"grading-notice-{submission_id}"
    )

    if grading_notice:
        if grading_notice["success"]:
            st.success(grading_notice["message"])
        else:
            st.error(
                f"Grading failed: {grading_notice['message']}"
            )

    # -----------------------------------------------------
    # INDIVIDUAL ANSWER REVIEWS
    # -----------------------------------------------------

    for answer in answers:
        answer_id = str(answer["answer_id"])
        question_number = answer["question_number"]

        max_marks = float(answer["max_marks"] or 0)
        model_score = answer["model_score"]

        with st.container(border=True):
            st.markdown(
                f'<div class="submission-question">'
                f'Question {question_number}</div>',
                unsafe_allow_html=True,
            )

            st.markdown(answer["question_text"])

            st.markdown(
                '<div class="submission-section-label">'
                'Reference answer</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="answer-box">'
                f'{safe_html(answer["reference_answer"], "No reference answer available.")}'
                f'</div>',
                unsafe_allow_html=True,
            )

            st.markdown("")
            st.markdown(
                '<div class="submission-section-label">'
                'Student answer</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="answer-box">'
                f'{safe_html(answer["student_answer"], "No answer submitted.")}'
                f'</div>',
                unsafe_allow_html=True,
            )

            st.markdown("")

            if model_score is None:
                st.warning(
                    "This answer has not been graded by the AI yet. "
                    "Teacher review will be available once grading is complete."
                )
                continue

            ai_marks = float(model_score) * max_marks

            st.markdown("**AI grading result**")

            ai_cols = st.columns([1, 1, 2])

            with ai_cols[0]:
                st.metric(
                    "AI score",
                    f"{ai_marks:.2f} / {max_marks:.2f}",
                )

            with ai_cols[1]:
                st.metric(
                    "Predicted label",
                    answer["predicted_label"] or "—",
                )

            with ai_cols[2]:
                st.caption(
                    f"Model: {answer['model_name'] or '—'}"
                )
                st.caption(
                    f"Retriever: {answer['retriever_name'] or '—'}"
                )

            st.markdown(
                '<div class="submission-section-label">'
                'AI feedback</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="ai-box">'
                f'{safe_html(answer["ai_feedback"], "No AI feedback available.")}'
                f'</div>',
                unsafe_allow_html=True,
            )

            st.markdown("")
            st.markdown("**Teacher review**")

            current_score = (
                float(answer["revised_score"]) * max_marks
                if answer["revised_score"] is not None
                else ai_marks
            )

            current_feedback = (
                answer["revised_feedback"]
                if answer["revised_feedback"] is not None
                else (answer["ai_feedback"] or "")
            )

            current_comments = answer["teacher_comments"] or ""

            if answer["review_number"]:
                st.caption(
                    f"Previously reviewed · "
                    f"Revision {answer['review_number']}"
                )
            else:
                st.caption("Not reviewed yet")

            with st.form(key=f"review-form-{answer_id}"):

                revised_marks = st.number_input(
                    "Final score",
                    min_value=0.0,
                    max_value=max_marks,
                    value=min(current_score, max_marks),
                    step=0.25,
                    key=f"score-{answer_id}",
                    help=f"Enter the final score out of {max_marks:g} marks.",
                )

                revised_feedback = st.text_area(
                    "Final feedback",
                    value=current_feedback,
                    height=120,
                    key=f"feedback-{answer_id}",
                )

                comments = st.text_area(
                    "Private teacher comments (optional)",
                    value=current_comments,
                    height=75,
                    key=f"comments-{answer_id}",
                    help="These comments are for the teacher's records.",
                )

                submitted = st.form_submit_button(
                    "Save review",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    normalized_score = (
                        revised_marks / max_marks
                        if max_marks > 0
                        else 0
                    )

                    success, message = save_teacher_review(
                        teacher_id=teacher_id,
                        answer_id=answer_id,
                        revised_score=normalized_score,
                        revised_feedback=revised_feedback,
                        comments=comments,
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)


def render():
    inject_submission_styles()
    render_banner()

    # The authenticated user's UUID is stored in session state.
    user = st.session_state.get("user", {})
    teacher_id = (
        user.get("id")
        if str(user.get("role", "")).lower() == "teacher"
        else None
    )

    if not teacher_id:
        st.error("Unable to identify the logged-in teacher.")
        return

    if "submission_page_view" not in st.session_state:
        st.session_state["submission_page_view"] = "list"

    if st.session_state["submission_page_view"] == "details":
        submission_id = st.session_state.get(
            "selected_submission_id"
        )

        if submission_id:
            render_submission_details(
                teacher_id,
                submission_id,
            )
        else:
            st.session_state["submission_page_view"] = "list"
            render_submission_list(teacher_id)

    else:
        render_submission_list(teacher_id)