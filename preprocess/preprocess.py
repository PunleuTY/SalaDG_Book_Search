import json
from pathlib import Path

from utils.config import GRADED_OUTPUT_FILE
from utils.log import PipelineLogger
from .stopwords import filter_stopwords
from .tokenize import tokenize_text

FIELDS = ("title", "category_title_kh", "category_title_en",
          "subcategories_kh", "subcategories_en", "tags", "grade")
DEFAULT_INPUT = GRADED_OUTPUT_FILE
DEFAULT_OUTPUT = GRADED_OUTPUT_FILE.parent / "books_tokenized.jsonl"


def preprocess_text(text, remove_stopwords=False, stopwords=None):
    return filter_stopwords(tokenize_text(text), remove_stopwords, stopwords)


def preprocess_record(record, remove_stopwords=False):
    if not isinstance(record, dict):
        raise ValueError("Record must be an object")
    book_id = record.get("id")
    if not isinstance(book_id, str) or not book_id.strip():
        raise ValueError("Record needs a nonempty string id")
    fields = {}
    for field in FIELDS:
        value = record.get(field)
        if field == "grade" and isinstance(value, str):
            values = [value]
        else:
            values = value if isinstance(value, list) else [value]
        tokens = []
        for item in values:
            if isinstance(item, str):
                if field == "grade" and item.strip().lower() == "unknown":
                    continue
                tokens.extend(preprocess_text(item, remove_stopwords))
        fields[field] = tokens
    return {"id": book_id, "tokens": fields}


def preprocess_file(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT,
                    remove_stopwords=False, logger=None):
    input_path, output_path = Path(input_path), Path(output_path)
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Input and output must be different files")
    log = logger or PipelineLogger("preprocess")
    stats = {"written": 0, "skipped": 0, "blank_lines": 0, "empty_documents": 0}
    log.phase_start("start text preprocessing")
    log.step("read", str(input_path))
    with input_path.open(encoding="utf-8-sig") as source:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("x", encoding="utf-8") as target:
            try:
                for line_number, line in enumerate(source, 1):
                    if not line.strip():
                        stats["blank_lines"] += 1
                        continue
                    try:
                        record = json.loads(line)
                        result = preprocess_record(record, remove_stopwords)
                    except (json.JSONDecodeError, ValueError) as error:
                        stats["skipped"] += 1
                        log.warning(f"line {line_number}: {error}")
                        continue
                    target.write(json.dumps(result, ensure_ascii=False) + "\n")
                    stats["written"] += 1
                    if not any(result["tokens"].values()):
                        stats["empty_documents"] += 1
            except BaseException:
                target.close()
                output_path.unlink()
                raise
    log.step("summary", f"{stats}; stopwords={remove_stopwords}; output={output_path}")
    log.success("preprocessing completed")
    return stats
