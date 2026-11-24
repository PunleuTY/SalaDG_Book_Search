import re
import unicodedata
from functools import lru_cache

from .normalize import normalize_text

ENGLISH_OR_NUMBER = re.compile(r"[a-z]+|[0-9]+")


@lru_cache(maxsize=1)
def _khmer_segmenter():
    try:
        from khmernltk import word_tokenize
    except ImportError as error:
        raise ImportError("Install KhmerNLTK: python -m pip install khmer-nltk") from error
    return word_tokenize


def _is_khmer(character):
    return "KHMER" in unicodedata.name(character, "")


def tokenize_text(text):
    text = normalize_text(text)
    runs = []
    current = ""
    previous_kind = None
    for character in text:
        kind = "khmer" if _is_khmer(character) else "other"
        if kind != previous_kind and current:
            runs.append((previous_kind, current))
            current = ""
        current += character
        previous_kind = kind
    if current:
        runs.append((previous_kind, current))

    tokens = []
    for kind, run in runs:
        if kind == "khmer":
            words = _khmer_segmenter()(run, return_tokens=True)
            for word in words:
                word = normalize_text(word)
                tokens.extend(word.split())
        else:
            tokens.extend(ENGLISH_OR_NUMBER.findall(run))
    return tokens
