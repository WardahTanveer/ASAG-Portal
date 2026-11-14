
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
# Embedding index cache
# --------------------------------------------------

# Cache format:
# {
#     resolved_path: {
#         "mtime": file_modification_time,
#         "embeddings": ...,
#         "entries": [...]
#     }
# }

loaded_indexes = {}


def load_index(index_metadata):
    """
    Load an embedding index from its database metadata.

    The supplied path must resolve to a file inside EMBEDDINGS_DIR.
    Loaded indexes are cached to avoid repeatedly reading large files.
    """

    index_name = index_metadata.get("name")
    index_version = index_metadata.get("version")
    embedding_path = index_metadata.get("embedding_path")

    if not isinstance(embedding_path, str) or not embedding_path.strip():
        raise ValueError("Index embedding path is missing.")

    path = Path(embedding_path)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    path = path.resolve()
    allowed_directory = EMBEDDINGS_DIR.resolve()

    if not path.is_relative_to(allowed_directory):
        raise ValueError(
            f"Index path is outside the embeddings directory: {path}"
        )

    if not path.is_file():
        raise FileNotFoundError(
            f"Embedding file not found for index {index_name}: {path}"
        )

    modified_time = path.stat().st_mtime

    # Reuse the cached index if the file has not changed.
    cached = loaded_indexes.get(str(path))

    if cached and cached["mtime"] == modified_time:
        return cached

    print(
        f"\nLoading index: {index_name} ({index_version})"
    )

    data = torch.load(
        path,
        map_location="cpu",
        weights_only=False
    )

    if "embeddings" not in data or "entries" not in data:
        raise ValueError(
            f"Invalid embedding file format: {path}"
        )

    index_data = {
        "mtime": modified_time,
        "embeddings": data["embeddings"],
        "entries": data["entries"],
    }

    if len(index_data["embeddings"]) != len(index_data["entries"]):
        raise ValueError(
            f"Embedding and entry counts do not match for {index_name}."
        )

    loaded_indexes[str(path)] = index_data

    print("Documents:", len(index_data["entries"]))
    print("Embeddings:", len(index_data["embeddings"]))
    print("First embedding shape:", index_data["embeddings"][0].shape)

    return index_data


# --------------------------------------------------
# Jina-ColBERT Retriever
# --------------------------------------------------

def search_index(index_metadata, query, k=DEFAULT_K):
    """
    Retrieve the top-k candidates from one selected index.
    """

    index_data = load_index(index_metadata)

    embeddings = index_data["embeddings"]
    entries = index_data["entries"]

    if len(entries) == 0:
        return []

    k = min(int(k), MAX_K, len(entries))

    if k < 1:
        return []

    query_embedding = model.encode_query([query])

    # Match the saved document embedding dtype.
    query_embedding = [
        embedding.to(dtype=embeddings[0].dtype)
        for embedding in query_embedding
    ]

    scores = model.similarity(
        query_embedding,
        embeddings
    )

    top_scores, top_indices = torch.topk(
        scores[0],
        k=k
    )

    results = []

    for rank, (score, idx) in enumerate(
        zip(top_scores, top_indices),
        start=1
    ):

        pid = idx.item()

        results.append({
            "text": entries[pid],
            "pid": pid,
            "rank": rank,
            "score": float(score.item()),
            "index_id": index_metadata.get("id"),
            "index_name": index_metadata.get("name"),
            "index_version": index_metadata.get("version"),
        })

    return results


def search_selected_indexes(indexes, query, k=DEFAULT_K):
    """
    Retrieve from all selected indexes, merge the candidates,
    and return one global top-k list.
    """

    if not isinstance(indexes, list) or not indexes:
        raise ValueError(
            "At least one retrieval index must be selected."
        )

    candidates = []

    for index_metadata in indexes:

        if not isinstance(index_metadata, dict):
            raise ValueError("Invalid index metadata.")

        retrieved = search_index(
            index_metadata=index_metadata,
            query=query,
            k=k
        )

        candidates.extend(retrieved)

    if not candidates:
        raise ValueError(
            "No retrieval candidates were found in the selected indexes."
        )

    # Similarity scores come from the same Jina-ColBERT model,
    # so candidates can be ranked together.
    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    # Keep one shared top-k, not k results per index.
    final_results = candidates[:k]

    for rank, item in enumerate(final_results, start=1):
        item["rank"] = rank

    return final_results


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
    indexes,
    k=DEFAULT_K
):

    if not student_answer.strip():
        return {
            "label": "incorrect",
            "score": 0.0,
            "feedback": "No answer was provided for this question.",
            "examples": [],
        }

    # Retrieve one shared set of examples from all selected indexes.
    retrieved = search_selected_indexes(
        indexes=indexes,
        query=student_answer,
        k=k
    )

    similar_scored_examples = "\n\n".join(
        (
            f"Example {i + 1} "
            f"[Source: {item['index_name']} "
            f"{item['index_version']}]:\n"
            f"{item['text']}"
        )
        for i, item in enumerate(retrieved)
    )

    # Generate grading prediction.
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
        retriever="Jina-ColBERT v2",
        cached_indexes=len(loaded_indexes)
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

        indexes = data.get("indexes")
        k = data.get("k", DEFAULT_K)

        if not all(
            isinstance(value, str) and value.strip()
            for value in [question, reference_answer]
        ):
            return jsonify(
                error="Question and reference answer are required."
            ), 400

        if not isinstance(student_answer, str):
            return jsonify(error="Student answer must be a string."), 400

        if not isinstance(indexes, list) or not indexes:
            return jsonify(
                error="At least one retrieval index must be selected."
            ), 400

        try:
            k = int(k)
        except (TypeError, ValueError):
            return jsonify(error="k must be an integer."), 400

        if k < 1 or k > MAX_K:
            return jsonify(
                error=f"k must be between 1 and {MAX_K}."
            ), 400

        result = grade_student_answer(
            question=question,
            reference_answer=reference_answer,
            student_answer=student_answer,
            indexes=indexes,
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
    print("Retriever: Jina-ColBERT v2")
    print("Port:", PORT)

    print("\nStarting Flask server...")

    app.run(
        host="127.0.0.1",
        port=PORT,
        use_reloader=False
    )
