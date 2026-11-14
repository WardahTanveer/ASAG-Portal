
-- Required for bcrypt password hashing
CREATE EXTENSION IF NOT EXISTS pgcrypto;

BEGIN;

-- ==========================================
-- 1. Admin Teacher Account
-- ==========================================

INSERT INTO teachers (
    email,
    name,
    password_hash
)
VALUES (
    'admin@asag.local',
    'Admin',
    crypt('12345', gen_salt('bf', 12))
)
ON CONFLICT (email)
DO UPDATE SET
    name = EXCLUDED.name,
    password_hash = EXCLUDED.password_hash;


-- ==========================================
-- 2. Test Course
-- ==========================================

INSERT INTO courses (
    course_name,
    teacher_id,
    description,
    is_active
)
SELECT
    'Test Course',
    teacher_id,
    'Default course for testing the ASAG Portal.',
    TRUE
FROM teachers
WHERE email = 'admin@asag.local'
AND NOT EXISTS (
    SELECT 1
    FROM courses
    WHERE teacher_id = teachers.teacher_id
      AND course_name = 'Test Course'
);


-- ==========================================
-- 3. Retrieval Indexes
-- ==========================================

INSERT INTO retrieval_indexes (
    index_name,
    dataset_name,
    index_version,
    embedding_path,
    created_by,
    is_active
)
VALUES
(
    'SAF',
    'SAF',
    'v1',
    'embeddings/jina_saf_embeddings.pt',
    NULL,
    TRUE
),
(
    'EngSAF',
    'EngSAF',
    'v1',
    'embeddings/jina_engsaf_embeddings.pt',
    NULL,
    TRUE
)
ON CONFLICT (index_name, index_version)
DO NOTHING;

COMMIT;
