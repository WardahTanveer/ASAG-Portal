
import bcrypt
import psycopg2

from backend.database import get_connection


def hash_password(password):
    """Hash a password using bcrypt."""
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(password, password_hash):
    """Verify a password against its stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def register_user(name, email, password, role):
    """
    Register a new student or teacher.

    Returns:
        (True, success_message) on success.
        (False, error_message) on validation or duplicate errors.
    """

    name = name.strip()
    email = email.strip().lower()
    role = role.strip().lower()

    # Basic validation
    if not name or not email or not password:
        return False, "Please fill in all required fields."

    if len(name) > 150:
        return False, "Name must not exceed 150 characters."

    if len(email) > 255:
        return False, "Email address is too long."

    if "@" not in email:
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if len(password.encode("utf-8")) > 72:
        return False, "Password must not exceed 72 bytes."

    # Map account role to the appropriate database table
    if role == "student":
        table = "students"
        id_column = "student_id"
    elif role == "teacher":
        table = "teachers"
        id_column = "teacher_id"
    else:
        return False, "Invalid account type."

    password_hash = hash_password(password)

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                # Check both tables to avoid duplicate emails
                cur.execute(
                    """
                    SELECT email FROM teachers
                    WHERE LOWER(email) = %s

                    UNION ALL

                    SELECT email FROM students
                    WHERE LOWER(email) = %s
                    """,
                    (email, email),
                )

                if cur.fetchone():
                    return False, (
                        "An account with this email already exists."
                    )

                # Insert into the appropriate account table
                if table == "teachers":
                    cur.execute(
                        """
                        INSERT INTO teachers (name, email, password_hash)
                        VALUES (%s, %s, %s)
                        RETURNING teacher_id
                        """,
                        (name, email, password_hash),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO students (name, email, password_hash)
                        VALUES (%s, %s, %s)
                        RETURNING student_id
                        """,
                        (name, email, password_hash),
                    )

                user_id = cur.fetchone()[0]

        return True, "Account created successfully!"

    except psycopg2.errors.UniqueViolation:
        return False, "An account with this email already exists."

    finally:
        conn.close()


def authenticate_user(email, password):
    """
    Authenticate a student or teacher.

    Returns a user dictionary on success, otherwise None.
    """

    email = email.strip().lower()

    if not email or not password:
        return None

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    teacher_id AS user_id,
                    name,
                    email,
                    password_hash,
                    'Teacher' AS role
                FROM teachers
                WHERE LOWER(email) = %s
                  AND deleted_at IS NULL

                UNION ALL

                SELECT
                    student_id AS user_id,
                    name,
                    email,
                    password_hash,
                    'Student' AS role
                FROM students
                WHERE LOWER(email) = %s
                  AND deleted_at IS NULL
                """,
                (email, email),
            )

            users = cur.fetchall()

        # An email should correspond to exactly one active account
        if len(users) != 1:
            return None

        user_id, name, email, password_hash, role = users[0]

        if not verify_password(password, password_hash):
            return None

        return {
            "id": str(user_id),
            "name": name,
            "email": email,
            "role": role,
        }

    finally:
        conn.close()