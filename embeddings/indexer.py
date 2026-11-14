
import time
from pathlib import Path

import pandas as pd
import torch
from sentence_transformers import MultiVectorEncoder


# --------------------------------------------------
# Configuration
# --------------------------------------------------

DATASET = "EngSAF"  # "SAF" or "EngSAF"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = Path(__file__).resolve().parent

DATASET_PATHS = {
    "SAF": PROJECT_ROOT / "data/processed/SAF/saf_train.csv",
    "EngSAF": PROJECT_ROOT / "data/processed/EngSAF/engsaf_train.csv",
}


# --------------------------------------------------
# Environment
# --------------------------------------------------

print("Python:", __import__("sys").version)
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())

if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))


# --------------------------------------------------
# Load Jina-ColBERT v2
# --------------------------------------------------

print("\nLoading Jina-ColBERT v2...")

model = MultiVectorEncoder(
    "jinaai/jina-colbert-v2",
    trust_remote_code=True
)

print("Jina-ColBERT v2 loaded successfully!")


# --------------------------------------------------
# Create indexed entries
# --------------------------------------------------

def create_entry(row):
    return (
        f'Input: {{"question": "{row["question"]}", '
        f'"student": "{row["student"]}", '
        f'"reference": "{row["reference"]}"}} '
        f'Output: {{"label": "{row["label"]}", '
        f'"numeric_score": {row["score"]}, '
        f'"feedback": "{row["feedback"]}"}}'
    )


# --------------------------------------------------
# Process both datasets
# --------------------------------------------------

for DATASET in ["SAF", "EngSAF"]:

    dataset_path = DATASET_PATHS[DATASET]

    print("\n" + "=" * 60)
    print(f"PROCESSING DATASET: {DATASET}")
    print("=" * 60)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    df = pd.read_csv(dataset_path)

    print("Number of rows:", len(df))
    print("Columns:", df.columns.tolist())

    # Create indexed entries
    df["Entry"] = df.apply(create_entry, axis=1)
    entries = df["Entry"].tolist()

    if not entries:
        raise ValueError(f"No entries found in {DATASET} dataset.")

    print("Number of entries:", len(entries))
    print("\nFirst entry:\n")
    print(entries[0])

    # Generate embeddings
    print(f"\nEncoding full {DATASET} corpus...")

    start = time.time()

    embeddings = model.encode_document(entries)

    elapsed = time.time() - start

    print(f"\nEncoding completed in {elapsed:.2f} seconds.")
    print(f"Average time per document: {elapsed / len(entries):.4f} s")
    print("Number of embeddings:", len(embeddings))
    print("First embedding shape:", embeddings[0].shape)

    # Save embedding artifact
    output_path = OUTPUT_DIR / f"jina_{DATASET.lower()}_embeddings.pt"

    torch.save(
        {
            "dataset": DATASET,
            "embeddings": embeddings,
            "entries": entries,
        },
        output_path
    )

    size_mb = output_path.stat().st_size / (1024 ** 2)

    print("\nSaved:", output_path)
    print(f"File size: {size_mb:.2f} MB")