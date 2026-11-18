import json
import sys
import time
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import (  # noqa: E402
    API_URL,
    CHECKPOINT_PATH,
    LIMIT,
    MAX_RETRIES,
    OUTPUT_RAW_FILE,
    RATE_LIMIT_DELAY,
    REQUEST_DELAY,
    RETRY_DELAY,
)
from utils.log import PipelineLogger  # noqa: E402
from utils.report import append_report, relative_path  # noqa: E402

QUERY = """
query getAllBooks($limit: Int, $offset: Int, $cate: String, $sort: String, $search: String) {
  books(limit: $limit, offset: $offset, cate: $cate, sort: $sort, search: $search) {
    total
    books {
      id
      title
      views
      downloads
      thumbnail
      createdAt
      file
      orgId
      slug
      ownerId
      updatedAt
      language
      category {
        id
        title { kh en }
      }
      subcategories {
        title { kh en }
      }
      tags {
        id
        title
      }
    }
  }
}
"""


class BookFetcher:
    def __init__(
        self,
        api_url=API_URL,
        limit=LIMIT,
        max_retries=MAX_RETRIES,
        retry_delay=RETRY_DELAY,
        request_delay=REQUEST_DELAY,
        rate_limit_delay=RATE_LIMIT_DELAY,
        output_file=OUTPUT_RAW_FILE,
        checkpoint_path=CHECKPOINT_PATH,
        logger=None,
    ):
        self.api_url = api_url
        self.limit = limit
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.request_delay = request_delay
        self.rate_limit_delay = rate_limit_delay
        self.output_file = Path(output_file)
        self.checkpoint_path = Path(checkpoint_path)
        self.log = logger or PipelineLogger("fetch")

    def load_checkpoint(self):
        if self.checkpoint_path.exists():
            with self.checkpoint_path.open("r", encoding="utf-8") as f:
                return json.load(f)
        return {"offset": 1}

    def save_checkpoint(self, offset):
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with self.checkpoint_path.open("w", encoding="utf-8") as f:
            json.dump({"offset": offset}, f)

    def fetch_books(self, limit, offset):
        payload = {
            "operationName": "getAllBooks",
            "variables": {
                "limit": limit,
                "offset": offset,
                "cate": None,
                "search": "",
            },
            "extensions": {
                "clientLibrary": {
                    "name": "@apollo/client",
                    "version": "4.1.4",
                }
            },
            "query": QUERY,
        }
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
        }

        response = requests.post(self.api_url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()["data"]["books"]

    def append_jsonl(self, records):
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        with self.output_file.open("a", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _retry_wait(self, error):
        if error.response is not None and error.response.status_code == 429:
            retry_after = error.response.headers.get("Retry-After")
            if retry_after is not None:
                try:
                    return max(float(retry_after), self.rate_limit_delay)
                except ValueError:
                    pass
            return self.rate_limit_delay
        return self.retry_delay

    def _count_raw_records(self):
        if not self.output_file.exists():
            return 0
        with self.output_file.open("rb") as f:
            return sum(1 for _ in f)

    def crawl(self, start_offset=None):
        started = time.perf_counter()
        checkpoint = self.load_checkpoint()
        offset = checkpoint["offset"] if start_offset is None else start_offset
        before_records = self._count_raw_records()
        total = None

        stats = {
            "input": {
                "api_url": self.api_url,
                "checkpoint_file": relative_path(self.checkpoint_path),
                "start_offset": offset,
            },
            "output": {
                "file": relative_path(self.output_file),
            },
            "before": {
                "raw_records": before_records,
                "next_offset": offset,
            },
            "after": {
                "raw_records": before_records,
                "next_offset": offset,
                "total_available": None,
            },
            "changes": {
                "records_added": 0,
                "pages_fetched": 0,
                "retries": 0,
                "rate_limited": 0,
                "file_cleared": False,
            },
            "status": "failed",
            "stop_reason": None,
            "error": None,
            "duration_seconds": None,
        }

        try:
            self.log.phase_start("start fetching books")
            self.log.step("checkpoint", f"resume from offset {offset}")

            if offset == 1 and self.output_file.exists():
                self.output_file.unlink()
                stats["changes"]["file_cleared"] = True
                self.log.info(f"cleared existing {relative_path(self.output_file)}")

            while True:
                self.log.step(
                    "request",
                    f"fetching offset {offset} (limit {self.limit})",
                )
                result = None
                error = None

                for attempt in range(1, self.max_retries + 1):
                    try:
                        result = self.fetch_books(self.limit, offset)
                        break
                    except requests.RequestException as exc:
                        error = exc
                        stats["changes"]["retries"] += 1
                        status = (
                            exc.response.status_code
                            if exc.response is not None
                            else None
                        )
                        wait = self._retry_wait(exc)
                        if status == 429:
                            stats["changes"]["rate_limited"] += 1
                            self.log.warning(
                                f"HTTP 429 at offset {offset}; wait {wait:.1f}s; "
                                f"retry {attempt}/{self.max_retries}"
                            )
                        else:
                            self.log.warning(
                                f"error at offset {offset}: {exc}; "
                                f"wait {wait:.1f}s; retry "
                                f"{attempt}/{self.max_retries}"
                            )
                        time.sleep(wait)

                if result is None:
                    stats["stop_reason"] = "max_retries"
                    stats["status"] = (
                        "partial" if stats["changes"]["records_added"] else "failed"
                    )
                    stats["error"] = str(error)
                    self.log.error(
                        f"max retries at offset {offset}; last error: {error}"
                    )
                    break

                books = result.get("books") or []
                total = result.get("total", total)

                if not books:
                    stats["stop_reason"] = "empty_page"
                    stats["status"] = "success"
                    self.log.info(f"empty page at offset {offset}; stop")
                    break

                self.append_jsonl(books)
                stats["changes"]["pages_fetched"] += 1
                stats["changes"]["records_added"] += len(books)
                self.log.progress(
                    f"saved {len(books)} books (offset {offset}/{total})"
                )

                offset += 1
                stats["after"]["next_offset"] = offset
                self.save_checkpoint(offset)

                if total is not None and offset * self.limit > total:
                    stats["stop_reason"] = "reached_total"
                    stats["status"] = "success"
                    self.log.info(f"reached end of dataset ({total} books)")
                    break

                time.sleep(self.request_delay)
        except Exception as exc:
            stats["status"] = "failed"
            stats["stop_reason"] = "error"
            stats["error"] = str(exc)
            self.log.error(f"stopped: {exc}")
            raise
        finally:
            stats["after"]["raw_records"] = self._count_raw_records()
            stats["after"]["next_offset"] = offset
            stats["after"]["total_available"] = total
            stats["duration_seconds"] = round(time.perf_counter() - started, 2)
            append_report("fetch", stats)

            changes = stats["changes"]
            self.log.step(
                "summary",
                f"{changes['records_added']} added, "
                f"{changes['pages_fetched']} pages, "
                f"{changes['retries']} retries, "
                f"{stats['duration_seconds']}s -> "
                f"{relative_path(self.output_file)}",
            )
            if stats["status"] == "success":
                self.log.success("fetch completed")
            elif stats["status"] == "partial":
                self.log.warning("fetch stopped early")
            else:
                self.log.error(f"fetch failed: {stats['error']}")


if __name__ == "__main__":
    BookFetcher().crawl()
