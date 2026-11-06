"""Teacher view: overview, assessments, question bank, materials, submissions + review."""
import uuid

import pandas as pd
import streamlit as st

from core import *


def overview():
    atts = attempts()
    pcts = [p for p in (total_pct(a) for a in atts) if p is not None]
    banner("Teacher Dashboard", "Create assessments, manage questions and review AI-graded submissions.", "🧑‍🏫")
    cols = st.columns(4)
    stat(cols[0], "📘", "Courses", len(courses()))
    stat(cols[1], "📝", "Assessments", len(assessments()))
    stat(cols[2], "📥", "Submissions", len(atts))
    stat(cols[3], "📈", "Class Average", f"{sum(pcts) / len(pcts):.1f}%" if pcts else "—")
    if not atts:
        st.info("No submissions yet. Switch to the Student view, take an assessment, and results appear here.")
        return
    bins = {"0-39": 0, "40-64": 0, "65-84": 0, "85-100": 0}
    for p in pcts:
        bins["0-39" if p < 40 else "40-64" if p < 65 else "65-84" if p < 85 else "85-100"] += 1
    st.markdown("#### Score distribution")
    st.bar_chart(pd.Series(bins))
    st.markdown("#### Needs review")
    todo = [a for a in atts if not a.get("reviewed")]
    st.write(f"{len(todo)} submission(s) not yet reviewed. Open the Submissions page to review them.")


def assessments_page():
    st.markdown("## Assessments")
    allq = assessments()
    for a in allq:
        c = course_by_id(a["course_id"])
        with st.container(border=True):
            r = st.columns([4, 1.4, 1.2, 1.2])
            r[0].markdown(f"**{a['title']}** · {c['title']}  \n{len(a['question_ids'])} questions · {a['minutes']} mins")
            r[1].markdown(pill("Published", "#16a34a") if a["published"] else pill("Draft", "#6b7280"), unsafe_allow_html=True)
            if r[2].button("Unpublish" if a["published"] else "Publish", key=f"pub_{a['id']}"):
                a["published"] = not a["published"]
                jsave("assessments.json", allq)
                st.rerun()
            if r[3].button("Delete", key=f"da_{a['id']}"):
                jsave("assessments.json", [x for x in allq if x["id"] != a["id"]])
                st.rerun()
    st.markdown("#### Create a new assessment")
    c = st.selectbox("Course", courses(), format_func=lambda x: x["title"], key="na_course")
    qs = questions(c["id"])
    with st.form("new_assessment", clear_on_submit=True):
        title = st.text_input("Title", placeholder="Assessment 2")
        minutes = st.number_input("Time limit (minutes)", 5, 180, 30, step=5)
        pick = st.multiselect("Questions (dataset and your own)", [q["id"] for q in qs],
                              format_func=lambda i: next(q["question"] for q in qs if q["id"] == i)[:110])
        if st.form_submit_button("Create assessment", type="primary"):
            if not title.strip() or not pick:
                st.error("Add a title and pick at least one question.")
            else:
                allq.append({"id": uuid.uuid4().hex[:8], "course_id": c["id"], "title": title.strip(),
                             "minutes": int(minutes), "question_ids": pick, "published": True})
                jsave("assessments.json", allq)
                st.success("Created and published.")
                st.rerun()


def question_bank():
    st.markdown("## Question Bank")
    c = st.selectbox("Course", courses(), format_func=lambda x: x["title"], key="qb_course")
    qs = questions(c["id"])
    st.caption(f"{len(qs)} questions ({sum(q['source'] == 'dataset' for q in qs)} from the dataset, "
               f"{sum(q['source'] == 'custom' for q in qs)} added by teachers).")
    term = st.text_input("Search questions", key="qb_search")
    for q in [q for q in qs if term.lower() in q["question"].lower()][:25]:
        with st.expander(("⭐ " if q["source"] == "custom" else "") + q["question"].replace("\n", " ")[:110]):
            st.write(q["question"])
            st.markdown("**Reference answer**")
            st.write(q["reference"])
            if q["source"] == "custom" and st.button("Delete question", key=f"dq_{q['id']}"):
                d = jload("custom_questions.json", {})
                d[c["id"]] = [x for x in d.get(c["id"], []) if x["id"] != q["id"]]
                jsave("custom_questions.json", d)
                st.rerun()
    with st.expander("➕ Add a new question"):
        with st.form("add_q", clear_on_submit=True):
            nq = st.text_area("Question")
            nref = st.text_area("Reference (model) answer")
            st.caption("Optional: up to 3 graded example answers. They help the grader on a brand new question.")
            ex = []
            for i in range(3):
                a, b = st.columns([4, 1])
                ex.append({"student": a.text_input(f"Example answer {i + 1}", key=f"exa_{i}").strip(),
                           "label": b.selectbox("Grade", LABELS, key=f"exl_{i}")})
            if st.form_submit_button("Save question"):
                if not nq.strip() or not nref.strip():
                    st.error("Question and reference answer are required.")
                else:
                    d = jload("custom_questions.json", {})
                    d.setdefault(c["id"], []).append({
                        "id": "custom-" + uuid.uuid4().hex[:8], "dataset": c["dataset"], "source": "custom",
                        "question": nq.strip(), "reference": nref.strip(), "samples": [],
                        "examples": [e for e in ex if e["student"]]})
                    jsave("custom_questions.json", d)
                    st.success("Saved.")
                    st.rerun()
    st.caption("New questions have no graded answers in the index, so grading behaves like the 'Unseen Questions' test (lower accuracy).")


def materials():
    st.markdown("## Course Materials")
    c = st.selectbox("Course", courses(), format_func=lambda x: x["title"], key="cm_course")
    with st.form("add_mat", clear_on_submit=True):
        kind = st.radio("Type", ["Lecture", "Study material"], horizontal=True)
        title = st.text_input("Title")
        url = st.text_input("Link (optional)")
        dur = st.text_input("Duration (lectures, optional)", placeholder="45 min")
        if st.form_submit_button("Add", type="primary"):
            if not title.strip():
                st.error("Add a title.")
            else:
                d = jload("materials.json", {})
                key = "lectures" if kind == "Lecture" else "study_material"
                d.setdefault(c["id"], {}).setdefault(key, []).append({"title": title.strip(), "url": url.strip(), "duration": dur.strip()})
                jsave("materials.json", d)
                st.success("Added. Students see it right away.")
                st.rerun()
    st.markdown("**Lectures**")
    for m in c["lectures"]:
        st.write("- " + m["title"] + ("" if m.get("url") else "  _(no link)_"))
    st.markdown("**Study material**")
    for m in c["study_material"] or [{"title": "None yet"}]:
        st.write("- " + m["title"])


def submissions():
    st.markdown("## Submissions")
    atts = attempts()
    if not atts:
        st.info("No submissions yet.")
        return
    df = pd.DataFrame([{"id": a["id"], "Student": a["student"], "Course": course_by_id(a["course_id"])["title"],
                        "Assessment": a["title"], "Date": a["date"], "Score %": total_pct(a),
                        "Reviewed": "Yes" if a.get("reviewed") else "No"} for a in atts])
    st.dataframe(df.drop(columns="id"), width="stretch", hide_index=True)
    pick = st.selectbox("Open a submission to review", [a["id"] for a in reversed(atts)],
                        format_func=lambda i: " · ".join(str(df[df.id == i].iloc[0][k]) for k in ("Student", "Assessment", "Date")))
    a = next(x for x in atts if x["id"] == pick)
    st.markdown("#### Review")
    st.caption("AI grades are suggestions. Set the final score and add a comment; students see your changes.")
    with st.form(f"rev_{pick}"):
        review = {}
        for i, r in enumerate(a["results"]):
            with st.container(border=True):
                st.markdown(f"**Q{i + 1}. {r['question']}**")
                st.write("Student answer: " + (r["answer"] or "—"))
                st.markdown("AI: " + label_pill(r["label"]) + f" score {r['score'] if r['score'] is not None else '—'}",
                            unsafe_allow_html=True)
                st.caption(r["feedback"])
                cur = eff_score(a, i)
                cur = 0.0 if cur is None else min(1.0, max(0.0, round(cur * 2) / 2))
                old = a.get("review", {}).get(str(i), {})
                c1, c2 = st.columns([1, 3])
                sc = c1.selectbox("Final score", [0.0, 0.5, 1.0], index=[0.0, 0.5, 1.0].index(cur), key=f"fs_{pick}_{i}")
                cm = c2.text_input("Comment", value=old.get("comment", ""), key=f"fc_{pick}_{i}")
                review[str(i)] = {"score": sc, "comment": cm.strip()}
        if st.form_submit_button("Save review", type="primary"):
            for x in atts:
                if x["id"] == pick:
                    x["review"], x["reviewed"] = review, True
            jsave("attempts.json", atts)
            st.success("Review saved.")
            st.rerun()


def render(nav):
    {T_NAV[0]: overview, T_NAV[1]: assessments_page, T_NAV[2]: question_bank, T_NAV[3]: materials, T_NAV[4]: submissions}[nav]()
