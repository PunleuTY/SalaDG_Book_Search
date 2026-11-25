from preprocess import preprocess_text


def process_query(raw_query, remove_stopwords=True):
    """Tokenize a raw query using the same rules applied when the index was built.

    Returns the original query string alongside its processed tokens so both
    remain available for expansion and later debugging.
    """
    raise NotImplementedError
