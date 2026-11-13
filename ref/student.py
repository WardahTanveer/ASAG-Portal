"""Student view: dashboard, courses, assessments, results, performance."""
import time
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st

from core import *


def pub_assessments(cid=None):
    return [a for a in assessments() if a.get("published") and (cid is None or a["course_id"] == cid)]


def latest_attempt(aid):
    mine = [a for a in my_attempts() if a["assessment_id"] == aid]
    return mine[-1] if mine else None


def start(aid):
    for k in [k for k in st.session_state if str(k).startswith(f"ans_{aid}_")]:
        del st.session_state[k]
    go(v_mode="take", v_aid=aid, v_attempt=None, start_ts=time.time())


def open_course(cid):
    go(**{"nav_student": S_NAV[1]}, v_mode="course", v_course=cid)


# ---------- dashboard ----------
def course_card(c):
    with st.container(border=True):
        st.markdown(f"### {c['icon']} {c['title']}")
        st.caption(f"{len(c['lectures'])} Lectures · {len(pub_assessments(c['id']))} Assessment(s)")
        st.button("View Course →", key=f"vc_{c['id']}", type="primary", on_click=open_course, args=(c["id"],))


def attempt_row(a, key):
    c = course_by_id(a["course_id"])
    r = st.columns([4, 1.2, 1.3, 1.3, 1])
    r[0].markdown(f"**{a['title']}**  \n{c['title'] if c else ''}")
    r[1].markdown(pill("Completed", "#16a34a"), unsafe_allow_html=True)
    p = total_pct(a)
    r[2].write("Score: " + ("—" if p is None else f"{p}%"))
    r[3].write(a["date"])
    r[4].button("View", key=key, on_click=go, kwargs={"v_mode": "result", "v_attempt": a["id"]})


def dashboard():
    atts = my_attempts()
    pcts = [p for p in (total_pct(a) for a in atts) if p is not None]
    banner(f"Welcome back, {STUDENT['name']}!", "Continue your learning journey with ASAG.")
    cols = st.columns(3)
    stat(cols[0], "📘", "Enrolled Courses", len(courses()))
    stat(cols[1], "✅", "Completed Assessments", len({a["assessment_id"] for a in atts}))
    stat(cols[2], "⭐", "Average Score", f"{sum(pcts) / len(pcts):.1f}%" if pcts else "—")
    st.markdown("#### My Courses")
    cc = st.columns(3)
    for i, c in enumerate(courses()):
        with cc[i % 3]:
            course_card(c)
    st.markdown("#### Recent Assessments")
    if not atts:
        st.info("No assessments completed yet. Open a course and start one.")
    for a in reversed(atts[-3:]):
        with st.container(border=True):
            attempt_row(a, f"rec_{a['id']}")


def my_courses():
    st.markdown("## My Courses")
    cc = st.columns(3)
    for i, c in enumerate(courses()):
        with cc[i % 3]:
            course_card(c)


# ---------- course page ----------
def link_list(items, empty):
    if not items:
        st.info(empty)
    for it in items:
        meta = f" · {it['duration']}" if it.get("duration") else ""
        if it.get("url"):
            st.markdown(f"- [{it.get('icon', '')} {it['title']}]({it['url']}){meta}")
        else:
            st.markdown(f"- {it.get('icon', '')} {it['title']}{meta} _(link not added yet)_")


def assessment_rows(cid, where=""):
    rows = pub_assessments(cid)
    if not rows:
        st.info("No assessments published for this course yet.")
    for a in rows:
        la = latest_attempt(a["id"])
        with st.container(border=True):
            r = st.columns([4, 2, 1.6])
            r[0].markdown(f"**{a['title']}**  \nShort answer questions · {len(a['question_ids'])} questions · {a['minutes']} mins")
            if la:
                p = total_pct(la)
                r[1].markdown(pill("Completed", "#16a34a") + f"  {'—' if p is None else str(p) + '%'}", unsafe_allow_html=True)
            r[2].button("Retake" if la else "Start Assessment →", key=f"st_{where}_{a['id']}", type="primary", on_click=start, args=(a["id"],))


def course_detail(c):
    st.button("← Back to Courses", on_click=go, kwargs={"v_mode": None, "v_course": None})
    rows = pub_assessments(c["id"])
    done = len({a["assessment_id"] for a in my_attempts() if a["course_id"] == c["id"]})
    prog = round(100 * done / len(rows)) if rows else 0
    h = st.columns([4, 1])
    h[0].markdown(f'<div class="hero"><div class="ic">{c["icon"]}</div><div><h2>{esc(c["title"])}</h2>'
                  f'<p>{esc(c["description"])}</p></div></div>', unsafe_allow_html=True)
    h[1].markdown(f"**Progress**  \n### {prog}%" + bar(prog), unsafe_allow_html=True)
    t = st.tabs(["Overview", "Lectures", "Study Material", "Assessments"])
    with t[0]:
        a, b = st.columns([2, 1])
        a.markdown("#### Course Overview")
        a.write(c["description"])
        with b:
            st.markdown("#### Course Resources")
            link_list(c.get("resources", []), "No resources yet.")
        st.markdown("#### Assessments")
        assessment_rows(c["id"], "ov")
    with t[1]:
        link_list(c["lectures"], "Your teacher has not added lectures yet.")
    with t[2]:
        link_list(c["study_material"], "Your teacher has not added study material yet.")
    with t[3]:
        assessment_rows(c["id"], "tab")


# ---------- taking an assessment ----------
@st.fragment(run_every=1)
def timer(minutes):
    left = max(0, int(minutes * 60 - (time.time() - st.session_state.get("start_ts", time.time()))))
    st.markdown(f'<div class="timer">⏱ {left // 60:02d}:{left % 60:02d}</div>', unsafe_allow_html=True)


def fill_demo(aid, qs):
    for i, q in enumerate(qs):
        s = q.get("samples", [])
        if s:
            st.session_state[f"ans_{aid}_{i}"] = s[i % len(s)]["student"][:500]


def take(aid):
    a = next(x for x in assessments() if x["id"] == aid)
    c = course_by_id(a["course_id"])
    qs = [q for q in (question_by_id(i) for i in a["question_ids"]) if q]
    h = st.columns([5, 1])
    h[0].markdown(f"## 📋 {c['title']} · {a['title']}")
    with h[1]:
        timer(a["minutes"])
    st.caption("Answer the following questions. Be clear and concise in your responses.")
    for i, q in enumerate(qs):
        with st.container(border=True):
            st.markdown(f"**Q{i + 1}. {q['question']}**")
            st.text_area("answer", key=f"ans_{aid}_{i}", max_chars=500, height=110,
                         label_visibility="collapsed", placeholder="Type your answer here...")
    with st.expander("Demo helper (works without the live grader)"):
        st.caption("Fills the boxes with saved dataset sample answers, so saved model output can be shown offline.")
        st.button("Fill with sample answers", on_click=fill_demo, args=(aid, qs))
    b = st.columns([1, 4, 1.6])
    b[0].button("Cancel", on_click=go, kwargs={"v_mode": "course", "v_course": c["id"]})
    if not b[2].button("Submit Assessment", type="primary"):
        return
    answers = [st.session_state.get(f"ans_{aid}_{i}", "").strip() for i in range(len(qs))]
    if not any(answers):
        st.warning("Answer at least one question before submitting.")
        return
    results = []
    with st.spinner("Grading your answers..."):
        for q, ans in zip(qs, answers):
            if ans:
                r = grade_answer(c, q, ans)
            else:
                r = {"label": "incorrect", "score": 0.0, "feedback": "No answer submitted.", "mode": "blank"}
            results.append({"qid": q["id"], "question": q["question"], "answer": ans, **r})
    att = {"id": uuid.uuid4().hex[:8], "student": STUDENT["email"], "course_id": c["id"], "assessment_id": aid,
           "title": a["title"], "date": datetime.now().strftime("%b %d, %Y"), "ts": time.time(),
           "results": results, "reviewed": False, "review": {}}
    jsave("attempts.json", attempts() + [att])
    go(v_mode="result", v_attempt=att["id"])
    st.rerun()


# ---------- results ----------
def breakdown_html(a):
    rows = ""
    for i, r in enumerate(a["results"]):
        rv = a.get("review", {}).get(str(i))
        sc = eff_score(a, i)
        lab = r["label"]
        score_txt = "" if sc is None else f" ({sc:.1f}/1.0)"
        fb = esc(r["feedback"])
        if rv:
            fb += f"<br><b>Teacher:</b> {esc(rv.get('comment', '')) or 'Reviewed'}"
        rows += (f"<tr><td>Q{i + 1}</td><td>{esc(r['question'])}<br><i style='color:#6b7080'>Your answer: {esc(r['answer']) or '—'}</i></td>"
                 f"<td>{label_pill(lab)}<br>{score_txt}</td><td>{fb}</td></tr>")
    return f"<table class='bd'><tr><th>#</th><th>Question</th><th>Label</th><th>Feedback</th></tr>{rows}</table>"


def result_page(att_id):
    a = next((x for x in attempts() if x["id"] == att_id), None)
    if not a:
        st.error("Result not found.")
        return
    p = total_pct(a)
    banner("Assessment Results", f"Here are your results for {a['title']}", "✅")
    c1, c2 = st.columns([3, 1])
    c1.markdown(f"**Overall Performance**  \n## {'—' if p is None else str(p) + '%'}" + bar(p), unsafe_allow_html=True)
    c2.markdown("**Label**  \n" + pill(verdict(p), "#16a34a" if (p or 0) >= 65 else "#d97706"), unsafe_allow_html=True)
    if any(r["mode"] == "offline" for r in a["results"]):
        st.warning("Some answers could not be graded because the grader was offline.")
    if a.get("reviewed"):
        st.success("A teacher has reviewed this assessment. Scores below include their changes.")
    else:
        st.caption("AI-suggested grades. A teacher may review them.")
    st.markdown("#### Question Breakdown")
    st.markdown(breakdown_html(a), unsafe_allow_html=True)
    b = st.columns([1, 1, 4])
    b[0].button("Back to course", on_click=go, kwargs={"v_mode": "course", "v_course": a["course_id"],
                                                         "nav_student": S_NAV[1]})
    b[1].button("Retake", on_click=start, args=(a["assessment_id"],))


# ---------- assessments page + practice ----------
def practice():
    st.caption("Type any question and your answer. It is graded live and is not saved. "
               "Retrieval uses the chosen course's graded answers.")
    c = st.selectbox("Course", courses(), format_func=lambda x: x["title"], key="pr_course")
    q = st.text_area("Your question", key="pr_q", height=90)
    ref = st.text_area("Reference answer (optional)", key="pr_ref", height=90,
                       help="With a reference the grader is more reliable. Without one it uses its own knowledge.")
    ans = st.text_area("Type your answer", key="pr_a", height=140, max_chars=500)
    if st.button("Grade my answer", type="primary", key="pr_go"):
        if not q.strip() or not ans.strip():
            st.warning("Type both a question and an answer.")
        elif not grader_url():
            st.error("Grading your own question needs the live grader. Add its URL under Demo settings in the sidebar.")
        else:
            with st.spinner("Grading..."):
                r = grade_answer(c, {"question": q.strip(), "reference": ref.strip()}, ans)
            with st.container(border=True):
                st.markdown(label_pill(r["label"]) + f"  Score: {r['score'] if r['score'] is not None else '—'}",
                            unsafe_allow_html=True)
                st.write(r["feedback"])
                st.caption("AI suggestion only.")


def assessments_page():
    st.markdown("## Assessments")
    t = st.tabs(["Assigned assessments", "Practice: type your own question"])
    with t[0]:
        for c in courses():
            st.markdown(f"##### {c['icon']} {c['title']}")
            assessment_rows(c["id"], "pg")
    with t[1]:
        practice()


def performance():
    st.markdown("## My Performance")
    atts = my_attempts()
    if not atts:
        st.info("Complete an assessment to see your performance here.")
        return
    df = pd.DataFrame([{"Course": course_by_id(a["course_id"])["title"], "Assessment": a["title"], "Date": a["date"],
                        "Score %": total_pct(a), "Reviewed": "Yes" if a.get("reviewed") else "No", "id": a["id"]}
                       for a in atts])
    cols = st.columns(3)
    stat(cols[0], "📝", "Attempts", len(df))
    stat(cols[1], "⭐", "Average Score", f"{df['Score %'].mean():.1f}%" if df["Score %"].notna().any() else "—")
    stat(cols[2], "🏆", "Best Score", f"{df['Score %'].max():.1f}%" if df["Score %"].notna().any() else "—")
    chart = df.assign(Attempt=[f"#{i + 1} {r.Course[:14]}" for i, r in enumerate(df.itertuples())]).set_index("Attempt")["Score %"]
    st.bar_chart(chart)
    st.dataframe(df.drop(columns="id"), width="stretch", hide_index=True)
    pick = st.selectbox("Open a result", df["id"], format_func=lambda i: f"{df[df.id == i].iloc[0]['Course']} · {df[df.id == i].iloc[0]['Date']}")
    st.button("View result", on_click=go, kwargs={"v_mode": "result", "v_attempt": pick})


def render(nav):
    mode = st.session_state.get("v_mode")
    if mode == "take" and st.session_state.get("v_aid"):
        return take(st.session_state["v_aid"])
    if mode == "result" and st.session_state.get("v_attempt"):
        return result_page(st.session_state["v_attempt"])
    c = course_by_id(st.session_state.get("v_course"))
    if mode == "course" and c:
        return course_detail(c)
    {S_NAV[0]: dashboard, S_NAV[1]: my_courses, S_NAV[2]: assessments_page, S_NAV[3]: performance}[nav]()
