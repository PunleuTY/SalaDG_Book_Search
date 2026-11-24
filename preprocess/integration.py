import json
import os
import shutil
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp

from utils.config import CHECKPOINT_PATH, CLEANED_OUTPUT_FILE, LINK_CACHE_FILE, OUTPUT_RAW_FILE, REPORT_FILE
from utils.log import PipelineLogger
from .inverted_index import (
    DEFAULT_INDEX_OUTPUT,
    DEFAULT_STATS_OUTPUT,
    _load_vocabulary,
    _validate_counts,
    get_document_stats,
    get_postings,
    load_document_stats,
    load_inverted_index,
    build_inverted_index,
)
from .preprocess import DEFAULT_INPUT, DEFAULT_OUTPUT, FIELDS, preprocess_file
from .vocabulary import DEFAULT_VOCABULARY_OUTPUT, build_vocabulary, count_document_terms

DEFAULT_INDEX_DIR = DEFAULT_VOCABULARY_OUTPUT.parent


@dataclass
class IndexData:
    vocabulary: dict
    postings: dict
    document_stats: dict
    document_count: int
    average_document_length: float

    def get_postings(self, term_id):
        return get_postings(self.postings, term_id)

    def get_document_stats(self, book_id):
        return get_document_stats(self.document_stats, book_id)


@contextmanager
def _index_lock(index_dir):
    path = index_dir / ".index.lock"
    try:
        lock = path.open("x", encoding="utf-8")
    except FileExistsError as error:
        raise OSError(f"Index directory is busy: {path}. Retry after the other operation finishes.") from error
    try:
        with lock:
            lock.write(f"{os.getpid()}\n")
        yield
    finally:
        path.unlink()


def _load_index_files(vocabulary_path, index_path, stats_path):
    count, vocabulary = _load_vocabulary(vocabulary_path)
    postings = load_inverted_index(index_path)
    stats = load_document_stats(stats_path)
    expected_ids = {str(entry["term_id"]) for entry in vocabulary.values()}
    if set(postings) != expected_ids:
        raise ValueError("Index term IDs do not match the vocabulary")
    for book_id, entry in stats.items():
        fields = entry.get("field_lengths") if isinstance(entry, dict) else None
        if (not book_id.strip() or not isinstance(fields, dict) or set(fields) != set(FIELDS)
                or any(type(value) is not int or value < 0 for value in fields.values())
                or type(entry.get("length")) is not int or entry["length"] != sum(fields.values())):
            raise ValueError(f"Invalid document statistics for {book_id!r}")
    for term_id, documents in postings.items():
        if not isinstance(documents, dict):
            raise ValueError(f"Invalid postings for term ID {term_id}")
        for book_id, posting in documents.items():
            fields = posting.get("fields") if isinstance(posting, dict) else None
            if (book_id not in stats or not isinstance(fields, dict) or not fields
                    or not fields.keys() <= set(FIELDS)
                    or any(type(value) is not int or value <= 0 for value in fields.values())
                    or type(posting.get("tf")) is not int or posting["tf"] != sum(fields.values())):
                raise ValueError(f"Invalid posting for term ID {term_id}, book {book_id!r}")
    _validate_counts(postings, stats, vocabulary, count)
    average = sum(entry["length"] for entry in stats.values()) / count if count else 0.0
    return IndexData(vocabulary, postings, stats, count, average)


def load_index(index_dir=DEFAULT_INDEX_DIR):
    directory = Path(index_dir).resolve()
    with _index_lock(directory):
        return _load_index_files(directory / DEFAULT_VOCABULARY_OUTPUT.name,
                                 directory / DEFAULT_INDEX_OUTPUT.name,
                                 directory / DEFAULT_STATS_OUTPUT.name)


def _validate_tokens(input_path, tokenized_path, index):
    expected_ids = set()
    with input_path.open(encoding="utf-8-sig") as source:
        for line in source:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            book_id = record.get("id") if isinstance(record, dict) else None
            if isinstance(book_id, str) and book_id.strip():
                expected_ids.add(book_id)

    seen = set()
    with tokenized_path.open(encoding="utf-8") as source:
        for line in source:
            record = json.loads(line)
            book_id = record["id"]
            document_tf, field_tf = count_document_terms(record)
            if book_id in seen:
                continue
            seen.add(book_id)
            lengths = {field: sum(counts.values()) for field, counts in field_tf.items()}
            if index.get_document_stats(book_id) != {
                    "length": sum(document_tf.values()), "field_lengths": lengths}:
                raise ValueError(f"Tokenized lengths do not match index statistics for {book_id!r}")
            for term, tf in document_tf.items():
                entry = index.vocabulary.get(term)
                fields = {field: counts[term] for field, counts in field_tf.items() if term in counts}
                if entry is None or index.get_postings(entry["term_id"]).get(book_id) != {
                        "tf": tf, "fields": fields}:
                    raise ValueError(f"Saved posting differs from tokens for {term!r}, book {book_id!r}")
    if seen != expected_ids or seen != index.document_stats.keys():
        raise ValueError("Book IDs differ between the input, tokenized data, and index")


def _publish(staged, workspace_by_parent):
    staged = tuple(staged)
    backups = {}
    published = []
    for source, destination in staged:
        if destination.exists():
            backup_dir = workspace_by_parent[destination.parent] / "backups"
            backup_dir.mkdir(exist_ok=True)
            backup = backup_dir / destination.name
            shutil.copy2(destination, backup)
            backups[destination] = backup
    try:
        for source, destination in staged:
            os.replace(source, destination)
            published.append(destination)
    except BaseException:
        rollback_errors = []
        for destination in reversed(published):
            try:
                if destination in backups:
                    os.replace(backups[destination], destination)
                else:
                    destination.unlink()
            except OSError as error:
                rollback_errors.append(f"{destination}: {error}")
        if rollback_errors:
            locations = ", ".join(map(str, workspace_by_parent.values()))
            raise _RollbackError(
                f"Publication rollback could not finish. Backups kept in {locations}. "
                + "; ".join(rollback_errors)
            )
        raise


class _RollbackError(OSError):
    pass


def run_preprocessing_pipeline(input_path=DEFAULT_INPUT, tokenized_output=DEFAULT_OUTPUT,
                               index_dir=DEFAULT_INDEX_DIR, remove_stopwords=True):
    input_path = Path(input_path).resolve()
    tokenized_output = Path(tokenized_output).absolute()
    index_dir = Path(index_dir).resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Graded input dataset not found: {input_path}")
    destinations = (
        tokenized_output,
        index_dir / DEFAULT_VOCABULARY_OUTPUT.name,
        index_dir / DEFAULT_INDEX_OUTPUT.name,
        index_dir / DEFAULT_STATS_OUTPUT.name,
    )
    if len({input_path, *(path.resolve() for path in destinations)}) != 5:
        raise ValueError("Graded input and all four outputs must be separate files")
    protected = {DEFAULT_INPUT.resolve(), input_path, index_dir / ".index.lock"}
    protected.update(path.resolve() for path in
                     (CLEANED_OUTPUT_FILE, OUTPUT_RAW_FILE, CHECKPOINT_PATH, LINK_CACHE_FILE, REPORT_FILE))
    for path in destinations:
        if path.resolve() in protected or path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Unsafe output path: {path}")

    index_dir.mkdir(parents=True, exist_ok=True)
    log = PipelineLogger("integration")
    log.phase_start("start preprocessing pipeline")
    with _index_lock(index_dir):
        workspaces = {}
        try:
            for path in destinations:
                if path.parent not in workspaces:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    workspace = Path(mkdtemp(prefix=".preprocess-", dir=path.parent))
                    workspaces[path.parent] = workspace
                    (workspace / "new").mkdir()
            temporary = tuple(workspaces[path.parent] / "new" / path.name for path in destinations)
            tokens, vocab, postings, stats = temporary
            log.step("stage 1", "text preprocessing")
            preprocess_file(input_path, tokens, remove_stopwords)
            log.step("stage 2", "vocabulary construction")
            build_vocabulary(tokens, vocab)
            log.step("stage 3", "inverted index construction")
            build_inverted_index(tokens, vocab, postings, stats)
            log.step("validate", "verify the four generated files")
            index = _load_index_files(vocab, postings, stats)
            _validate_tokens(input_path, tokens, index)
            log.step("publish", "replace generated outputs")
            _publish(zip(temporary, destinations, strict=True), workspaces)
        except _RollbackError:
            workspaces.clear()
            raise
        finally:
            for directory in workspaces.values():
                shutil.rmtree(directory)
    log.step("summary", "preprocess, vocabulary, and index: SUCCESS")
    log.info(f"Final validation: PASS. Stopword removal: {'ENABLED' if remove_stopwords else 'DISABLED'}.")
    log.success("output publication: SUCCESS")
    return index
