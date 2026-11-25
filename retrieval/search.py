def search(query, index, algorithm="bm25", field_weights=None, expand=True, top_k=10):
    """Return the top_k ranked (book_id, score) pairs for query.

    query: raw query string.
    index: a preprocess.IndexData instance (preprocess.load_index()).
    algorithm: "tfidf" or "bm25".
    field_weights: optional dict mapping field name to weight.
    expand: whether to apply bilingual/grade query expansion.
    top_k: maximum number of results to return.
    """
    raise NotImplementedError
