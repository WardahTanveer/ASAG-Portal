from datetime import datetime, date, time
from zoneinfo import ZoneInfo
import streamlit as st

from backend.teacher_service import (
    get_teacher_courses,
    get_teacher_assessments,
    create_assessment,
    get_teacher_assessment_details,
    set_assessment_published,
    get_question_bank,
    get_assessment_questions,
    add_question_to_assessment,
    remove_assessment_question,
)

# -----------------------------------
# NAVIGATION
# -----------------------------------

def open_assessment(assessment_id):
    st.session_state.selected_assessment_id = assessment_id
    st.session_state.assessment_view = "details"
    st.rerun()


def back_to_assessments():
    st.session_state.assessment_view = "list"
    st.session_state.selected_assessment_id = None
    st.rerun()


# -----------------------------------
# PAGE BANNER
# -----------------------------------

def render_banner():
    st.markdown(
        """
<div style="display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#f1efff,#f8f7ff);border:1px solid #ebe8ff;border-radius:16px;padding:22px 24px;margin-bottom:24px;">
<div style="width:48px;height:48px;min-width:48px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:#e3dfff;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:27px;">assignment</span>
</div>
<div style="flex:1;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#292943;">Your Assessments</div>
<div style="font-size:13px;color:#85839e;margin-top:3px;">Create, organize and manage your course assessments.</div>
</div>
<span class="material-symbols-rounded" style="font-size:55px;color:#d4cef9;margin-right:12px;">quiz</span>
</div>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------
# ASSESSMENT LIST
# -----------------------------------

def render_assessment_list(teacher_id):
    render_banner()

    courses = get_teacher_courses(teacher_id)

    # -----------------------------------
    # CREATE ASSESSMENT
    # -----------------------------------

    with st.expander("Create a new assessment", icon=":material/add:"):

        if not courses:
            st.info("Create a course before adding an assessment.")

        else:
            with st.form("create_assessment_form", clear_on_submit=True):

                course_options = {
                    course["id"]: course["name"]
                    for course in courses
                }

                selected_course = st.selectbox(
                    "Course",
                    options=list(course_options.keys()),
                    format_func=lambda course_id: course_options[course_id],
                )

                name = st.text_input(
                    "Assessment name",
                    placeholder="e.g. Computer Networks - Test 2",
                )

                description = st.text_area(
                    "Description",
                    placeholder="Briefly describe this assessment...",
                    height=90,
                )

                col1, col2 = st.columns(2)

                with col1:
                    duration = st.number_input(
                        "Time limit (minutes)",
                        min_value=1,
                        max_value=600,
                        value=30,
                        step=5,
                    )

                with col2:
                    max_attempts = st.number_input(
                        "Maximum attempts",
                        min_value=1,
                        max_value=10,
                        value=1,
                        step=1,
                    )

                st.divider()

                st.markdown("#### Assessment availability")
                st.caption(
                    "Choose when students will be allowed to attempt this assessment."
                )

                col1, col2 = st.columns(2)

                with col1:
                    start_date = st.date_input(
                        "Start date",
                        value=date.today(),
                        key="new_assessment_start_date",
                    )

                    start_time = st.time_input(
                        "Start time",
                        value=time(9, 0),
                        key="new_assessment_start_time",
                    )

                with col2:
                    end_date = st.date_input(
                        "End date",
                        value=date.today(),
                        key="new_assessment_end_date",
                    )

                    end_time = st.time_input(
                        "End time",
                        value=time(10, 0),
                        key="new_assessment_end_time",
                    )

                st.caption("All times are in Indian Standard Time (IST).")

                submitted = st.form_submit_button(
                    "Create assessment",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    start_datetime = datetime.combine(
                        start_date,
                        start_time,
                        tzinfo=ZoneInfo("Asia/Kolkata"),
                    )

                    end_datetime = datetime.combine(
                        end_date,
                        end_time,
                        tzinfo=ZoneInfo("Asia/Kolkata"),
                    )

                    if end_datetime <= start_datetime:
                        st.error(
                            "The end date and time must be later than the start date and time."
                        )

                    else:
                        try:
                            success, message = create_assessment(
                                teacher_id=teacher_id,
                                course_id=selected_course,
                                name=name,
                                description=description,
                                duration_minutes=int(duration),
                                max_attempts=int(max_attempts),
                                start_time=start_datetime,
                                end_time=end_datetime,
                            )

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as e:
                            st.error(
                                f"Something went wrong while creating the assessment: {e}"
                            )

    # -----------------------------------
    # EXISTING ASSESSMENTS
    # -----------------------------------

    st.markdown("### All assessments")

    try:
        assessments = get_teacher_assessments(teacher_id)
    except Exception:
        st.error("Unable to load assessments.")
        return

    if not assessments:
        st.info(
            "No assessments yet. Create your first assessment using the form above."
        )
        return

    for assessment in assessments:

        with st.container(
            border=True,
            key=f"assessment-card-{assessment['id']}",
        ):
            left, status_col = st.columns([4, 1.2])

            with left:
                st.markdown(f"**{assessment['name']}**")
                st.caption(assessment["course_name"])

            with status_col:
                if assessment["is_published"]:
                    st.success("Published")
                else:
                    st.caption("Draft")

            description = assessment["description"]

            if description:
                st.write(description)

            col1, col2, col3 = st.columns(3)

            col1.caption(
                f"**{assessment['question_count']}** questions"
            )

            duration_text = (
                f"{assessment['duration']} min"
                if assessment["duration"]
                else "No time limit"
            )
            col2.caption(f"**{duration_text}**")

            col3.caption(
                f"**{assessment['submission_count']}** submissions"
            )

            st.divider()

            manage_col, publish_col = st.columns([3, 1.5])

            with manage_col:
                if st.button(
                    "Manage assessment",
                    key=f"manage-assessment-{assessment['id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    open_assessment(assessment["id"])

            with publish_col:
                if not assessment["is_published"]:
                    if st.button(
                        "Publish",
                        key=f"publish-assessment-{assessment['id']}",
                        use_container_width=True,
                    ):
                        try:
                            success, message = set_assessment_published(
                                teacher_id,
                                assessment["id"],
                                True,
                            )

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.warning(message)

                        except Exception as e:
                            st.error(f"Unable to publish assessment: {e}")

                else:
                    st.caption("Permanently published")


# -----------------------------------
# ASSESSMENT QUESTION EDITOR
# -----------------------------------

def render_assessment_questions(teacher_id, assessment):

    assessment_id = assessment["id"]

    try:
        assigned_questions = get_assessment_questions(
            teacher_id,
            assessment_id,
        )

        question_bank = get_question_bank()

    except Exception as e:
        st.error(f"Unable to load assessment questions: {e}")
        return

    # -----------------------------------
    # CURRENT QUESTIONS
    # -----------------------------------

    st.markdown("### Questions")

    total_marks = sum(
        question["max_marks"]
        for question in assigned_questions
    )

    col1, col2 = st.columns(2)

    col1.metric("Questions", len(assigned_questions))
    col2.metric("Total marks", f"{total_marks:.2f}")

    if not assigned_questions:
        st.info(
            "No questions have been added yet. "
            "Select questions from the Question Bank below."
        )

    editable = not assessment["is_published"]

    for question in assigned_questions:

        title = " ".join(
            question["question_text"].split()
        )

        if len(title) > 100:
            title = title[:97] + "..."

        with st.expander(
            f"Q{question['number']}. {title}"
        ):

            st.markdown("**Question**")
            st.write(question["question_text"])

            st.markdown("**Reference answer**")
            st.write(question["reference_answer"])

            if question["topic"]:
                st.caption(f"Topic: {question['topic']}")

            col1, col2 = st.columns(2)

            col1.caption(
                f"Maximum marks: {question['max_marks']:g}"
            )

            col2.caption(
                f"Contributed by: {question['contributor']}"
            )

            if editable:
                if st.button(
                    "Remove from assessment",
                    key=f"remove-question-{assessment_id}-{question['id']}",
                    type="secondary",
                ):
                    try:
                        success, message = remove_assessment_question(
                            teacher_id,
                            assessment_id,
                            question["id"],
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    except Exception as e:
                        st.error(f"Could not remove question: {e}")

    # -----------------------------------
    # EDITING RESTRICTIONS
    # -----------------------------------

    if assessment["is_published"]:
        st.info(
            "This assessment has been published and is now locked. "
            "Its questions and reference answers can no longer be changed."
        )
        return

        st.divider()

    # -----------------------------------
    # QUESTION SELECTION
    # -----------------------------------

    st.markdown("### Add a question")

    assigned_ids = {
        question["id"]
        for question in assigned_questions
    }

    available_questions = [
        question
        for question in question_bank
        if question["id"] not in assigned_ids
    ]

    BLANK_OPTION = "__blank_question__"

    option_labels = {
        BLANK_OPTION: "＋ Create a blank question"
    }

    for question in available_questions:
        preview = " ".join(
            question["question_text"].split()
        )

        if len(preview) > 90:
            preview = preview[:87] + "..."

        option_labels[question["id"]] = preview

    options = [
        BLANK_OPTION
    ] + [
        question["id"]
        for question in available_questions
    ]

    question_lookup = {
        question["id"]: question
        for question in available_questions
    }

    # Change the widget key after saving to reset the editor.
    editor_nonce = st.session_state.get(
        "question_editor_nonce",
        0,
    )

    selected_question_id = st.selectbox(
        "Choose a question",
        options=options,
        format_func=lambda option: option_labels[option],
        key=f"question-selector-{assessment_id}-{editor_nonce}",
    )

    editor_key = (
        f"{assessment_id}-{editor_nonce}-{selected_question_id}"
    )

    selected_question = question_lookup.get(
        selected_question_id
    )

    default_text = (
        selected_question["question_text"]
        if selected_question
        else ""
    )

    default_answer = (
        selected_question["reference_answer"]
        if selected_question
        else ""
    )

    default_topic = (
        selected_question["topic"]
        if selected_question
        else ""
    )

    # -----------------------------------
    # EDITABLE QUESTION FORM
    # -----------------------------------

    with st.form(f"assessment-question-form-{editor_key}"):

        question_text = st.text_area(
            "Question",
            value=default_text,
            height=110,
            key=f"question-text-{editor_key}",
        )

        reference_answer = st.text_area(
            "Reference answer",
            value=default_answer,
            height=150,
            key=f"reference-answer-{editor_key}",
        )

        topic = st.text_input(
            "Topic (optional)",
            value=default_topic,
            max_chars=150,
            key=f"question-topic-{editor_key}",
        )

        max_marks = st.number_input(
            "Maximum marks",
            min_value=0.01,
            max_value=9999.99,
            value=1.0,
            step=0.5,
            key=f"question-marks-{editor_key}",
        )

        st.caption(
            "You can modify an existing question before adding it. "
            "Any changed question-answer combination will be saved "
            "as a new entry in the shared Question Bank."
        )

        submitted = st.form_submit_button(
            "Add question to assessment",
            type="primary",
            use_container_width=True,
        )

        if submitted:
            try:
                success, message = add_question_to_assessment(
                    teacher_id=teacher_id,
                    assessment_id=assessment_id,
                    selected_question_id=(
                        None
                        if selected_question_id == BLANK_OPTION
                        else selected_question_id
                    ),
                    question_text=question_text,
                    reference_answer=reference_answer,
                    topic=topic,
                    max_marks=max_marks,
                )

                if success:
                    st.success(message)

                    st.session_state.question_editor_nonce = (
                        editor_nonce + 1
                    )

                    st.rerun()

                else:
                    st.error(message)

            except Exception as e:
                st.error(f"Could not add question: {e}")


# -----------------------------------
# ASSESSMENT DETAILS
# -----------------------------------


def render_assessment_details(teacher_id, assessment_id):
    assessment = get_teacher_assessment_details(
        teacher_id,
        assessment_id,
    )

    if not assessment:
        st.error("Assessment not found or unavailable.")

        if st.button("Back to assessments"):
            back_to_assessments()

        return

    if st.button("← Back to assessments"):
        back_to_assessments()

    st.markdown(f"## {assessment['name']}")
    st.caption(assessment["course_name"])

    if assessment["is_published"]:
        st.success("This assessment is published.")
    else:
        st.info("This assessment is currently a draft.")

    if assessment["description"]:
        st.write(assessment["description"])

    if assessment["start_time"] and assessment["end_time"]:
        st.caption(
            f"Available: "
            f"{assessment['start_time'].strftime('%d %b %Y, %I:%M %p')} "
            f"– "
            f"{assessment['end_time'].strftime('%d %b %Y, %I:%M %p')} IST"
        )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Time limit",
        f"{assessment['duration']} min"
        if assessment["duration"]
        else "None",
    )

    col2.metric(
        "Maximum attempts",
        assessment["max_attempts"],
    )

    col3.metric(
        "Created",
        assessment["created_at"].strftime("%d %b %Y"),
    )

    st.divider()

    # Question selection and management
    render_assessment_questions(
        teacher_id,
        assessment,
    )

    st.divider()

    # -----------------------------------
    # AVAILABILITY
    # -----------------------------------

    st.markdown("### Availability")

    start = assessment["start_time"]
    end = assessment["end_time"]

    col1, col2 = st.columns(2)

    col1.write(
        "**Starts:** "
        + (
            start.strftime("%d %b %Y, %I:%M %p IST")
            if start
            else "Not scheduled"
        )
    )

    col2.write(
        "**Ends:** "
        + (
            end.strftime("%d %b %Y, %I:%M %p IST")
            if end
            else "Not scheduled"
        )
    )


# -----------------------------------
# MAIN RENDER
# -----------------------------------

def render():
    user = st.session_state.user
    teacher_id = user["id"]

    view = st.session_state.get("assessment_view", "list")
    assessment_id = st.session_state.get("selected_assessment_id")

    if view == "details" and assessment_id:
        render_assessment_details(teacher_id, assessment_id)
    else:
        render_assessment_list(teacher_id)
