import json
from pathlib import Path

DICTIONARY_PATH = Path(__file__).resolve().parent / "bilingual-data" / "bilingual_dictionary.json"

# KhmerNLTK does not consistently keep subject compounds whole (e.g. it splits
# "ភូមិវិទ្យា" into "ភូមិ"+"វិទ្យា"), so dictionary keys are limited to subjects
# confirmed to survive segmentation as a single token in the real corpus.
#
# Grade markers ("ថ្នាក់", "ទី", "grade") are deliberately not expanded into one
# another: "ទី" alone appears in a third of the corpus (an ordinal-number
# particle used for dates and volume numbers, not just grades) and "ថ្នាក់" in
# nearly a quarter, so expanding either floods results with unrelated
# documents. The grade number itself already bridges Khmer/Arabic numerals via
# normalize_text, so no dictionary entry is needed to match grades cross-language.

_dictionary_cache = None


def _load_dictionary():
    with DICTIONARY_PATH.open(encoding="utf-8-sig") as source:
        base = json.load(source)

    expanded = {}
    for kh_term, en_terms in base.items():
        expanded.setdefault(kh_term, set()).update(en_terms)
        for en_term in en_terms:
            expanded.setdefault(en_term, set()).add(kh_term)
            expanded[en_term].update(other for other in en_terms if other != en_term)

    return {term: sorted(values) for term, values in expanded.items()}


def _dictionary():
    global _dictionary_cache
    if _dictionary_cache is None:
        _dictionary_cache = _load_dictionary()
    return _dictionary_cache


def expand_query(query_tokens):
    """Expand query tokens with bilingual Khmer-English and grade-normalized equivalents.

    Expanded terms are returned separately from the original tokens so callers
    can weight them with a lower contribution during scoring.
    """
    dictionary = _dictionary()
    seen = set(query_tokens)
    expanded = []

    for token in query_tokens:
        for equivalent in dictionary.get(token, ()):
            if equivalent not in seen:
                expanded.append(equivalent)
                seen.add(equivalent)

    return expanded
