
import html
import pandas as pd
import streamlit as st

from backend.student_service import get_student_performance_data


# =========================================================
# PAGE STYLING
# =========================================================

def inject_performance_styles():
    st.markdown(
        """
<style>
.performance-banner {
    display: flex;
    align-items: center;
    gap: 16px;
    background: linear-gradient(110deg, #f1efff, #f8f7ff);
    border: 1px solid #ebe8ff;
    border-radius: 16px;
    padding: 22px 24px;
    margin-bottom: 24px;
}

.performance-banner-icon {
    width: 48px;
    height: 48px;
    min-width: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 13px;
    background: #e3dfff;
    color: #6555df;
}

.performance-banner-title {
    font-family: 'Manrope', sans-serif;
    font-size: 23px;
    font-weight: 800;
    color: #292943;
}

.performance-banner-subtitle {
    font-size: 13px;
    color: #85839e;
    margin-top: 3px;
}

.performance-status {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}

.performance-ai {
    background: #F0ECFF;
    color: #6555C8;
}

.performance-reviewed {
    background: #EAF6EF;
    color: #39845A;
}

.performance-partial {
    background: #FFF4E5;
    color: #A66A20;
}

.performance-pending {
    background: #F1F0F5;
    color: #777487;
}
</style>
""",
        unsafe_allow_html=True,
    )


def render_banner():
    st.markdown(
        """
<div class="performance-banner">
    <div class="performance-banner-icon">
        <span class="material-symbols-rounded" style="font-size:27px;">
            monitoring
        </span>
    </div>
    <div style="flex:1;">
        <div class="performance-banner-title">My Performance</div>
        <div class="performance-banner-subtitle">
            Track your assessment results and monitor your progress.
        </div>
    </div>
    <span class="material-symbols-rounded"
          style="font-size:55px;color:#d4cef9;margin-right:12px;">
        query_stats
    </span>
</div>
""",
        unsafe_allow_html=True,
    )


# =========================================================
# FORMATTING
# =========================================================

def format_datetime(value):
    if not value:
        return "—"

    return value.astimezone().strftime("%d %b %Y, %I:%M %p")


def render_status(status):
    styles = {
        "AI graded": "performance-ai",
        "Teacher reviewed": "performance-reviewed",
        "Partially reviewed": "performance-partial",
        "Awaiting grading": "performance-pending",
    }

    css_class = styles.get(status, "performance-pending")

    st.markdown(
        f'<span class="performance-status {css_class}">'
        f'{html.escape(status)}</span>',
        unsafe_allow_html=True,
    )


# =========================================================
# PERFORMANCE STATISTICS
# =========================================================

def render_statistics(data):
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total attempts",
            data["total_attempts"],
            help="Number of submitted assessment attempts.",
        )

    with col2:
        average = data["average_score"]

        st.metric(
            "Average score",
            f"{average:.1f}%" if average is not None else "—",
            help="Average of fully graded attempts.",
        )

    with col3:
        best = data["best_score"]

        st.metric(
            "Best score",
            f"{best:.1f}%" if best is not None else "—",
            help="Highest score among fully graded attempts.",
        )

    if (
        data["total_attempts"] > data["graded_attempts"]
    ):
        st.caption(
            f"{data['graded_attempts']} of "
            f"{data['total_attempts']} attempts have completed grading."
        )


# =========================================================
# PERFORMANCE CHART
# =========================================================


def render_progress_chart(attempts):
    st.markdown("### Performance over time")
    st.caption(
        "Your scores across completed and graded assessment attempts."
    )

    # The query returns newest first; reverse for chronological order.
    graded = [
        attempt
        for attempt in reversed(attempts)
        if attempt["percentage"] is not None
    ]

    if not graded:
        st.info(
            "Your performance chart will appear once an assessment "
            "has been graded."
        )
        return

    chart_data = []

    for index, attempt in enumerate(graded, start=1):
        chart_data.append({
            "Attempt": f"#{index} · {attempt['course_name'][:14]}",
            "Score": round(attempt["percentage"], 2),
        })

    df = pd.DataFrame(chart_data).set_index("Attempt")

    st.line_chart(
        df,
        y="Score",
    )



# =========================================================
# ATTEMPT HISTORY
# =========================================================

def open_result(submission_id):
    st.session_state.page = "assessments"
    st.session_state.selected_submission_id = submission_id
    st.session_state.assessment_view = "result"
    st.session_state.active_submission_id = None
    st.rerun()


def render_attempt_history(attempts):
    st.markdown("### Assessment history")
    st.caption(
        "View your previous submissions and their grading results."
    )

    if not attempts:
        st.info("You have not submitted any assessments yet.")
        return

    header_cols = st.columns([1.5, 1.5, 1.35, 1.1, 1.3, 0.35])

    headers = [
        "Assessment",
        "Course",
        "Submitted",
        "Score",
        "Status",
        "",
    ]

    for col, heading in zip(header_cols, headers):
        with col:
            if heading:
                st.markdown(
                    f"<div style='font-size:12px;font-weight:700;"
                    f"color:#85839e;padding:5px 0;'>"
                    f"{heading}</div>",
                    unsafe_allow_html=True,
                )

    st.divider()

    for attempt in attempts:
        submission_id = attempt["id"]

        cols = st.columns([1.5, 1.5, 1.35, 1.1, 1.3, 0.35])

        with cols[0]:
            st.markdown(
                f"**{html.escape(attempt['assessment_name'])}**"
            )
            st.caption(f"Attempt {attempt['attempt_number']}")

        with cols[1]:
            st.markdown(
                html.escape(attempt["course_name"])
            )

        with cols[2]:
            st.markdown(
                format_datetime(attempt["submitted_at"])
            )

        with cols[3]:
            percentage = attempt["percentage"]

            st.markdown(
                f"**{percentage:.1f}%**"
                if percentage is not None
                else "—"
            )

        with cols[4]:
            render_status(attempt["display_status"])

        with cols[5]:
            if st.button(
                "→",
                key=f"performance-result-{submission_id}",
                help="View assessment result",
                use_container_width=True,
            ):
                open_result(submission_id)

        st.divider()


# =========================================================
# MAIN PAGE
# =========================================================

def render():
    inject_performance_styles()
    render_banner()

    user = st.session_state.get("user") or {}
    student_id = user.get("id")

    if not student_id:
        st.error("Unable to identify the logged-in student.")
        return

    try:
        data = get_student_performance_data(student_id)

    except Exception as e:
        st.error("Unable to load your performance data.")
        st.exception(e)
        return

    if data["total_attempts"] == 0:
        st.info(
            "Complete an assessment to see your performance here."
        )
        return

    render_statistics(data)

    st.markdown("")
    st.divider()

    render_progress_chart(data["attempts"])

    st.markdown("")
    st.divider()

    render_attempt_history(data["attempts"])
