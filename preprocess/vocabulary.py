import json
from collections import Counter
from pathlib import Path

from utils.config import ROOT
from utils.log import PipelineLogger
from .preprocess import DEFAULT_OUTPUT as DEFAULT_TOKENIZED_INPUT, FIELDS

DEFAULT_VOCABULARY_OUTPUT = ROOT / "data" / "index" / "vocabulary.json"


def count_document_terms(record):
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    tokens = record.get("tokens")
    if not isinstance(tokens, dict):
        raise ValueError("tokens must be a JSON object")
    document_tf = Counter()
    field_tf = {}
    for field in FIELDS:
        values = tokens.get(field, [])
        if not isinstance(values, list):
            raise ValueError(f"{field} must be a token array")
        if any(not isinstance(term, str) or not term.strip() for term in values):
            raise ValueError(f"{field} must contain nonempty strings")
        counts = Counter(values)
        field_tf[field] = counts
        document_tf.update(counts)
    return document_tf, field_tf


def build_vocabulary(input_path=DEFAULT_TOKENIZED_INPUT,
                     output_path=DEFAULT_VOCABULARY_OUTPUT, logger=None):
    input_path, output_path = Path(input_path), Path(output_path)
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Input and output must be different files")
    if output_path.exists():
        raise FileExistsError(f"Output already exists: {output_path}")

    log = logger or PipelineLogger("vocabulary")
    log.phase_start("start vocabulary construction")
    log.step("read", str(input_path))
    seen = set()
    df, cf = Counter(), Counter()
    empty_documents = duplicate_ids = invalid_records = 0
    with input_path.open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                book_id = record.get("id") if isinstance(record, dict) else None
                if not isinstance(book_id, str) or not book_id.strip():
                    raise ValueError("record needs a nonempty string id")
                document_tf, _ = count_document_terms(record)
            except ValueError as error:
                invalid_records += 1
                log.warning(f"line {line_number}: {error}")
                continue
            if book_id in seen:
                duplicate_ids += 1
                log.warning(f"line {line_number}: duplicate ID {book_id!r}; first valid record kept")
                continue
            seen.add(book_id)
            df.update(document_tf.keys())
            cf.update(document_tf)
            if not document_tf:
                empty_documents += 1

    vocabulary = {}
    for term_id, term in enumerate(sorted(cf)):
        vocabulary[term] = {"term_id": term_id, "df": df[term], "cf": cf[term]}
    document_count = len(seen)
    total_tokens = sum(cf.values())
    payload = {"document_count": document_count, "vocabulary": vocabulary}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    target = output_path.open("x", encoding="utf-8")
    try:
        with target:
            json.dump(payload, target, ensure_ascii=False, indent=2)
            target.write("\n")
    except BaseException:
        output_path.unlink()
        raise

    stats = {
        "Total documents processed": document_count,
        "Total unique terms": len(vocabulary),
        "Total token occurrences": total_tokens,
        "Average tokens per document": round(total_tokens / document_count, 2) if document_count else 0.0,
        "Empty documents": empty_documents,
        "Duplicate document IDs": duplicate_ids,
    }
    log.step("summary", str(output_path))
    for label, value in stats.items():
        log.info(f"{label}: {value}")
    if invalid_records:
        log.info(f"Invalid records skipped: {invalid_records}")
    log.success("vocabulary construction completed")
    return stats
