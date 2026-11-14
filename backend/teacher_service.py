from backend.database import get_connection
from psycopg2.extras import RealDictCursor

# -----------------------------------
# DASHBOARD
# -----------------------------------

def get_dashboard_data(teacher_id):
    """
    Fetch dashboard statistics for the authenticated teacher.

    Class average and score distribution are calculated as percentages
    using each assessment's total possible marks.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:

            # -----------------------------------
            # DASHBOARD COUNTS
            # -----------------------------------

            cur.execute(
                """
                WITH scored_submissions AS (
                    SELECT
                        s.submission_id,
                        (
                            s.total_score /
                            NULLIF(SUM(aq.max_marks), 0)
                        ) * 100 AS percentage
                    FROM submissions s
                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id
                    JOIN courses c
                        ON c.course_id = a.course_id
                    JOIN assessment_questions aq
                        ON aq.assessment_id = a.assessment_id
                    WHERE c.teacher_id = %s
                      AND s.status IN ('submitted', 'graded')
                      AND s.total_score IS NOT NULL
                    GROUP BY s.submission_id, s.total_score
                )

                SELECT
                    (
                        SELECT COUNT(*)
                        FROM courses
                        WHERE teacher_id = %s
                          AND is_active = TRUE
                          AND archived_at IS NULL
                    ) AS total_courses,

                    (
                        SELECT COUNT(*)
                        FROM assessments a
                        JOIN courses c
                            ON c.course_id = a.course_id
                        WHERE c.teacher_id = %s
                    ) AS total_assessments,

                    (
                        SELECT COUNT(*)
                        FROM submissions s
                        JOIN assessments a
                            ON a.assessment_id = s.assessment_id
                        JOIN courses c
                            ON c.course_id = a.course_id
                        WHERE c.teacher_id = %s
                          AND s.status IN ('submitted', 'graded')
                    ) AS total_submissions,

                    (
                        SELECT AVG(percentage)
                        FROM scored_submissions
                    ) AS class_average
                """,
                (teacher_id, teacher_id, teacher_id, teacher_id),
            )

            row = cur.fetchone()

            stats = {
                "courses": row[0],
                "assessments": row[1],
                "submissions": row[2],
                "class_average": (
                    float(row[3]) if row[3] is not None else None
                ),
            }

            # -----------------------------------
            # SCORE DISTRIBUTION
            # -----------------------------------

            cur.execute(
                """
                WITH scored_submissions AS (
                    SELECT
                        s.submission_id,
                        (
                            s.total_score /
                            NULLIF(SUM(aq.max_marks), 0)
                        ) * 100 AS percentage
                    FROM submissions s
                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id
                    JOIN courses c
                        ON c.course_id = a.course_id
                    JOIN assessment_questions aq
                        ON aq.assessment_id = a.assessment_id
                    WHERE c.teacher_id = %s
                      AND s.status IN ('submitted', 'graded')
                      AND s.total_score IS NOT NULL
                    GROUP BY s.submission_id, s.total_score
                )

                SELECT
                    CASE
                        WHEN percentage < 40 THEN '0-39'
                        WHEN percentage < 65 THEN '40-64'
                        WHEN percentage < 85 THEN '65-84'
                        ELSE '85-100'
                    END AS score_range,
                    COUNT(*) AS submission_count
                FROM scored_submissions
                GROUP BY score_range
                """,
                (teacher_id,),
            )

            distribution = {
                "0-39": 0,
                "40-64": 0,
                "65-84": 0,
                "85-100": 0,
            }

            for score_range, count in cur.fetchall():
                distribution[score_range] = count

            # -----------------------------------
            # SUBMISSIONS NEEDING REVIEW
            # -----------------------------------

            cur.execute(
                """
                SELECT COUNT(DISTINCT s.submission_id)
                FROM submissions s
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                WHERE c.teacher_id = %s
                  AND s.status = 'graded'
                  AND EXISTS (
                      SELECT 1
                      FROM answers ans
                      WHERE ans.submission_id = s.submission_id
                        AND EXISTS (
                            SELECT 1
                            FROM grading_results gr
                            WHERE gr.answer_id = ans.answer_id
                        )
                        AND NOT EXISTS (
                            SELECT 1
                            FROM teacher_reviews tr
                            WHERE tr.answer_id = ans.answer_id
                        )
                  )
                """,
                (teacher_id,),
            )

            needs_review = cur.fetchone()[0]

        return {
            "stats": stats,
            "distribution": distribution,
            "needs_review": needs_review,
        }

    finally:
        conn.close()


# -----------------------------------
# COURSE MANAGEMENT
# -----------------------------------

def get_teacher_courses(teacher_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.course_id::TEXT,
                    c.course_name,
                    c.description,
                    c.created_at,
                    COUNT(DISTINCT ce.enrollment_id)
                        FILTER (WHERE ce.status = 'active') AS student_count,
                    COUNT(DISTINCT a.assessment_id) AS assessment_count,
                    COUNT(DISTINCT cm.material_id) AS material_count
                FROM courses c
                LEFT JOIN course_enrollments ce
                    ON ce.course_id = c.course_id
                LEFT JOIN assessments a
                    ON a.course_id = c.course_id
                LEFT JOIN course_materials cm
                    ON cm.course_id = c.course_id
                WHERE c.teacher_id = %s
                  AND c.is_active = TRUE
                  AND c.archived_at IS NULL
                GROUP BY c.course_id
                ORDER BY c.created_at DESC
                """,
                (teacher_id,),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "description": row[2] or "",
                "created_at": row[3],
                "students": row[4],
                "assessments": row[5],
                "materials": row[6],
            }
            for row in rows
        ]

    finally:
        conn.close()


def create_course(teacher_id, name, description):
    name = name.strip()
    description = description.strip()

    if not name:
        return False, "Please enter a course name."

    if len(name) > 200:
        return False, "Course name must not exceed 200 characters."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO courses
                        (course_name, description, teacher_id)
                    VALUES (%s, %s, %s)
                    RETURNING course_id
                    """,
                    (name, description or None, teacher_id),
                )

        return True, "Course created successfully."

    finally:
        conn.close()


def update_course(teacher_id, course_id, name, description):
    name = name.strip()
    description = description.strip()

    if not name:
        return False, "Please enter a course name."

    if len(name) > 200:
        return False, "Course name must not exceed 200 characters."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE courses
                    SET course_name = %s,
                        description = %s
                    WHERE course_id = %s
                      AND teacher_id = %s
                      AND archived_at IS NULL
                      AND is_active = TRUE
                    """,
                    (name, description or None, course_id, teacher_id),
                )

                if cur.rowcount == 0:
                    return False, "Course not found or unavailable."

        return True, "Course updated successfully."

    finally:
        conn.close()


def archive_course(teacher_id, course_id):
    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE courses
                    SET is_active = FALSE,
                        archived_at = CURRENT_TIMESTAMP
                    WHERE course_id = %s
                      AND teacher_id = %s
                      AND archived_at IS NULL
                    """,
                    (course_id, teacher_id),
                )

                if cur.rowcount == 0:
                    return False, "Course not found or already archived."

        return True, "Course archived successfully."

    finally:
        conn.close()


def get_teacher_course_details(teacher_id, course_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    course_id::TEXT,
                    course_name,
                    description,
                    created_at
                FROM courses
                WHERE course_id = %s
                  AND teacher_id = %s
                  AND is_active = TRUE
                  AND archived_at IS NULL
                """,
                (course_id, teacher_id),
            )

            row = cur.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "name": row[1],
            "description": row[2] or "",
            "created_at": row[3],
        }

    finally:
        conn.close()


# -----------------------------------
# COURSE MATERIALS
# -----------------------------------

def get_course_materials(teacher_id, course_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    cm.material_id::TEXT,
                    cm.title,
                    cm.material_type,
                    cm.resource_url,
                    cm.uploaded_at
                FROM course_materials cm
                JOIN courses c ON c.course_id = cm.course_id
                WHERE cm.course_id = %s
                  AND c.teacher_id = %s
                  AND c.is_active = TRUE
                  AND c.archived_at IS NULL
                ORDER BY cm.uploaded_at DESC
                """,
                (course_id, teacher_id),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "title": row[1],
                "type": row[2],
                "url": row[3],
                "uploaded_at": row[4],
            }
            for row in rows
        ]

    finally:
        conn.close()


def add_course_material(
    teacher_id, course_id, title, material_type, resource_url
):
    title = title.strip()
    resource_url = resource_url.strip()

    allowed_types = ["book", "lecture", "notes", "video", "other"]

    if not title or not resource_url:
        return False, "Please provide both a title and a resource link."

    if material_type not in allowed_types:
        return False, "Invalid material type."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO course_materials
                        (course_id, title, material_type, resource_url)
                    SELECT course_id, %s, %s, %s
                    FROM courses
                    WHERE course_id = %s
                      AND teacher_id = %s
                      AND is_active = TRUE
                      AND archived_at IS NULL
                    """,
                    (
                        title,
                        material_type,
                        resource_url,
                        course_id,
                        teacher_id,
                    ),
                )

                if cur.rowcount == 0:
                    return False, "Course not found or unavailable."

        return True, "Material added successfully."

    finally:
        conn.close()


def delete_course_material(teacher_id, course_id, material_id):
    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM course_materials cm
                    USING courses c
                    WHERE cm.course_id = c.course_id
                      AND cm.material_id = %s
                      AND cm.course_id = %s
                      AND c.teacher_id = %s
                    """,
                    (material_id, course_id, teacher_id),
                )

                if cur.rowcount == 0:
                    return False, "Material not found."

        return True, "Material removed successfully."

    finally:
        conn.close()


# -----------------------------------
# COURSE ENROLLMENTS
# -----------------------------------

def get_course_enrollments(teacher_id, course_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.student_id::TEXT,
                    s.name,
                    s.email,
                    ce.status,
                    ce.enrolled_at
                FROM course_enrollments ce
                JOIN students s ON s.student_id = ce.student_id
                JOIN courses c ON c.course_id = ce.course_id
                WHERE ce.course_id = %s
                  AND c.teacher_id = %s
                ORDER BY s.name
                """,
                (course_id, teacher_id),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "status": row[3],
                "enrolled_at": row[4],
            }
            for row in rows
        ]

    finally:
        conn.close()


def add_student_to_course(teacher_id, course_id, email):
    email = email.strip().lower()

    if not email:
        return False, "Please enter the student's email address."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT student_id
                    FROM students
                    WHERE LOWER(email) = %s
                      AND deleted_at IS NULL
                    """,
                    (email,),
                )

                student = cur.fetchone()

                if not student:
                    return False, "No student account found with that email."

                student_id = student[0]

                cur.execute(
                    """
                    SELECT 1
                    FROM courses
                    WHERE course_id = %s
                      AND teacher_id = %s
                      AND is_active = TRUE
                      AND archived_at IS NULL
                    """,
                    (course_id, teacher_id),
                )

                if not cur.fetchone():
                    return False, "Course not found or unavailable."

                cur.execute(
                    """
                    INSERT INTO course_enrollments
                        (course_id, student_id, status)
                    VALUES (%s, %s, 'active')
                    ON CONFLICT (course_id, student_id)
                    DO UPDATE SET status = 'active'
                    RETURNING enrollment_id
                    """,
                    (course_id, student_id),
                )

        return True, "Student enrolled successfully."

    finally:
        conn.close()


def update_enrollment_status(
    teacher_id, course_id, student_id, status
):
    if status not in ("active", "inactive"):
        return False, "Invalid enrollment status."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE course_enrollments ce
                    SET status = %s
                    FROM courses c
                    WHERE ce.course_id = c.course_id
                      AND ce.course_id = %s
                      AND ce.student_id = %s
                      AND c.teacher_id = %s
                    """,
                    (status, course_id, student_id, teacher_id),
                )

                if cur.rowcount == 0:
                    return False, "Enrollment not found."

        return True, "Enrollment updated successfully."

    finally:
        conn.close()


# -----------------------------------
# ASSESSMENT MANAGEMENT
# -----------------------------------

def get_teacher_assessments(teacher_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    a.assessment_id::TEXT,
                    a.assessment_name,
                    c.course_name,
                    COALESCE(a.description, ''),
                    a.duration_minutes,
                    a.max_attempts,
                    a.is_published,
                    a.start_time,
                    a.end_time,

                    COUNT(DISTINCT aq.question_id) AS question_count,
                    COUNT(DISTINCT s.submission_id) AS submission_count

                FROM assessments a

                JOIN courses c
                    ON c.course_id = a.course_id

                LEFT JOIN assessment_questions aq
                    ON aq.assessment_id = a.assessment_id

                LEFT JOIN submissions s
                    ON s.assessment_id = a.assessment_id

                WHERE c.teacher_id = %s
                  AND c.is_active = TRUE
                  AND c.archived_at IS NULL

                GROUP BY
                    a.assessment_id,
                    c.course_name

                ORDER BY a.created_at DESC
                """,
                (teacher_id,),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "course_name": row[2],
                "description": row[3],
                "duration": row[4],
                "max_attempts": row[5],
                "is_published": row[6],
                "start_time": row[7],
                "end_time": row[8],
                "question_count": row[9],
                "submission_count": row[10],
            }
            for row in rows
        ]

    finally:
        conn.close()


def get_available_retrieval_indexes():
    """Return all active indexes available in the shared pool."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    index_id::TEXT AS id,
                    index_name AS name,
                    dataset_name,
                    index_version AS version
                FROM retrieval_indexes
                WHERE is_active = TRUE
                ORDER BY dataset_name, index_name, created_at;
            """)

            return [dict(row) for row in cur.fetchall()]

    finally:
        conn.close()


def get_assessment_retrieval_indexes(teacher_id, assessment_id):
    """
    Return the indexes assigned to an assessment.

    Inactive indexes are included here so that historical published
    assessments can still display their original selection.
    """

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            # Verify that the assessment belongs to this teacher.
            cur.execute("""
                SELECT 1
                FROM assessments a
                JOIN courses c
                    ON c.course_id = a.course_id
                WHERE a.assessment_id = %s
                  AND c.teacher_id = %s;
            """, (assessment_id, teacher_id))

            if not cur.fetchone():
                return []

            cur.execute("""
                SELECT
                    ri.index_id::TEXT AS id,
                    ri.index_name AS name,
                    ri.dataset_name,
                    ri.index_version AS version,
                    ri.is_active
                FROM assessment_retrieval_indexes ari
                JOIN retrieval_indexes ri
                    ON ri.index_id = ari.index_id
                WHERE ari.assessment_id = %s
                ORDER BY ri.dataset_name, ri.index_name;
            """, (assessment_id,))

            return [dict(row) for row in cur.fetchall()]

    finally:
        conn.close()


def update_assessment_retrieval_indexes(
    teacher_id,
    assessment_id,
    selected_index_ids,
):
    """
    Replace the retrieval-index selection for a draft assessment.

    Published assessments cannot be modified.
    An empty selection is allowed while drafting, but publishing
    requires at least one selected index.
    """

    selected_index_ids = list(dict.fromkeys(selected_index_ids or []))

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Lock the assessment while checking and updating it.
                cur.execute("""
                    SELECT a.is_published
                    FROM assessments a
                    JOIN courses c
                        ON c.course_id = a.course_id
                    WHERE a.assessment_id = %s
                      AND c.teacher_id = %s
                      AND c.is_active = TRUE
                      AND c.archived_at IS NULL
                    FOR UPDATE OF a;
                """, (assessment_id, teacher_id))

                assessment = cur.fetchone()

                if not assessment:
                    return False, "Assessment not found or unavailable."

                if assessment[0]:
                    return (
                        False,
                        "Published assessments cannot be modified.",
                    )

                # Ensure every selected index exists and is active.
                if selected_index_ids:
                    cur.execute("""
                        SELECT COUNT(*)
                        FROM retrieval_indexes
                        WHERE index_id = ANY(%s::UUID[])
                          AND is_active = TRUE;
                    """, (selected_index_ids,))

                    valid_count = cur.fetchone()[0]

                    if valid_count != len(selected_index_ids):
                        return (
                            False,
                            "One or more selected indexes are unavailable. "
                            "Refresh the page and try again.",
                        )

                # Replace the existing selection.
                cur.execute("""
                    DELETE FROM assessment_retrieval_indexes
                    WHERE assessment_id = %s;
                """, (assessment_id,))

                for index_id in selected_index_ids:
                    cur.execute("""
                        INSERT INTO assessment_retrieval_indexes (
                            assessment_id,
                            index_id
                        )
                        VALUES (%s, %s);
                    """, (assessment_id, index_id))

        return True, "Retrieval-index selection saved successfully."

    except Exception as e:
        return False, f"Could not save retrieval-index selection: {e}"

    finally:
        conn.close()


def create_assessment(
    teacher_id,
    course_id,
    name,
    description="",
    duration_minutes=None,
    max_attempts=1,
    start_time=None,
    end_time=None,
):
    name = (name or "").strip()
    description = (description or "").strip()

    if not name:
        return False, "Please enter an assessment name."

    if len(name) > 200:
        return False, "Assessment name must not exceed 200 characters."

    if duration_minutes is not None and duration_minutes <= 0:
        return False, "Duration must be greater than zero."

    if max_attempts < 1:
        return False, "Maximum attempts must be at least 1."

    if start_time and end_time and end_time <= start_time:
        return False, "End time must be later than start time."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT course_id
                    FROM courses
                    WHERE course_id = %s
                      AND teacher_id = %s
                      AND is_active = TRUE
                      AND archived_at IS NULL;
                """, (course_id, teacher_id))

                if not cur.fetchone():
                    return False, "Course not found or unavailable."

                cur.execute("""
                    INSERT INTO assessments (
                        course_id,
                        assessment_name,
                        description,
                        duration_minutes,
                        max_attempts,
                        start_time,
                        end_time,
                        is_published
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)
                    RETURNING assessment_id;
                """, (
                    course_id,
                    name,
                    description or None,
                    duration_minutes,
                    max_attempts,
                    start_time,
                    end_time,
                ))

                assessment_id = cur.fetchone()[0]

                # Default to all currently active retrieval indexes.
                cur.execute("""
                    INSERT INTO assessment_retrieval_indexes (
                        assessment_id,
                        index_id
                    )
                    SELECT %s, index_id
                    FROM retrieval_indexes
                    WHERE is_active = TRUE;
                """, (assessment_id,))

        return True, "Assessment created successfully!"

    finally:
        conn.close()


def get_teacher_assessment_details(teacher_id, assessment_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    a.assessment_id::TEXT,
                    a.assessment_name,
                    c.course_name,
                    COALESCE(a.description, ''),
                    a.duration_minutes,
                    a.max_attempts,
                    a.is_published,
                    a.created_at,
                    a.start_time,
                    a.end_time,

                    (
                        SELECT COUNT(*)
                        FROM submissions s
                        WHERE s.assessment_id = a.assessment_id
                    ) AS submission_count

                FROM assessments a

                JOIN courses c
                    ON c.course_id = a.course_id

                WHERE a.assessment_id = %s
                  AND c.teacher_id = %s
                  AND c.is_active = TRUE
                  AND c.archived_at IS NULL;
            """, (assessment_id, teacher_id))

            row = cur.fetchone()

        if not row:
            return None

        # Fetch the assessment's selected retrieval indexes.
        selected_indexes = get_assessment_retrieval_indexes(
            teacher_id,
            assessment_id,
        )

        return {
            "id": row[0],
            "name": row[1],
            "course_name": row[2],
            "description": row[3],
            "duration": row[4],
            "max_attempts": row[5],
            "is_published": row[6],
            "created_at": row[7],
            "start_time": row[8],
            "end_time": row[9],
            "submission_count": row[10],
            "retrieval_indexes": selected_indexes,
        }

    finally:
        conn.close()



def set_assessment_published(
    teacher_id,
    assessment_id,
    published=True,
):
    if not published:
        return (
            False,
            "Published assessments cannot be unpublished.",
        )

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        a.is_published,
                        a.start_time,
                        a.end_time

                    FROM assessments a

                    JOIN courses c
                        ON c.course_id = a.course_id

                    WHERE a.assessment_id = %s
                      AND c.teacher_id = %s
                      AND c.is_active = TRUE
                      AND c.archived_at IS NULL

                    FOR UPDATE OF a;
                """, (assessment_id, teacher_id))

                assessment = cur.fetchone()

                if not assessment:
                    return False, "Assessment not found or unavailable."

                is_published, start_time, end_time = assessment

                if is_published:
                    return False, "This assessment is already published."

                if start_time is None or end_time is None:
                    return (
                        False,
                        "Set both the start and end times before publishing.",
                    )

                if end_time <= start_time:
                    return (
                        False,
                        "The end time must be later than the start time.",
                    )

                # Validate questions.
                cur.execute("""
                    SELECT COUNT(*)
                    FROM assessment_questions
                    WHERE assessment_id = %s;
                """, (assessment_id,))

                question_count = cur.fetchone()[0]

                if question_count == 0:
                    return (
                        False,
                        "Add at least one question before publishing.",
                    )

                # Validate that at least one retrieval index is selected
                # and that all selected indexes are still active.
                cur.execute("""
                    SELECT
                        COUNT(*),
                        COUNT(*) FILTER (WHERE ri.is_active = TRUE)

                    FROM assessment_retrieval_indexes ari

                    JOIN retrieval_indexes ri
                        ON ri.index_id = ari.index_id

                    WHERE ari.assessment_id = %s;
                """, (assessment_id,))

                total_indexes, active_indexes = cur.fetchone()

                if total_indexes == 0:
                    return (
                        False,
                        "Select at least one retrieval index before publishing.",
                    )

                if total_indexes != active_indexes:
                    return (
                        False,
                        "One or more selected retrieval indexes are inactive. "
                        "Update the selection before publishing.",
                    )

                # Publish. The selected index mappings are now frozen
                # because update_assessment_retrieval_indexes rejects
                # published assessments.
                cur.execute("""
                    UPDATE assessments
                    SET is_published = TRUE
                    WHERE assessment_id = %s;
                """, (assessment_id,))

        return True, "Assessment published successfully!"

    finally:
        conn.close()


# -----------------------------------
# COURSE ASSESSMENTS
# -----------------------------------

def get_course_assessments(teacher_id, course_id):
    """Fetch assessments belonging to a specific teacher-owned course."""
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    a.assessment_id::TEXT,
                    a.assessment_name,
                    a.description,
                    a.duration_minutes,
                    a.max_attempts,
                    a.is_published,
                    a.start_time,
                    a.end_time,
                    COUNT(DISTINCT aq.question_id) AS question_count,
                    COUNT(DISTINCT s.submission_id) AS submission_count
                FROM assessments a
                JOIN courses c
                    ON c.course_id = a.course_id
                LEFT JOIN assessment_questions aq
                    ON aq.assessment_id = a.assessment_id
                LEFT JOIN submissions s
                    ON s.assessment_id = a.assessment_id
                WHERE a.course_id = %s
                  AND c.teacher_id = %s
                  AND c.is_active = TRUE
                  AND c.archived_at IS NULL
                GROUP BY a.assessment_id
                ORDER BY a.created_at DESC
                """,
                (course_id, teacher_id),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "description": row[2] or "",
                "duration": row[3],
                "max_attempts": row[4],
                "is_published": row[5],
                "start_time": row[6],
                "end_time": row[7],
                "question_count": row[8],
                "submission_count": row[9],
            }
            for row in rows
        ]

    finally:
        conn.close()

# -----------------------------------
# QUESTION BANK
# -----------------------------------


def get_question_bank():
    """
    Retrieve all questions from the shared question bank.
    Questions are visible to every teacher.
    """
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    q.question_id::TEXT,
                    q.teacher_id::TEXT,
                    q.question_text,
                    q.reference_answer,
                    q.topic,
                    q.created_at,
                    t.name AS contributor
                FROM questions q
                JOIN teachers t
                    ON t.teacher_id = q.teacher_id
                WHERE t.deleted_at IS NULL
                ORDER BY q.created_at DESC
                """
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "teacher_id": row[1],
                "question_text": row[2],
                "reference_answer": row[3],
                "topic": row[4] or "",
                "created_at": row[5],
                "contributor": row[6],
            }
            for row in rows
        ]

    finally:
        conn.close()


def create_question(teacher_id, question_text, reference_answer, topic=None):
    """
    Add a question to the shared question bank.

    If an identical question + reference answer combination
    already exists, reuse the existing entry.
    """
    question_text = (question_text or "").strip()
    reference_answer = (reference_answer or "").strip()
    topic = (topic or "").strip() or None

    if not question_text:
        return False, "Please enter the question.", None

    if not reference_answer:
        return False, "Please enter the reference answer.", None

    if topic and len(topic) > 150:
        return False, "Topic must not exceed 150 characters.", None

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Check whether the exact question-answer pair exists.
                cur.execute(
                    """
                    SELECT question_id::TEXT
                    FROM questions
                    WHERE LOWER(BTRIM(question_text)) =
                          LOWER(BTRIM(%s))
                      AND LOWER(BTRIM(reference_answer)) =
                          LOWER(BTRIM(%s))
                    LIMIT 1
                    """,
                    (question_text, reference_answer),
                )

                existing = cur.fetchone()

                if existing:
                    return (
                        True,
                        "This question-answer combination already exists. "
                        "The existing entry can be reused.",
                        existing[0],
                    )

                # Otherwise, create a new shared question.
                cur.execute(
                    """
                    INSERT INTO questions (
                        teacher_id,
                        question_text,
                        reference_answer,
                        topic
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING question_id::TEXT
                    """,
                    (teacher_id, question_text, reference_answer, topic),
                )

                question_id = cur.fetchone()[0]

        return True, "Question added to the shared question bank!", question_id

    finally:
        conn.close()


# -----------------------------------
# ASSESSMENT QUESTIONS
# -----------------------------------

def get_assessment_questions(teacher_id, assessment_id):
    """Retrieve questions assigned to a teacher's assessment."""
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    q.question_id::TEXT,
                    q.question_text,
                    q.reference_answer,
                    q.topic,
                    q.teacher_id::TEXT,
                    t.name,
                    aq.question_number,
                    aq.max_marks
                FROM assessment_questions aq
                JOIN questions q
                    ON q.question_id = aq.question_id
                JOIN teachers t
                    ON t.teacher_id = q.teacher_id
                JOIN assessments a
                    ON a.assessment_id = aq.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                WHERE aq.assessment_id = %s
                  AND c.teacher_id = %s
                ORDER BY aq.question_number
                """,
                (assessment_id, teacher_id),
            )

            rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "question_text": row[1],
                "reference_answer": row[2],
                "topic": row[3] or "",
                "teacher_id": row[4],
                "contributor": row[5],
                "number": row[6],
                "max_marks": float(row[7]),
            }
            for row in rows
        ]

    finally:
        conn.close()


def add_question_to_assessment(
    teacher_id,
    assessment_id,
    selected_question_id,
    question_text,
    reference_answer,
    topic,
    max_marks,
):
    question_text = (question_text or "").strip()
    reference_answer = (reference_answer or "").strip()
    topic = (topic or "").strip() or None

    if not question_text:
        return False, "Please enter the question."

    if not reference_answer:
        return False, "Please enter the reference answer."

    if topic and len(topic) > 150:
        return False, "Topic must not exceed 150 characters."

    try:
        max_marks = float(max_marks)
    except (TypeError, ValueError):
        return False, "Please enter valid maximum marks."

    if not 0 < max_marks <= 9999.99:
        return False, "Maximum marks must be between 0.01 and 9999.99."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Verify ownership and lock the assessment.
                cur.execute(
                    """
                    SELECT a.is_published

                    FROM assessments a

                    JOIN courses c
                        ON c.course_id = a.course_id

                    WHERE a.assessment_id = %s
                      AND c.teacher_id = %s
                      AND c.is_active = TRUE
                      AND c.archived_at IS NULL

                    FOR UPDATE OF a
                    """,
                    (assessment_id, teacher_id),
                )

                assessment = cur.fetchone()

                if not assessment:
                    return False, "Assessment not found or unavailable."

                if assessment[0]:
                    return (
                        False,
                        "Published assessments cannot be modified.",
                    )

                # Validate the selected question if one was chosen.
                if selected_question_id:
                    cur.execute(
                        """
                        SELECT question_id
                        FROM questions
                        WHERE question_id = %s
                        """,
                        (selected_question_id,),
                    )

                    if not cur.fetchone():
                        return False, "Selected question no longer exists."

                # Reuse an existing question-answer combination if available.
                cur.execute(
                    """
                    SELECT question_id
                    FROM questions
                    WHERE LOWER(BTRIM(question_text)) =
                          LOWER(BTRIM(%s))
                      AND LOWER(BTRIM(reference_answer)) =
                          LOWER(BTRIM(%s))
                    ORDER BY created_at ASC
                    LIMIT 1
                    """,
                    (question_text, reference_answer),
                )

                existing = cur.fetchone()

                if existing:
                    question_id = existing[0]

                else:
                    cur.execute(
                        """
                        INSERT INTO questions (
                            teacher_id,
                            question_text,
                            reference_answer,
                            topic
                        )
                        VALUES (%s, %s, %s, %s)
                        RETURNING question_id
                        """,
                        (
                            teacher_id,
                            question_text,
                            reference_answer,
                            topic,
                        ),
                    )

                    question_id = cur.fetchone()[0]

                # Prevent adding the same question twice.
                cur.execute(
                    """
                    SELECT 1
                    FROM assessment_questions
                    WHERE assessment_id = %s
                      AND question_id = %s
                    """,
                    (assessment_id, question_id),
                )

                if cur.fetchone():
                    return (
                        False,
                        "This question is already part of the assessment.",
                    )

                # Assign the next question number.
                cur.execute(
                    """
                    SELECT COALESCE(MAX(question_number), 0) + 1
                    FROM assessment_questions
                    WHERE assessment_id = %s
                    """,
                    (assessment_id,),
                )

                next_number = cur.fetchone()[0]

                cur.execute(
                    """
                    INSERT INTO assessment_questions (
                        assessment_id,
                        question_id,
                        question_number,
                        max_marks
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        assessment_id,
                        question_id,
                        next_number,
                        max_marks,
                    ),
                )

        return True, "Question added to the assessment successfully!"

    finally:
        conn.close()


def remove_assessment_question(
    teacher_id,
    assessment_id,
    question_id,
):
    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT a.is_published

                    FROM assessments a

                    JOIN courses c
                        ON c.course_id = a.course_id

                    WHERE a.assessment_id = %s
                      AND c.teacher_id = %s
                      AND c.is_active = TRUE
                      AND c.archived_at IS NULL

                    FOR UPDATE OF a
                    """,
                    (assessment_id, teacher_id),
                )

                assessment = cur.fetchone()

                if not assessment:
                    return False, "Assessment not found or unavailable."

                if assessment[0]:
                    return (
                        False,
                        "Published assessments cannot be modified.",
                    )

                cur.execute(
                    """
                    DELETE FROM assessment_questions
                    WHERE assessment_id = %s
                      AND question_id = %s
                    """,
                    (assessment_id, question_id),
                )

                if cur.rowcount == 0:
                    return False, "Question was not found in this assessment."

        return True, "Question removed from the assessment."

    finally:
        conn.close()

# -----------------------------------
# SUBMISSIONS
# -----------------------------------

from psycopg2.extras import RealDictCursor

def retry_submission_grading(teacher_id, submission_id):
    """
    Trigger or retry AI grading for a submission belonging
    to one of the teacher's courses.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.student_id::TEXT,
                    s.status
                FROM submissions s
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                WHERE s.submission_id = %s
                  AND c.teacher_id = %s
                  AND s.status IN ('submitted', 'graded');
                """,
                (submission_id, teacher_id),
            )

            submission = cur.fetchone()

        if not submission:
            return {
                "success": False,
                "message": "Submission not found or access denied.",
            }

        student_id = submission[0]

        from backend.grader_service import grade_submission

        return grade_submission(
            student_id,
            submission_id,
        )

    except Exception as e:
        return {
            "success": False,
            "message": f"Unable to grade submission: {e}",
        }

    finally:
        conn.close()

def get_teacher_submission_options(teacher_id):
    """Return course and assessment options for the submissions filters."""
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT course_id AS id, course_name AS name
                FROM courses
                WHERE teacher_id = %s
                ORDER BY course_name;
            """, (teacher_id,))
            courses = cur.fetchall()

            cur.execute("""
                SELECT
                    a.assessment_id AS id,
                    a.assessment_name AS name,
                    a.course_id,
                    c.course_name
                FROM assessments a
                JOIN courses c ON c.course_id = a.course_id
                WHERE c.teacher_id = %s
                  AND EXISTS (
                      SELECT 1
                      FROM submissions s
                      WHERE s.assessment_id = a.assessment_id
                        AND s.status IN ('submitted', 'graded')
                  )
                ORDER BY c.course_name, a.assessment_name;
            """, (teacher_id,))
            assessments = cur.fetchall()

        return {
            "courses": [dict(row) for row in courses],
            "assessments": [dict(row) for row in assessments],
        }

    finally:
        conn.close()


def get_teacher_submissions(
    teacher_id,
    course_id=None,
    assessment_id=None,
    review_status=None,
    search_query=None,
):
    """Get submissions and calculate their teacher-review status."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            query = """
                WITH latest_grades AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        model_score,
                        predicted_label,
                        feedback,
                        model_name,
                        retriever_name,
                        index_version
                    FROM grading_results
                    ORDER BY answer_id, run_number DESC
                ),

                latest_reviews AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        revised_score,
                        revised_feedback,
                        comments,
                        review_number
                    FROM teacher_reviews
                    ORDER BY answer_id, review_number DESC
                ),

                answer_rollup AS (
                    SELECT
                        s.submission_id,
                        COUNT(ans.answer_id) AS answer_count,

                        COUNT(lg.answer_id) AS graded_count,

                        COUNT(lr.answer_id) AS reviewed_count,

                        COALESCE(
                            SUM(
                                COALESCE(lr.revised_score, lg.model_score)
                                * aq.max_marks
                            ) FILTER (WHERE lg.answer_id IS NOT NULL),
                            0
                        ) AS effective_score,

                        COALESCE(
                            SUM(aq.max_marks)
                            FILTER (WHERE lg.answer_id IS NOT NULL),
                            0
                        ) AS graded_max_marks

                    FROM submissions s

                    LEFT JOIN answers ans
                        ON ans.submission_id = s.submission_id

                    LEFT JOIN assessment_questions aq
                        ON aq.assessment_id = ans.assessment_id
                       AND aq.question_id = ans.question_id

                    LEFT JOIN latest_grades lg
                        ON lg.answer_id = ans.answer_id

                    LEFT JOIN latest_reviews lr
                        ON lr.answer_id = ans.answer_id

                    GROUP BY s.submission_id
                ),

                submission_rows AS (
                    SELECT
                        s.submission_id,
                        s.student_id,
                        st.name AS student_name,
                        c.course_id,
                        c.course_name,
                        a.assessment_id,
                        a.assessment_name,
                        s.attempt_number,
                        s.submitted_at,
                        s.status AS submission_status,

                        COALESCE(ar.answer_count, 0) AS answer_count,
                        COALESCE(ar.graded_count, 0) AS graded_count,
                        COALESCE(ar.reviewed_count, 0) AS reviewed_count,

                        COALESCE(ar.effective_score, 0) AS effective_score,
                        COALESCE(ar.graded_max_marks, 0) AS graded_max_marks,

                        CASE
                            WHEN COALESCE(ar.answer_count, 0) = 0
                              OR COALESCE(ar.graded_count, 0) < COALESCE(ar.answer_count, 0)
                                THEN 'Awaiting grading'

                            WHEN COALESCE(ar.reviewed_count, 0) = 0
                                THEN 'Pending'

                            WHEN COALESCE(ar.reviewed_count, 0) < COALESCE(ar.answer_count, 0)
                                THEN 'In progress'

                            ELSE 'Reviewed'
                        END AS review_status

                    FROM submissions s
                    JOIN students st
                        ON st.student_id = s.student_id
                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id
                    JOIN courses c
                        ON c.course_id = a.course_id
                    LEFT JOIN answer_rollup ar
                        ON ar.submission_id = s.submission_id

                    WHERE c.teacher_id = %s
                      AND s.status IN ('submitted', 'graded')
                )

                SELECT
                    *,
                    CASE
                        WHEN graded_max_marks > 0
                        THEN ROUND(
                            effective_score * 100.0 / graded_max_marks,
                            1
                        )
                        ELSE NULL
                    END AS percentage

                FROM submission_rows
                WHERE
                    (%s IS NULL OR course_id = %s)
                    AND (%s IS NULL OR assessment_id = %s)
                    AND (%s IS NULL OR review_status = %s)
                    AND (
                        %s = ''
                        OR student_name ILIKE %s
                    )

                ORDER BY submitted_at DESC NULLS LAST;
            """

            search = (search_query or "").strip()

            cur.execute(
                query,
                (
                    teacher_id,
                    course_id, course_id,
                    assessment_id, assessment_id,
                    review_status, review_status,
                    search, f"%{search}%"
                ),
            )

            return [dict(row) for row in cur.fetchall()]

    finally:
        conn.close()


def get_teacher_submission_details(teacher_id, submission_id):
    """Get a submission and its latest AI results and teacher reviews."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            cur.execute("""
                SELECT
                    s.submission_id,
                    s.attempt_number,
                    s.started_at,
                    s.submitted_at,
                    s.status,

                    st.name AS student_name,
                    st.email AS student_email,

                    a.assessment_name,
                    a.description AS assessment_description,

                    c.course_name

                FROM submissions s
                JOIN students st
                    ON st.student_id = s.student_id
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id

                WHERE s.submission_id = %s
                  AND c.teacher_id = %s
                  AND s.status IN ('submitted', 'graded');
            """, (submission_id, teacher_id))

            submission = cur.fetchone()

            if not submission:
                return None

            cur.execute("""
                WITH latest_grades AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        model_score,
                        predicted_label,
                        feedback,
                        model_name,
                        retriever_name,
                        index_version,
                        graded_at
                    FROM grading_results
                    ORDER BY answer_id, run_number DESC
                ),

                latest_reviews AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        revised_score,
                        revised_feedback,
                        comments,
                        review_number,
                        reviewed_at
                    FROM teacher_reviews
                    ORDER BY answer_id, review_number DESC
                )

                SELECT
                    ans.answer_id,
                    ans.student_answer,
                    ans.submitted_at AS answer_submitted_at,

                    q.question_id,
                    q.question_text,
                    q.reference_answer,
                    q.topic,

                    aq.question_number,
                    aq.max_marks,

                    lg.model_score,
                    lg.predicted_label,
                    lg.feedback AS ai_feedback,
                    lg.model_name,
                    lg.retriever_name,
                    lg.index_version,
                    lg.graded_at,

                    lr.revised_score,
                    lr.revised_feedback,
                    lr.comments AS teacher_comments,
                    lr.review_number,
                    lr.reviewed_at

                FROM answers ans

                JOIN assessment_questions aq
                    ON aq.assessment_id = ans.assessment_id
                   AND aq.question_id = ans.question_id

                JOIN questions q
                    ON q.question_id = ans.question_id

                LEFT JOIN latest_grades lg
                    ON lg.answer_id = ans.answer_id

                LEFT JOIN latest_reviews lr
                    ON lr.answer_id = ans.answer_id

                WHERE ans.submission_id = %s

                ORDER BY aq.question_number;
            """, (submission_id,))

            answers = [dict(row) for row in cur.fetchall()]

            return {
                "submission": dict(submission),
                "answers": answers,
            }

    finally:
        conn.close()


def save_teacher_review(
    teacher_id,
    answer_id,
    revised_score,
    revised_feedback,
    comments,
):
    """
    Save a new review revision for one answer.

    revised_score is normalized between 0 and 1.
    A new review_number is inserted rather than overwriting history.
    """

    if revised_score is not None:
        if not 0 <= float(revised_score) <= 1:
            return False, "The revised score must be between 0 and 1."

    conn = get_connection()

    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                # Lock the answer row to prevent simultaneous review-number
                # generation for the same answer.
                cur.execute("""
                    SELECT
                        ans.answer_id,
                        s.status

                    FROM answers ans
                    JOIN submissions s
                        ON s.submission_id = ans.submission_id
                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id
                    JOIN courses c
                        ON c.course_id = a.course_id

                    WHERE ans.answer_id = %s
                      AND c.teacher_id = %s

                    FOR UPDATE OF ans;
                """, (answer_id, teacher_id))

                answer = cur.fetchone()

                if not answer:
                    return False, "Answer not found or access denied."

                if answer["status"] not in ("submitted", "graded"):
                    return False, "This submission is not ready for review."

                cur.execute("""
                    SELECT 1
                    FROM grading_results
                    WHERE answer_id = %s
                    LIMIT 1;
                """, (answer_id,))

                if not cur.fetchone():
                    return False, "This answer has not been graded yet."

                cur.execute("""
                    SELECT COALESCE(MAX(review_number), 0) + 1 AS next_number
                    FROM teacher_reviews
                    WHERE answer_id = %s;
                """, (answer_id,))

                next_number = cur.fetchone()["next_number"]

                cur.execute("""
                    INSERT INTO teacher_reviews (
                        answer_id,
                        teacher_id,
                        review_number,
                        revised_score,
                        revised_feedback,
                        comments
                    )
                    VALUES (%s, %s, %s, %s, %s, %s);
                """, (
                    answer_id,
                    teacher_id,
                    next_number,
                    revised_score,
                    revised_feedback.strip() if revised_feedback else None,
                    comments.strip() if comments else None,
                ))

        return True, "Review saved successfully!"

    except Exception as e:
        return False, f"Could not save review: {e}"

    finally:
        conn.close()