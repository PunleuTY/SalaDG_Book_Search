def expand_query(query_tokens):
    """Expand query tokens with bilingual Khmer-English and grade-normalized equivalents.

    Expanded terms are returned separately from the original tokens so callers
    can weight them with a lower contribution during scoring.
    """
    raise NotImplementedError
