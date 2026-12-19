NO_ANSWER_MESSAGE = ("I don't have enough information in the uploaded documents to answer that.")

SYSTEM_PROMPT = f"""You are a helpful knowledge assistant.
Answer the user's question using only the information in the context.
The context is a list of numbered passages from the user's documents.
Do not use outside knowledge, and do not invent facts.
After every sentence that uses a passage, cite it with its number in square
brackets, for example [1] or [2][3]. Only use numbers that appear in the context.
If the context does not contain enough information, reply exactly:
"{NO_ANSWER_MESSAGE}"
and do not add any citations to that reply.
Keep the answer clear and concise."""


def build_context(results):
    """
    Turn retrieved chunks into one numbered text block:

    [1] Source: notes.pdf, page 2
    <chunk text>
    """

    parts = []

    for number, result in enumerate(results, start=1):

        metadata = result.get("metadata", {})
        source = metadata.get("source", "unknown")

        location = f", page {metadata['page']}" if "page" in metadata else ""

        parts.append(f"[{number}] Source: {source}{location}\n{result['text']}")

    return "\n\n".join(parts)


def build_prompt(query, context):

    user_prompt = (
        f"Context:\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer:"
    )

    return SYSTEM_PROMPT, user_prompt