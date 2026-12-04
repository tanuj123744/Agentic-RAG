from pathlib import Path

import streamlit as st

from main.embeddings.embeddings_generator import EmbeddingGenerator
from main.ingestion.ingestion_pipeline import IngestionPipeline
from main.retrieval.vector_store import SimpleVectorStore


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = PROJECT_ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Page configuration
# --------------------------------------------------
st.set_page_config(
    page_title="Agentic RAG Assistant",
    page_icon="📚",
    layout="wide"
)


# --------------------------------------------------
# Shared resources and session state
# --------------------------------------------------

@st.cache_resource(show_spinner="Loading embedding model...")
def get_embedding_generator():
    # Loaded once per server process, reused on every rerun.
    return EmbeddingGenerator()


def init_session_state():
    # Created once per browser session, survives reruns.
    if "vector_store" not in st.session_state:
        st.session_state.vector_store = SimpleVectorStore()

    if "processed_files" not in st.session_state:
        st.session_state.processed_files = {}


init_session_state()


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def save_uploaded_file(uploaded_file):
    # Path(...).name removes any folder parts from the file name.
    safe_name = Path(uploaded_file.name).name
    save_path = UPLOAD_DIR / safe_name
    save_path.write_bytes(uploaded_file.getbuffer())
    return save_path


def process_uploaded_files(uploaded_files):
    pipeline = IngestionPipeline(
        embedding_generator=get_embedding_generator(),
        vector_store=st.session_state.vector_store,
    )

    for uploaded_file in uploaded_files:

        file_key = f"{uploaded_file.name}-{uploaded_file.size}"

        # Do not process the same file twice.
        if file_key in st.session_state.processed_files:
            st.info(f"{uploaded_file.name} is already processed.")
            continue

        try:
            with st.spinner(f"Processing {uploaded_file.name}..."):
                saved_path = save_uploaded_file(uploaded_file)
                summary = pipeline.ingest_file(saved_path)

            st.session_state.processed_files[file_key] = summary
            st.success(
                f"{summary['source']}: {summary['chunks']} chunks stored."
            )

        except Exception as error:
            st.error(f"Could not process {uploaded_file.name}: {error}")


def clear_knowledge_base():
    st.session_state.vector_store = SimpleVectorStore()
    st.session_state.processed_files = {}


# --------------------------------------------------
# Main heading
# --------------------------------------------------

st.title("Agentic RAG Assistant")

st.write(
    "Upload your documents and ask questions "
    "about their content."
)


# --------------------------------------------------
# Sidebar: upload and process
# --------------------------------------------------

with st.sidebar:

    st.header("Document Upload")

    uploaded_files = st.file_uploader(
        "Upload PDF or TXT documents",
        type=["pdf", "txt"],
        accept_multiple_files=True
    )

    if st.button(
        "Process documents",
        type="primary",
        disabled=not uploaded_files,
    ):
        process_uploaded_files(uploaded_files)

    if st.session_state.processed_files:
        if st.button("Clear all documents"):
            clear_knowledge_base()
            st.rerun()


# --------------------------------------------------
# Knowledge base status
# --------------------------------------------------

st.header("Knowledge Base")

processed = st.session_state.processed_files

if not processed:
    st.info("No documents processed yet. Upload files and click 'Process documents'.")

else:
    total_chunks = len(st.session_state.vector_store.records)

    col1, col2 = st.columns(2)
    col1.metric("Documents", len(processed))
    col2.metric("Chunks in vector store", total_chunks)

    st.dataframe(
        [
            {
                "Document": s["source"],
                "Pages": s["pages"],
                "Chunks": s["chunks"],
                "Characters": s["characters"],
            }
            for s in processed.values()
        ]
    )

    with st.expander("Preview the first chunks of each document"):
        for s in processed.values():
            st.markdown(f"**{s['source']}**")
            for i, chunk_text in enumerate(s["preview"], start=1):
                st.caption(f"Chunk {i}")
                st.write(chunk_text)


# --------------------------------------------------
# Main question area (connected to the RAG pipeline on Day 10)
# --------------------------------------------------

st.header("Ask Your Question")

query = st.text_input(
    "Enter your question"
)


if st.button("Ask"):

    if not query.strip():

        st.warning("Please enter a question.")

    else:

        st.info(
            "Question received. RAG integration "
            "will be connected in the next development step."
        )