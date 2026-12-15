from pathlib import Path

import streamlit as st

from main.embeddings.embeddings_generator import EmbeddingGenerator
from main.generation.llm_client import LLMClient, LLMError
from main.generation.RAG_pipeline import RAGPipeline
from main.retrieval.retriever import Retriever
from main.ingestion.ingestion_pipeline import IngestionPipeline
from main.retrieval.vector_store import SimpleVectorStore
from main.utils.validation import MAX_QUERY_CHARS, InvalidQueryError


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

@st.cache_resource
def get_llm_client():
    # One Ollama client per server process.
    return LLMClient()


@st.cache_data(ttl=30, show_spinner=False)
def get_llm_status():
    # Re-checked at most every 30 seconds, not on every rerun.
    return get_llm_client().check_connection()

def init_session_state():
    # Created once per browser session, survives reruns.
    if "vector_store" not in st.session_state:
        st.session_state.vector_store = SimpleVectorStore()

    if "processed_files" not in st.session_state:
        st.session_state.processed_files = {}

    if "last_response" not in st.session_state:
        st.session_state.last_response = None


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

def build_rag_pipeline(top_k):
    # Cheap to build (no model loading), so we build it per question.
    # It must use THIS session's vector store, which can be replaced.
    retriever = Retriever(
        embed_query=get_embedding_generator().embed,
        vector_store=st.session_state.vector_store,
    )

    return RAGPipeline(retriever, llm=get_llm_client(), top_k=top_k)


def answer_question(query, top_k):
    # Clear the old answer so it is never shown under a new question.
    st.session_state.last_response = None

    try:
        with st.spinner("Searching your documents and writing an answer..."):
            response = build_rag_pipeline(top_k).ask(query)

        st.session_state.last_response = response

    except InvalidQueryError as error:
        st.warning(str(error))

    except LLMError as error:
        st.error(f"The language model is unavailable. {error}")

    except Exception as error:
        st.error(f"Something went wrong while answering: {error}")


def show_response(response):
    st.subheader("Answer")
    st.caption(f"Question: {response['query']}")

    if response["status"] == "answered":
        st.markdown(response["answer"])
    else:
        st.warning(response["answer"])

    timings = response["timings"]
    st.caption(
        f"Retrieval: {timings['retrieval_s']} s · "
        f"Generation: {timings['generation_s']} s"
    )

    sources = response["sources"]

    if sources:
        # Raw view for now; Day 11 turns this into proper citations.
        with st.expander(f"Passages used ({len(sources)})"):
            for number, source in enumerate(sources, start=1):
                metadata = source["metadata"]
                page = f", page {metadata['page']}" if "page" in metadata else ""
                st.markdown(
                    f"**[{number}] {metadata.get('source', 'unknown')}{page}** "
                    f"· similarity {source['similarity']:.3f}"
                )
                st.write(source["text"])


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

    st.divider()
    st.header("Answer Settings")

    top_k = st.slider(
        "Passages to retrieve (top-k)",
        min_value=1,
        max_value=8,
        value=3,
        help="More passages give the LLM more context but a longer prompt.",
    )

    llm_ok, llm_message = get_llm_status()

    if llm_ok:
        st.success(llm_message)
    else:
        st.error(llm_message)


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

if not processed:
    st.caption("Process at least one document before asking questions.")

# A form sends the question only on submit (button or Enter),
# not on every keystroke.
with st.form("question_form"):

    query = st.text_input(
        "Enter your question",
        max_chars=MAX_QUERY_CHARS,
        placeholder="e.g. What is regularization?",
    )

    submitted = st.form_submit_button("Ask", type="primary")

if submitted:
    answer_question(query, top_k)

if st.session_state.last_response:
    show_response(st.session_state.last_response)