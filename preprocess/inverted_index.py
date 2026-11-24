import json
from collections import Counter
from pathlib import Path

from utils.log import PipelineLogger
from .preprocess import FIELDS
from .vocabulary import (
    DEFAULT_TOKENIZED_INPUT,
    DEFAULT_VOCABULARY_OUTPUT,
    count_document_terms,
)

DEFAULT_INDEX_OUTPUT = DEFAULT_VOCABULARY_OUTPUT.with_name("inverted_index.json")
DEFAULT_STATS_OUTPUT = DEFAULT_VOCABULARY_OUTPUT.with_name("document_stats.json")


def _load_json_object(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        value = json.load(source)
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def load_inverted_index(path=DEFAULT_INDEX_OUTPUT):
    return _load_json_object(path)


def load_document_stats(path=DEFAULT_STATS_OUTPUT):
    return _load_json_object(path)


def get_postings(index, term_id):
    return index.get(str(term_id), {})


def get_document_stats(document_stats, book_id):
    return document_stats.get(book_id)


def _load_vocabulary(path):
    payload = _load_json_object(path)
    document_count = payload.get("document_count")
    vocabulary = payload.get("vocabulary")
    if type(document_count) is not int or document_count < 0 or not isinstance(vocabulary, dict):
        raise ValueError("Vocabulary needs a nonnegative document_count and a vocabulary object")
    for expected_id, term in enumerate(sorted(vocabulary)):
        entry = vocabulary[term]
        if not term.strip() or not isinstance(entry, dict):
            raise ValueError(f"Invalid vocabulary entry for {term!r}")
        term_id, df, cf = entry.get("term_id"), entry.get("df"), entry.get("cf")
        if type(term_id) is not int or term_id != expected_id:
            raise ValueError(f"Invalid Task 2 term ID for {term!r}: expected {expected_id}")
        if type(df) is not int or type(cf) is not int or not 1 <= df <= min(cf, document_count):
            raise ValueError(f"Invalid vocabulary DF or CF for {term!r}")
    return document_count, vocabulary


def _collect_postings(input_path, vocabulary, log):
    index = {str(entry["term_id"]): {} for entry in vocabulary.values()}
    document_stats = {}
    with Path(input_path).open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                book_id = record.get("id") if isinstance(record, dict) else None
                if not isinstance(book_id, str) or not book_id.strip():
                    raise ValueError("record needs a nonempty string id")
                document_tf, field_tf = count_document_terms(record)
            except ValueError as error:
                log.warning(f"line {line_number}: {error}")
                continue
            if book_id in document_stats:
                log.warning(f"line {line_number}: duplicate ID {book_id!r}; first valid record kept")
                continue

            field_lengths = {field: len(record["tokens"].get(field, [])) for field in FIELDS}
            length = sum(document_tf.values())
            if length != sum(field_lengths.values()):
                raise ValueError(f"Document length mismatch for book {book_id!r}")
            document_stats[book_id] = {"length": length, "field_lengths": field_lengths}
            for term, tf in document_tf.items():
                if term not in vocabulary:
                    raise ValueError(f"Vocabulary mismatch: term {term!r} is missing (book {book_id!r})")
                fields = {field: counts[term] for field, counts in field_tf.items() if term in counts}
                if tf != sum(fields.values()):
                    raise ValueError(f"Field TF mismatch for term {term!r} in book {book_id!r}")
                term_id = str(vocabulary[term]["term_id"])
                index[term_id][book_id] = {"tf": tf, "fields": fields}
    return index, document_stats


def _validate_counts(index, document_stats, vocabulary, expected_documents):
    if len(document_stats) != expected_documents:
        raise ValueError(
            f"Vocabulary mismatch: expected {expected_documents} documents, got {len(document_stats)}"
        )
    indexed_lengths = Counter()
    indexed_fields = {}
    for term, entry in vocabulary.items():
        postings = index[str(entry["term_id"])]
        df = len(postings)
        cf = sum(posting["tf"] for posting in postings.values())
        if df != entry["df"] or cf != entry["cf"]:
            raise ValueError(
                f"Vocabulary mismatch for {term!r}: expected DF {entry['df']} and CF {entry['cf']}, "
                f"got DF {df} and CF {cf}"
            )
        for book_id, posting in postings.items():
            indexed_lengths[book_id] += posting["tf"]
            indexed_fields.setdefault(book_id, Counter()).update(posting["fields"])
    for book_id, stats in document_stats.items():
        if (indexed_lengths[book_id] != stats["length"]
                or indexed_fields.get(book_id, Counter()) != Counter(stats["field_lengths"])):
            raise ValueError(f"Posting lengths do not match token counts for book {book_id!r}")


def _write_outputs(outputs):
    created = []
    try:
        for path, payload in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as target:
                created.append(path)
                json.dump(payload, target, ensure_ascii=False, indent=2)
                target.write("\n")
    except BaseException:
        for path in created:
            path.unlink()
        raise


def build_inverted_index(input_path=DEFAULT_TOKENIZED_INPUT,
                         vocabulary_path=DEFAULT_VOCABULARY_OUTPUT,
                         index_output=DEFAULT_INDEX_OUTPUT,
                         stats_output=DEFAULT_STATS_OUTPUT, logger=None):
    paths = [Path(path).resolve() for path in (input_path, vocabulary_path, index_output, stats_output)]
    input_path, vocabulary_path, index_output, stats_output = paths
    if len(set(paths)) != len(paths):
        raise ValueError("Index inputs and outputs must be different paths")
    for path in (index_output, stats_output):
        if path.exists():
            raise FileExistsError(f"Output already exists: {path}")

    log = logger or PipelineLogger("index")
    log.phase_start("start inverted index construction")
    log.step("read", str(input_path))
    try:
        expected_documents, vocabulary = _load_vocabulary(vocabulary_path)
        index, document_stats = _collect_postings(input_path, vocabulary, log)
        _validate_counts(index, document_stats, vocabulary, expected_documents)
    except ValueError:
        log.error("Index consistency: FAIL")
        raise
    _write_outputs(((index_output, index), (stats_output, document_stats)))

    document_count = len(document_stats)
    total_length = sum(stats["length"] for stats in document_stats.values())
    summary = {
        "Indexed documents": document_count,
        "Total posting entries": sum(len(postings) for postings in index.values()),
        "Average document length": round(total_length / document_count, 2) if document_count else 0.0,
        "Empty documents": sum(stats["length"] == 0 for stats in document_stats.values()),
        "Index consistency": "PASS",
    }
    log.step("summary", "inverted index construction report")
    for label, value in summary.items():
        log.info(f"{label}: {value}")
    log.success(f"saved {index_output} and {stats_output}")
    return summary
