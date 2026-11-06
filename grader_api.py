# Run this as a cell in your Colab RAG notebook AFTER the cells that define
# DatasetJinaColBERT, AutomaticStudentAnswerScoring and JINA_URL, with the Jina retrieval
# server and Ollama (llama3:8b) already running.
import json, threading
import dspy
from flask import Flask, request, jsonify

MODEL_NAME = "llama3:8b"
LM = dspy.LM(f"ollama_chat/{MODEL_NAME}", api_base="http://127.0.0.1:11434",
             temperature=0.0, max_tokens=8192)
ADAPTER = dspy.JSONAdapter()
PREDICT = dspy.Predict(AutomaticStudentAnswerScoring)
SCORE = {"correct": 1.0, "partially correct": 0.5, "incorrect": 0.0}

app = Flask(__name__)


def format_example(e, question, reference):
    """Teacher-provided example for a new question, written like the indexed entries."""
    return ("Input: " + json.dumps({"question": question, "student_answer": e["student"],
                                    "reference_answer": reference}) +
            "\nOutput: " + json.dumps({"label": e["label"], "numeric_score": SCORE[e["label"]]}))


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/grade")
def grade():
    try:
        d = request.get_json(force=True)
        retrieved = DatasetJinaColBERT(d.get("dataset", "SAF"), int(d.get("k", 5)))(d["student_answer"]).passages
        manual = [format_example(e, d["question"], d["reference_answer"]) for e in d.get("extra_examples", [])]
        passages = manual + retrieved
        text = "\n\n".join(f"Example {i + 1}:\n{p}" for i, p in enumerate(passages))
        with dspy.context(lm=LM, adapter=ADAPTER):
            out = PREDICT(question=d["question"], reference_answer=d["reference_answer"],
                          student_answer=d["student_answer"], similar_scored_examples=text)
        return jsonify(label=out.label, score=float(out.numeric_score),
                       feedback=out.feedback, examples=passages)
    except Exception as e:
        return jsonify(error=str(e)), 500


threading.Thread(target=lambda: app.run(host="0.0.0.0", port=8000), daemon=True).start()
print("Grader API running on port 8000")

# ---- NEXT COLAB CELL (separate cell): start the tunnel, same commands as your jina_colbert_server notebook ----
# !wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
# !dpkg -i cloudflared-linux-amd64.deb
# !nohup cloudflared tunnel --url http://127.0.0.1:8000 > /content/grader_tunnel.log 2>&1 &
#
# ---- ONE MORE CELL: print the public URL (wait ~10 seconds first) ----
# !grep -o "https://[a-z0-9-]*\\.trycloudflare\\.com" /content/grader_tunnel.log | head -1
# Paste that URL into the website sidebar, then click "Test connection".
