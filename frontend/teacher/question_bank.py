
import streamlit as st

from backend.teacher_service import (
    get_question_bank,
    create_question,
)



def render_banner():
    st.markdown(
        """
<div style="display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#f1efff,#f8f7ff);border:1px solid #ebe8ff;border-radius:16px;padding:22px 24px;margin-bottom:24px;">
<div style="width:48px;height:48px;min-width:48px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:#e3dfff;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:27px;">quiz</span>
</div>
<div style="flex:1;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#292943;">Question Bank</div>
<div style="font-size:13px;color:#85839e;margin-top:3px;">Browse, search and manage your reusable question library.</div>
</div>
<span class="material-symbols-rounded" style="font-size:55px;color:#d4cef9;margin-right:12px;">library_books</span>
</div>
""",
        unsafe_allow_html=True,
    )



def render_question_list(questions):
    st.markdown(
        """
        <div style="
            font-family:'Manrope',sans-serif;
            font-size:17px;
            font-weight:750;
            color:#292943;
            margin: 1.5rem 0 0.75rem;
        ">
            All Questions
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not questions:
        st.info(
            "No questions found. Try a different search "
            "or add a new question."
        )
        return

    for question in questions:
        # Keep the collapsed entry compact.
        title = " ".join(question["question_text"].split())

        if len(title) > 110:
            title = title[:107] + "..."

        with st.expander(title):

            st.markdown("**Question**")
            st.write(question["question_text"])

            st.markdown("**Reference answer**")
            st.write(question["reference_answer"])

            if question["topic"]:
                st.caption(f"Topic: {question['topic']}")

            st.caption(
                f"Contributed by {question['contributor']}"
            )


def render_add_question(teacher_id):
    with st.expander(
            "Add a new question",
            icon=":material/add:",
        ):
        with st.form(
            "add_question_form",
            clear_on_submit=True,
        ):
            question_text = st.text_area(
                "Question",
                placeholder="Enter the question...",
                height=110,
            )

            reference_answer = st.text_area(
                "Reference answer",
                placeholder="Enter the expected answer...",
                height=150,
            )

            topic = st.text_input(
                "Topic (optional)",
                placeholder="e.g. Transport Layer",
                max_chars=150,
            )

            submitted = st.form_submit_button(
                "Save question",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                try:
                    success, message, question_id = create_question(
                        teacher_id=teacher_id,
                        question_text=question_text,
                        reference_answer=reference_answer,
                        topic=topic,
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                except Exception as e:
                    st.error(
                        f"Could not save the question: {e}"
                    )


def render():
    user = st.session_state.get("user", {})
    teacher_id = user.get("id")

    render_banner()

    if not teacher_id:
        st.error("Unable to identify the logged-in teacher.")
        return

    try:
        questions = get_question_bank()
    except Exception as e:
        st.error(f"Could not load the question bank: {e}")
        return

    st.caption(f"{len(questions)} questions in the shared question bank.")

    # Search
    search_term = st.text_input(
        "Search questions",
        placeholder="Search by question, answer or topic...",
        key="question_bank_search",
    ).strip().lower()

    filtered_questions = [
        question
        for question in questions
        if (
            search_term in question["question_text"].lower()
            or search_term in question["reference_answer"].lower()
            or search_term in question["topic"].lower()
        )
    ]

    # Add question form
    render_add_question(teacher_id)

    # Question list
    render_question_list(filtered_questions)
