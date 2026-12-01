import sys
from pathlib import Path

from main.embeddings.embeddings_generator import EmbeddingGenerator
from main.ingestion.chunker import chunk_text
from main.ingestion.document_cleaner import clean_text
from main.ingestion.ingestion_pipeline import IngestionPipeline
from main.retrieval.retriever import Retriever
from main.retrieval.vector_store import SimpleVectorStore


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_FILE = (
    PROJECT_ROOT / "data" / "sample_documents" / "sample_notes.txt"
)

# Use a file passed on the command line, otherwise the sample file.
file_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE


# --------------------------------------------------
# Experiment 1: how chunk size changes the number of chunks
# --------------------------------------------------

print("\n===== EXPERIMENT 1: chunk size vs number of chunks =====")

text = clean_text(file_path.read_text(encoding="utf-8"))
print(f"Cleaned text length: {len(text)} characters")

for chunk_size, overlap in [(200, 40), (500, 100), (800, 150)]:
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    print(f"chunk_size={chunk_size:>4}, overlap={overlap:>3} -> {len(chunks)} chunks")


# --------------------------------------------------
# Experiment 2: see the overlap between neighbouring chunks
# --------------------------------------------------

print("\n===== EXPERIMENT 2: overlap =====")

chunks = chunk_text(text, chunk_size=300, overlap=60)

for first, second in zip(chunks[:2], chunks[1:3]):
    print("END of chunk   :", "..." + first[-80:])
    print("START of next  :", second[:80] + "...")
    print()


# --------------------------------------------------
# Experiment 3: run the full ingestion pipeline
# --------------------------------------------------

print("===== EXPERIMENT 3: full ingestion =====")

embedder = EmbeddingGenerator()
store = SimpleVectorStore()

pipeline = IngestionPipeline(embedder, store, chunk_size=300, overlap=60)
summary = pipeline.ingest_file(file_path)

print(f"Source     : {summary['source']}")
print(f"Pages      : {summary['pages']}")
print(f"Chunks     : {summary['chunks']}")
print(f"Vectors    : {len(store.records)}")
print(f"Vector dim : {store.records[0]['vector'].shape}")
print(f"Metadata   : {store.records[0]['metadata']}")


# --------------------------------------------------
# Experiment 4: can the ingested data be retrieved?
# --------------------------------------------------

print("\n===== EXPERIMENT 4: retrieval test =====")

retriever = Retriever(embed_query=embedder.embed, vector_store=store)

for question in [
    "How do I stop a model from overfitting?",
    "What does the learning rate do?",
]:
    print(f"\nQuestion: {question}")

    for result in retriever.retrieve(question, top_k=2):
        print(
            f"  {result['similarity']:.3f} | "
            f"{result['metadata']['chunk_id']} | "
            f"{result['text'][:90]}..."
        )