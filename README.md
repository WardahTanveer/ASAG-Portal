# ASAG Portal
### Explainable LLM-Based Automatic Short Answer Grading System

ASAG Portal is a web-based learning and assessment platform developed as part of a B.Tech minor project. It integrates an **Automatic Short Answer Grading (ASAG)** system with a course management and assessment environment.

The application provides separate interfaces for teachers and students, supporting course management, assessment creation, timed submissions, AI-assisted grading, teacher reviews and student performance tracking.

The grading component builds upon *Beyond Scores: A Modular RAG-Based System for Automatic Short Answer Scoring with Feedback* (Fateen et al., IEEE Access, 2024), with an emphasis on generating explanatory feedback alongside numerical scores.

---

## Project Presentation

View the project presentation on Canva:

[**ASAG Portal – Project Presentation**](https://www.canva.com/design/DAHSc0GeH2Q/yYe3Lt8uRUAM51c6JXf72A/edit)

---

## Features

### Student Portal

- **Dashboard:** Overview of enrolled courses, completed assessments, average score and recent activity.
- **Courses:** Browse enrolled courses, view course details and access learning materials.
- **Assessments:** View published assessments, check availability and manage attempts.
- **Timed Assessments:** Attempt assessments with a countdown timer, answer persistence during an active session and automatic submission when time expires.
- **Results:** View assessment scores, grading labels and question-wise feedback.
- **My Performance:** Track assessment history, average and best scores, and performance trends.

### Teacher Portal

- **Dashboard:** Overview of courses, assessments, submissions and class performance.
- **Course Management:** Create, edit and archive courses.
- **Student Enrollment:** Enroll students and manage their enrollment status.
- **Course Materials:** Add and manage learning resources.
- **Assessment Management:** Create assessments, configure schedules and attempt limits, add questions and publish assessments.
- **Question Bank:** Browse and contribute questions and reference answers to a shared question repository.
- **Submissions:** View student attempts and AI grading results.
- **Teacher Reviews:** Override AI-generated scores, provide revised feedback and retain review history.
- **AI Grading:** Trigger or retry grading for submitted assessments.

### Authentication and Data Management

- Separate student and teacher registration and login.
- Password hashing using bcrypt.
- Role-based access to application features.
- PostgreSQL database for persistent application data.
- Database-backed course, assessment, submission and grading records.
- Separate storage of AI-generated grading results and teacher reviews.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend / UI | Streamlit |
| Backend | Python, Flask |
| Database | PostgreSQL |
| Database connectivity | psycopg2 |
| Authentication | bcrypt |
| Data processing | Pandas |
| LLM orchestration | DSPy |
| Language model | Qwen 2.5 7B Instruct |
| LLM runtime | Ollama |
| Retriever | Jina-ColBERT v2 |
| Embedding framework | Sentence Transformers |
| Deep learning framework | PyTorch |

---

## Grading Architecture

The grading module follows a Retrieval-Augmented Generation (RAG) approach.

1. **Retrieval:** The student's answer is encoded using Jina-ColBERT v2, and semantically similar previously graded student responses are retrieved from the selected retrieval index.
2. **Context construction:** The retrieved examples, including their grading labels, numerical scores and feedback, are provided as contextual references.
3. **LLM-based grading:** Qwen 2.5 7B Instruct evaluates the student's response against the question and reference answer, using the retrieved examples as additional context.
4. **Structured output:** The model generates a categorical grading label, a normalized numerical score and explanatory feedback.
5. **Database integration:** The grading results are stored in PostgreSQL and made available through the teacher and student portals.
6. **Teacher review:** Teachers can revise AI-generated scores and feedback while preserving the original grading results and review history.

### Selected Grading Configuration

- **Retriever:** Jina-ColBERT v2
- **Retrieval strategy:** Student-answer-based retrieval
- **Number of retrieved examples:** Top-5
- **Language model:** Qwen 2.5 7B Instruct
- **LLM runtime:** Ollama
- **Output:** Grading label, normalized numerical score and explanatory feedback

The system aims to provide output-level explainability through natural-language feedback. AI-generated results are intended to support, rather than replace, teacher evaluation.

---

## Dataset Sources and Preparation

The project uses two datasets for retrieval-based automatic short-answer grading.

### 1. SAF Dataset

- **Source:** [Modular RAG-Based ASAS-F Repository](https://github.com/mennafateen/modular-asas-f-rag)
- The processed SAF training data was obtained from the repository's `data` directory.
- The dataset is used to construct a retrieval index.

### 2. EngSAF Dataset

- **Source:** [EngSAF Repository](https://github.com/dishankaggarwal/EngSAF)
- The dataset was obtained directly from its authors.
- Access is subject to the dataset's terms of use. Redistribution is prohibited without appropriate permission.

### Dataset Preparation

To regenerate the retrieval embeddings, obtain the datasets independently and place the processed training CSV files in the following directory structure:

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
| `label` | Grading label |
| `score` | Numerical grading score |
| `feedback` | Grading feedback |

Run the indexer from the project root:

```bash
python embeddings/indexer.py
```

This generates:

- `embeddings/jina_saf_embeddings.pt`
- `embeddings/jina_engsaf_embeddings.pt`

**Note:** Embedding generation is an optional preprocessing step. Users with the required pre-generated embedding files can skip this step and proceed directly to running the grading server.

**Dataset restrictions:** Users must obtain access to EngSAF independently and comply with its terms of use. Do not redistribute the dataset or derived artifacts containing its original textual examples without appropriate permission.

---

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/WardahTanveer/ASAG-Portal.git
cd ASAG-Portal
```

### 2. Create a virtual environment

Python 3.11 is recommended.

```bash
python -m venv .venv
```

Activate the environment:

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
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

Apply the project's database schema and initialization scripts from the `database/` directory.

**Important:** Do not commit `secrets.toml` or any other files containing database credentials.

### 5. Configure AI Grading

The AI grading module uses [Ollama](https://ollama.com/) to run Qwen 2.5 7B Instruct locally.

**i. Install Ollama**

Download and install Ollama from [ollama.com](https://ollama.com/).

**ii. Download the model**

```bash
ollama pull qwen2.5:7b-instruct
```

**iii. Start the Ollama service**

Ollama normally runs automatically after installation. If it is not already running, start it with:

```bash
ollama serve
```

**iv. Prepare retrieval embeddings**

Ensure that the required embedding files are available in the `embeddings/` directory:

- `jina_saf_embeddings.pt`
- `jina_engsaf_embeddings.pt`

These files can be generated using the preprocessing instructions above, provided the corresponding datasets have been obtained.

### 6. Run the Grading Server

Open a terminal in the project root, activate the virtual environment and run:

```bash
python grader_server.py
```

The Flask grading API runs locally at:

```text
http://127.0.0.1:8000
```

The API exposes the following endpoints:

- `GET /health` – Check the grading server status.
- `POST /grade` – Submit a student answer for AI grading.

Keep this terminal running while using AI grading functionality.

### 7. Run the Streamlit Application

Open a **second terminal** in the project root, activate the virtual environment and run:

```bash
streamlit run app.py
```

The application will be available at:

```text
http://localhost:8501
```

Register as either a student or a teacher to access the corresponding portal.

**Note:** Both the Streamlit application and Flask grading server must be running for the integrated AI grading workflow to operate. PostgreSQL and Ollama must also be available.

---

## Database Design

The application uses PostgreSQL for persistent storage.

The primary database tables include:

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

The database maintains relationships between courses, assessments, questions, student submissions, grading outputs and teacher reviews.

Additional tables support retrieval-index configuration and assessment-specific index selection.

---

## Project Structure

```text
ASAG-Portal/
│
├── app.py
├── grader_server.py
│
├── backend/
│   ├── database.py
│   ├── auth_service.py
│   ├── student_service.py
│   ├── teacher_service.py
│   └── grader_service.py
│
├── database/
│   └── SQL schema and initialization scripts
│
├── embeddings/
│   └── indexer.py
│
├── frontend/
│   ├── auth/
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

Generated embedding files, local credentials, processed datasets and other environment-specific artifacts are not included in the public repository.

---

## Project Status

The project includes:

- Student and teacher authentication.
- Course and enrollment management.
- Learning material management.
- Assessment creation, scheduling and publishing.
- Timed student assessments and automatic submission.
- Submission management and AI-assisted grading.
- Retrieval-based grading using Jina-ColBERT v2 and Qwen 2.5 7B Instruct.
- Persistent storage of grading results.
- Teacher review and score revision workflows.
- Student results and performance tracking.

The application and grading server have been implemented and tested locally. Running the complete system requires the appropriate database configuration, locally available LLM and retrieval resources, and the required datasets or pre-generated embeddings.

---

## Created By

- [Nahid Parveen Khanam](https://github.com/Nahidkhanam)
- [Wardah Tanveer](https://github.com/WardahTanveer)