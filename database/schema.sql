-- These are all the DDL queries used for the PostgreSQL database:

CREATE DATABASE asag_portal;

\c asag_portal

CREATE TABLE teachers (
    teacher_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(150) NOT NULL,
    password_hash TEXT NOT NULL,
    phone VARCHAR(20),
    date_registered TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE students (
    student_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(150) NOT NULL,
    password_hash TEXT NOT NULL,
    phone VARCHAR(20),
    date_registered TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE courses (
    course_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_name VARCHAR(200) NOT NULL,
    teacher_id UUID REFERENCES teachers(teacher_id) ON DELETE RESTRICT,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    archived_at TIMESTAMPTZ
);

CREATE TABLE course_enrollments (
    enrollment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID NOT NULL REFERENCES courses(course_id) ON DELETE RESTRICT,
    student_id UUID NOT NULL REFERENCES students(student_id) ON DELETE RESTRICT,
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive')),
    UNIQUE (course_id, student_id)
);

CREATE TABLE course_materials (
    material_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID NOT NULL REFERENCES courses(course_id) ON DELETE RESTRICT,
    title VARCHAR(200) NOT NULL,
    material_type VARCHAR(30) NOT NULL
        CHECK (material_type IN ('book', 'lecture', 'notes', 'video', 'other')),
    resource_url TEXT NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE assessments (
    assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID NOT NULL REFERENCES courses(course_id) ON DELETE RESTRICT,
    assessment_name VARCHAR(200) NOT NULL,
    description TEXT,
    start_time TIMESTAMPTZ,
    end_time TIMESTAMPTZ,
    duration_minutes INTEGER CHECK (duration_minutes > 0),
    max_attempts INTEGER NOT NULL DEFAULT 1 CHECK (max_attempts > 0),
    is_published BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (end_time IS NULL OR start_time IS NULL OR end_time > start_time)
);

CREATE TABLE questions (
    question_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id UUID NOT NULL REFERENCES teachers(teacher_id) ON DELETE RESTRICT,
    question_text TEXT NOT NULL,
    reference_answer TEXT NOT NULL,
    topic VARCHAR(150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE assessment_questions (
    assessment_id UUID NOT NULL REFERENCES assessments(assessment_id) ON DELETE RESTRICT,
    question_id UUID NOT NULL REFERENCES questions(question_id) ON DELETE RESTRICT,
    question_number INTEGER NOT NULL CHECK (question_number > 0),
    max_marks NUMERIC(6,2) NOT NULL DEFAULT 1 CHECK (max_marks > 0),
    PRIMARY KEY (assessment_id, question_id),
    UNIQUE (assessment_id, question_number)
);

CREATE TABLE submissions (
    submission_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES assessments(assessment_id) ON DELETE RESTRICT,
    student_id UUID NOT NULL REFERENCES students(student_id) ON DELETE RESTRICT,
    attempt_number INTEGER NOT NULL DEFAULT 1 CHECK (attempt_number > 0),
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    submitted_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'in_progress'
        CHECK (status IN ('in_progress', 'submitted', 'graded')),
    total_score NUMERIC(8,2),
    UNIQUE (assessment_id, student_id, attempt_number),
    UNIQUE (submission_id, assessment_id),
    CHECK (total_score IS NULL OR total_score >= 0)
);

CREATE TABLE answers (
    answer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    submission_id UUID NOT NULL,
    assessment_id UUID NOT NULL,
    question_id UUID NOT NULL,
    student_answer TEXT,
    submitted_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (submission_id, assessment_id)
        REFERENCES submissions(submission_id, assessment_id)
        ON DELETE RESTRICT,

    FOREIGN KEY (assessment_id, question_id)
        REFERENCES assessment_questions(assessment_id, question_id)
        ON DELETE RESTRICT,

    UNIQUE (submission_id, question_id)
);

CREATE TABLE grading_results (
    grading_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id UUID NOT NULL REFERENCES answers(answer_id) ON DELETE RESTRICT,
    run_number INTEGER NOT NULL DEFAULT 1 CHECK (run_number > 0),
    model_score NUMERIC(5,4) NOT NULL
        CHECK (model_score BETWEEN 0 AND 1),
    predicted_label VARCHAR(50),
    feedback TEXT,
    model_name VARCHAR(100),
    retriever_name VARCHAR(100),
    index_version TEXT,
    graded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (answer_id, run_number)
);

CREATE TABLE teacher_reviews (
    review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id UUID NOT NULL REFERENCES answers(answer_id) ON DELETE RESTRICT,
    teacher_id UUID NOT NULL REFERENCES teachers(teacher_id) ON DELETE RESTRICT,
    review_number INTEGER NOT NULL DEFAULT 1 CHECK (review_number > 0),
    revised_score NUMERIC(5,4)
        CHECK (revised_score BETWEEN 0 AND 1),
    revised_feedback TEXT,
    comments TEXT,
    reviewed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (answer_id, review_number)
);

CREATE TABLE retrieval_indexes (
    index_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_name VARCHAR(200) NOT NULL,
    dataset_name VARCHAR(150) NOT NULL,
    index_version VARCHAR(100) NOT NULL,
    embedding_path TEXT NOT NULL,
    created_by UUID REFERENCES teachers(teacher_id),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (index_name, index_version)
);

CREATE TABLE assessment_retrieval_indexes (
    assessment_id UUID NOT NULL
        REFERENCES assessments(assessment_id) ON DELETE RESTRICT,

    index_id UUID NOT NULL
        REFERENCES retrieval_indexes(index_id) ON DELETE RESTRICT,

    PRIMARY KEY (assessment_id, index_id)
);

CREATE INDEX idx_courses_teacher
    ON courses(teacher_id);

CREATE INDEX idx_enrollments_student
    ON course_enrollments(student_id);

CREATE INDEX idx_assessments_course
    ON assessments(course_id);

CREATE INDEX idx_submissions_student
    ON submissions(student_id);

CREATE INDEX idx_submissions_assessment
    ON submissions(assessment_id);

CREATE INDEX idx_answers_submission
    ON answers(submission_id);

CREATE INDEX idx_grading_answer
    ON grading_results(answer_id);

CREATE INDEX idx_reviews_answer
    ON teacher_reviews(answer_id);