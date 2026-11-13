from psycopg2.extras import RealDictCursor
from backend.database import get_connection


def get_student_courses(student_id):
    """
    Return all active courses in which the student is actively enrolled.
    """

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    c.course_id AS id,
                    c.course_name AS name,
                    c.description,
                    t.name AS teacher,

                    COUNT(DISTINCT cm.material_id) AS materials,

                    COUNT(DISTINCT a.assessment_id)
                        FILTER (WHERE a.is_published = TRUE)
                        AS assessments

                FROM course_enrollments ce

                JOIN courses c
                    ON c.course_id = ce.course_id

                LEFT JOIN teachers t
                    ON t.teacher_id = c.teacher_id

                LEFT JOIN course_materials cm
                    ON cm.course_id = c.course_id

                LEFT JOIN assessments a
                    ON a.course_id = c.course_id
                    AND a.is_published = TRUE

                WHERE ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE

                GROUP BY
                    c.course_id,
                    c.course_name,
                    c.description,
                    t.name,
                    c.created_at

                ORDER BY c.created_at DESC
                """,
                (student_id,),
            )

            return [dict(row) for row in cur.fetchall()]

    finally:
        conn.close()


def get_student_dashboard_data(student_id):
    """
    Return dashboard statistics and recent assessment attempts.
    """

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            # -----------------------------------
            # DASHBOARD STATISTICS
            # -----------------------------------

            cur.execute(
                """
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM course_enrollments ce
                        JOIN courses c
                            ON c.course_id = ce.course_id
                        WHERE ce.student_id = %s
                          AND ce.status = 'active'
                          AND c.is_active = TRUE
                    ) AS enrolled_courses,

                    (
                        SELECT COUNT(DISTINCT s.assessment_id)
                        FROM submissions s
                        WHERE s.student_id = %s
                          AND s.status IN ('submitted', 'graded')
                    ) AS completed_assessments,

                    (
                        SELECT AVG(
                            100.0 * s.total_score /
                            NULLIF(m.total_marks, 0)
                        )
                        FROM submissions s

                        JOIN (
                            SELECT
                                assessment_id,
                                SUM(max_marks) AS total_marks
                            FROM assessment_questions
                            GROUP BY assessment_id
                        ) m
                            ON m.assessment_id = s.assessment_id

                        WHERE s.student_id = %s
                          AND s.status = 'graded'
                          AND s.total_score IS NOT NULL
                    ) AS average_score
                """,
                (student_id, student_id, student_id),
            )

            stats = dict(cur.fetchone())

            # -----------------------------------
            # RECENT ASSESSMENT ATTEMPTS
            # -----------------------------------

            cur.execute(
                """
                SELECT
                    s.submission_id,
                    s.assessment_id,
                    s.attempt_number,
                    s.submitted_at,
                    s.status,
                    s.total_score,

                    a.assessment_name,
                    c.course_name,

                    COALESCE(m.total_marks, 0) AS total_marks,

                    COUNT(DISTINCT ans.answer_id) AS answer_count,

                    COUNT(DISTINCT ans.answer_id)
                        FILTER (
                            WHERE EXISTS (
                                SELECT 1
                                FROM teacher_reviews tr
                                WHERE tr.answer_id = ans.answer_id
                            )
                        ) AS reviewed_count

                FROM submissions s

                JOIN assessments a
                    ON a.assessment_id = s.assessment_id

                JOIN courses c
                    ON c.course_id = a.course_id

                LEFT JOIN (
                    SELECT
                        assessment_id,
                        SUM(max_marks) AS total_marks
                    FROM assessment_questions
                    GROUP BY assessment_id
                ) m
                    ON m.assessment_id = a.assessment_id

                LEFT JOIN answers ans
                    ON ans.submission_id = s.submission_id

                WHERE s.student_id = %s
                  AND s.status IN ('submitted', 'graded')

                GROUP BY
                    s.submission_id,
                    s.assessment_id,
                    s.attempt_number,
                    s.submitted_at,
                    s.status,
                    s.total_score,
                    a.assessment_name,
                    c.course_name,
                    m.total_marks

                ORDER BY s.submitted_at DESC NULLS LAST
                LIMIT 5
                """,
                (student_id,),
            )

            recent_attempts = [
                dict(row) for row in cur.fetchall()
            ]

            # -----------------------------------
            # FORMAT ATTEMPT STATUS AND SCORE
            # -----------------------------------

            for attempt in recent_attempts:

                if (
                    attempt["answer_count"] > 0
                    and attempt["reviewed_count"]
                    == attempt["answer_count"]
                ):
                    attempt["display_status"] = "Reviewed"

                elif attempt["status"] == "graded":
                    attempt["display_status"] = "Graded"

                else:
                    attempt["display_status"] = "Submitted"

                total_marks = float(attempt["total_marks"] or 0)
                total_score = attempt["total_score"]

                if total_score is not None and total_marks > 0:
                    attempt["percentage"] = (
                        float(total_score) / total_marks
                    ) * 100
                else:
                    attempt["percentage"] = None

            return {
                "stats": stats,
                "recent_attempts": recent_attempts,
            }

    finally:
        conn.close()


from backend.database import get_connection


# =========================================================
# STUDENT COURSES
# =========================================================


def get_student_course_details(student_id, course_id):
    """Return course details only if the student is actively enrolled."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.course_id,
                    c.course_name,
                    c.description,
                    c.created_at,
                    t.name AS teacher_name
                FROM courses c
                JOIN course_enrollments ce
                    ON ce.course_id = c.course_id
                LEFT JOIN teachers t
                    ON t.teacher_id = c.teacher_id
                WHERE c.course_id = %s
                  AND ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE
                """,
                (course_id, student_id),
            )

            row = cur.fetchone()

            if not row:
                return None

            return {
                "id": str(row[0]),
                "name": row[1],
                "description": row[2],
                "created_at": row[3],
                "teacher_name": row[4],
            }

    finally:
        conn.close()


def get_student_course_materials(student_id, course_id):
    """Return materials for a course the student is enrolled in."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    cm.material_id,
                    cm.title,
                    cm.material_type,
                    cm.resource_url,
                    cm.uploaded_at
                FROM course_materials cm
                JOIN course_enrollments ce
                    ON ce.course_id = cm.course_id
                JOIN courses c
                    ON c.course_id = cm.course_id
                WHERE cm.course_id = %s
                  AND ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE
                ORDER BY cm.uploaded_at DESC
                """,
                (course_id, student_id),
            )

            return [
                {
                    "id": str(row[0]),
                    "title": row[1],
                    "type": row[2],
                    "url": row[3],
                    "uploaded_at": row[4],
                }
                for row in cur.fetchall()
            ]

    finally:
        conn.close()


# =========================================================
# STUDENT ASSESSMENTS
# =========================================================

def get_student_assessments(student_id, course_id=None):
    """Return published assessments for the student's active courses."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    a.assessment_id,
                    a.assessment_name,
                    a.description,
                    a.course_id,
                    c.course_name,
                    a.start_time,
                    a.end_time,
                    a.duration_minutes,
                    a.max_attempts,
                    COUNT(aq.question_id) AS question_count
                FROM assessments a
                JOIN courses c
                    ON c.course_id = a.course_id
                JOIN course_enrollments ce
                    ON ce.course_id = c.course_id
                LEFT JOIN assessment_questions aq
                    ON aq.assessment_id = a.assessment_id
                WHERE ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE
                  AND a.is_published = TRUE
                  AND (%s::uuid IS NULL OR a.course_id = %s::uuid)
                GROUP BY
                    a.assessment_id,
                    c.course_name
                ORDER BY a.start_time ASC
                """,
                (student_id, course_id, course_id),
            )

            rows = cur.fetchall()

            return [
                {
                    "id": str(row[0]),
                    "name": row[1],
                    "description": row[2],
                    "course_id": str(row[3]),
                    "course_name": row[4],
                    "start_time": row[5],
                    "end_time": row[6],
                    "duration": row[7],
                    "max_attempts": row[8],
                    "question_count": row[9],
                }
                for row in rows
            ]

    finally:
        conn.close()


def get_student_assessment_details(student_id, assessment_id):
    """Return an assessment only if it belongs to an active enrolled course."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    a.assessment_id,
                    a.assessment_name,
                    a.description,
                    a.course_id,
                    c.course_name,
                    a.start_time,
                    a.end_time,
                    a.duration_minutes,
                    a.max_attempts,
                    a.created_at,
                    COUNT(aq.question_id) AS question_count
                FROM assessments a
                JOIN courses c
                    ON c.course_id = a.course_id
                JOIN course_enrollments ce
                    ON ce.course_id = c.course_id
                LEFT JOIN assessment_questions aq
                    ON aq.assessment_id = a.assessment_id
                WHERE a.assessment_id = %s
                  AND ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE
                  AND a.is_published = TRUE
                GROUP BY
                    a.assessment_id,
                    c.course_name
                """,
                (assessment_id, student_id),
            )

            row = cur.fetchone()

            if not row:
                return None

            return {
                "id": str(row[0]),
                "name": row[1],
                "description": row[2],
                "course_id": str(row[3]),
                "course_name": row[4],
                "start_time": row[5],
                "end_time": row[6],
                "duration": row[7],
                "max_attempts": row[8],
                "created_at": row[9],
                "question_count": row[10],
            }

    finally:
        conn.close()


def get_student_assessment_questions(student_id, assessment_id):
    """
    Return questions assigned to an accessible published assessment.

    Reference answers are deliberately NOT returned to students.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    q.question_id,
                    q.question_text,
                    q.topic,
                    aq.question_number,
                    aq.max_marks
                FROM assessment_questions aq
                JOIN questions q
                    ON q.question_id = aq.question_id
                JOIN assessments a
                    ON a.assessment_id = aq.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                JOIN course_enrollments ce
                    ON ce.course_id = c.course_id
                WHERE aq.assessment_id = %s
                  AND ce.student_id = %s
                  AND ce.status = 'active'
                  AND c.is_active = TRUE
                  AND a.is_published = TRUE
                ORDER BY aq.question_number
                """,
                (assessment_id, student_id),
            )

            return [
                {
                    "id": str(row[0]),
                    "question_text": row[1],
                    "topic": row[2],
                    "number": row[3],
                    "max_marks": float(row[4]),
                }
                for row in cur.fetchall()
            ]

    finally:
        conn.close()


# =========================================================
# ATTEMPTS
# =========================================================

def get_student_attempts(student_id, assessment_id=None):
    """Return the student's attempts, optionally for one assessment."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.submission_id,
                    s.assessment_id,
                    a.assessment_name,
                    a.course_id,
                    c.course_name,
                    s.attempt_number,
                    s.started_at,
                    s.submitted_at,
                    s.status,
                    s.total_score,
                    COUNT(ans.answer_id) AS answer_count,
                    COUNT(DISTINCT gr.answer_id) AS graded_count,
                    COUNT(DISTINCT tr.answer_id) AS reviewed_count
                FROM submissions s
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                LEFT JOIN answers ans
                    ON ans.submission_id = s.submission_id
                LEFT JOIN LATERAL (
                    SELECT DISTINCT answer_id
                    FROM grading_results
                    WHERE answer_id = ans.answer_id
                ) gr ON TRUE
                LEFT JOIN LATERAL (
                    SELECT DISTINCT answer_id
                    FROM teacher_reviews
                    WHERE answer_id = ans.answer_id
                ) tr ON TRUE
                WHERE s.student_id = %s
                  AND (%s::uuid IS NULL OR s.assessment_id = %s::uuid)
                GROUP BY
                    s.submission_id,
                    a.assessment_name,
                    a.course_id,
                    c.course_name
                ORDER BY s.started_at DESC
                """,
                (student_id, assessment_id, assessment_id),
            )

            rows = cur.fetchall()

            return [
                {
                    "id": str(row[0]),
                    "assessment_id": str(row[1]),
                    "assessment_name": row[2],
                    "course_id": str(row[3]),
                    "course_name": row[4],
                    "attempt_number": row[5],
                    "started_at": row[6],
                    "submitted_at": row[7],
                    "status": row[8],
                    "total_score": (
                        float(row[9]) if row[9] is not None else None
                    ),
                    "answer_count": row[10],
                    "graded_count": row[11],
                    "reviewed_count": row[12],
                }
                for row in rows
            ]

    finally:
        conn.close()

def get_student_attempt_details(student_id, submission_id):
    """
    Get an attempt's details, including its calculated deadline.
    """
    from datetime import timedelta

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.submission_id,
                    s.assessment_id,
                    s.status,
                    s.started_at,
                    s.submitted_at,
                    a.assessment_name,
                    a.duration_minutes,
                    a.end_time,
                    a.course_id,
                    c.course_name
                FROM submissions s
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                WHERE s.submission_id = %s
                  AND s.student_id = %s
                """,
                (submission_id, student_id),
            )

            row = cur.fetchone()

        if not row:
            return None

        (
            submission_id,
            assessment_id,
            status,
            started_at,
            submitted_at,
            assessment_name,
            duration_minutes,
            end_time,
            course_id,
            course_name,
        ) = row

        # The scheduled end time is the initial deadline.
        deadline = end_time

        # The duration-based deadline may be earlier.
        if duration_minutes is not None and duration_minutes > 0:
            duration_deadline = started_at + timedelta(
                minutes=duration_minutes
            )

            if deadline is None or duration_deadline < deadline:
                deadline = duration_deadline

        return {
            "id": str(submission_id),
            "submission_id": str(submission_id),
            "assessment_id": str(assessment_id),
            "status": status,
            "started_at": started_at,
            "submitted_at": submitted_at,
            "assessment_name": assessment_name,
            "duration_minutes": duration_minutes,
            "end_time": end_time,
            "deadline": deadline,
            "course_id": str(course_id),
            "course_name": course_name,
        }

    finally:
        conn.close()

def get_assessment_attempt_summary(student_id, assessment_id):
    """Return attempt count, remaining attempts, and latest attempt."""

    attempts = get_student_attempts(student_id, assessment_id)
    assessment = get_student_assessment_details(
        student_id,
        assessment_id,
    )

    if not assessment:
        return None

    used = len(attempts)

    return {
        "attempts": attempts,
        "used": used,
        "remaining": max(0, assessment["max_attempts"] - used),
        "latest": attempts[0] if attempts else None,
    }



def start_assessment_attempt(student_id, assessment_id):
    """
    Create a new in-progress submission.

    Availability and attempt limits are checked again inside the
    transaction to prevent invalid or duplicate attempts.
    """

    from datetime import datetime, timezone

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Fetch and lock the assessment row.
                # Question count is calculated separately to avoid GROUP BY.
                cur.execute(
                    """
                    SELECT
                        a.course_id,
                        a.start_time,
                        a.end_time,
                        a.max_attempts,
                        a.is_published,

                        (
                            SELECT COUNT(*)
                            FROM assessment_questions aq
                            WHERE aq.assessment_id = a.assessment_id
                        ) AS question_count

                    FROM assessments a

                    JOIN courses c
                        ON c.course_id = a.course_id

                    WHERE a.assessment_id = %s
                      AND c.is_active = TRUE

                      AND EXISTS (
                          SELECT 1
                          FROM course_enrollments ce
                          WHERE ce.course_id = c.course_id
                            AND ce.student_id = %s
                            AND ce.status = 'active'
                      )

                    FOR UPDATE OF a
                    """,
                    (assessment_id, student_id),
                )

                row = cur.fetchone()

                if not row:
                    return False, "This assessment is unavailable.", None

                course_id, start, end, max_attempts, published, question_count = row

                if not published:
                    return False, "This assessment has not been published.", None

                now = datetime.now(timezone.utc)

                if start is None or end is None:
                    return False, "This assessment has no valid schedule.", None

                if now < start:
                    return False, "This assessment is not available yet.", None

                if now >= end:
                    return False, "The assessment submission window has ended.", None

                if question_count == 0:
                    return False, "This assessment has no questions.", None

                # Check the student's existing attempts.
                cur.execute(
                    """
                    SELECT
                        COUNT(*),
                        COALESCE(MAX(attempt_number), 0)
                    FROM submissions
                    WHERE assessment_id = %s
                      AND student_id = %s
                    """,
                    (assessment_id, student_id),
                )

                used, last_attempt = cur.fetchone()

                if used >= max_attempts:
                    return False, "You have used all available attempts.", None

                # Create the new attempt.
                cur.execute(
                    """
                    INSERT INTO submissions (
                        assessment_id,
                        student_id,
                        attempt_number,
                        status
                    )
                    VALUES (%s, %s, %s, 'in_progress')
                    RETURNING submission_id, started_at
                    """,
                    (assessment_id, student_id, last_attempt + 1),
                )

                submission_id, started_at = cur.fetchone()

        return True, "Assessment started.", {
            "id": str(submission_id),
            "started_at": started_at,
        }

    finally:
        conn.close()



def save_assessment_submission(
    student_id,
    submission_id,
    answers,
    auto_submit=False,
):
    """
    Save all answers and mark the attempt as submitted.

    answers must be a list of:
        {"question_id": "...", "student_answer": "..."}

    auto_submit=True is accepted only after the server-side deadline.
    """
    from datetime import datetime, timedelta, timezone

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.assessment_id,
                        s.status,
                        s.started_at,
                        a.end_time,
                        a.duration_minutes
                    FROM submissions s
                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id
                    WHERE s.submission_id = %s
                      AND s.student_id = %s
                    FOR UPDATE OF s
                    """,
                    (submission_id, student_id),
                )

                submission = cur.fetchone()

                if not submission:
                    return False, "Submission not found."

                (
                    assessment_id,
                    status,
                    started_at,
                    end_time,
                    duration_minutes,
                ) = submission

                if status != "in_progress":
                    return False, "This attempt has already been submitted."

                # Calculate the authoritative deadline.
                deadlines = []

                if duration_minutes is not None and duration_minutes > 0:
                    deadlines.append(
                        started_at + timedelta(minutes=duration_minutes)
                    )

                if end_time is not None:
                    deadlines.append(end_time)

                deadline = min(deadlines) if deadlines else None
                now = datetime.now(timezone.utc)

                if deadline is not None:
                    if auto_submit and now < deadline:
                        return False, "The assessment deadline has not been reached."

                    if not auto_submit and now >= deadline:
                        return False, "The assessment time has expired. Your attempt must be submitted as a timeout."

                elif auto_submit:
                    return False, "No assessment deadline is available."

                # Verify that every question belonging to the assessment
                # has exactly one answer entry.
                cur.execute(
                    """
                    SELECT question_id
                    FROM assessment_questions
                    WHERE assessment_id = %s
                    """,
                    (assessment_id,),
                )

                valid_question_ids = {
                    str(row[0]) for row in cur.fetchall()
                }

                submitted_ids = [
                    str(answer["question_id"])
                    for answer in answers
                ]

                if (
                    len(submitted_ids) != len(valid_question_ids)
                    or set(submitted_ids) != valid_question_ids
                ):
                    return False, "Invalid or incomplete assessment answers."

                # Save every answer, including blank answers on timeout.
                for answer in answers:
                    student_answer = answer.get("student_answer") or ""

                    cur.execute(
                        """
                        INSERT INTO answers (
                            submission_id,
                            assessment_id,
                            question_id,
                            student_answer
                        )
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            submission_id,
                            assessment_id,
                            answer["question_id"],
                            student_answer.strip(),
                        ),
                    )

                cur.execute(
                    """
                    UPDATE submissions
                    SET status = 'submitted',
                        submitted_at = CURRENT_TIMESTAMP
                    WHERE submission_id = %s
                    """,
                    (submission_id,),
                )

        message = (
            "Time expired. Your answers have been submitted automatically."
            if auto_submit
            else "Your assessment has been submitted successfully."
        )

        return True, message

    finally:
        conn.close()

# =========================================================
# RESULTS
# =========================================================

def get_student_submission_results(student_id, submission_id):
    """Return an attempt's questions, answers, grades, and teacher reviews."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.submission_id,
                    s.assessment_id,
                    a.assessment_name,
                    a.course_id,
                    c.course_name,
                    s.attempt_number,
                    s.started_at,
                    s.submitted_at,
                    s.status,
                    s.total_score,
                    aq.question_number,
                    aq.max_marks,
                    q.question_text,
                    ans.answer_id,
                    ans.student_answer,
                    gr.model_score,
                    gr.predicted_label,
                    gr.feedback,
                    gr.model_name,
                    gr.retriever_name,
                    gr.index_version,
                    tr.revised_score,
                    tr.revised_feedback,
                    tr.comments,
                    tr.reviewed_at
                FROM submissions s
                JOIN assessments a
                    ON a.assessment_id = s.assessment_id
                JOIN courses c
                    ON c.course_id = a.course_id
                JOIN answers ans
                    ON ans.submission_id = s.submission_id
                JOIN assessment_questions aq
                    ON aq.assessment_id = ans.assessment_id
                   AND aq.question_id = ans.question_id
                JOIN questions q
                    ON q.question_id = ans.question_id
                LEFT JOIN LATERAL (
                    SELECT *
                    FROM grading_results
                    WHERE answer_id = ans.answer_id
                    ORDER BY run_number DESC
                    LIMIT 1
                ) gr ON TRUE
                LEFT JOIN LATERAL (
                    SELECT *
                    FROM teacher_reviews
                    WHERE answer_id = ans.answer_id
                    ORDER BY review_number DESC
                    LIMIT 1
                ) tr ON TRUE
                WHERE s.submission_id = %s
                  AND s.student_id = %s
                ORDER BY aq.question_number
                """,
                (submission_id, student_id),
            )

            rows = cur.fetchall()

            if not rows:
                return None

            first = rows[0]

            results = []

            for row in rows:
                results.append({
                    "question_number": row[10],
                    "max_marks": float(row[11]),
                    "question_text": row[12],
                    "answer_id": str(row[13]),
                    "student_answer": row[14],
                    "model_score": (
                        float(row[15]) if row[15] is not None else None
                    ),
                    "predicted_label": row[16],
                    "ai_feedback": row[17],
                    "model_name": row[18],
                    "retriever_name": row[19],
                    "index_version": row[20],
                    "teacher_score": (
                        float(row[21]) if row[21] is not None else None
                    ),
                    "teacher_feedback": row[22],
                    "teacher_comments": row[23],
                    "reviewed_at": row[24],
                })

            return {
                "id": str(first[0]),
                "assessment_id": str(first[1]),
                "assessment_name": first[2],
                "course_id": str(first[3]),
                "course_name": first[4],
                "attempt_number": first[5],
                "started_at": first[6],
                "submitted_at": first[7],
                "status": first[8],
                "total_score": (
                    float(first[9]) if first[9] is not None else None
                ),
                "results": results,
            }

    finally:
        conn.close()

# =========================================================
# PERFORMANCE
# =========================================================

def get_student_performance_data(student_id):
    """
    Return submitted attempts and performance statistics.

    Effective answer score:
    - Latest teacher-revised score, if available.
    - Otherwise, latest AI model score.

    Only fully AI-graded attempts contribute to score statistics.
    """

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                WITH latest_grades AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        model_score
                    FROM grading_results
                    ORDER BY answer_id, run_number DESC
                ),

                latest_reviews AS (
                    SELECT DISTINCT ON (answer_id)
                        answer_id,
                        revised_score,
                        review_id
                    FROM teacher_reviews
                    ORDER BY answer_id, review_number DESC
                ),

                attempt_scores AS (
                    SELECT
                        s.submission_id,
                        s.assessment_id,
                        s.attempt_number,
                        s.started_at,
                        s.submitted_at,
                        s.status,

                        a.assessment_name,
                        c.course_name,

                        COUNT(ans.answer_id) AS answer_count,

                        COUNT(lg.model_score) AS graded_count,

                        COUNT(lr.review_id) AS reviewed_count,

                        COALESCE(
                            SUM(
                                COALESCE(
                                    lr.revised_score,
                                    lg.model_score
                                ) * aq.max_marks
                            ),
                            0
                        ) AS effective_score,

                        COALESCE(
                            SUM(aq.max_marks),
                            0
                        ) AS total_marks

                    FROM submissions s

                    JOIN assessments a
                        ON a.assessment_id = s.assessment_id

                    JOIN courses c
                        ON c.course_id = a.course_id

                    JOIN answers ans
                        ON ans.submission_id = s.submission_id

                    JOIN assessment_questions aq
                        ON aq.assessment_id = ans.assessment_id
                       AND aq.question_id = ans.question_id

                    LEFT JOIN latest_grades lg
                        ON lg.answer_id = ans.answer_id

                    LEFT JOIN latest_reviews lr
                        ON lr.answer_id = ans.answer_id

                    WHERE s.student_id = %s
                      AND s.status IN ('submitted', 'graded')

                    GROUP BY
                        s.submission_id,
                        s.assessment_id,
                        s.attempt_number,
                        s.started_at,
                        s.submitted_at,
                        s.status,
                        a.assessment_name,
                        c.course_name
                )

                SELECT *
                FROM attempt_scores
                ORDER BY submitted_at DESC NULLS LAST
                """,
                (student_id,),
            )

            attempts = []

            for row in cur.fetchall():
                attempt = dict(row)

                answer_count = attempt["answer_count"]
                graded_count = attempt["graded_count"]
                reviewed_count = attempt["reviewed_count"]

                total_marks = float(attempt["total_marks"] or 0)

                # A score is available only when every answer is graded.
                if (
                    answer_count > 0
                    and graded_count == answer_count
                    and total_marks > 0
                ):
                    attempt["percentage"] = (
                        float(attempt["effective_score"])
                        / total_marks
                    ) * 100
                else:
                    attempt["percentage"] = None

                if graded_count < answer_count:
                    attempt["display_status"] = "Awaiting grading"

                elif reviewed_count == answer_count and answer_count > 0:
                    attempt["display_status"] = "Teacher reviewed"

                elif reviewed_count > 0:
                    attempt["display_status"] = "Partially reviewed"

                else:
                    attempt["display_status"] = "AI graded"

                attempt["id"] = str(attempt["submission_id"])
                attempt["assessment_id"] = str(attempt["assessment_id"])

                attempts.append(attempt)

            graded_attempts = [
                attempt
                for attempt in attempts
                if attempt["percentage"] is not None
            ]

            percentages = [
                attempt["percentage"]
                for attempt in graded_attempts
            ]

            return {
                "total_attempts": len(attempts),
                "graded_attempts": len(graded_attempts),
                "average_score": (
                    sum(percentages) / len(percentages)
                    if percentages else None
                ),
                "best_score": (
                    max(percentages)
                    if percentages else None
                ),
                "attempts": attempts,
            }

    finally:
        conn.close()

