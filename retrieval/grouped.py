"""Concept-grouped BM25: the ranking used by the search application.

search() in search.py scores a translation as a separate query term. Two problems
follow: "grade" is rare in this mostly Khmer catalogue, so its IDF is very high and
English textbooks dominate "Grade 7 Mathematics"; and a book tagged in both
languages is counted twice. Here, equivalent terms form one concept with one shared
document frequency (the structured-query idea of Pirkola, 1998), scored with BM25.
"""
from collections import defaultdict

from .bm25 import _idf_bm25, _weighted_tf
from .expansion import expand_query

# Same values as the "weighted" configurations in evaluation/__main__.py.
FIELD_WEIGHTS = {
    "title": 3, "category_title_kh": 2, "category_title_en": 2,
    "subcategories_kh": 1.5, "subcategories_en": 1.5, "tags": 1,
}

GRADE_MARKERS = frozenset({"grade", "ថ្នាក់", "ទី"})
GRADE_CONCEPT = {"grade": 1.0, "ថ្នាក់": 1.0}

# Spellings of one loanword that appear in the catalogue ("olampiad" is a source typo).
SPELLING_VARIANTS = [
    {"អូឡាំព្យាដ", "អូឡាំពិច", "អូឡាំពេច", "អូឡាំពេជ",
     "olympiad", "olympiads", "olympic", "olampiad"},
]


def _is_grade_number(token):
    return token.isascii() and token.isdigit() and 1 <= int(token) <= 12


def build_concepts(tokens, expand=True, expansion_weight=0.5):
    """Group query tokens into concepts, each a dict of {term: weight}.

    Grade markers are merged only when a grade number (1-12) follows them, because
    "ទី" on its own is a general ordinal particle.
    """
    concepts, seen, position = [], set(), 0
    while position < len(tokens):
        end = position
        while end < len(tokens) and tokens[end] in GRADE_MARKERS:
            end += 1
        if expand and end > position and end < len(tokens) and _is_grade_number(tokens[end]):
            if GRADE_CONCEPT not in concepts:
                concepts.append(dict(GRADE_CONCEPT))
                seen.update(GRADE_CONCEPT)
            position = end

        token = tokens[position]
        position += 1
        if token in seen:
            continue
        concept = {token: 1.0}
        if expand:
            for equivalent in expand_query([token]):
                concept[equivalent] = expansion_weight
            for variants in SPELLING_VARIANTS:
                if token in variants:
                    concept.update({variant: 1.0 for variant in variants})
        concepts.append(concept)
        seen.update(concept)
    return concepts


def grouped_bm25_score(concepts, index, field_weights=None, k1=1.5, b=0.75):
    """Return {book_id: score}, treating each concept as a single BM25 term."""
    scores = defaultdict(float)
    average = index.average_document_length
    for concept in concepts:
        frequencies = defaultdict(float)
        for term, weight in concept.items():
            entry = index.vocabulary.get(term)
            if entry is None:
                continue
            for book_id, posting in index.get_postings(entry["term_id"]).items():
                frequencies[book_id] += weight * _weighted_tf(posting, field_weights)
        if not frequencies:
            continue
        idf = _idf_bm25({"df": len(frequencies)}, index.document_count)
        for book_id, tf in frequencies.items():
            stats = index.get_document_stats(book_id)
            length = stats["length"] if stats else 0
            norm = (1 - b + b * length / average) if average else 1.0
            if tf + k1 * norm:
                scores[book_id] += idf * tf * (k1 + 1) / (tf + k1 * norm)
    return dict(scores)
