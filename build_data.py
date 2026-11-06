"""Build data/question_bank.json from your repo's processed data + saved model results.

Usage:  python build_data.py path/to/LLM-Explainable-ASAG-main
Uses the saved ColBERT / k=5 / Llama 3 8B results, so the website can run in demo mode
(no GPU) and still show real model output for every dataset question.
"""
import ast, hashlib, json, sys
from pathlib import Path
import pandas as pd

REPO = Path(sys.argv[1] if len(sys.argv) > 1 else "LLM-Explainable-ASAG-main")
OUT = Path(__file__).parent / "data" / "question_bank.json"
RES = REPO / "results_diff_configs"
FILES = {
    "SAF": ["saf_ua_colbert_k5_llama3_8b.csv", "saf_uq_colbert_k5_llama3_8b.csv"],
    "EngSAF": ["engsaf_ua_colbert_k5_llama3_8b.csv", "engsaf_uq_colbert_k5_llama3_8b.csv"],
}
DEFAULT_COURSE = {"SAF": "comm-networks", "EngSAF": "engineering"}
# EngSAF has no course column. To split it into courses, add keyword rules, e.g.
#   COURSE_RULES = {"operating-systems": ["page table", "fork", "kernel", "deadlock"]}
# and add a matching course (same id) in courses.json.
COURSE_RULES = {}
LABELS = ["correct", "partially correct", "incorrect"]


def clean_ref(x):
    x = str(x)
    if x.startswith("["):
        try:
            return "\n".join(ast.literal_eval(x))
        except Exception:
            pass
    return x


def num(x):
    try:
        return round(float(x), 2)
    except Exception:
        return None


def course_for(ds, question):
    q = question.lower()
    for cid, words in COURSE_RULES.items():
        if any(w in q for w in words):
            return cid
    return DEFAULT_COURSE[ds]


def pick_samples(g, n=4):
    g = g[g["pred_label"].isin(LABELS) & g["label"].isin(LABELS)]
    chosen = []
    for lab in LABELS:                      # one of each human grade first
        r = g[g["label"] == lab].head(1)
        chosen += r.to_dict("records")
    for r in g.to_dict("records"):          # then fill up
        if len(chosen) >= n:
            break
        if r not in chosen:
            chosen.append(r)
    return [{
        "student": str(r["student"]), "label": r["label"], "score": num(r["score"]),
        "feedback": str(r["feedback"]), "pred_label": r["pred_label"],
        "pred_score": num(r["pred_score"]), "pred_feedback": str(r["pred_feedback"]),
    } for r in chosen[:n]]


bank = {}
for ds, files in FILES.items():
    df = pd.concat([pd.read_csv(RES / f).fillna("") for f in files], ignore_index=True)
    for question, g in df.groupby("question", sort=False):
        samples = pick_samples(g)
        if not samples:
            continue
        cid = course_for(ds, question)
        bank.setdefault(cid, []).append({
            "id": ds.lower() + "-" + hashlib.md5(question.encode()).hexdigest()[:8],
            "dataset": ds, "source": "dataset", "question": question,
            "reference": clean_ref(g.iloc[0]["reference"]), "samples": samples,
        })

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(bank, ensure_ascii=False, indent=1))
for cid, qs in bank.items():
    print(f"{cid}: {len(qs)} questions")
print("Wrote", OUT)
