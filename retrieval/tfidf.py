def tfidf_score(query_tokens, index, field_weights=None):
    """Score every candidate document against query_tokens using TF-IDF and cosine similarity.

    query_tokens: list[str] of processed query terms (with weights applied upstream
        if expansion is enabled).
    index: a preprocess.IndexData instance (vocabulary, postings, document_stats).
    field_weights: optional dict mapping field name to weight, applied to document
        term frequencies before vectorizing.

    Returns a dict mapping book_id to its cosine similarity score.
    """
    raise NotImplementedError
