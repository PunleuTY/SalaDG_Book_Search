import math
from collections import defaultdict


def _idf_bm25(entry, document_count):
    df = entry["df"]
    return math.log((document_count - df + 0.5) / (df + 0.5) + 1)


def _weighted_tf(posting, field_weights):
    if not field_weights:
        return posting["tf"]
    return sum(field_weights.get(field, 1.0) * count
               for field, count in posting["fields"].items())


def bm25_score(query_tokens, index, field_weights=None, k1=1.5, b=0.75):
    """Score every candidate document against query_tokens using field-weighted BM25.

    Field weighting is applied by summing each field's raw term count times its
    weight into a single pseudo term frequency per document, which then goes
    through standard BM25 saturation and document-length normalization (using
    the document's overall length, not a per-field length).

    query_tokens: list[str] of processed query terms. Repeated terms are treated
        as a single query term, matching the standard Okapi BM25 formulation.
    index: a preprocess.IndexData instance (vocabulary, postings, document_stats).
    field_weights: optional dict mapping field name to weight, applied to per-field
        term counts before saturation.
    k1: term frequency saturation parameter.
    b: document length normalization parameter.

    Returns a dict mapping book_id to its BM25 score.
    """
    if not query_tokens:
        return {}

    avgdl = index.average_document_length
    scores = defaultdict(float)

    for term in set(query_tokens):
        entry = index.vocabulary.get(term)
        if entry is None:
            continue
        idf = _idf_bm25(entry, index.document_count)
        for book_id, posting in index.get_postings(entry["term_id"]).items():
            tf = _weighted_tf(posting, field_weights)
            doc_stats = index.get_document_stats(book_id)
            doc_len = doc_stats["length"] if doc_stats else 0
            length_norm = (1 - b + b * (doc_len / avgdl)) if avgdl else 1.0
            denom = tf + k1 * length_norm
            if denom == 0:
                continue
            scores[book_id] += idf * (tf * (k1 + 1)) / denom

    return dict(scores)
