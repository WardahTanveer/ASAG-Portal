# ASAG Portal
### Explainable LLM-Based Automatic Short Answer Grading System

ASAG Portal is a web-based learning and assessment platform developed as part of a B.Tech minor project. It integrates an **Automatic Short Answer Grading (ASAG)** system with a course management and assessment environment.

The application provides separate interfaces for teachers and students, supporting course management, assessment creation, timed submissions, AI-assisted grading, teacher reviews, and student performance tracking.

The grading component is based on the research paper *Beyond Scores* (Fateen et al., IEEE Access, 2024), with an emphasis on generating explanatory feedback alongside numerical scores.

---

## Features

### Student Portal

- **Dashboard:** Overview of enrolled courses, completed assessments, average score, and recent activity.
- **Courses:** Browse enrolled courses, view course details, and access learning materials.
- **Assessments:** View published assessments, check availability, and manage attempts.
- **Timed Assessments:** Attempt assessments with a countdown timer, answer persistence during an active session, and automatic submission when time expires.
- **Results:** View assessment scores, grading labels, and question-wise feedback.
- **My Performance:** Track assessment history, average and best scores, and performance trends.

### Teacher Portal

- **Dashboard:** Overview of courses, assessments, submissions, and class performance.
- **Course Management:** Create, edit, and archive courses.
- **Student Enrollment:** Enroll students and manage their enrollment status.
- **Course Materials:** Add and manage learning resources.
- **Assessment Management:** Create assessments, configure schedules and attempt limits, add questions, and publish assessments.
- **Question Bank:** Browse and contribute questions and reference answers to a shared question repository.
- **Submissions:** View student attempts and AI grading results.
- **Teacher Reviews:** Override AI-generated scores, provide revised feedback, and retain review history.

### Authentication and Data Management

- Separate student and teacher registration and login.
- Password hashing using bcrypt.
- Role-based access to application features.
- PostgreSQL database for persistent application data.
- Database-backed course, assessment, submission, and grading records.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend / UI | Streamlit |
| Backend | Python |
| Database | PostgreSQL |
| Database connectivity | psycopg2 |
| Authentication | bcrypt |
| Data processing | Pandas |
| Grading pipeline | LLM-based RAG and retrieval |
| Language model | Qwen 2.5 7B Instruct (research configuration) |
| Retriever | Jina |

---

## Dataset Sources and Preparation

The project uses two datasets for retrieval-based automatic short-answer grading.

### 1. SAF Dataset

- **Source:** [Modular RAG-Based ASAS-F Repository](https://github.com/mennafateen/modular-asas-f-rag)
- The processed SAF training data was obtained from the repository's `data` directory.
- The dataset is used to construct the default retrieval index.

### 2. EngSAF Dataset

- **Source:** [EngSAF Repository](https://github.com/dishankaggarwal/EngSAF)
- **Access method:** The dataset was obtained by submitting the [Dataset Access Request Form](https://forms.gle/).
- Access is subject to the dataset's terms of use. Redistribution is prohibited.

### Dataset Preparation

To regenerate the retrieval embeddings, place the processed training CSV files in the following directory structure:

```text
ASAG-Portal/
├── data/
│   └── processed/
│       ├── SAF/
│       │   └── saf_train.csv
│       └── EngSAF/
│           └── engsaf_train.csv
│
└── embeddings/
    └── indexer.py
```

Both CSV files must contain the following columns:

| Column | Description |
|---|---|
| `question` | Assessment question |
| `student` | Student answer |
| `reference` | Reference answer |
| `label` | Human-assigned grading label |
| `score` | Human-assigned numerical score |
| `feedback` | Human-provided feedback |

Run the indexer from the project root:

```bash
python embeddings/indexer.py
```

This generates:

- `embeddings/jina_saf_embeddings.pt`
- `embeddings/jina_engsaf_embeddings.pt`

**Note:** Embedding generation is an optional preprocessing step. Users with the required pre-generated embedding files can skip this step and proceed directly to running the grading server.

**Dataset restrictions:** Users must obtain access to EngSAF independently and comply with its terms of use. Do not redistribute the dataset or derived artifacts containing its original textual examples without appropriate permission.

## Installation and Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd <repository-directory>
```

### 2. Create a virtual environment

Python 3.11 is recommended.

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Install PostgreSQL and create a database named:

```sql
CREATE DATABASE asag_portal;
```

Configure the database credentials in `.streamlit/secrets.toml`:

```toml
[postgres]
host = "localhost"
port = 5432
database = "asag_portal"
username = "postgres"
password = "YOUR_POSTGRES_PASSWORD"
```

Apply the project's database schema and seed data to initialize the application.

**Important:** Do not commit `secrets.toml` or other files containing database credentials.

### 5. AI Grading Setup

The AI grading module uses [Ollama](https://ollama.com/) to run the Qwen 2.5 7B Instruct model locally.

**i. Install Ollama**

Download and install Ollama from [ollama.com](https://ollama.com/).

**ii. Download the model**

Open a terminal and run:

```bash
ollama pull qwen2.5:7b-instruct
```

**iii. Start the Ollama service**

Ollama normally runs automatically after installation. If it is not already running, start it with:

```bash
ollama serve
```

**iv. Start the grading server**

From the project root, activate the Python virtual environment and run:

```bash
python grader_server.py
```

The grading API runs locally at `http://127.0.0.1:8000`.

**Note:** The AI grading functionality requires Ollama and the downloaded model to be available locally. The Streamlit portal and database can be run independently of the grading server, but AI-based grading will not be available until the server is running.

### 6. Run the application

```bash
python -m streamlit run app.py
```

The application will be available at:

`http://localhost:8501`

Register as either a student or a teacher to access the corresponding portal.

---

## Database Design

The application uses PostgreSQL for persistent storage.

The database includes the following primary tables:

1. `teachers`
2. `students`
3. `courses`
4. `course_enrollments`
5. `course_materials`
6. `assessments`
7. `questions`
8. `assessment_questions`
9. `submissions`
10. `answers`
11. `grading_results`
12. `teacher_reviews`

The schema maintains relationships between courses, assessments, questions, student submissions, grading outputs, and teacher reviews.

---

## Grading System

The ASAG component uses a retrieval-augmented grading approach.

The research pipeline retrieves relevant graded examples and uses them as contextual references for an LLM to evaluate student answers.

The intended grading configuration is:

- **Retriever:** Jina
- **Retrieval strategy:** Student-answer-based retrieval
- **Top-k:** 5
- **Language model:** Qwen 2.5 7B Instruct

The grading system is designed to produce:

- A normalized numerical score.
- A predicted grading label.
- Explanatory feedback for the student's answer.

AI-generated grading results are stored separately from teacher reviews, allowing teachers to revise scores and feedback while preserving the original AI output and review history.

**Integration status:** The application-side AI grading integration and end-to-end validation are pending.

---

## Project Structure

```text
ASAG-Portal/
│
├── app.py
│
├── backend/
│   ├── database.py
│   ├── auth_service.py
│   ├── student_service.py
│   └── teacher_service.py
│
├── frontend/
|   ├── auth/
│   ├── components/
│   ├── student/
│   └── teacher/
│
├── .streamlit/
│   └── secrets.toml
│
├── requirements.txt
├── .gitignore
└── README.md
```

Additional research and grading pipeline files may be maintained separately from the application.

---

## Project Status

The application currently includes:

- Student and teacher authentication.
- Course and enrollment management.
- Learning material management.
- Assessment creation, scheduling, and publishing.
- Timed student assessments and automatic submission.
- Submission management and teacher review workflows.
- Student results and performance tracking.

Remaining development work includes:

- Integration of the research grading pipeline with the application.
- End-to-end validation of grading, submissions, and performance calculations.
- Preparation of representative question banks, reference answers, and assessment data for demonstration.

---

## Created By

- [Nahid Parveen Khanam](https://github.com/Nahidkhanam)
- [Wardah Tanveer](https://github.com/WardahTanveer)