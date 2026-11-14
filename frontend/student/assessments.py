from datetime import datetime, timezone
import html
import streamlit as st

from backend.grader_service import grade_submission
from backend.student_service import (
    get_student_assessments,
    get_student_assessment_details,
    get_student_assessment_questions,
    get_assessment_attempt_summary,
    get_student_attempt_details,
    start_assessment_attempt,
    save_assessment_submission,
    get_student_submission_results,
)


# =========================================================
# NAVIGATION
# =========================================================

def back_to_assessments():
    st.session_state.assessment_view = "list"
    st.session_state.selected_assessment_id = None
    st.session_state.active_submission_id = None
    st.rerun()


def open_assessment(assessment_id):
    st.session_state.selected_assessment_id = assessment_id
    st.session_state.assessment_view = "details"
    st.rerun()


def start_attempt(student_id, assessment_id):
    try:
        success, message, submission = start_assessment_attempt(
            student_id,
            assessment_id,
        )

        if not success:
            st.warning(message)
            return

        st.session_state.active_submission_id = submission["id"]
        st.session_state.assessment_view = "take"
        st.rerun()

    except Exception as e:
        st.error("Unable to start this assessment.")
        st.exception(e)


# =========================================================
# PAGE BANNER
# =========================================================

def render_banner():
    st.markdown(
        """
<div style="display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#f1efff,#f8f7ff);border:1px solid #ebe8ff;border-radius:16px;padding:22px 24px;margin-bottom:24px;">
<div style="width:48px;height:48px;min-width:48px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:#e3dfff;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:27px;">assignment</span>
</div>
<div style="flex:1;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#292943;">My Assessments</div>
<div style="font-size:13px;color:#85839e;margin-top:3px;">Attempt assessments, review your results and track your progress.</div>
</div>
<span class="material-symbols-rounded" style="font-size:55px;color:#d4cef9;margin-right:12px;">quiz</span>
</div>
""",
        unsafe_allow_html=True,
    )


# =========================================================
# ASSESSMENT LIST
# =========================================================

def render_assessment_list(student_id):
    render_banner()

    try:
        assessments = get_student_assessments(student_id)

    except Exception as e:
        st.error("Unable to load assessments.")
        st.exception(e)
        return

    if not assessments:
        st.info(
            "There are no published assessments available for your courses yet."
        )
        return

    grouped = {}

    for assessment in assessments:
        grouped.setdefault(
            assessment["course_name"],
            [],
        ).append(assessment)

    for course_name, course_assessments in grouped.items():
        st.markdown(f"### {html.escape(course_name)}")

        for assessment in course_assessments:
            summary = get_assessment_attempt_summary(
                student_id,
                assessment["id"],
            )

            if not summary:
                continue

            latest = summary["latest"]

            with st.container(
                border=True,
                key=f"student-assessment-card-{assessment['id']}",
            ):
                col1, col2 = st.columns([4, 1.4])

                with col1:
                    st.markdown(f"**{html.escape(assessment['name'])}**")

                    duration_text = (
                        f"{assessment['duration']} mins"
                        if assessment["duration"]
                        else "No time limit"
                    )

                    st.caption(
                        f"{assessment['question_count']} questions"
                        f" · {duration_text}"
                        f" · {assessment['max_attempts']} allowed attempt(s)"
                    )

                    st.caption(
                        f"{summary['used']} of {assessment['max_attempts']} "
                        "attempt(s) used"
                    )

                with col2:
                    if latest and latest["status"] == "in_progress":
                        st.warning("Attempt in progress")
                    elif summary["remaining"] <= 0:
                        st.caption("No attempts remaining")
                    elif latest and latest["status"] in ("submitted", "graded"):
                        st.success("Attempt submitted")
                    else:
                        st.info("Not attempted")

                    if st.button(
                        "View",
                        key=f"student-assessment-view-{assessment['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        open_assessment(assessment["id"])


# =========================================================
# ASSESSMENT DETAILS
# =========================================================

def render_assessment_details(student_id, assessment_id):
    assessment = get_student_assessment_details(
        student_id,
        assessment_id,
    )

    if not assessment:
        st.error("Assessment not found or unavailable.")

        if st.button("Back to assessments"):
            back_to_assessments()

        return

    if st.button(
        "Back to assessments",
        icon=":material/arrow_back:",
    ):
        back_to_assessments()

    st.markdown(f"## {html.escape(assessment['name'])}")
    st.caption(assessment["course_name"])

    if assessment["description"]:
        st.write(assessment["description"])

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Questions", assessment["question_count"])

    col2.metric(
        "Time limit",
        f"{assessment['duration']} min"
        if assessment["duration"]
        else "None",
    )

    col3.metric("Maximum attempts", assessment["max_attempts"])

    st.markdown("### Availability")

    start = assessment["start_time"]
    end = assessment["end_time"]
    now = datetime.now(timezone.utc)

    col1, col2 = st.columns(2)

    col1.write(
        "**Starts:** "
        + (
            start.astimezone().strftime("%d %b %Y, %I:%M %p")
            if start else "Not scheduled"
        )
    )

    col2.write(
        "**Ends:** "
        + (
            end.astimezone().strftime("%d %b %Y, %I:%M %p")
            if end else "Not scheduled"
        )
    )

    if not start or not end:
        st.error("This assessment does not have a valid availability schedule.")
        return

    if now < start:
        st.info("This assessment has not opened yet.")
        return

    if now >= end:
        st.warning("The submission window for this assessment has ended.")
        return

    summary = get_assessment_attempt_summary(
        student_id,
        assessment_id,
    )

    if not summary:
        st.error("Unable to retrieve your attempt information.")
        return

    st.divider()
    st.markdown("### Your attempts")

    st.write(
        f"You have used **{summary['used']}** of "
        f"**{assessment['max_attempts']}** available attempts."
    )

    if summary["latest"]:
        latest = summary["latest"]

        st.caption(
            f"Most recent attempt: "
            f"{latest['started_at'].astimezone().strftime('%d %b %Y, %I:%M %p')} "
            f"· {latest['status'].replace('_', ' ').capitalize()}"
        )

        if latest["status"] == "in_progress":
            st.warning(
                "You have an unfinished attempt. You can resume it; "
                "the original timer will continue."
            )

            if st.button(
                "Resume assessment",
                icon=":material/play_arrow:",
                type="primary",
                use_container_width=True,
            ):
                st.session_state.active_submission_id = latest["id"]
                st.session_state.assessment_view = "take"
                st.rerun()

            return

        if latest["status"] in ("submitted", "graded"):
            if st.button(
                "View latest result",
                icon=":material/visibility:",
            ):
                st.session_state.selected_submission_id = latest["id"]
                st.session_state.assessment_view = "result"
                st.rerun()

    if summary["remaining"] <= 0:
        st.warning("You have used all available attempts.")
        return

    st.caption(
        "Once you submit, your answers cannot be changed."
    )

    if st.button(
        "Start assessment",
        icon=":material/play_arrow:",
        type="primary",
        use_container_width=True,
    ):
        start_attempt(student_id, assessment_id)


# =========================================================
# SUBMISSION HELPER
# =========================================================

def submit_attempt(
    student_id,
    submission_id,
    questions,
    auto_submit=False,
):
    """
    Save the student's answers, then trigger AI grading.
    Navigate to results even if grading is unsuccessful.
    """

    answers = []

    for question in questions:
        answer_key = (
            f"student-answer-{submission_id}-{question['id']}"
        )

        answers.append(
            {
                "question_id": question["id"],
                "student_answer": st.session_state.get(answer_key, ""),
            }
        )

    if not auto_submit and not any(
        answer["student_answer"].strip()
        for answer in answers
    ):
        st.warning("Please answer at least one question before submitting.")
        return

    try:
        # ---------------------------------------------
        # STEP 1: SAVE THE SUBMISSION
        # ---------------------------------------------

        success, message = save_assessment_submission(
            student_id,
            submission_id,
            answers,
            auto_submit=auto_submit,
        )

        if not success:
            st.error(message)
            return

        # The submission is now safely saved.
        st.session_state.assessment_view = "result"
        st.session_state.selected_submission_id = submission_id
        st.session_state.active_submission_id = None

        st.session_state.pop(
            f"auto-submit-attempted-{submission_id}",
            None,
        )

        # ---------------------------------------------
        # STEP 2: TRIGGER AI GRADING
        # ---------------------------------------------

        grading_status = st.status(
            "AI grading in progress...",
            expanded=True,
        )

        try:
            grading_status.write(
                "Evaluating your submitted answers using the AI grading system."
            )

            grading_result = grade_submission(
                student_id,
                submission_id,
            )

            if grading_result["success"]:
                st.session_state.pop(
                    f"grading-notice-{submission_id}",
                    None,
                )

                grading_status.update(
                    label="AI grading completed!",
                    state="complete",
                    expanded=False,
                )

            else:
                st.session_state[
                    f"grading-notice-{submission_id}"
                ] = grading_result["message"]

                grading_status.update(
                    label="AI grading incomplete",
                    state="error",
                    expanded=True,
                )

        except Exception as e:
            st.session_state[
                f"grading-notice-{submission_id}"
            ] = str(e)

            grading_status.update(
                label="AI grading encountered an error",
                state="error",
                expanded=True,
            )

        # ---------------------------------------------
        # STEP 3: OPEN RESULTS
        # ---------------------------------------------

        st.rerun()

    except Exception as e:
        st.error("Unable to submit your assessment.")
        st.exception(e)


# =========================================================
# TIMED ASSESSMENT INTERFACE
# =========================================================

@st.fragment(run_every="1s")
def render_timed_assessment(
    student_id,
    submission_id,
    assessment,
    questions,
    deadline,
):
    """
    This fragment reruns every second to update the countdown
    without resetting the answer widgets.
    """

    st.markdown(f"## {html.escape(assessment['name'])}")
    st.caption(assessment["course_name"])

    # -----------------------------------------------------
    # COUNTDOWN
    # -----------------------------------------------------

    if deadline is not None:
        now = datetime.now(timezone.utc)

        remaining_seconds = max(
            0,
            int((deadline - now).total_seconds()),
        )

        hours, remainder = divmod(remaining_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        timer_text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        if remaining_seconds <= 0:
            st.error("Time is up! Submitting your answers automatically...")

            auto_submit_key = f"auto-submit-attempted-{submission_id}"

            if not st.session_state.get(auto_submit_key, False):
                st.session_state[auto_submit_key] = True

                submit_attempt(
                    student_id,
                    submission_id,
                    questions,
                    auto_submit=True,
                )

            return

        if remaining_seconds <= 300:
            st.error(f"Time remaining: **{timer_text}**")
        elif remaining_seconds <= 600:
            st.warning(f"Time remaining: **{timer_text}**")
        else:
            st.info(f"Time remaining: **{timer_text}**")

    else:
        st.info("This assessment has no time limit.")

    st.caption(
        "Your timer continues even if you refresh or leave this page. "
        "Your answers are retained while you work."
    )

    st.divider()

    # -----------------------------------------------------
    # QUESTIONS
    # -----------------------------------------------------

    for question in questions:
        with st.container(
            border=True,
            key=f"student-question-{submission_id}-{question['id']}",
        ):
            st.markdown(
                f"**Q{question['number']}. "
                f"{html.escape(question['question_text'])}**"
            )

            st.caption(f"Maximum marks: {question['max_marks']:g}")

            st.text_area(
                "Your answer",
                key=f"student-answer-{submission_id}-{question['id']}",
                height=120,
                max_chars=5000,
                placeholder="Type your answer here...",
                label_visibility="collapsed",
            )

    st.divider()

    st.warning(
        "Please review your answers before submitting. "
        "You will not be able to edit them afterwards."
    )

    if st.button(
        "Submit assessment",
        type="primary",
        icon=":material/send:",
        use_container_width=True,
        key=f"submit-assessment-{submission_id}",
    ):
        submit_attempt(
            student_id,
            submission_id,
            questions,
            auto_submit=False,
        )


# =========================================================
# TAKE ASSESSMENT
# =========================================================

def render_take_assessment(student_id, submission_id):
    try:
        attempt = get_student_attempt_details(
            student_id,
            submission_id,
        )

        if not attempt:
            st.error("This assessment attempt could not be found.")
            return

        # If already submitted, go directly to the result.
        if attempt["status"] in ("submitted", "graded"):
            st.session_state.assessment_view = "result"
            st.session_state.selected_submission_id = submission_id
            st.session_state.active_submission_id = None
            st.rerun()
            return

        if attempt["status"] != "in_progress":
            st.error("This assessment attempt is no longer available.")
            return

        assessment = get_student_assessment_details(
            student_id,
            attempt["assessment_id"],
        )

        if not assessment:
            st.error("Assessment unavailable.")
            return

        questions = get_student_assessment_questions(
            student_id,
            attempt["assessment_id"],
        )

        if not questions:
            st.error("No questions are available for this assessment.")
            return

        render_timed_assessment(
            student_id,
            submission_id,
            assessment,
            questions,
            attempt["deadline"],
        )

    except Exception as e:
        st.error("Unable to load this assessment attempt.")
        st.exception(e)


# =========================================================
# RESULTS
# =========================================================

def render_result(student_id, submission_id):
    result = get_student_submission_results(
        student_id,
        submission_id,
    )

    if not result:
        st.error("Result not found.")
        return

    if st.button(
        "Back to assessments",
        icon=":material/arrow_back:",
    ):
        back_to_assessments()

    st.markdown("## Assessment results")
    st.caption(
        f"{result['course_name']} · {result['assessment_name']} "
        f"· Attempt {result['attempt_number']}"
    )

    total_possible = sum(
        question["max_marks"]
        for question in result["results"]
    )

    scored = 0.0
    scored_questions = 0

    for question in result["results"]:
        score = (
            question["teacher_score"]
            if question["teacher_score"] is not None
            else question["model_score"]
        )

        if score is not None:
            scored += score * question["max_marks"]

        if question["model_score"] is not None:
            scored_questions += 1

    total_questions = len(result["results"])

    if result["status"] == "submitted" and scored_questions < total_questions:
        st.warning("AI grading is pending or incomplete.")

        if total_questions:
            progress = scored_questions / total_questions

            st.progress(
                progress,
                text=(
                    f"Grading progress: "
                    f"{scored_questions}/{total_questions} questions"
                ),
            )

        if scored_questions == 0:
            st.caption("Grading has not produced any results yet.")
        else:
            st.caption(
                "Some answers have been graded. "
                "The remaining answers are awaiting grading."
            )

        grading_notice = st.session_state.get(
            f"grading-notice-{submission_id}"
        )

        if grading_notice:
            st.error(f"Grading status: {grading_notice}")

        if st.button(
            "Retry AI grading",
            icon=":material/refresh:",
            type="primary",
        ):
            grading_status = st.status(
                "Retrying AI grading...",
                expanded=True,
            )

            try:
                grading_status.write(
                    "Processing the answers that do not yet have grading results."
                )

                grading_result = grade_submission(
                    student_id,
                    submission_id,
                )

                if grading_result["success"]:
                    st.session_state.pop(
                        f"grading-notice-{submission_id}",
                        None,
                    )

                    grading_status.update(
                        label="AI grading completed!",
                        state="complete",
                        expanded=False,
                    )

                else:
                    st.session_state[
                        f"grading-notice-{submission_id}"
                    ] = grading_result["message"]

                    grading_status.update(
                        label="AI grading remains incomplete",
                        state="error",
                        expanded=True,
                    )

                st.rerun()

            except Exception as e:
                st.session_state[
                    f"grading-notice-{submission_id}"
                ] = str(e)

                grading_status.update(
                    label="Unable to complete AI grading",
                    state="error",
                    expanded=True,
                )

                st.rerun()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Score",
        (
            f"{scored:.2f} / {total_possible:.2f}"
            if scored_questions == len(result["results"])
            else "Pending"
        ),
    )

    col2.metric("Questions", len(result["results"]))

    col3.metric(
        "Graded",
        f"{scored_questions} / {len(result['results'])}",
    )

    st.divider()
    st.markdown("### Question breakdown")

    for question in result["results"]:
        with st.container(border=True):
            st.markdown(
                f"**Q{question['question_number']}. "
                f"{html.escape(question['question_text'])}**"
            )

            st.markdown("**Your answer**")
            st.write(
                question["student_answer"]
                if question["student_answer"]
                else "No answer submitted."
            )

            if question["model_score"] is not None:
                st.markdown("**AI assessment**")

                effective_score = (
                    question["teacher_score"]
                    if question["teacher_score"] is not None
                    else question["model_score"]
                )

                st.write(
                    f"Score: {effective_score:.2f} / 1.00"
                )

                if question["predicted_label"]:
                    st.caption(
                        f"Predicted label: {question['predicted_label']}"
                    )

                if question["ai_feedback"]:
                    st.write(question["ai_feedback"])

            if question["teacher_score"] is not None or question["teacher_feedback"]:
                st.divider()
                st.markdown("**Teacher review**")

                if question["teacher_score"] is not None:
                    st.write(
                        f"Revised score: {question['teacher_score']:.2f} / 1.00"
                    )

                if question["teacher_feedback"]:
                    st.write(question["teacher_feedback"])

            if question["model_name"] or question["retriever_name"]:
                st.caption(
                    f"Model: {question['model_name'] or '—'}"
                    f" · Retriever: {question['retriever_name'] or '—'}"
                )


# =========================================================
# MAIN RENDER
# =========================================================

def render():
    user = st.session_state.get("user") or {}
    student_id = user.get("id")

    if not student_id:
        st.error("Unable to identify the logged-in student.")
        return

    view = st.session_state.get("assessment_view", "list")
    assessment_id = st.session_state.get("selected_assessment_id")
    submission_id = st.session_state.get("active_submission_id")

    if view == "details" and assessment_id:
        render_assessment_details(student_id, assessment_id)

    elif view == "take" and submission_id:
        render_take_assessment(student_id, submission_id)

    elif view == "result":
        result_id = st.session_state.get("selected_submission_id")

        if result_id:
            render_result(student_id, result_id)
        else:
            render_assessment_list(student_id)

    else:
        render_assessment_list(student_id)
