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
