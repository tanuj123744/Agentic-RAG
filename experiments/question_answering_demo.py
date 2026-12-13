from pathlib import Path

from main.embeddings.embeddings_generator import EmbeddingGenerator
from main.generation.llm_client import LLMClient
from main.generation.prompt_builder import build_context, build_prompt
from main.generation.RAG_pipeline import RAGPipeline
from main.ingestion.ingestion_pipeline import IngestionPipeline
from main.retrieval.retriever import Retriever
from main.retrieval.vector_store import SimpleVectorStore
from main.utils.validation import InvalidQueryError, validate_query


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_FILE = PROJECT_ROOT / "data" / "sample_documents" / "sample_notes.txt"

# --------------------------------------------------
# Experiment 1: query validation
# --------------------------------------------------

print("\n===== EXPERIMENT 1: query validation =====")

for raw in ["", "   ", "hi", "???", "What   is\n overfitting?", "x" * 1200]:
    try:
        cleaned = validate_query(raw)
        print(f"ACCEPTED  {raw[:30]!r:<35} -> {cleaned!r}")
    except InvalidQueryError as error:
        print(f"REJECTED  {raw[:30]!r:<35} -> {error}")

# --------------------------------------------------
# Experiment 2: asking before any document is ingested
# --------------------------------------------------

print("\n===== EXPERIMENT 2: empty knowledge base =====")

embedder = EmbeddingGenerator()
store = SimpleVectorStore()
retriever = Retriever(embed_query=embedder.embed, vector_store=store)

llm = LLMClient()
rag = RAGPipeline(retriever, llm=llm, top_k=3)

response = rag.ask("What is overfitting?")
print("status :", response["status"])
print("answer :", response["answer"])   # the LLM was never called


# --------------------------------------------------
# Experiment 3: the exact prompt the LLM receives
# --------------------------------------------------

print("\n===== EXPERIMENT 3: prompt preview =====")

IngestionPipeline(embedder, store).ingest_file(SAMPLE_FILE)
print(f"Chunks stored: {len(store.records)}")

question = "How can I reduce overfitting?"
results = retriever.retrieve(question, top_k=2)
system_prompt, user_prompt = build_prompt(question, build_context(results))

print("--- SYSTEM PROMPT ---")
print(system_prompt)
print("--- USER PROMPT ---")
print(user_prompt)


# --------------------------------------------------
# Experiment 4: relevant vs off-topic questions
# --------------------------------------------------

print("\n===== EXPERIMENT 4: full question answering =====")

ok, message = llm.check_connection()
print("LLM check:", message)

if not ok:
    print("Skipping generation. Start Ollama and run again.")

else:
    for question in [
        "How can I reduce overfitting?",
        "Who won the 2018 FIFA World Cup?",
    ]:
        # Print raw similarities first so you can see why a question is
        # answered or filtered out.
        scores = [r["similarity"] for r in retriever.retrieve(question, top_k=3)]
        print(f"\nQuestion    : {question}")
        print(f"Similarities: {[round(s, 3) for s in scores]}")

        response = rag.ask(question)
        print(f"Status      : {response['status']}")
        print(f"Timings     : {response['timings']}")
        print(f"Answer      : {response['answer']}")