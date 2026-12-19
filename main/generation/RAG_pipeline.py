import time

from main.generation.citations import attach_citations, is_refusal
from main.generation.llm_client import LLMClient
from main.generation.prompt_builder import (NO_ANSWER_MESSAGE, build_context, build_prompt)
from main.utils.validation import validate_query


NO_DOCUMENTS_MESSAGE = (
    "No documents have been processed yet. "
    "Upload a document and click 'Process documents' first."
)

NO_RELEVANT_CONTEXT_MESSAGE = (
    "I couldn't find any passages in your documents "
    "that are related to this question."
)


class RAGPipeline:
    """
    validate -> retrieve -> filter -> build prompt -> generate

    The retriever and the LLM are passed in (dependency injection),
    so the app, experiments and tests can each give their own.
    """

    def __init__(self, retriever, llm=None, top_k=3, min_similarity=0.2):

        self.retriever = retriever
        self.llm = llm or LLMClient()
        self.top_k = top_k
        self.min_similarity = min_similarity

    def ask(self, query, top_k=None):

        # 1. Validate. Raises InvalidQueryError for bad input.
        query = validate_query(query)
        top_k = top_k or self.top_k

        # 2. Retrieve.
        start = time.perf_counter()
        results = self.retriever.retrieve(query=query, top_k=top_k)
        retrieval_time = time.perf_counter() - start

        # 3a. Empty knowledge base: nothing to search, so do not call the LLM.
        if not results:
            return self._response(
                query, NO_DOCUMENTS_MESSAGE, [], "no_documents", retrieval_time
            )

        # 3b. Keep only passages that are similar enough to the question.
        relevant = [
            result for result in results
            if result["similarity"] >= self.min_similarity
        ]

        if not relevant:
            return self._response(
                query, NO_RELEVANT_CONTEXT_MESSAGE, [],
                "no_relevant_context", retrieval_time,
            )

        # 4. Build the prompt from the relevant passages.
        context = build_context(relevant)
        system_prompt, user_prompt = build_prompt(query, context)

        # 5. Generate. Raises LLMError if the model is unavailable.
        start = time.perf_counter()
        answer = self.llm.generate(system_prompt, user_prompt)
        generation_time = time.perf_counter() - start

        return self._response(
            query, answer, relevant, "answered",
            retrieval_time, generation_time,
        )

    @staticmethod
    def _response(query, answer, sources, status,
                  retrieval_time=0.0, generation_time=0.0):

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "status": status,
            "timings": {
                "retrieval_s": round(retrieval_time, 3),
                "generation_s": round(generation_time, 3),
            },
        }