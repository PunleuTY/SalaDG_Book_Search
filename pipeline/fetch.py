import json
import sys
import time
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (  # noqa: E402
    API_URL,
    CHECKPOINT_PATH,
    LIMIT,
    MAX_RETRIES,
    OUTPUT_RAW_FILE,
    RATE_LIMIT_DELAY,
    REQUEST_DELAY,
    RETRY_DELAY,
)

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
    ):
        self.api_url = api_url
        self.limit = limit
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.request_delay = request_delay
        self.rate_limit_delay = rate_limit_delay
        self.output_file = Path(output_file)
        self.checkpoint_path = Path(checkpoint_path)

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

    def crawl(self, start_offset=None):
        checkpoint = self.load_checkpoint()
        offset = checkpoint["offset"] if start_offset is None else start_offset
        print(f"Resuming from offset: {offset}")

        if offset == 1 and self.output_file.exists():
            self.output_file.unlink()
            print(f"Cleared existing raw file: {self.output_file}")

        total = None
        while True:
            result = None
            error = None

            for attempt in range(1, self.max_retries + 1):
                try:
                    result = self.fetch_books(self.limit, offset)
                    break
                except requests.RequestException as exc:
                    error = exc
                    status = exc.response.status_code if exc.response is not None else None
                    wait = self._retry_wait(exc)
                    if status == 429:
                        print(
                            f"[Rate limited] HTTP 429 at offset {offset}. "
                            f"Waiting {wait:.1f}s before retry {attempt}/{self.max_retries}."
                        )
                    else:
                        print(
                            f"[Retry {attempt}/{self.max_retries}] Error at offset "
                            f"{offset}: {exc}. Waiting {wait:.1f}s."
                        )
                    time.sleep(wait)

            if result is None:
                print(f"Max retries reached at offset {offset}. Stopping.")
                print(f"Last error: {error}")
                break

            books = result.get("books") or []
            total = result.get("total", total)

            if not books:
                print(f"Reached end or empty page at offset {offset}. Stopping.")
                break

            self.append_jsonl(books)
            print(f"Saved {len(books)} books at offset {offset}/{total}")

            offset += 1
            self.save_checkpoint(offset)

            if total is not None and offset * self.limit > total:
                print(f"Reached end of dataset. Total books: {total}")
                break

            time.sleep(self.request_delay)


if __name__ == "__main__":
    BookFetcher().crawl()
