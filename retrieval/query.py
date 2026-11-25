from dataclasses import dataclass

from preprocess import preprocess_text


@dataclass
class ProcessedQuery:
    original: str
    tokens: list


def process_query(raw_query, remove_stopwords=True):
    """Tokenize a raw query using the same rules applied when the index was built.

    Returns the original query string alongside its processed tokens so both
    remain available for expansion and later debugging.
    """
    if not isinstance(raw_query, str) or not raw_query.strip():
        raise ValueError("Query must be a nonempty string")
    tokens = preprocess_text(raw_query, remove_stopwords=remove_stopwords)
    return ProcessedQuery(original=raw_query, tokens=tokens)
