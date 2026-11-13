"""Shared data, grading and UI helpers."""
import html
import json
import os
from pathlib import Path

import requests
import streamlit as st

ROOT = Path(__file__).parent
DATA = ROOT / "data"
LABELS = ["correct", "partially correct", "incorrect"]
LABEL_COLOR = {"correct": "#16a34a", "partially correct": "#d97706", "incorrect": "#dc2626", "not graded": "#6b7280"}
STUDENT = {"name": "Student", "email": "student@uni.edu"}
NO_REF = "No reference answer was provided. Judge the answer using your own knowledge of the topic."
S_NAV = ["🏠 Dashboard", "📖 My Courses", "📝 Assessments", "📊 My Performance"]
T_NAV = ["🏠 Overview", "📝 Assessments", "🗂 Question Bank", "📚 Course Materials", "✅ Submissions"]


# ---------- storage ----------
def jload(name, default):
    p = DATA / name
    return json.loads(p.read_text()) if p.exists() else default


def jsave(name, obj):
    DATA.mkdir(exist_ok=True)
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1))


@st.cache_data
def _courses_base():
    return json.loads((ROOT / "courses.json").read_text(encoding="utf-8"))


@st.cache_data
def bank():
    return json.loads((DATA / "question_bank.json").read_text(encoding="utf-8"))


def courses():
    extra, out = jload("materials.json", {}), []
    for c in _courses_base():
        c, e = dict(c), extra.get(c["id"], {})
        c["lectures"] = c.get("lectures", []) + e.get("lectures", [])
        c["study_material"] = c.get("study_material", []) + e.get("study_material", [])
        out.append(c)
    return out


def course_by_id(cid):
    return next((c for c in courses() if c["id"] == cid), None)


def questions(cid):
    return bank().get(cid, []) + jload("custom_questions.json", {}).get(cid, [])


def question_by_id(qid):
    for cid in [c["id"] for c in courses()]:
        for q in questions(cid):
            if q["id"] == qid:
                return q


def assessments():
    a = jload("assessments.json", None)
    if a is None:  # seed one assessment per course from the dataset questions
        a = []
        for c in courses():
            ids = [q["id"] for q in bank().get(c["id"], []) if q.get("samples")][:3]
            if ids:
                a.append({"id": c["id"] + "-a1", "course_id": c["id"], "title": "Assessment 1",
                          "minutes": 30, "question_ids": ids, "published": True})
        jsave("assessments.json", a)
    return a


def attempts():
    return jload("attempts.json", [])


def my_attempts():
    return [a for a in attempts() if a["student"] == STUDENT["email"]]


def eff_score(a, i):
    rv = a.get("review", {}).get(str(i))
    return rv["score"] if rv else a["results"][i]["score"]


def total_pct(a):
    v = [eff_score(a, i) for i in range(len(a["results"]))]
    v = [x for x in v if x is not None]
    return round(100 * sum(v) / len(v), 1) if v else None


def verdict(p):
    return "—" if p is None else "Excellent" if p >= 85 else "Good" if p >= 65 else "Fair" if p >= 40 else "Needs work"


# ---------- grading ----------
def grader_url():
    return (st.session_state.get("grader_url") or os.getenv("GRADER_URL", "")).strip()


def to_float(x):
    try:
        return float(x)
    except Exception:
        return None


def call_grader(course, q, answer):
    payload = {"dataset": course["dataset"], "k": 5, "question": q["question"],
               "reference_answer": q.get("reference") or NO_REF, "student_answer": answer,
               "extra_examples": q.get("examples", [])}
    r = requests.post(grader_url().rstrip("/") + "/grade", json=payload, timeout=180)
    r.raise_for_status()
    return r.json()


def grade_answer(course, q, answer):
    """Live grader first, then saved model output for dataset sample answers, else 'not graded'."""
    answer = answer.strip()
    if grader_url():
        try:
            r = call_grader(course, q, answer)
            return {"label": r["label"], "score": to_float(r["score"]), "feedback": r["feedback"],
                    "mode": "live", "examples": r.get("examples", [])}
        except Exception:
            pass
    for s in q.get("samples", []):
        if s["student"].strip()[:500] == answer:
            return {"label": s["pred_label"], "score": to_float(s["pred_score"]),
                    "feedback": s["pred_feedback"], "mode": "saved"}
    return {"label": "not graded", "score": None, "mode": "offline",
            "feedback": "The grader is offline, so this answer could not be graded."}


# ---------- navigation ----------
def go(**kw):
    st.session_state.update(kw)


def reset_view():
    for k in ("v_mode", "v_course", "v_aid", "v_attempt"):
        st.session_state[k] = None


# ---------- UI helpers ----------
def esc(s):
    return html.escape(str(s))


CSS = """<style>
header[data-testid="stHeader"]{background:transparent}
#MainMenu,footer{visibility:hidden}
.block-container{padding-top:1.5rem;max-width:1150px}
[data-testid="stSidebar"]{border-right:1px solid #e8e6fb}
[data-testid="stSidebar"] div[role="radiogroup"] label>div:first-child{display:none}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:9px 14px;border-radius:10px;width:100%}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:#ece9ff;color:#5b4fd6;font-weight:600}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:14px;border-color:#e8e6fb;background:#fff}
.logo{font-size:1.25rem;padding:4px 6px 14px}
.banner{background:linear-gradient(90deg,#5b4fd6,#8b7cf6);color:#fff;border-radius:16px;padding:26px 32px;
 display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}
.banner h2{margin:0 0 4px;color:#fff;font-size:1.7rem}.banner p{margin:0;opacity:.92}.banner .big{font-size:3.2rem}
.stat{background:#fff;border:1px solid #e8e6fb;border-radius:14px;padding:16px 18px;display:flex;gap:14px;align-items:center}
.stat .ic{font-size:1.6rem;background:#ece9ff;border-radius:12px;padding:8px 11px}
.stat .lb{font-size:.8rem;color:#6b7080}.stat .vl{font-size:1.6rem;font-weight:700}
.pill{display:inline-block;padding:3px 12px;border-radius:999px;font-size:.8rem;font-weight:600}
.timer{background:#ece9ff;color:#5b4fd6;border-radius:999px;padding:8px 14px;font-weight:700;text-align:center}
.bar{background:#e6e3fb;border-radius:99px;height:10px;overflow:hidden}.bar>div{background:#5b4fd6;height:10px}
.hero{background:#e9e6fd;border-radius:16px;padding:20px 26px;display:flex;gap:20px;align-items:center;margin-bottom:10px}
.hero .ic{font-size:2.6rem}.hero h2{margin:0}.hero p{margin:2px 0 0;color:#4b4f6b}
table.bd{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e8e6fb;border-radius:12px}
table.bd td,table.bd th{padding:12px 14px;border-bottom:1px solid #eeecfb;text-align:left;vertical-align:top;font-size:.92rem}
table.bd th{color:#6b7080;font-weight:600;background:#faf9ff}
</style>"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def banner(title, sub, emoji="📖"):
    st.markdown(f'<div class="banner"><div><h2>{esc(title)}</h2><p>{esc(sub)}</p></div><div class="big">{emoji}</div></div>',
                unsafe_allow_html=True)


def stat(col, icon, label, value):
    col.markdown(f'<div class="stat"><div class="ic">{icon}</div><div><div class="lb">{esc(label)}</div>'
                 f'<div class="vl">{esc(value)}</div></div></div>', unsafe_allow_html=True)


def pill(text, color="#5b4fd6"):
    return f'<span class="pill" style="background:{color}1f;color:{color}">{esc(text)}</span>'


def label_pill(label):
    return pill(label.title(), LABEL_COLOR.get(label, "#6b7280"))


def bar(pct):
    return f'<div class="bar"><div style="width:{max(0, min(100, pct or 0))}%"></div></div>'


def grader_box():
    with st.expander("Demo settings: grader connection"):
        st.text_input("Grader URL (Colab tunnel)", key="grader_url", placeholder="https://xxxx.trycloudflare.com")
        if st.button("Test connection", key="test_conn"):
            url = grader_url()
            if not url:
                st.info("No URL. Demo mode: saved model outputs for dataset sample answers only.")
            else:
                try:
                    requests.get(url.rstrip("/") + "/health", timeout=10).raise_for_status()
                    st.success("Live grader connected.")
                except Exception as e:
                    st.error(f"Not reachable: {type(e).__name__}")
