
import os
import requests

from backend.database import get_connection


# =========================================================
# CONFIGURATION
# =========================================================

GRADER_URL = os.getenv(
    "ASAG_GRADER_URL",
    "http://127.0.0.1:8000/grade",
)

MODEL_NAME = "qwen2.5:7b-instruct"
RETRIEVER_NAME = "Jina-ColBERT v2"

DEFAULT_K = 5
REQUEST_TIMEOUT = 600


# =========================================================
# GRADING HELPERS
# =========================================================

def get_submission_grading_data(student_id, submission_id):
    """
    Fetch the submission, its answers, and the assessment's
    frozen retrieval-index selection.

    Inactive indexes are deliberately included: an index selected
    for a published assessment must remain usable for that assessment.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            # Verify submission ownership and status.
            cur.execute(
                """
                SELECT
                    s.assessment_id,
                    s.status
                FROM submissions s
                WHERE s.submission_id = %s
                  AND s.student_id = %s
                """,
                (submission_id, student_id),
            )

            submission = cur.fetchone()

            if not submission:
                return None, "Submission not found."

            assessment_id, status = submission

            if status not in ("submitted", "graded"):
                return None, (
                    "Only submitted assessments can be graded."
                )

            # Retrieve the exact index selection saved for this assessment.
            cur.execute(
                """
                SELECT
                    ri.index_id::TEXT,
                    ri.index_name,
                    ri.dataset_name,
                    ri.index_version,
                    ri.embedding_path
                FROM assessment_retrieval_indexes ari
                JOIN retrieval_indexes ri
                    ON ri.index_id = ari.index_id
                WHERE ari.assessment_id = %s
                ORDER BY ri.dataset_name, ri.index_name
                """,
                (assessment_id,),
            )

            indexes = [
                {
                    "id": row[0],
                    "name": row[1],
                    "dataset_name": row[2],
                    "version": row[3],
                    "embedding_path": row[4],
                }
                for row in cur.fetchall()
            ]

            if not indexes:
                return None, (
                    "No retrieval indexes are configured "
                    "for this assessment."
                )

            # Fetch questions, reference answers and student answers.
            cur.execute(
                """
                SELECT
                    ans.answer_id::TEXT,
                    aq.question_number,
                    q.question_text,
                    q.reference_answer,
                    ans.student_answer,
                    aq.max_marks
                FROM answers ans
                JOIN assessment_questions aq
                    ON aq.assessment_id = ans.assessment_id
                   AND aq.question_id = ans.question_id
                JOIN questions q
                    ON q.question_id = ans.question_id
                WHERE ans.submission_id = %s
                ORDER BY aq.question_number
                """,
                (submission_id,),
            )

            answers = [
                {
                    "answer_id": row[0],
                    "question_number": row[1],
                    "question": row[2],
                    "reference_answer": row[3],
                    "student_answer": row[4] or "",
                    "max_marks": float(row[5]),
                }
                for row in cur.fetchall()
            ]

            if not answers:
                return None, "No answers were found for this submission."

            return {
                "assessment_id": str(assessment_id),
                "status": status,
                "indexes": indexes,
                "answers": answers,
            }, None

    finally:
        conn.close()


def has_grading_result(answer_id):
    """Check whether an answer already has a saved grading result."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM grading_results
                    WHERE answer_id = %s
                )
                """,
                (answer_id,),
            )

            return cur.fetchone()[0]

    finally:
        conn.close()


def save_grading_result(answer_id, result, index_version):
    """
    Save one successful grading result.

    Existing results are not overwritten. This makes a retry safe:
    answers graded in an earlier run are skipped.
    """

    label = result.get("label")
    score = result.get("score")
    feedback = result.get("feedback")

    if label not in (
        "correct",
        "partially correct",
        "incorrect",
    ):
        raise ValueError("Grader returned an invalid label.")

    try:
        score = float(score)
    except (TypeError, ValueError):
        raise ValueError("Grader returned an invalid score.")

    if not 0.0 <= score <= 1.0:
        raise ValueError("Grader score must be between 0 and 1.")

    if not isinstance(feedback, str):
        raise ValueError("Grader returned invalid feedback.")

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Lock the answer row so concurrent grading requests for
                # the same answer cannot insert duplicate results.
                cur.execute(
                    """
                    SELECT answer_id
                    FROM answers
                    WHERE answer_id = %s
                    FOR UPDATE
                    """,
                    (answer_id,),
                )

                if not cur.fetchone():
                    raise ValueError("Answer not found.")

                cur.execute(
                    """
                    SELECT grading_id
                    FROM grading_results
                    WHERE answer_id = %s
                    ORDER BY run_number DESC
                    LIMIT 1
                    """,
                    (answer_id,),
                )

                if cur.fetchone():
                    return False

                cur.execute(
                    """
                    SELECT COALESCE(MAX(run_number), 0) + 1
                    FROM grading_results
                    WHERE answer_id = %s
                    """,
                    (answer_id,),
                )

                run_number = cur.fetchone()[0]

                cur.execute(
                    """
                    INSERT INTO grading_results (
                        answer_id,
                        run_number,
                        model_score,
                        predicted_label,
                        feedback,
                        model_name,
                        retriever_name,
                        index_version
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        answer_id,
                        run_number,
                        score,
                        label,
                        feedback,
                        MODEL_NAME,
                        RETRIEVER_NAME,
                        index_version,
                    ),
                )

        return True

    finally:
        conn.close()


def finalize_submission_if_complete(submission_id):
    """
    Mark a submission as graded only if every answer has a grading result.
    Calculate total_score using the latest model score for each answer.
    """

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        COUNT(*) AS answer_count,
                        COUNT(gr.grading_id) AS graded_count,
                        COALESCE(
                            SUM(gr.model_score * aq.max_marks),
                            0
                        ) AS total_score
                    FROM answers ans

                    JOIN assessment_questions aq
                        ON aq.assessment_id = ans.assessment_id
                       AND aq.question_id = ans.question_id

                    LEFT JOIN LATERAL (
                        SELECT
                            grading_id,
                            model_score
                        FROM grading_results
                        WHERE answer_id = ans.answer_id
                        ORDER BY run_number DESC
                        LIMIT 1
                    ) gr ON TRUE

                    WHERE ans.submission_id = %s
                    """,
                    (submission_id,),
                )

                answer_count, graded_count, total_score = cur.fetchone()

                if answer_count == 0 or answer_count != graded_count:
                    return False, {
                        "answer_count": answer_count,
                        "graded_count": graded_count,
                        "total_score": None,
                    }

                cur.execute(
                    """
                    UPDATE submissions
                    SET status = 'graded',
                        total_score = %s
                    WHERE submission_id = %s
                      AND status IN ('submitted', 'graded')
                    """,
                    (total_score, submission_id),
                )

        return True, {
            "answer_count": answer_count,
            "graded_count": graded_count,
            "total_score": float(total_score),
        }

    finally:
        conn.close()


# =========================================================
# MAIN GRADING ORCHESTRATION
# =========================================================

def grade_submission(
    student_id,
    submission_id,
    k=DEFAULT_K,
):
    """
    Grade all answers in a submitted assessment.

    Successfully graded answers are saved immediately.
    If grading fails partway through, the submission remains
    submitted and can be retried without regrading completed answers.
    """

    try:
        grading_data, error = get_submission_grading_data(
            student_id,
            submission_id,
        )

        if error:
            return {
                "success": False,
                "message": error,
                "graded_count": 0,
                "total_count": 0,
            }

        indexes = grading_data["indexes"]
        answers = grading_data["answers"]

        # Record the selected index names and versions used for grading.
        index_version = ", ".join(
            f"{item['name']}:{item['version']}"
            for item in indexes
        )

        graded_count = 0
        skipped_count = 0

        for answer in answers:

            answer_id = answer["answer_id"]

            # Skip answers already graded in a previous run.
            if has_grading_result(answer_id):
                skipped_count += 1
                continue

            # Send the answer and the exact selected index metadata
            # to the Flask grading server.
            payload = {
                "question": answer["question"],
                "reference_answer": answer["reference_answer"],
                "student_answer": answer["student_answer"],
                "indexes": indexes,
                "k": k,
            }

            try:
                response = requests.post(
                    GRADER_URL,
                    json=payload,
                    timeout=REQUEST_TIMEOUT,
                )

                response.raise_for_status()
                result = response.json()

                if not isinstance(result, dict):
                    raise ValueError(
                        "Grader returned an invalid response."
                    )

                if "error" in result:
                    raise RuntimeError(result["error"])

                saved = save_grading_result(
                    answer_id,
                    result,
                    index_version,
                )

                if saved:
                    graded_count += 1
                else:
                    skipped_count += 1

            except Exception as e:
                finalized, summary = finalize_submission_if_complete(
                    submission_id
                )

                return {
                    "success": False,
                    "message": (
                        f"Grading failed at question "
                        f"{answer['question_number']}: {e}"
                    ),
                    "graded_count": (
                        summary["graded_count"]
                    ),
                    "total_count": len(answers),
                    "skipped_count": skipped_count,
                    "submission_graded": finalized,
                }

        finalized, summary = finalize_submission_if_complete(
            submission_id
        )

        if finalized:
            message = "All answers have been graded successfully."
        else:
            message = (
                "Grading is incomplete. You can retry the "
                "remaining answers."
            )

        return {
            "success": finalized,
            "message": message,
            "graded_count": summary["graded_count"],
            "total_count": summary["answer_count"],
            "skipped_count": skipped_count,
            "total_score": summary["total_score"],
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"Unable to grade submission: {e}",
            "graded_count": 0,
            "total_count": 0,
        }
