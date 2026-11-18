import json
import posixpath
import re
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import CLEANED_OUTPUT_FILE, OUTPUT_RAW_FILE  # noqa: E402
from utils.report import append_report, relative_path  # noqa: E402

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
WHITESPACE_RE = re.compile(r"\s+")

DEFAULT_CATEGORY_ID = "64dc89dc97e50596429fcfa2"
DEFAULT_CATEGORY_KH = "ស្នាដៃទូទៅ"
DEFAULT_CATEGORY_EN = "General Work"
DEFAULT_SUBCATEGORY_KH = "មិនមាន"
DEFAULT_SUBCATEGORY_EN = "Other"


class BookCleaner:
    def __init__(self, input_file=OUTPUT_RAW_FILE, output_file=CLEANED_OUTPUT_FILE):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)

    def normalize_text(self, value):
        if not isinstance(value, str):
            return value
        value = unicodedata.normalize("NFC", value)
        value = CONTROL_CHARS_RE.sub("", value)
        value = WHITESPACE_RE.sub(" ", value).strip()
        return value or None

    def unique_texts(self, values):
        seen = set()
        result = []
        for value in values:
            value = self.normalize_text(value)
            if value and value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def normalize_file_url(self, url):
        url = self.normalize_text(url)
        if not url:
            return None

        url = url.replace(
            "https://upload.weteka.orghttps://upload.weteka.org",
            "https://upload.weteka.org",
        )
        url = url.replace("books//", "books/")

        parts = urlsplit(url)
        stem, extension = posixpath.splitext(parts.path)
        if extension:
            path = stem + extension.lower()
        else:
            path = parts.path

        return urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))

    def flatten_book(self, book):
        category = book.get("category") or {}
        category_title = category.get("title") or {}
        subcategories = book.get("subcategories") or []
        tags = book.get("tags") or []

        subcategories_kh = self.unique_texts(
            item.get("title", {}).get("kh")
            for item in subcategories
            if isinstance(item, dict)
        )
        subcategories_en = self.unique_texts(
            item.get("title", {}).get("en")
            for item in subcategories
            if isinstance(item, dict)
        )
        tag_ids = self.unique_texts(
            item.get("id") for item in tags if isinstance(item, dict)
        )
        tag_titles = self.unique_texts(
            item.get("title") for item in tags if isinstance(item, dict)
        )

        category_id = self.normalize_text(category.get("id")) or DEFAULT_CATEGORY_ID
        category_title_kh = (
            self.normalize_text(category_title.get("kh")) or DEFAULT_CATEGORY_KH
        )
        category_title_en = (
            self.normalize_text(category_title.get("en")) or DEFAULT_CATEGORY_EN
        )

        record = {}
        for key, value in book.items():
            if key in {"category", "subcategories", "tags"}:
                continue
            if key == "file":
                record[key] = self.normalize_file_url(value)
            else:
                record[key] = self.normalize_text(value)

        record.update(
            {
                "category_id": category_id,
                "category_title_kh": category_title_kh,
                "category_title_en": category_title_en,
                "subcategories_kh": subcategories_kh or [DEFAULT_SUBCATEGORY_KH],
                "subcategories_en": subcategories_en or [DEFAULT_SUBCATEGORY_EN],
                "tag_ids": tag_ids,
                "tags": tag_titles,
            }
        )

        search_parts = [
            record.get("title"),
            category_title_kh,
            category_title_en,
            *record["subcategories_kh"],
            *record["subcategories_en"],
            *tag_titles,
        ]
        record["search_text"] = " ".join(part for part in search_parts if part)

        return record

    def clean_book(self, book):
        return self.flatten_book(book)

    def clean(self):
        started = time.perf_counter()
        stats = {
            "input": {"file": relative_path(self.input_file)},
            "output": {"file": relative_path(self.output_file)},
            "before": {
                "records": 0,
                "invalid_records": 0,
                "categories_missing": 0,
                "subcategories_missing": 0,
                "file_urls_invalid": 0,
                "language_counts": {},
            },
            "after": {
                "records": 0,
                "categories_missing": 0,
                "subcategories_missing": 0,
                "file_urls_invalid": 0,
                "language_counts": {},
            },
            "changes": {
                "records_dropped": 0,
                "categories_filled": 0,
                "subcategories_filled": 0,
                "file_urls_fixed": 0,
                "invalid_records_skipped": 0,
            },
            "status": "failed",
            "error": None,
            "duration_seconds": None,
        }

        try:
            self.output_file.parent.mkdir(parents=True, exist_ok=True)

            with self.input_file.open(
                "r", encoding="utf-8"
            ) as source, self.output_file.open("w", encoding="utf-8") as target:
                for line in source:
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        book = json.loads(line)
                    except json.JSONDecodeError:
                        stats["before"]["invalid_records"] += 1
                        continue

                    if not isinstance(book, dict):
                        stats["before"]["invalid_records"] += 1
                        continue

                    stats["before"]["records"] += 1

                    language = self.normalize_text(book.get("language")) or "unknown"
                    stats["before"]["language_counts"][language] = (
                        stats["before"]["language_counts"].get(language, 0) + 1
                    )

                    category = book.get("category") or {}
                    if not category.get("id"):
                        stats["before"]["categories_missing"] += 1

                    if not (book.get("subcategories") or []):
                        stats["before"]["subcategories_missing"] += 1

                    raw_file = book.get("file")
                    if not raw_file or self.normalize_file_url(raw_file) != raw_file:
                        stats["before"]["file_urls_invalid"] += 1

                    record = self.clean_book(book)
                    target.write(json.dumps(record, ensure_ascii=False) + "\n")

                    stats["after"]["records"] += 1

                    after_language = (
                        self.normalize_text(record.get("language")) or "unknown"
                    )
                    stats["after"]["language_counts"][after_language] = (
                        stats["after"]["language_counts"].get(after_language, 0) + 1
                    )

                    if not record.get("category_id"):
                        stats["after"]["categories_missing"] += 1

                    if not (
                        record.get("subcategories_kh")
                        or record.get("subcategories_en")
                    ):
                        stats["after"]["subcategories_missing"] += 1

                    record_file = record.get("file")
                    if (
                        not record_file
                        or self.normalize_file_url(record_file) != record_file
                    ):
                        stats["after"]["file_urls_invalid"] += 1

            stats["status"] = "success"
        except Exception as exc:
            stats["status"] = "partial" if stats["after"]["records"] else "failed"
            stats["error"] = str(exc)
            raise
        finally:
            before = stats["before"]
            after = stats["after"]
            changes = stats["changes"]

            changes["records_dropped"] = max(
                0, before["records"] - after["records"]
            )
            changes["categories_filled"] = max(
                0, before["categories_missing"] - after["categories_missing"]
            )
            changes["subcategories_filled"] = max(
                0, before["subcategories_missing"] - after["subcategories_missing"]
            )
            changes["file_urls_fixed"] = max(
                0, before["file_urls_invalid"] - after["file_urls_invalid"]
            )
            changes["invalid_records_skipped"] = before["invalid_records"]

            stats["duration_seconds"] = round(time.perf_counter() - started, 2)
            append_report("clean", stats)

            print(f"Loaded {before['records']} records from {self.input_file}")
            print(f"Skipped {before['invalid_records']} invalid records")
            print(
                f"File URLs invalid: {before['file_urls_invalid']} -> "
                f"{after['file_urls_invalid']} (fixed {changes['file_urls_fixed']})"
            )
            print(
                f"Categories missing: {before['categories_missing']} -> "
                f"{after['categories_missing']} "
                f"(filled {changes['categories_filled']})"
            )
            print(
                f"Subcategories missing: {before['subcategories_missing']} -> "
                f"{after['subcategories_missing']} "
                f"(filled {changes['subcategories_filled']})"
            )
            print(
                f"Saved {after['records']} cleaned records "
                f"to {self.output_file}"
            )

        return stats["after"]["records"]


if __name__ == "__main__":
    BookCleaner().clean()
