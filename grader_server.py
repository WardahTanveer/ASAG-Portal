
import torch
import dspy

from pathlib import Path
from flask import Flask, request, jsonify
from sentence_transformers import MultiVectorEncoder
from typing import Literal


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

DATASETS = ["SAF", "EngSAF"]

MODEL_NAME = "qwen2.5:7b-instruct"
OLLAMA_URL = "http://127.0.0.1:11434"

DEFAULT_K = 5
MAX_K = 100

PORT = 8000


# --------------------------------------------------
# Load Jina-ColBERT v2
# --------------------------------------------------

print("Loading Jina-ColBERT v2...")

model = MultiVectorEncoder(
    "jinaai/jina-colbert-v2",
    trust_remote_code=True
)

print("Jina-ColBERT v2 loaded successfully!")


# --------------------------------------------------
# Load saved embeddings
# --------------------------------------------------

print("\nLoading saved Jina-ColBERT embeddings...")

embeddings = {}
collections = {}

for dataset in DATASETS:

    embedding_path = (
        EMBEDDINGS_DIR /
        f"jina_{dataset.lower()}_embeddings.pt"
    )

    if not embedding_path.exists():
        raise FileNotFoundError(
            f"Embedding file not found: {embedding_path}"
        )

    print(f"\nLoading {dataset}...")

    data = torch.load(
        embedding_path,
        map_location="cpu",
        weights_only=False
    )

    embeddings[dataset] = data["embeddings"]
    collections[dataset] = data["entries"]

    print("Documents:", len(collections[dataset]))
    print("Embeddings:", len(embeddings[dataset]))
    print("First embedding shape:", embeddings[dataset][0].shape)

print("\nAll embedding collections loaded!")


# --------------------------------------------------
# Jina-ColBERT Retriever
# --------------------------------------------------

def search(dataset, query, k=DEFAULT_K):
    if dataset not in embeddings:
        raise ValueError(f"Unknown dataset: {dataset}")

    k = min(int(k), MAX_K, len(collections[dataset]))

    if k < 1:
        raise ValueError("No indexed examples available.")

    query_embedding = model.encode_query([query])

    query_embedding = [
        embedding.to(dtype=embeddings[dataset][0].dtype)
        for embedding in query_embedding
    ]

    print("\n--- RETRIEVAL DTYPE DEBUG ---")
    print("Query embedding type:", type(query_embedding))

    if isinstance(query_embedding, list):
        print("Query item type:", type(query_embedding[0]))
        print("Query dtype:", query_embedding[0].dtype)
        print("Query shape:", query_embedding[0].shape)
    else:
        print("Query dtype:", query_embedding.dtype)
        print("Query shape:", query_embedding.shape)

    print("Document embedding type:", type(embeddings[dataset]))
    print("Document dtype:", embeddings[dataset][0].dtype)
    print("Document shape:", embeddings[dataset][0].shape)

    print("--- END DEBUG ---")

    scores = model.similarity(
        query_embedding,
        embeddings[dataset]
    )

    top_scores, top_indices = torch.topk(scores[0], k=k)

    topk = []

    for rank, (score, idx) in enumerate(
        zip(top_scores, top_indices),
        start=1
    ):
        pid = idx.item()
        topk.append({
            "text": collections[dataset][pid],
            "pid": pid,
            "rank": rank,
            "score": score.item()
        })

    return topk


# --------------------------------------------------
# Grading Signature
# --------------------------------------------------

class AutomaticStudentAnswerScoring(dspy.Signature):
    """
    Score a student's answer against a reference answer.

    Use the similar scored examples as context for understanding
    grading patterns. Do not copy their labels, scores, or feedback
    directly; evaluate the current student answer independently.

    Grading criteria:
    - Correct: The student's answer demonstrates a clear understanding
      of the core concept and addresses the key points accurately.
      Minor errors are acceptable.
    - Partially correct: The student's answer demonstrates some
      understanding but misses key points or contains notable
      inaccuracies.
    - Incorrect: The student's answer fails to demonstrate an
      understanding of the core concept or is largely inaccurate.
    """

    question: str = dspy.InputField(
        desc="The question posed to the student."
    )

    reference_answer: str = dspy.InputField(
        desc="The reference answer used to assess correctness."
    )

    similar_scored_examples: str = dspy.InputField(
        desc=(
            "Previously graded similar student answers, including "
            "their labels, scores, and feedback. Use these examples "
            "only as grading context."
        )
    )

    student_answer: str = dspy.InputField(
        desc="The student's answer to grade."
    )

    label: Literal[
        "correct",
        "partially correct",
        "incorrect"
    ] = dspy.OutputField(
        desc="The grading label."
    )

    numeric_score: float = dspy.OutputField(
        desc="A grading score from 0 to 1."
    )

    feedback: str = dspy.OutputField(
        desc="A concise explanation supporting the assigned label and score."
    )


# --------------------------------------------------
# Initialize Qwen through Ollama
# --------------------------------------------------

print("\nInitializing Qwen through Ollama...")

llm = dspy.LM(
    f"ollama_chat/{MODEL_NAME}",
    api_base=OLLAMA_URL,
    temperature=0.0,
    max_tokens=8192
)

adapter = dspy.JSONAdapter()

predictor = dspy.Predict(
    AutomaticStudentAnswerScoring
)

print("DSPy grading predictor initialized!")


# --------------------------------------------------
# RAG Grader
# --------------------------------------------------

def grade_student_answer(
    question,
    reference_answer,
    student_answer,
    dataset="SAF",
    k=DEFAULT_K
):

    # Retrieve similar scored examples
    retrieved = search(
        dataset=dataset,
        query=student_answer,
        k=k
    )

    similar_scored_examples = "\n\n".join(
        f"Example {i + 1}:\n{item['text']}"
        for i, item in enumerate(retrieved)
    )

    # Generate grading prediction
    with dspy.context(
        lm=llm,
        adapter=adapter
    ):
        scoring = predictor(
            question=question,
            reference_answer=reference_answer,
            student_answer=student_answer,
            similar_scored_examples=similar_scored_examples
        )

    return {
        "label": scoring.label,
        "score": float(scoring.numeric_score),
        "feedback": scoring.feedback,
        "examples": retrieved
    }


# --------------------------------------------------
# Flask API
# --------------------------------------------------

app = Flask(__name__)


@app.get("/health")
def health():

    return jsonify(
        status="ok",
        model=MODEL_NAME,
        datasets=DATASETS
    )


@app.post("/grade")
def grade():

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify(error="Invalid JSON request."), 400

        question = data.get("question")
        reference_answer = data.get("reference_answer")
        student_answer = data.get("student_answer")

        dataset = data.get("dataset", "SAF")
        k = data.get("k", DEFAULT_K)

        if not all(
            isinstance(value, str) and value.strip()
            for value in [question, reference_answer, student_answer]
        ):
            return jsonify(
                error="Question, reference answer and student answer are required."
            ), 400

        if dataset not in DATASETS:
            return jsonify(
                error=f"Unknown dataset: {dataset}"
            ), 400

        try:
            k = int(k)
        except (TypeError, ValueError):
            return jsonify(error="k must be an integer."), 400

        if k < 1:
            return jsonify(error="k must be at least 1."), 400

        result = grade_student_answer(
            question=question,
            reference_answer=reference_answer,
            student_answer=student_answer,
            dataset=dataset,
            k=k
        )

        return jsonify(result)

    except Exception as e:

        app.logger.exception("Grading request failed.")

        return jsonify(
            error=str(e)
        ), 500


# --------------------------------------------------
# Run Server
# --------------------------------------------------

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("ASAG GRADER SERVER")
    print("=" * 60)

    print("Model:", MODEL_NAME)
    print("Datasets:", DATASETS)
    print("Port:", PORT)

    print("\nStarting Flask server...")

    app.run(
        host="127.0.0.1",
        port=PORT,
        use_reloader=False
    )