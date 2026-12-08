MIN_QUERY_CHARS = 3
MAX_QUERY_CHARS = 1000


class InvalidQueryError(ValueError):
    """Raised when a user question cannot be sent to the RAG pipeline."""


def validate_query(query, min_chars=MIN_QUERY_CHARS, max_chars=MAX_QUERY_CHARS):
    """
    Check a user question and return a cleaned version of it.
    Raises InvalidQueryError with a message that is safe to show in the UI.
    """

    if not isinstance(query, str):
        raise InvalidQueryError("The question must be text.")

    # Collapse repeated spaces, tabs and newlines into single spaces.
    query = " ".join(query.split())

    if not query:
        raise InvalidQueryError("Please enter a question.")

    if len(query) < min_chars:
        raise InvalidQueryError(
            f"The question is too short. Use at least {min_chars} characters."
        )

    if len(query) > max_chars:
        raise InvalidQueryError(
            f"The question is too long ({len(query)} characters). "
            f"Please keep it under {max_chars} characters."
        )

    if not any(character.isalnum() for character in query):
        raise InvalidQueryError("The question must contain letters or numbers.")

    return query