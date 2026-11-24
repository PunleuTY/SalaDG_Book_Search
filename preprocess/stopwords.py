ENGLISH_STOPWORDS = frozenset({"a", "an", "the", "i", "he", "she", "they"})
KHMER_STOPWORDS = frozenset({"គឺ", "ដែល", "នេះ", "នោះ", "ដោយ", "ដើម្បី"})


def filter_stopwords(tokens, enabled=False, stopwords=None):
    if not enabled:
        return list(tokens)
    if stopwords is None:
        stopwords = ENGLISH_STOPWORDS | KHMER_STOPWORDS
    return [token for token in tokens if token not in stopwords]
