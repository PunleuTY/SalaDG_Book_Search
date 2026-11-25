def bm25_score(query_tokens, index, field_weights=None, k1=1.5, b=0.75):
    """Score every candidate document against query_tokens using field-weighted BM25 (BM25F).

    query_tokens: list[str] of processed query terms (with weights applied upstream
        if expansion is enabled).
    index: a preprocess.IndexData instance (vocabulary, postings, document_stats).
    field_weights: optional dict mapping field name to weight, applied to per-field
        term counts before computing the saturated term frequency.
    k1: term frequency saturation parameter.
    b: document length normalization parameter.

    Returns a dict mapping book_id to its BM25 score.
    """
    raise NotImplementedError
