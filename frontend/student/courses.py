
import html
import streamlit as st

from backend.student_service import (
    get_student_courses,
    get_student_course_details,
    get_student_course_materials,
    get_student_assessments,
)


# =========================================================
# NAVIGATION
# =========================================================

def open_course(course_id):
    st.session_state.selected_course_id = course_id
    st.session_state.course_view = "details"
    st.rerun()


def back_to_courses():
    st.session_state.course_view = "list"
    st.session_state.selected_course_id = None
    st.rerun()


def open_assessment(assessment_id):
    st.session_state.selected_assessment_id = assessment_id
    st.session_state.assessment_view = "details"
    st.session_state.page = "assessments"
    st.rerun()


# =========================================================
# BANNER
# =========================================================

def render_course_list_banner():
    st.markdown(
        """
<div style="display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#f1efff,#f8f7ff);border:1px solid #ebe8ff;border-radius:16px;padding:22px 24px;margin-bottom:24px;">
<div style="width:48px;height:48px;min-width:48px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:#e3dfff;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:27px;">menu_book</span>
</div>
<div style="flex:1;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#292943;">My Courses</div>
<div style="font-size:13px;color:#85839e;margin-top:3px;">Explore your learning spaces and course resources.</div>
</div>
<span class="material-symbols-rounded" style="font-size:55px;color:#d4cef9;margin-right:12px;">school</span>
</div>
""",
        unsafe_allow_html=True,
    )


def render_course_banner(course, material_count, assessment_count):
    name = html.escape(course["name"])
    description = html.escape(
        (course["description"] or "Your course learning space.")[:180]
    )

    st.markdown(
        f"""
<div style="display:flex;align-items:center;gap:22px;background:linear-gradient(115deg,#e9e8ff 0%,#f2f0ff 52%,#f9f7ff 100%);border:1px solid #e5e1ff;border-radius:18px;padding:27px 28px;margin:8px 0 25px;min-height:125px;">
<div style="flex:1;min-width:0;">
<div style="font-size:11px;font-weight:700;letter-spacing:1.1px;text-transform:uppercase;color:#7770c9;margin-bottom:7px;">Course workspace</div>
<div style="font-family:'Manrope',sans-serif;font-size:26px;font-weight:800;color:#292943;line-height:1.25;">{name}</div>
<div style="font-size:13px;color:#77758f;margin-top:7px;">{description}</div>
</div>
<div style="display:flex;gap:12px;">
<div style="background:rgba(255,255,255,0.72);border:1px solid #e5e1ff;border-radius:13px;padding:13px 16px;min-width:85px;text-align:center;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#6555df;">{material_count}</div>
<div style="font-size:11px;color:#85839e;font-weight:600;">Materials</div>
</div>
<div style="background:rgba(255,255,255,0.72);border:1px solid #e5e1ff;border-radius:13px;padding:13px 16px;min-width:85px;text-align:center;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#6555df;">{assessment_count}</div>
<div style="font-size:11px;color:#85839e;font-weight:600;">Assessments</div>
</div>
</div>
</div>
""",
        unsafe_allow_html=True,
    )


# =========================================================
# COURSE LIST
# =========================================================

def render_course_list(student_id):
    render_course_list_banner()

    try:
        courses = get_student_courses(student_id)

    except Exception as e:
        st.error("Unable to load your courses.")
        st.exception(e)
        return

    if not courses:
        st.info(
            "You are not enrolled in any active courses yet. "
            "Your courses will appear here once your teacher enrolls you."
        )
        return

    st.markdown(f"### Enrolled courses · {len(courses)}")

    for i in range(0, len(courses), 2):
        cols = st.columns(2)

        for col, course in zip(cols, courses[i:i + 2]):
            with col:
                with st.container(
                    border=True,
                    key=f"student-course-card-{course['id']}",
                ):
                    st.markdown(f"#### {html.escape(course['name'])}")

                    description = course["description"]

                    if description:
                        st.caption(
                            description[:105]
                            + ("…" if len(description) > 105 else "")
                        )
                    else:
                        st.caption("No description available.")

                    st.divider()

                    stat_cols = st.columns(2)

                    card_stats = [
                        ("folder_open", course["materials"], "Materials"),
                        ("assignment", course["assessments"], "Assessments"),
                    ]

                    for stat_col, (icon, value, label) in zip(
                        stat_cols,
                        card_stats,
                    ):
                        with stat_col:
                            st.markdown(
                                f"""
<div style="text-align:center;">
<span class="material-symbols-rounded" style="font-size:21px;color:#7770c9;">{icon}</span>
<div style="font-size:19px;font-weight:700;color:#292943;">{value}</div>
<div style="font-size:11px;color:#9292a5;">{label}</div>
</div>
""",
                                unsafe_allow_html=True,
                            )

                    st.write("")

                    if st.button(
                        "Open course",
                        icon=":material/arrow_forward:",
                        key=f"student-open-course-{course['id']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        open_course(course["id"])


# =========================================================
# COURSE DETAILS
# =========================================================

def render_course_details(student_id, course_id):
    course = get_student_course_details(student_id, course_id)

    if not course:
        st.error("This course could not be found or you are no longer enrolled.")

        if st.button("Back to courses"):
            back_to_courses()

        return

    if st.button(
        "Back to courses",
        icon=":material/arrow_back:",
    ):
        back_to_courses()

    try:
        materials = get_student_course_materials(
            student_id,
            course_id,
        )

        assessments = get_student_assessments(
            student_id,
            course_id,
        )

    except Exception as e:
        st.error("Unable to load course information.")
        st.exception(e)
        return

    render_course_banner(
        course,
        len(materials),
        len(assessments),
    )

    # -----------------------------------
    # COURSE OVERVIEW
    # -----------------------------------

    st.markdown("### Course overview")

    overview_col, stats_col = st.columns([3, 1])

    with overview_col:
        st.write(
            course["description"]
            if course["description"]
            else "No course description has been added yet."
        )

        if course["teacher_name"]:
            st.caption(f"Course instructor: {course['teacher_name']}")

    with stats_col:
        st.metric("Learning materials", len(materials))
        st.metric("Assessments", len(assessments))

    st.divider()

    # -----------------------------------
    # LEARNING MATERIALS
    # -----------------------------------

    st.markdown("### Learning materials")

    if not materials:
        st.info("Your teacher has not added any learning materials yet.")

    else:
        icon_map = {
            "book": "menu_book",
            "lecture": "co_present",
            "notes": "description",
            "video": "play_circle",
            "other": "folder",
        }

        for material in materials:
            with st.container(
                border=True,
                key=f"student-course-material-{material['id']}",
            ):
                material_icon = icon_map.get(
                    material["type"],
                    "folder",
                )

                col1, col2 = st.columns([4, 1.2])

                with col1:
                    st.markdown(
                        f"""
<div style="display:flex;align-items:center;gap:12px;">
<div style="width:40px;height:40px;min-width:40px;border-radius:10px;background:#f0eeff;display:flex;align-items:center;justify-content:center;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:22px;">{material_icon}</span>
</div>
<div>
<div style="font-size:14px;font-weight:700;color:#292943;">{html.escape(material['title'])}</div>
<div style="font-size:11px;color:#9292a5;margin-top:3px;">{html.escape(material['type'].capitalize())}</div>
</div>
</div>
""",
                        unsafe_allow_html=True,
                    )

                with col2:
                    st.link_button(
                        "Open resource",
                        material["url"],
                        icon=":material/open_in_new:",
                        type="primary",
                        use_container_width=True,
                    )

    st.divider()

    # -----------------------------------
    # ASSESSMENTS
    # -----------------------------------

    st.markdown("### Assessments")

    if not assessments:
        st.info("No assessments have been published for this course yet.")

    else:
        for assessment in assessments:
            with st.container(
                border=True,
                key=f"student-course-assessment-{assessment['id']}",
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
                        f" · {assessment['max_attempts']} attempt(s)"
                    )

                    if assessment["start_time"] and assessment["end_time"]:
                        st.caption(
                            f"Available: "
                            f"{assessment['start_time'].astimezone().strftime('%d %b %Y, %I:%M %p')} "
                            f"– "
                            f"{assessment['end_time'].astimezone().strftime('%d %b %Y, %I:%M %p')}"
                        )

                with col2:
                    if st.button(
                        "View",
                        key=f"student-view-assessment-{assessment['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        open_assessment(assessment["id"])


# =========================================================
# MAIN RENDER
# =========================================================

def render():
    user = st.session_state.get("user") or {}
    student_id = user.get("id")

    if not student_id:
        st.error("Unable to identify the logged-in student.")
        return

    if "course_view" not in st.session_state:
        st.session_state.course_view = "list"

    if "selected_course_id" not in st.session_state:
        st.session_state.selected_course_id = None

    course_id = st.session_state.selected_course_id
    view = st.session_state.course_view

    if view == "details" and course_id:
        render_course_details(student_id, course_id)
    else:
        render_course_list(student_id)
