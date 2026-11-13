
-- ============================================================
-- ASAG PORTAL
-- SAMPLE DATA / SEED FILE
-- Database: asag_portal
-- ============================================================

-- ============================================================
-- 1. TEACHERS
-- ============================================================

INSERT INTO teachers
(teacher_id, email, name, password_hash, phone)
VALUES
('10000000-0000-0000-0000-000000000001',
 'sarah@example.com', 'Sarah Ahmed',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876543210'),

('10000000-0000-0000-0000-000000000002',
 'daniel@example.com', 'Daniel Thomas',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876543211')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 2. STUDENTS
-- ============================================================

INSERT INTO students
(student_id, email, name, password_hash, phone)
VALUES
('20000000-0000-0000-0000-000000000001',
 'alice@example.com', 'Alice Johnson',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876500001'),

('20000000-0000-0000-0000-000000000002',
 'bob@example.com', 'Bob Smith',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876500002'),

('20000000-0000-0000-0000-000000000003',
 'charlie@example.com', 'Charlie Brown',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876500003'),

('20000000-0000-0000-0000-000000000004',
 'diana@example.com', 'Diana Wilson',
 'REPLACE_WITH_VALID_PASSWORD_HASH', '9876500004')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 3. COURSES
-- ============================================================

INSERT INTO courses
(course_id, course_name, teacher_id, description)
VALUES
('30000000-0000-0000-0000-000000000001',
 'Computer Networks',
 '10000000-0000-0000-0000-000000000001',
 'Introduction to computer networking, protocols and communication.'),

('30000000-0000-0000-0000-000000000002',
 'Database Management Systems',
 '10000000-0000-0000-0000-000000000001',
 'Database design, relational models and SQL.'),

('30000000-0000-0000-0000-000000000003',
 'Operating Systems',
 '10000000-0000-0000-0000-000000000002',
 'Operating system concepts, processes and memory management.')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 4. COURSE ENROLLMENTS
-- ============================================================

INSERT INTO course_enrollments
(enrollment_id, course_id, student_id)
VALUES
-- Computer Networks
('40000000-0000-0000-0000-000000000001',
 '30000000-0000-0000-0000-000000000001',
 '20000000-0000-0000-0000-000000000001'),

('40000000-0000-0000-0000-000000000002',
 '30000000-0000-0000-0000-000000000001',
 '20000000-0000-0000-0000-000000000002'),

('40000000-0000-0000-0000-000000000003',
 '30000000-0000-0000-0000-000000000001',
 '20000000-0000-0000-0000-000000000003'),

-- DBMS
('40000000-0000-0000-0000-000000000004',
 '30000000-0000-0000-0000-000000000002',
 '20000000-0000-0000-0000-000000000001'),

('40000000-0000-0000-0000-000000000005',
 '30000000-0000-0000-0000-000000000002',
 '20000000-0000-0000-0000-000000000002'),

('40000000-0000-0000-0000-000000000006',
 '30000000-0000-0000-0000-000000000002',
 '20000000-0000-0000-0000-000000000004'),

-- Operating Systems
('40000000-0000-0000-0000-000000000007',
 '30000000-0000-0000-0000-000000000003',
 '20000000-0000-0000-0000-000000000003'),

('40000000-0000-0000-0000-000000000008',
 '30000000-0000-0000-0000-000000000003',
 '20000000-0000-0000-0000-000000000004')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 5. COURSE MATERIALS
-- ============================================================

INSERT INTO course_materials
(material_id, course_id, title, material_type, resource_url)
VALUES
('50000000-0000-0000-0000-000000000001',
 '30000000-0000-0000-0000-000000000001',
 'Computer Networking: A Top-Down Approach',
 'book', 'https://example.com/networking-book'),

('50000000-0000-0000-0000-000000000002',
 '30000000-0000-0000-0000-000000000001',
 'Introduction to TCP/IP',
 'lecture', 'https://example.com/tcp-ip'),

('50000000-0000-0000-0000-000000000003',
 '30000000-0000-0000-0000-000000000002',
 'Database Systems Concepts',
 'book', 'https://example.com/database-book'),

('50000000-0000-0000-0000-000000000004',
 '30000000-0000-0000-0000-000000000003',
 'Process Management Notes',
 'notes', 'https://example.com/os-notes')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 6. QUESTIONS
-- ============================================================

INSERT INTO questions
(question_id, teacher_id, question_text, reference_answer, topic)
VALUES

-- Computer Networks
('60000000-0000-0000-0000-000000000001',
 '10000000-0000-0000-0000-000000000001',
 'What is the primary purpose of the TCP protocol?',
 'TCP provides reliable, connection-oriented data transmission. It ensures ordered delivery, error detection, retransmission of lost packets and flow control.',
 'Transport Layer'),

('60000000-0000-0000-0000-000000000002',
 '10000000-0000-0000-0000-000000000001',
 'Differentiate between TCP and UDP.',
 'TCP is connection-oriented and provides reliable, ordered delivery with error recovery. UDP is connectionless and provides faster communication without guaranteeing delivery or ordering.',
 'Transport Layer'),

-- DBMS
('60000000-0000-0000-0000-000000000003',
 '10000000-0000-0000-0000-000000000001',
 'What is database normalization?',
 'Normalization is the process of organizing database tables to reduce redundancy and improve data integrity by decomposing relations and defining appropriate dependencies.',
 'Normalization'),

('60000000-0000-0000-0000-000000000004',
 '10000000-0000-0000-0000-000000000001',
 'What is a primary key?',
 'A primary key is a column or combination of columns that uniquely identifies each record in a table. It cannot contain NULL values.',
 'Relational Model'),

-- Operating Systems
('60000000-0000-0000-0000-000000000005',
 '10000000-0000-0000-0000-000000000002',
 'What is a process in an operating system?',
 'A process is a program in execution. It includes its code, data, stack, CPU state and other resources managed by the operating system.',
 'Process Management'),

('60000000-0000-0000-0000-000000000006',
 '10000000-0000-0000-0000-000000000002',
 'Explain the purpose of virtual memory.',
 'Virtual memory provides each process with a logical address space independent of physical memory. It allows efficient memory utilization, process isolation and execution of programs that may exceed available physical RAM.',
 'Memory Management')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 7. ASSESSMENTS
-- ============================================================

INSERT INTO assessments
(assessment_id, course_id, assessment_name, description,
 start_time, end_time, duration_minutes, max_attempts, is_published)
VALUES

('70000000-0000-0000-0000-000000000001',
 '30000000-0000-0000-0000-000000000001',
 'Computer Networks - Test 1',
 'Assessment covering transport layer concepts.',
 '2026-11-01 09:00:00+05:30',
 '2026-12-31 23:59:00+05:30',
 30, 1, TRUE),

('70000000-0000-0000-0000-000000000002',
 '30000000-0000-0000-0000-000000000002',
 'DBMS - Test 1',
 'Assessment covering normalization and relational models.',
 '2026-11-01 09:00:00+05:30',
 '2026-12-31 23:59:00+05:30',
 30, 1, TRUE),

('70000000-0000-0000-0000-000000000003',
 '30000000-0000-0000-0000-000000000003',
 'Operating Systems - Test 1',
 'Assessment covering process and memory management.',
 '2026-11-01 09:00:00+05:30',
 '2026-12-31 23:59:00+05:30',
 30, 1, TRUE)
ON CONFLICT DO NOTHING;


-- ============================================================
-- 8. ASSESSMENT QUESTIONS
-- ============================================================

INSERT INTO assessment_questions
(assessment_id, question_id, question_number, max_marks)
VALUES

-- Computer Networks assessment
('70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000001', 1, 5),

('70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000002', 2, 5),

-- DBMS assessment
('70000000-0000-0000-0000-000000000002',
 '60000000-0000-0000-0000-000000000003', 1, 5),

('70000000-0000-0000-0000-000000000002',
 '60000000-0000-0000-0000-000000000004', 2, 5),

-- Operating Systems assessment
('70000000-0000-0000-0000-000000000003',
 '60000000-0000-0000-0000-000000000005', 1, 5),

('70000000-0000-0000-0000-000000000003',
 '60000000-0000-0000-0000-000000000006', 2, 5)
ON CONFLICT DO NOTHING;


-- ============================================================
-- 9. SUBMISSIONS
-- ============================================================

INSERT INTO submissions
(submission_id, assessment_id, student_id, attempt_number,
 started_at, submitted_at, status, total_score)
VALUES

-- Alice: Computer Networks
('80000000-0000-0000-0000-000000000001',
 '70000000-0000-0000-0000-000000000001',
 '20000000-0000-0000-0000-000000000001',
 1, '2026-11-05 10:00:00+05:30',
 '2026-11-05 10:20:00+05:30', 'graded', 8.50),

-- Bob: Computer Networks
('80000000-0000-0000-0000-000000000002',
 '70000000-0000-0000-0000-000000000001',
 '20000000-0000-0000-0000-000000000002',
 1, '2026-11-05 10:00:00+05:30',
 '2026-11-05 10:25:00+05:30', 'graded', 6.00),

-- Alice: DBMS
('80000000-0000-0000-0000-000000000003',
 '70000000-0000-0000-0000-000000000002',
 '20000000-0000-0000-0000-000000000001',
 1, '2026-11-07 11:00:00+05:30',
 '2026-11-07 11:18:00+05:30', 'graded', 9.00),

-- Charlie: Operating Systems
('80000000-0000-0000-0000-000000000004',
 '70000000-0000-0000-0000-000000000003',
 '20000000-0000-0000-0000-000000000003',
 1, '2026-11-08 12:00:00+05:30',
 '2026-11-08 12:22:00+05:30', 'graded', 7.50)
ON CONFLICT DO NOTHING;


-- ============================================================
-- 10. ANSWERS
-- ============================================================

INSERT INTO answers
(answer_id, submission_id, assessment_id, question_id, student_answer)
VALUES

-- Alice: Computer Networks
('90000000-0000-0000-0000-000000000001',
 '80000000-0000-0000-0000-000000000001',
 '70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000001',
 'TCP makes sure that data is delivered reliably and in the correct order. It can retransmit lost packets and controls the flow of data.'),

('90000000-0000-0000-0000-000000000002',
 '80000000-0000-0000-0000-000000000001',
 '70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000002',
 'TCP establishes a connection and guarantees delivery, while UDP sends packets without establishing a connection and does not guarantee delivery.'),

-- Bob: Computer Networks
('90000000-0000-0000-0000-000000000003',
 '80000000-0000-0000-0000-000000000002',
 '70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000001',
 'TCP is used to send data between computers.'),

('90000000-0000-0000-0000-000000000004',
 '80000000-0000-0000-0000-000000000002',
 '70000000-0000-0000-0000-000000000001',
 '60000000-0000-0000-0000-000000000002',
 'TCP is slower and UDP is faster.'),

-- Alice: DBMS
('90000000-0000-0000-0000-000000000005',
 '80000000-0000-0000-0000-000000000003',
 '70000000-0000-0000-0000-000000000002',
 '60000000-0000-0000-0000-000000000003',
 'Normalization organizes tables to reduce repeated data and prevent update, insertion and deletion anomalies.'),

('90000000-0000-0000-0000-000000000006',
 '80000000-0000-0000-0000-000000000003',
 '70000000-0000-0000-0000-000000000002',
 '60000000-0000-0000-0000-000000000004',
 'A primary key uniquely identifies each row in a table and cannot be NULL.'),

-- Charlie: Operating Systems
('90000000-0000-0000-0000-000000000007',
 '80000000-0000-0000-0000-000000000004',
 '70000000-0000-0000-0000-000000000003',
 '60000000-0000-0000-0000-000000000005',
 'A process is a program that is currently running, along with its execution state and resources.'),

('90000000-0000-0000-0000-000000000008',
 '80000000-0000-0000-0000-000000000004',
 '70000000-0000-0000-0000-000000000003',
 '60000000-0000-0000-0000-000000000006',
 'Virtual memory allows programs to use a logical memory space and helps run programs even when physical RAM is limited.')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 11. GRADING RESULTS
-- Scores are normalized between 0 and 1.
-- ============================================================

INSERT INTO grading_results
(grading_id, answer_id, run_number, model_score,
 predicted_label, feedback, model_name, retriever_name, index_version)
VALUES

-- Alice: Computer Networks
('a0000000-0000-0000-0000-000000000001',
 '90000000-0000-0000-0000-000000000001',
 1, 0.90, 'Correct',
 'The answer correctly identifies reliable delivery, ordering, retransmission and flow control.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

('a0000000-0000-0000-0000-000000000002',
 '90000000-0000-0000-0000-000000000002',
 1, 0.80, 'Correct',
 'The answer correctly distinguishes connection-oriented TCP from connectionless UDP.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

-- Bob: Computer Networks
('a0000000-0000-0000-0000-000000000003',
 '90000000-0000-0000-0000-000000000003',
 1, 0.40, 'Partially Correct',
 'The answer identifies the general purpose of TCP but does not explain reliability or its mechanisms.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

('a0000000-0000-0000-0000-000000000004',
 '90000000-0000-0000-0000-000000000004',
 1, 0.80, 'Partially Correct',
 'The answer captures a general performance difference but misses the connection and reliability distinctions.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

-- Alice: DBMS
('a0000000-0000-0000-0000-000000000005',
 '90000000-0000-0000-0000-000000000005',
 1, 0.90, 'Correct',
 'The answer correctly explains redundancy reduction and identifies common database anomalies.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

('a0000000-0000-0000-0000-000000000006',
 '90000000-0000-0000-0000-000000000006',
 1, 0.90, 'Correct',
 'The answer correctly identifies uniqueness and the prohibition of NULL values in primary keys.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

-- Charlie: Operating Systems
('a0000000-0000-0000-0000-000000000007',
 '90000000-0000-0000-0000-000000000007',
 1, 0.80, 'Correct',
 'The answer correctly identifies a process as an executing program and mentions its state and resources.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1'),

('a0000000-0000-0000-0000-000000000008',
 '90000000-0000-0000-0000-000000000008',
 1, 0.70, 'Partially Correct',
 'The answer captures the idea of logical memory and limited physical memory, but could explain address translation and isolation.',
 'Qwen2.5-7B-Instruct', 'Jina', 'default_v1')
ON CONFLICT DO NOTHING;


-- ============================================================
-- 12. TEACHER REVIEWS
-- A teacher review does not overwrite the original model result.
-- ============================================================

INSERT INTO teacher_reviews
(review_id, answer_id, teacher_id, review_number,
 revised_score, revised_feedback, comments)
VALUES

('b0000000-0000-0000-0000-000000000001',
 '90000000-0000-0000-0000-000000000004',
 '10000000-0000-0000-0000-000000000001',
 1, 0.60,
 'The answer identifies that UDP is faster, but should also mention that UDP is connectionless and does not guarantee delivery.',
 'Teacher adjusted the score after reviewing the answer.')
ON CONFLICT DO NOTHING;


-- ============================================================
-- END OF SEED DATA
-- ============================================================
