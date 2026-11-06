# ASAG Portal (Streamlit): student view + teacher view

Run:  pip install -r requirements.txt  then  streamlit run app.py
Switch roles with "View as" in the sidebar (demo, no login).

## Student view
Dashboard (banner, stats, courses, recent assessments) -> Course page (Overview, Lectures, Study Material, Assessments)
-> Assessment (timer, text boxes with 500-char limit, Submit) -> Results (overall %, label, per-question breakdown)
My Performance (history and chart). Assessments page also has "Practice: type your own question" (live grader).

## Teacher view
Overview (stats, score distribution) | Assessments (create from dataset or own questions, publish, delete)
Question Bank (browse dataset questions, add new ones) | Course Materials (add lectures and study material links)
Submissions (see every attempt, override the AI score per question, add comments; students see the reviewed score)

## Grading
- Live: run grader_api.py in your Colab RAG notebook, tunnel it, paste the URL in sidebar "Demo settings".
- Demo (no GPU): on the assessment page open "Demo helper" and fill the boxes with dataset sample answers;
  saved Llama 3 8B output (ColBERT, k=5) is shown. Answers typed freely need the live grader, otherwise "Not graded".

## Files
app.py (layout/router) | student.py | teacher.py | core.py (data, grading, styling) | courses.json | build_data.py
grader_api.py (Colab endpoint) | data/question_bank.json | data/*.json are created at runtime (attempts, assessments, ...).
Streamlit Cloud resets those runtime files on restart.
