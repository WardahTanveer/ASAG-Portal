
import pandas as pd
from pathlib import Path
from collections import OrderedDict


# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

# Place the files below into the same directory as this script.
CSV_FILES = {
    "saf_train.csv": "SAF Train",
    "saf_uq.csv": "SAF UQ",
    "engsaf_train.csv": "EngSAF Train",
    "engsaf_uq.csv": "EngSAF UQ",
}

ADMIN_EMAIL = "admin@asag.local"

OUTPUT_FILE = BASE_DIR / "populate_question_bank.sql"


# =========================================================
# HELPERS
# =========================================================

def clean_text(value):
    """Convert a CSV value into clean text."""

    if pd.isna(value):
        return ""

    return str(value).strip()


def normalize_for_comparison(value):
    """
    Normalize text for duplicate detection.

    Ignores capitalization and differences in whitespace,
    but does not change the stored question/reference text.
    """

    return " ".join(value.split()).casefold()


def sql_escape(value):
    """Escape text for PostgreSQL string literals."""

    return "'" + value.replace("'", "''") + "'"


# =========================================================
# EXTRACT QUESTION-REFERENCE PAIRS
# =========================================================

def extract_question_pairs():

    unique_pairs = OrderedDict()

    for filename, source_name in CSV_FILES.items():

        file_path = BASE_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"CSV file not found: {file_path}"
            )

        print(f"Reading {filename}...")

        df = pd.read_csv(
            file_path,
            encoding="utf-8-sig",
        )

        required_columns = {"question", "reference"}

        if not required_columns.issubset(df.columns):
            raise ValueError(
                f"{filename} must contain columns: "
                f"{required_columns}"
            )

        for _, row in df.iterrows():

            question = clean_text(row["question"])
            reference = clean_text(row["reference"])

            # Skip incomplete pairs.
            if not question or not reference:
                continue

            # Deduplicate using both question and reference.
            key = (
                normalize_for_comparison(question),
                normalize_for_comparison(reference),
            )

            if key not in unique_pairs:

                unique_pairs[key] = {
                    "question": question,
                    "reference": reference,
                    "sources": [],
                }

            if source_name not in unique_pairs[key]["sources"]:
                unique_pairs[key]["sources"].append(source_name)

    return list(unique_pairs.values())


# =========================================================
# GENERATE POSTGRESQL INSERT QUERY
# =========================================================

def generate_sql(question_pairs):

    values = []

    for pair in question_pairs:

        question = sql_escape(pair["question"])
        reference = sql_escape(pair["reference"])

        topic = sql_escape(
            ", ".join(pair["sources"])
        )

        values.append(
            f"    ({question}, {reference}, {topic})"
        )

    values_sql = ",\n".join(values)
    admin_email = sql_escape(ADMIN_EMAIL)

    sql = f"""-- =====================================================
-- ASAG Portal: Populate Question Bank
-- Generated automatically from SAF and EngSAF datasets
-- All imported questions are attributed to Admin.
-- =====================================================

BEGIN;

-- Ensure the Admin teacher account exists.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM teachers
        WHERE email = {admin_email}
    ) THEN
        RAISE EXCEPTION
            'Admin account (%) not found. Run seed.sql first.',
            {admin_email};
    END IF;
END
$$;

-- Import unique question-reference pairs.
WITH admin_teacher AS (
    SELECT teacher_id
    FROM teachers
    WHERE email = {admin_email}
),
imported_questions (question_text, reference_answer, topic) AS (
    VALUES
{values_sql}
)

INSERT INTO questions (
    teacher_id,
    question_text,
    reference_answer,
    topic
)
SELECT
    admin.teacher_id,
    imported.question_text,
    imported.reference_answer,
    imported.topic
FROM imported_questions AS imported
CROSS JOIN admin_teacher AS admin
WHERE NOT EXISTS (
    SELECT 1
    FROM questions AS existing
    WHERE existing.teacher_id = admin.teacher_id
      AND existing.question_text = imported.question_text
      AND existing.reference_answer = imported.reference_answer
);

COMMIT;

-- End of question bank import.
"""

    return sql


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 55)
    print("ASAG PORTAL - QUESTION BANK EXTRACTOR")
    print("=" * 55)

    print(f"\nTarget teacher: Admin ({ADMIN_EMAIL})")

    # Extract and deduplicate.
    question_pairs = extract_question_pairs()

    if not question_pairs:
        print("\nNo valid question-reference pairs found.")
        return

    # Generate SQL.
    sql = generate_sql(question_pairs)

    OUTPUT_FILE.write_text(
        sql,
        encoding="utf-8",
    )

    # Summary.
    print("\n" + "=" * 55)
    print("EXTRACTION COMPLETE")
    print("=" * 55)

    print(f"Unique question-reference pairs: {len(question_pairs)}")

    print("\nSource distribution:")

    for source_name in CSV_FILES.values():
        count = sum(
            source_name in pair["sources"]
            for pair in question_pairs
        )

        print(f"  {source_name}: {count}")

    print(f"\nSQL file generated:")
    print(OUTPUT_FILE)

    print("\nTarget teacher: Admin")
    print("No database changes have been made.")
    print("Review the SQL file before executing it.")


if __name__ == "__main__":
    main()
