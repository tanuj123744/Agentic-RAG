import re

# Matches [1], [12], and also grouped forms like [1, 2] or [1,3].
CITATION_PATTERN = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def extract_citation_numbers(answer, max_number):
    """
    Find the passage numbers the LLM cited in its answer.

    "Use dropout [2] and early stopping [1, 3]."  ->  [1, 2, 3]

    Numbers outside 1..max_number are ignored: the model can invent
    a citation like [9] when only 3 passages exist.
    """

    found = set()

    for group in CITATION_PATTERN.findall(answer):
        for part in group.split(","):
            number = int(part)

            if 1 <= number <= max_number:
                found.add(number)

    return sorted(found)


def is_refusal(answer, refusal_message):
    """
    True when the model said "I don't have enough information".
    Compared in lowercase with straight quotes so small formatting
    differences (curly apostrophes, extra quotes) do not matter.
    """

    def normalise(text):
        return (
            text.lower()
            .replace("\u2019", "'")
            .replace('"', "")
            .strip()
        )

    return normalise(refusal_message) in normalise(answer)


def attach_citations(answer, passages):
    """
    Turn retrieved passages into source records.

    Each source keeps the number it had in the prompt, so [2] in the
    answer always points at the source whose "number" is 2.

    Returns (sources, citations_found).
    """

    cited = set(extract_citation_numbers(answer, len(passages)))

    sources = []

    for number, passage in enumerate(passages, start=1):
        sources.append({
            "number": number,
            "text": passage["text"],
            "metadata": passage.get("metadata", {}),
            "similarity": passage["similarity"],
            "cited": number in cited,
        })

    return sources, bool(cited)


def group_by_document(sources):
    """
    [(document_name, [pages]), ...] in first-seen order.
    TXT files have no pages, so their page list is empty.
    """

    documents = {}

    for source in sources:
        metadata = source["metadata"]
        name = metadata.get("source", "unknown")
        pages = documents.setdefault(name, [])

        if "page" in metadata and metadata["page"] not in pages:
            pages.append(metadata["page"])

    return [(name, sorted(pages)) for name, pages in documents.items()]


def highlight_citations(answer):
    """Make [1] stand out in the UI by turning it into **[1]**."""

    return CITATION_PATTERN.sub(lambda match: f"**[{match.group(1)}]**", answer)