from .query import process_query
from .expansion import expand_query
from .tfidf import tfidf_score
from .bm25 import bm25_score

ALGORITHMS = {"tfidf": tfidf_score, "bm25": bm25_score}

DEFAULT_EXPANSION_WEIGHT = 0.75
DEFAULT_FIELD_WEIGHTS = {
    "title": 2.0,
    "category_title_kh": 1.5,
    "category_title_en": 1.5,
    "subcategories_kh": 1.2,
    "subcategories_en": 1.2,
    "tags": 1.0,
    "grade": 2.5,
}


def search(query, index, algorithm="bm25", field_weights=DEFAULT_FIELD_WEIGHTS,
           expand=True, expansion_weight=DEFAULT_EXPANSION_WEIGHT, top_k=10,
           **algorithm_kwargs):
    """Return the top_k ranked (book_id, score) pairs for query.

    query: raw query string.
    index: a preprocess.IndexData instance (preprocess.load_index()).
    algorithm: "tfidf" or "bm25".
    field_weights: optional dict mapping field name to weight; pass {} to
        disable field weighting.
    expand: whether to apply bilingual query expansion.
    expansion_weight: contribution of expanded-term matches relative to
        original-term matches (1.0 would treat them as equally important,
        which the task spec explicitly warns against).
    top_k: maximum number of results to return.
    algorithm_kwargs: forwarded to the chosen scoring function (e.g. k1, b for bm25).
    """
    score_fn = ALGORITHMS.get(algorithm)
    if score_fn is None:
        raise ValueError(f"Unknown algorithm {algorithm!r}; choose from {sorted(ALGORITHMS)}")

    processed = process_query(query)
    scores = score_fn(processed.tokens, index, field_weights=field_weights, **algorithm_kwargs)

    if expand:
        expanded_tokens = expand_query(processed.tokens)
        if expanded_tokens:
            expanded_scores = score_fn(expanded_tokens, index, field_weights=field_weights,
                                       **algorithm_kwargs)
            for book_id, score in expanded_scores.items():
                scores[book_id] = scores.get(book_id, 0.0) + expansion_weight * score

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return ranked[:top_k]
