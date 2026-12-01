from pathlib import Path

from main.ingestion.document_loader import load_document
from main.ingestion.document_cleaner import clean_text
from main.ingestion.chunker import chunk_documents


class IngestionPipeline:
    """
    load -> clean -> chunk -> embed -> store

    Takes the embedding generator and the vector store as arguments
    (dependency injection), so either can be swapped later
    (for example SimpleVectorStore -> ChromaDB) without changing this file.
    """

    def __init__(
        self,
        embedding_generator,
        vector_store,
        chunk_size=500,
        overlap=100,
    ):
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store
        self.chunk_size = chunk_size
        self.overlap = overlap

    def ingest_file(self, file_path):
        path = Path(file_path)

        # 1. Load: text + metadata, one item per PDF page (or one for TXT).
        pages = load_document(path)

        # 2. Clean each page and drop pages with no readable text.
        cleaned_pages = []

        for page in pages:
            text = clean_text(page["text"])

            if text:
                cleaned_pages.append({
                    "text": text,
                    "metadata": page["metadata"],
                })

        if not cleaned_pages:
            raise ValueError(
                f"No readable text found in '{path.name}'. "
                "It may be empty or a scanned image."
            )

        # 3. Chunk.
        chunks = chunk_documents(
            cleaned_pages,
            chunk_size=self.chunk_size,
            overlap=self.overlap,
        )

        # 4. Embed all chunks in one batch (much faster than one by one).
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embedding_generator.embed_many(texts)

        # 5. Store vector + text + metadata together.
        for chunk, embedding in zip(chunks, embeddings):
            self.vector_store.add(
                vector=embedding,
                text=chunk["text"],
                metadata=chunk["metadata"],
            )

        # 6. Return a summary the UI can display.
        return {
            "source": path.name,
            "pages": len(pages),
            "chunks": len(chunks),
            "characters": sum(len(t) for t in texts),
            "preview": texts[:3],
        }