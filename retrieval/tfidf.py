import math
from collections import Counter, defaultdict


def _idf(entry, document_count):
    df = entry["df"]
    return math.log(document_count / df) if df else 0.0


def _weighted_tf(posting, field_weights):
    if not field_weights:
        return posting["tf"]
    return sum(field_weights.get(field, 1.0) * count
               for field, count in posting["fields"].items())


def _document_norms(index, field_weights):
    squared = defaultdict(float)
    for term, entry in index.vocabulary.items():
        idf = _idf(entry, index.document_count)
        if idf == 0.0:
            continue
        for book_id, posting in index.get_postings(entry["term_id"]).items():
            weight = _weighted_tf(posting, field_weights) * idf
            squared[book_id] += weight * weight
    return {book_id: math.sqrt(total) for book_id, total in squared.items()}


def tfidf_score(query_tokens, index, field_weights=None):
    """Score every candidate document against query_tokens using TF-IDF and cosine similarity.

    query_tokens: list[str] of processed query terms (with weights applied upstream
        if expansion is enabled).
    index: a preprocess.IndexData instance (vocabulary, postings, document_stats).
    field_weights: optional dict mapping field name to weight, applied to document
        term frequencies before vectorizing.

    Returns a dict mapping book_id to its cosine similarity score.
    """
    if not query_tokens:
        return {}

    query_weights = {}
    for term, tf in Counter(query_tokens).items():
        entry = index.vocabulary.get(term)
        if entry is None:
            continue
        idf = _idf(entry, index.document_count)
        if idf == 0.0:
            continue
        query_weights[term] = tf * idf

    if not query_weights:
        return {}

    query_norm = math.sqrt(sum(weight * weight for weight in query_weights.values()))

    dot_products = defaultdict(float)
    for term, query_weight in query_weights.items():
        entry = index.vocabulary[term]
        idf = _idf(entry, index.document_count)
        for book_id, posting in index.get_postings(entry["term_id"]).items():
            doc_weight = _weighted_tf(posting, field_weights) * idf
            dot_products[book_id] += doc_weight * query_weight

    document_norms = _document_norms(index, field_weights)

    scores = {}
    for book_id, dot in dot_products.items():
        doc_norm = document_norms.get(book_id)
        if not doc_norm:
            continue
        scores[book_id] = dot / (doc_norm * query_norm)
    return scores
