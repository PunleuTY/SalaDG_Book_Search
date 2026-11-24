import unicodedata

KHMER_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")


def normalize_text(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFC", text).lower().translate(KHMER_DIGITS)
    characters = []
    for character in text:
        category = unicodedata.category(character)
        if category[0] in "LMN":
            characters.append(character)
        else:
            characters.append(" ")
    return " ".join("".join(characters).split())
