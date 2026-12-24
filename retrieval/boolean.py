"""Boolean retrieval over the inverted index: AND, OR, NOT and parentheses.

Operators must be uppercase. NOT binds tightest, then AND, then OR. Neighbouring
words without an operator are joined with AND. Matching is exact (no expansion),
and the result is an unranked set.
"""
import re

from preprocess import preprocess_text

_LEXER = re.compile(r"[()]|[^\s()]+")
_OPERATORS = {"AND", "OR", "NOT"}


class BooleanQueryError(ValueError):
    """The Boolean expression is malformed."""


class _Parser:
    def __init__(self, query, index):
        self.tokens = _LEXER.findall(query)
        self.position = 0
        self.index = index
        self.all_books = set(index.document_stats)

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self):
        token = self.peek()
        self.position += 1
        return token

    # Each method returns a set, or None when the text holds no searchable term.
    def parse_or(self):
        result = self.parse_and()
        while self.peek() == "OR":
            self.take()
            other = self.parse_and()
            result = other if result is None else result if other is None else result | other
        return result

    def parse_and(self):
        result = self.parse_not()
        while self.peek() not in (None, ")", "OR"):
            if self.peek() == "AND":
                self.take()
            other = self.parse_not()
            result = other if result is None else result if other is None else result & other
        return result

    def parse_not(self):
        negate = False
        while self.peek() == "NOT":
            self.take()
            negate = not negate
        result = self.parse_operand()
        return self.all_books - result if negate and result is not None else result

    def parse_operand(self):
        token = self.take()
        if token is None:
            raise BooleanQueryError("The query ends where a search word is expected")
        if token == "(":
            result = self.parse_or()
            if self.take() != ")":
                raise BooleanQueryError("A closing parenthesis is missing")
            return result
        if token == ")" or token in _OPERATORS:
            raise BooleanQueryError(f"Expected a search word before '{token}'")
        terms = preprocess_text(token, remove_stopwords=True)
        if not terms:
            return None
        return set.intersection(*(self.books_with(term) for term in terms))

    def books_with(self, term):
        entry = self.index.vocabulary.get(term)
        return set(self.index.get_postings(entry["term_id"])) if entry else set()


def boolean_search(query, index):
    """Return the set of book IDs that satisfy a Boolean query."""
    if not isinstance(query, str) or not query.strip():
        raise BooleanQueryError("Query must not be empty")
    parser = _Parser(query, index)
    result = parser.parse_or()
    if parser.peek() is not None:
        raise BooleanQueryError("There is an unmatched closing parenthesis")
    return result or set()
