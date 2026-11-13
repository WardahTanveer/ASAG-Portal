import html
import streamlit as st

from backend.teacher_service import (
    get_teacher_courses,
    create_course,
    update_course,
    archive_course,
    get_teacher_course_details,
    get_course_materials,
    add_course_material,
    delete_course_material,
    get_course_enrollments,
    add_student_to_course,
    update_enrollment_status,
    get_course_assessments,
)


# -----------------------------------
# NAVIGATION
# -----------------------------------

def open_course(course_id):
    st.session_state.selected_course_id = course_id
    st.session_state.course_view = "details"
    st.rerun()


def back_to_courses():
    st.session_state.course_view = "list"
    st.session_state.selected_course_id = None
    st.rerun()


def open_course_edit():
    st.session_state.course_view = "edit"
    st.rerun()


def back_to_course():
    st.session_state.course_view = "details"
    st.rerun()


# -----------------------------------
# PAGE BANNER
# -----------------------------------

def render_course_list_banner():
    st.markdown(
        """
<div style="display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#f1efff,#f8f7ff);border:1px solid #ebe8ff;border-radius:16px;padding:22px 24px;margin-bottom:24px;">
<div style="width:48px;height:48px;min-width:48px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:#e3dfff;color:#6555df;">
<span class="material-symbols-rounded" style="font-size:27px;">menu_book</span>
</div>
<div style="flex:1;">
<div style="font-family:'Manrope',sans-serif;font-size:23px;font-weight:800;color:#292943;">Your Courses</div>
<div style="font-size:13px;color:#85839e;margin-top:3px;">Build, organize and manage your learning spaces.</div>
</div>
<span class="material-symbols-rounded" style="font-size:55px;color:#d4cef9;margin-right:12px;">school</span>
</div>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------
# COURSE LIST
# -----------------------------------

def render_course_list(teacher_id):

    render_course_list_banner()

    with st.expander(
        "Create a new course",
        icon=":material/add:",
    ):
        with st.form("create_course_form"):

            name = st.text_input(
                "Course name",
                placeholder="e.g. Computer Networks",
            )

            description = st.text_area(
                "Description",
                placeholder="What will students learn in this course?",
                height=100,
            )

            submitted = st.form_submit_button(
                "Create course",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                try:
                    success, message = create_course(
                        teacher_id,
                        name,
                        description,
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                except Exception as e:
                    st.error("Unable to create the course.")
                    st.exception(e)

    st.write("")

    try:
        courses = get_teacher_courses(teacher_id)

    except Exception as e:
        st.error("Unable to load your courses.")
        st.exception(e)
        return

    if not courses:
        st.info(
            "You haven't created any courses yet. "
            "Use the button above to create your first course."
        )
        return

    st.markdown(f"### Your courses · {len(courses)}")

    for i in range(0, len(courses), 2):

        cols = st.columns(2)

        for col, course in zip(cols, courses[i:i + 2]):

            with col:

                with st.container(
                    border=True,
                    key=f"course-card-{course['id']}",
                ):

                    st.markdown(f"#### {course['name']}")

                    description = course["description"]

                    if description:
                        st.caption(
                            description[:105]
                            + ("…" if len(description) > 105 else "")
                        )
                    else:
                        st.caption("No description available.")

                    st.divider()

                    stat_cols = st.columns(3)

                    card_stats = [
                        ("group", course["students"], "Students"),
                        ("assignment", course["assessments"], "Assessments"),
                        ("folder_open", course["materials"], "Materials"),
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
                        key=f"open_course_{course['id']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        open_course(course["id"])


# -----------------------------------
# COURSE LANDING PAGE
# -----------------------------------

def render_course_banner(course, student_count):
    course_name = html.escape(course["name"])
    course_description = html.escape(
        course["description"][:180]
        if course["description"]
        else "Your course learning space."
    )

    st.markdown(
        f"""
<div style="display:flex;align-items:center;gap:22px;background:linear-gradient(115deg,#e9e8ff 0%,#f2f0ff 52%,#f9f7ff 100%);border:1px solid #e5e1ff;border-radius:18px;padding:27px 28px;margin:8px 0 25px;min-height:125px;">
<div style="flex:1;min-width:0;">
<div style="font-size:11px;font-weight:700;letter-spacing:1.1px;text-transform:uppercase;color:#7770c9;margin-bottom:7px;">Course workspace</div>
<div style="font-family:'Manrope',sans-serif;font-size:26px;font-weight:800;color:#292943;line-height:1.25;">{course_name}</div>
<div style="font-size:13px;color:#77758f;margin-top:7px;">{course_description}</div>
</div>
<div style="background:rgba(255,255,255,0.72);border:1px solid #e5e1ff;border-radius:13px;padding:15px 20px;min-width:105px;text-align:center;">
<div style="font-family:'Manrope',sans-serif;font-size:25px;font-weight:800;color:#6555df;">{student_count}</div>
<div style="font-size:11px;color:#85839e;font-weight:600;">Students</div>
</div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_course_details(teacher_id, course_id):

    course = get_teacher_course_details(
        teacher_id,
        course_id,
    )

    if not course:
        st.error("This course could not be found.")
        if st.button("Back to courses"):
            back_to_courses()
        return

    # Top navigation and edit action
    nav_col, edit_col = st.columns([5, 1])

    with nav_col:
        if st.button(
            "Back to courses",
            icon=":material/arrow_back:",
        ):
            back_to_courses()

    with edit_col:
        if st.button(
            "Edit",
            icon=":material/edit:",
            key=f"edit_course_{course_id}",
            use_container_width=True,
        ):
            open_course_edit()

    # Load course data
    try:
        materials = get_course_materials(
            teacher_id,
            course_id,
        )

        students = get_course_enrollments(
            teacher_id,
            course_id,
        )

        assessments = get_course_assessments(
            teacher_id,
            course_id,
        )

    except Exception as e:
        st.error("Unable to load course information.")
        st.exception(e)
        return

    active_students = sum(
        student["status"] == "active"
        for student in students
    )

    # -----------------------------------
    # BANNER
    # -----------------------------------

    render_course_banner(
        course,
        active_students,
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

    with stats_col:
        st.metric("Learning materials", len(materials))
        st.metric("Assessments", len(assessments))

    st.divider()

    # -----------------------------------
    # LEARNING MATERIALS
    # -----------------------------------

    st.markdown("### Learning materials")

    if not materials:
        st.info("No learning materials have been added yet.")

    else:
        for material in materials:

            with st.container(
                border=True,
                key=f"course-material-{material['id']}",
            ):

                icon_map = {
                    "book": "menu_book",
                    "lecture": "co_present",
                    "notes": "description",
                    "video": "play_circle",
                    "other": "folder",
                }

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


    # -----------------------------------
    # ASSESSMENTS
    # -----------------------------------

    st.markdown("### Assessments")

    if not assessments:
        st.info("No assessments have been created for this course yet.")

    else:
        for assessment in assessments:

            with st.container(
                border=True,
                key=f"course-assessment-{assessment['id']}",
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

                with col2:
                    if assessment["is_published"]:
                        st.success("Published")
                    else:
                        st.caption("Draft")

                    if st.button(
                        "View",
                        key=f"view-assessment-{assessment['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        st.session_state.selected_assessment_id = assessment["id"]
                        st.session_state.assessment_view = "details"
                        st.session_state.page = "assessments"
                        st.rerun()



# -----------------------------------
# COURSE EDIT / MANAGEMENT PAGE
# -----------------------------------

def render_course_edit(teacher_id, course_id):

    course = get_teacher_course_details(
        teacher_id,
        course_id,
    )

    if not course:
        st.error("This course could not be found.")
        if st.button("Back to courses"):
            back_to_courses()
        return

    if st.button(
        "Back to course",
        icon=":material/arrow_back:",
    ):
        back_to_course()

    st.markdown("## Manage course")
    st.caption(course["name"])

    overview_tab, materials_tab, students_tab = st.tabs(
        ["Course details", "Materials", "Students"]
    )

    # -----------------------------------
    # COURSE DETAILS
    # -----------------------------------

    with overview_tab:

        st.markdown("### Edit course information")

        with st.form("edit_course_form"):

            name = st.text_input(
                "Course name",
                value=course["name"],
            )

            description = st.text_area(
                "Description",
                value=course["description"],
                height=120,
            )

            submitted = st.form_submit_button(
                "Save changes",
                type="primary",
            )

            if submitted:
                try:
                    success, message = update_course(
                        teacher_id,
                        course_id,
                        name,
                        description,
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                except Exception as e:
                    st.error("Unable to update the course.")
                    st.exception(e)

        st.divider()

        st.markdown("### Archive course")

        st.caption(
            "Archiving hides this course from active course lists. "
            "Its assessments, submissions and grading history are retained."
        )

        confirm_archive = st.checkbox(
            "I understand that this course will be archived.",
            key=f"confirm_archive_{course_id}",
        )

        if st.button(
            "Archive course",
            icon=":material/archive:",
            disabled=not confirm_archive,
            type="secondary",
            key=f"archive_course_{course_id}",
        ):
            try:
                success, message = archive_course(
                    teacher_id,
                    course_id,
                )

                if success:
                    st.success(message)
                    back_to_courses()
                else:
                    st.error(message)

            except Exception as e:
                st.error("Unable to archive the course.")
                st.exception(e)

    # -----------------------------------
    # MATERIAL MANAGEMENT
    # -----------------------------------

    with materials_tab:

        st.markdown("### Learning materials")

        with st.expander(
            "Add a material",
            icon=":material/add:",
        ):

            with st.form("add_material_form"):

                title = st.text_input(
                    "Material title",
                    placeholder="e.g. Unit 1 - Introduction",
                )

                material_type = st.selectbox(
                    "Material type",
                    ["book", "lecture", "notes", "video", "other"],
                    format_func=lambda value: value.capitalize(),
                )

                resource_url = st.text_input(
                    "Resource link",
                    placeholder="https://example.com/resource",
                )

                submitted = st.form_submit_button(
                    "Add material",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    try:
                        success, message = add_course_material(
                            teacher_id,
                            course_id,
                            title,
                            material_type,
                            resource_url,
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    except Exception as e:
                        st.error("Unable to add the material.")
                        st.exception(e)

        st.write("")

        try:
            materials = get_course_materials(
                teacher_id,
                course_id,
            )

        except Exception as e:
            st.error("Unable to load course materials.")
            st.exception(e)
            materials = []

        if not materials:
            st.info("No learning materials have been added yet.")

        for material in materials:

            with st.container(border=True):

                col1, col2 = st.columns([5, 1])

                with col1:
                    st.markdown(f"**{material['title']}**")
                    st.caption(material["type"].capitalize())

                    st.link_button(
                        "Open resource",
                        material["url"],
                        icon=":material/open_in_new:",
                    )

                with col2:
                    if st.button(
                        "Remove",
                        icon=":material/delete:",
                        key=f"delete_material_{material['id']}",
                    ):
                        try:
                            success, message = delete_course_material(
                                teacher_id,
                                course_id,
                                material["id"],
                            )

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as e:
                            st.error("Unable to remove the material.")
                            st.exception(e)

    # -----------------------------------
    # STUDENT MANAGEMENT
    # -----------------------------------

    with students_tab:

        st.markdown("### Enrolled students")

        with st.expander(
            "Enroll a student",
            icon=":material/person_add:",
        ):

            with st.form("enroll_student_form"):

                email = st.text_input(
                    "Student email address",
                    placeholder="student@example.com",
                )

                submitted = st.form_submit_button(
                    "Enroll student",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    try:
                        success, message = add_student_to_course(
                            teacher_id,
                            course_id,
                            email,
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    except Exception as e:
                        st.error("Unable to enroll the student.")
                        st.exception(e)

        st.write("")

        try:
            students = get_course_enrollments(
                teacher_id,
                course_id,
            )

        except Exception as e:
            st.error("Unable to load enrolled students.")
            st.exception(e)
            students = []

        active_count = sum(
            student["status"] == "active"
            for student in students
        )

        st.caption(
            f"{active_count} active student(s) · "
            f"{len(students)} total enrollment record(s)"
        )

        if not students:
            st.info("No students have enrolled in this course yet.")

        for student in students:

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"**{student['name']}**")
                    st.caption(student["email"])

                    if student["status"] == "active":
                        st.success("Active")
                    else:
                        st.caption("Inactive")

                with col2:

                    if student["status"] == "active":
                        new_status = "inactive"
                        button_label = "Deactivate"
                    else:
                        new_status = "active"
                        button_label = "Reactivate"

                    if st.button(
                        button_label,
                        key=f"enrollment_{student['id']}",
                        use_container_width=True,
                    ):
                        try:
                            success, message = update_enrollment_status(
                                teacher_id,
                                course_id,
                                student["id"],
                                new_status,
                            )

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as e:
                            st.error("Unable to update enrollment.")
                            st.exception(e)


# -----------------------------------
# MAIN RENDER FUNCTION
# -----------------------------------

def render():

    user = st.session_state.get("user") or {}
    teacher_id = user.get("id")

    if not teacher_id:
        st.error("Unable to identify the logged-in teacher.")
        return

    if "course_view" not in st.session_state:
        st.session_state.course_view = "list"

    if "selected_course_id" not in st.session_state:
        st.session_state.selected_course_id = None

    course_id = st.session_state.selected_course_id
    view = st.session_state.course_view

    if view == "details" and course_id:
        render_course_details(teacher_id, course_id)

    elif view == "edit" and course_id:
        render_course_edit(teacher_id, course_id)

    else:
        render_course_list(teacher_id)
