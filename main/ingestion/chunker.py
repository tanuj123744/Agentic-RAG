def chunk_text(text, chunk_size=500, overlap=100):
    """
    Split one string into overlapping chunks of roughly `chunk_size`
    characters. Chunks prefer to end at a sentence boundary, then at a
    space, so words are not cut in the middle.
    """

    if not isinstance(text, str):
        raise TypeError("text must be a string.")

    if chunk_size < 50:
        raise ValueError("chunk_size must be at least 50.")

    if overlap < 0 or overlap >= chunk_size // 2:
        raise ValueError("overlap must be >= 0 and less than half of chunk_size.")

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0
    length = len(text)

    while start < length:

        end = min(start + chunk_size, length)

        # Not the last chunk: try to end at a natural boundary.
        if end < length:

            window = text[start:end]

            sentence_end = max(
                window.rfind(". "),
                window.rfind("? "),
                window.rfind("! "),
            )

            if sentence_end + 1 > chunk_size // 2:
                end = start + sentence_end + 1

            else:
                last_space = window.rfind(" ")

                if last_space > chunk_size // 2:
                    end = start + last_space

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= length:
            break

        # Step back by `overlap` characters, then move forward to the
        # next word start so the next chunk does not begin mid-word.
        next_start = end - overlap

        if next_start > 0 and text[next_start - 1] != " ":
            space = text.find(" ", next_start)

            if space != -1 and space < end:
                next_start = space + 1

        start = max(next_start, start + 1)

    return chunks


def chunk_documents(pages, chunk_size=500, overlap=100):
    """
    Convert loaded pages (output of the document loader, after cleaning)
    into chunk records: [{"text": ..., "metadata": {...}}, ...]
    """

    records = []

    for page in pages:

        base = page["metadata"]
        source = base["source"]
        page_number = base.get("page")

        pieces = chunk_text(
            page["text"],
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for index, piece in enumerate(pieces):

            if page_number is not None:
                chunk_id = f"{source}-p{page_number}-c{index}"
            else:
                chunk_id = f"{source}-c{index}"

            metadata = {
                "source": source,
                "file_type": base.get("file_type", ""),
                "chunk_index": index,
                "chunk_id": chunk_id,
                "characters": len(piece),
            }

            # Only add page when it exists (TXT files have no pages).
            if page_number is not None:
                metadata["page"] = page_number

            records.append({
                "text": piece,
                "metadata": metadata,
            })

    return records