import html
import json
import os
import posixpath
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import (  # noqa: E402
    CATEGORY_DETAIL,
    CATEGORY_RULES,
    CLEANED_OUTPUT_FILE,
    DEFAULT_CATEGORY,
    LINK_CACHE_FILE,
    LINK_CACHE_TTL,
    LINK_CHECK_TIMEOUT,
    LINK_CHECK_WORKERS,
    LINK_FAILURE_ABORT_RATIO,
    OUTPUT_RAW_FILE,
)
from utils.log import PipelineLogger  # noqa: E402
from utils.report import append_report, relative_path  # noqa: E402

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
WHITESPACE_RE = re.compile(r"\s+")

CATEGORY_DETAIL_BY_ID = {
    detail["id"]: detail for detail in CATEGORY_DETAIL.values()
}
DEFAULT_SUBCATEGORY_KH = "មិនមាន"
DEFAULT_SUBCATEGORY_EN = "Other"


class BookCleaner:
    def __init__(
        self,
        input_file=OUTPUT_RAW_FILE,
        output_file=CLEANED_OUTPUT_FILE,
        logger=None,
        progress_every=1000,
        link_cache_file=LINK_CACHE_FILE,
        link_cache_ttl=LINK_CACHE_TTL,
        link_check_workers=LINK_CHECK_WORKERS,
        link_check_timeout=LINK_CHECK_TIMEOUT,
        link_failure_abort_ratio=LINK_FAILURE_ABORT_RATIO,
    ):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.log = logger or PipelineLogger("clean")
        self.progress_every = progress_every
        self.link_cache_file = Path(link_cache_file)
        self.link_cache_ttl = link_cache_ttl
        self.link_check_workers = max(1, link_check_workers)
        self.link_check_timeout = link_check_timeout
        self.link_failure_abort_ratio = link_failure_abort_ratio
        self.link_cache = {}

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

    def categorize_book(self, title):
        title_clean = (self.normalize_text(title) or "").lower()
        for category, keywords in CATEGORY_RULES.items():
            for keyword in keywords:
                if keyword.lower() in title_clean:
                    return CATEGORY_DETAIL[category]
        return CATEGORY_DETAIL[DEFAULT_CATEGORY]

    def normalize_file_url(self, url):
        if not isinstance(url, str):
            return None

        url = self.normalize_text(html.unescape(url))
        if not url:
            return None

        url = url.replace("\\", "/").replace(" ", "%20")
        while "https://upload.weteka.orghttps://upload.weteka.org" in url:
            url = url.replace(
                "https://upload.weteka.orghttps://upload.weteka.org",
                "https://upload.weteka.org",
            )
        while "books//" in url:
            url = url.replace("books//", "books/")

        if url.startswith("//"):
            url = "https:" + url
        elif not urlsplit(url).scheme:
            url = "https://" + url.lstrip("/")

        parts = urlsplit(url)
        path = re.sub(r"/{2,}", "/", parts.path).rstrip("/")
        stem, extension = posixpath.splitext(path)
        if extension:
            path = stem + extension.lower()

        return urlunsplit(
            (
                parts.scheme.lower(),
                parts.netloc.lower(),
                path,
                parts.query,
                parts.fragment,
            )
        )

    def is_valid_file_url(self, url):
        if not url:
            return False

        try:
            parts = urlsplit(url)
            hostname = parts.hostname
        except ValueError:
            return False

        if parts.scheme not in {"http", "https"}:
            return False
        if not hostname or "." not in hostname:
            return False
        if not parts.path:
            return False

        return posixpath.splitext(parts.path)[1].lower() == ".pdf"

    def load_link_cache(self):
        if not self.link_cache_file.exists():
            return {}

        try:
            with self.link_cache_file.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            self.log.warning(f"could not read link cache: {exc}")
            return {}

        return data if isinstance(data, dict) else {}

    def save_link_cache(self):
        if not self.link_cache:
            return

        self.link_cache_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.link_cache_file.with_name(
            f"{self.link_cache_file.name}.tmp"
        )
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump(self.link_cache, handle, ensure_ascii=False, indent=2)
        os.replace(temporary, self.link_cache_file)

    def cached_link_result(self, url):
        entry = self.link_cache.get(url)
        if not isinstance(entry, dict):
            return None

        checked_at = entry.get("checked_at")
        if not isinstance(checked_at, (int, float)):
            return None
        if time.time() - checked_at > self.link_cache_ttl:
            return None

        return entry

    def is_valid_link_response(self, status, content_type):
        if status not in {200, 206}:
            return False

        content_type = (content_type or "").lower()
        if "pdf" in content_type:
            return True
        if not content_type:
            return True

        return content_type in {
            "application/octet-stream",
            "binary/octet-stream",
            "application/force-download",
        }

    def check_link(self, url):
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/pdf,*/*",
        }
        last_status = None
        last_content_type = None
        last_error = None

        for method in ("HEAD", "GET"):
            request_headers = dict(headers)
            if method == "GET":
                request_headers["Range"] = "bytes=0-1023"

            try:
                response = requests.request(
                    method,
                    url,
                    headers=request_headers,
                    stream=True,
                    timeout=self.link_check_timeout,
                    allow_redirects=True,
                )
                try:
                    last_status = response.status_code
                    last_content_type = response.headers.get("Content-Type")
                    last_error = None
                    if self.is_valid_link_response(
                        last_status, last_content_type
                    ):
                        return {
                            "valid": True,
                            "status": last_status,
                            "content_type": last_content_type,
                        }
                finally:
                    response.close()
            except requests.RequestException as exc:
                last_error = str(exc)

        return {
            "valid": False,
            "status": last_status,
            "content_type": last_content_type,
            "error": last_error,
        }

    def check_links(self, urls, label, progress_every=500):
        urls = list(dict.fromkeys(urls))
        results = {}
        pending = []
        cached = 0

        for url in urls:
            entry = self.cached_link_result(url)
            if entry is None:
                pending.append(url)
            else:
                results[url] = entry
                cached += 1

        if pending:
            self.log.step(
                "links",
                f"checking {len(pending)} {label} ({cached} cached)",
            )
            workers = min(self.link_check_workers, len(pending))
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(self.check_link, url): url for url in pending
                }
                done = 0
                for future in as_completed(futures):
                    url = futures[future]
                    try:
                        result = future.result()
                    except Exception as exc:
                        result = {
                            "valid": False,
                            "status": None,
                            "error": str(exc),
                        }

                    result["checked_at"] = time.time()
                    self.link_cache[url] = result
                    results[url] = result
                    done += 1

                    if progress_every and done % progress_every == 0:
                        self.log.progress(
                            f"checked {done}/{len(pending)} {label}"
                        )
        else:
            self.log.step("links", f"all {len(urls)} {label} loaded from cache")

        return results, {"checked": len(pending), "cached": cached}

    def recovery_candidates(self, book, file_url):
        parts = urlsplit(file_url)
        name = posixpath.basename(parts.path)
        if not name or posixpath.splitext(name)[1].lower() != ".pdf":
            return []

        org_id = self.normalize_text(book.get("orgId"))
        book_id = self.normalize_text(book.get("id"))
        host = "https://api.saladigital.org"
        candidates = []

        def add(url):
            if url and url != file_url and url not in candidates:
                candidates.append(url)

        if book_id:
            add(f"{host}/public/books/{book_id}/{name}")
            add(f"{host}/public/books/{book_id}/pdf/{name}")
            add(f"{host}/public/books/{book_id}/pdfs/{name}")
        if org_id:
            add(f"{host}/public/orgs/{org_id}/pdf/{name}")
            add(f"{host}/public/orgs/{org_id}/pdfs/{name}")
            add(f"{host}/public/books/{org_id}/{name}")
        add(f"{host}/public/uploads/books/{name}")

        return candidates

    def log_dropped_file(self, book, raw_file, reason, stats):
        dropped = (
            stats["changes"]["records_dropped_missing_file"]
            + stats["changes"]["records_dropped_invalid_file"]
            + stats["changes"]["records_dropped_unreachable_file"]
        )
        if dropped > 5:
            return

        title = self.normalize_text(book.get("title"))
        book_id = self.normalize_text(book.get("id"))
        label = title or book_id or "unknown"
        self.log.warning(
            f"dropped {reason}: {label[:80]} -> {str(raw_file)[:160]}"
        )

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

        category_id = self.normalize_text(category.get("id"))
        category_title_kh = self.normalize_text(category_title.get("kh"))
        category_title_en = self.normalize_text(category_title.get("en"))

        if not category_id or not category_title_kh or not category_title_en:
            detail = (
                CATEGORY_DETAIL_BY_ID.get(category_id)
                or CATEGORY_DETAIL.get(category_title_en)
                or self.categorize_book(book.get("title"))
            )
            category_id = category_id or detail["id"]
            category_title_kh = category_title_kh or detail["title"]["kh"]
            category_title_en = category_title_en or detail["title"]["en"]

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
        temporary_output = self.output_file.with_name(
            f"{self.output_file.name}.tmp"
        )
        stats = {
            "input": {"file": relative_path(self.input_file)},
            "output": {"file": relative_path(self.output_file)},
            "before": {
                "records": 0,
                "invalid_records": 0,
                "categories_missing": 0,
                "subcategories_missing": 0,
                "file_urls_missing": 0,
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
            "links": {
                "unique": 0,
                "checked": 0,
                "cached": 0,
                "valid": 0,
                "invalid": 0,
                "candidate_urls": 0,
                "recovered": 0,
                "unrecoverable": 0,
                "cache_file": relative_path(self.link_cache_file),
            },
            "changes": {
                "records_dropped": 0,
                "records_dropped_missing_file": 0,
                "records_dropped_invalid_file": 0,
                "records_dropped_unreachable_file": 0,
                "categories_filled": 0,
                "subcategories_filled": 0,
                "file_urls_fixed": 0,
                "file_urls_recovered": 0,
                "invalid_records_skipped": 0,
            },
            "status": "failed",
            "error": None,
            "duration_seconds": None,
        }

        try:
            self.log.phase_start("start cleaning metadata")
            self.log.step("load", f"read {relative_path(self.input_file)}")

            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            self.link_cache = self.load_link_cache()

            books = []
            unique_urls = set()

            with self.input_file.open("r", encoding="utf-8") as source:
                self.log.step("transform", "flatten fields and normalize values")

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
                    if not isinstance(raw_file, str) or not raw_file.strip():
                        stats["before"]["file_urls_missing"] += 1
                        stats["changes"]["records_dropped_missing_file"] += 1
                        self.log_dropped_file(
                            book, raw_file, "missing file link", stats
                        )
                        continue

                    recovered_file = self.normalize_file_url(raw_file)
                    if not self.is_valid_file_url(recovered_file):
                        stats["before"]["file_urls_invalid"] += 1
                        stats["changes"]["records_dropped_invalid_file"] += 1
                        self.log_dropped_file(
                            book, raw_file, "invalid file link format", stats
                        )
                        continue

                    if recovered_file != raw_file:
                        stats["changes"]["file_urls_fixed"] += 1

                    book = dict(book)
                    book["file"] = recovered_file
                    books.append(book)
                    unique_urls.add(recovered_file)

            stats["links"]["unique"] = len(unique_urls)
            self.log.step(
                "links",
                f"{len(books)} records, {len(unique_urls)} unique file links",
            )

            original_results, counts = self.check_links(unique_urls, "file links")
            stats["links"]["checked"] += counts["checked"]
            stats["links"]["cached"] += counts["cached"]

            valid_original = {
                url
                for url, result in original_results.items()
                if result.get("valid")
            }
            invalid_original = unique_urls - valid_original
            stats["links"]["valid"] = len(valid_original)
            stats["links"]["invalid"] = len(invalid_original)

            if unique_urls:
                invalid_ratio = len(invalid_original) / len(unique_urls)
                if invalid_ratio > self.link_failure_abort_ratio:
                    raise RuntimeError(
                        "too many invalid file links "
                        f"({len(invalid_original)}/{len(unique_urls)} = "
                        f"{invalid_ratio:.1%}); refusing to drop records. "
                        "Check the network or the link cache."
                    )

            repairs = []
            candidate_urls = set()
            for book in books:
                file_url = book["file"]
                if file_url in valid_original:
                    continue

                candidates = self.recovery_candidates(book, file_url)
                repairs.append((book, candidates))
                candidate_urls.update(candidates)

            stats["links"]["candidate_urls"] = len(candidate_urls)
            candidate_results = {}
            if candidate_urls:
                candidate_results, counts = self.check_links(
                    candidate_urls, "recovery candidates"
                )
                stats["links"]["checked"] += counts["checked"]
                stats["links"]["cached"] += counts["cached"]

            repair_candidates = {
                id(book): candidates for book, candidates in repairs
            }
            kept_books = []

            for book in books:
                file_url = book["file"]
                if file_url in valid_original:
                    kept_books.append(book)
                    continue

                recovered_file = None
                for candidate in repair_candidates.get(id(book), []):
                    if candidate_results.get(candidate, {}).get("valid"):
                        recovered_file = candidate
                        break

                if recovered_file:
                    book["file"] = recovered_file
                    stats["changes"]["file_urls_recovered"] += 1
                    stats["links"]["recovered"] += 1
                    kept_books.append(book)
                else:
                    stats["changes"]["records_dropped_unreachable_file"] += 1
                    stats["links"]["unrecoverable"] += 1
                    self.log_dropped_file(
                        book, file_url, "unreachable file link", stats
                    )

            self.log.step("write", f"write {len(kept_books)} records")

            with temporary_output.open("w", encoding="utf-8") as target:
                for book in kept_books:
                    category = book.get("category") or {}
                    category_missing = not category.get("id")
                    subcategories_missing = not (book.get("subcategories") or [])

                    record = self.clean_book(book)
                    target.write(json.dumps(record, ensure_ascii=False) + "\n")

                    stats["after"]["records"] += 1

                    if category_missing and record.get("category_id"):
                        stats["changes"]["categories_filled"] += 1

                    if subcategories_missing and (
                        record.get("subcategories_kh")
                        or record.get("subcategories_en")
                    ):
                        stats["changes"]["subcategories_filled"] += 1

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

                    if not self.is_valid_file_url(record.get("file")):
                        stats["after"]["file_urls_invalid"] += 1

                    if (
                        self.progress_every
                        and stats["after"]["records"] % self.progress_every == 0
                    ):
                        self.log.progress(
                            f"processed {stats['after']['records']} records"
                        )

            os.replace(temporary_output, self.output_file)
            stats["status"] = "success"
        except Exception as exc:
            if temporary_output.exists():
                try:
                    temporary_output.unlink()
                except OSError:
                    pass
            stats["status"] = "failed"
            stats["error"] = str(exc)
            self.log.error(f"stopped: {exc}")
            raise
        finally:
            try:
                self.save_link_cache()
            except OSError as exc:
                self.log.warning(f"could not save link cache: {exc}")

            before = stats["before"]
            after = stats["after"]
            changes = stats["changes"]

            changes["records_dropped"] = (
                changes["records_dropped_missing_file"]
                + changes["records_dropped_invalid_file"]
                + changes["records_dropped_unreachable_file"]
            )
            changes["invalid_records_skipped"] = before["invalid_records"]

            stats["duration_seconds"] = round(time.perf_counter() - started, 2)
            append_report("clean", stats)

            if stats["status"] == "success":
                summary = (
                    f"{before['records']} -> {after['records']} records, "
                    f"{stats['duration_seconds']}s -> "
                    f"{relative_path(self.output_file)}"
                )
            else:
                summary = (
                    f"{before['records']} records, no output written, "
                    f"{stats['duration_seconds']}s"
                )

            self.log.step("summary", summary)
            self.log.info(
                f"categories filled {changes['categories_filled']}; "
                f"subcategories filled {changes['subcategories_filled']}; "
                f"file urls fixed {changes['file_urls_fixed']}; "
                f"file urls recovered {changes['file_urls_recovered']}; "
                f"dropped missing files {changes['records_dropped_missing_file']}; "
                f"dropped invalid files {changes['records_dropped_invalid_file']}; "
                f"dropped unreachable files "
                f"{changes['records_dropped_unreachable_file']}; "
                f"link checks {stats['links']['checked']} "
                f"({stats['links']['cached']} cached); "
                f"invalid skipped {changes['invalid_records_skipped']}"
            )

            if stats["status"] == "success":
                self.log.success("clean completed")
            elif stats["status"] == "partial":
                self.log.warning("clean stopped early")
            else:
                self.log.error(f"clean failed: {stats['error']}")

        return stats["after"]["records"]

if __name__ == "__main__":
    BookCleaner().clean()
