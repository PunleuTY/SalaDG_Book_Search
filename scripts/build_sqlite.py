"""Build data/books.sqlite from data/processed/books_graded.jsonl."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "processed" / "books_graded.jsonl"
TARGET = ROOT / "data" / "books.sqlite"

SCHEMA = """
CREATE TABLE books (
  book_id          TEXT PRIMARY KEY,
  title            TEXT NOT NULL,
  language         TEXT,
  category_en      TEXT,
  category_kh      TEXT,
  subcategories_en TEXT,
  subcategories_kh TEXT,
  tags             TEXT,
  grade            TEXT,
  thumbnail_url    TEXT,
  pdf_url          TEXT,
  views            INTEGER,
  downloads        INTEGER,
  created_at       TEXT,
  updated_at       TEXT
);
CREATE INDEX idx_books_language ON books(language);
CREATE INDEX idx_books_category ON books(category_en);
"""


def to_date(ms):
    """Sala stores dates as milliseconds since 1970 (as text). Convert to a readable date."""
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def to_json(value):
    """Lists are stored as JSON text, e.g. ["a", "b"]."""
    return json.dumps(value or [], ensure_ascii=False)


def to_row(b):
    grade = (b.get("grade") or "").strip()
    return (
        str(b["id"]),
        (b.get("title") or "").strip() or f"Untitled book (ID {b['id']})",
        b.get("language") or None,
        b.get("category_title_en") or None,
        b.get("category_title_kh") or None,
        to_json(b.get("subcategories_en")),
        to_json(b.get("subcategories_kh")),
        to_json(b.get("tags")),
        None if grade in ("", "unknown") else grade,   # unknown grade -> NULL (empty)
        b.get("thumbnail") or None,
        b.get("file") or None,
        b.get("views"),
        b.get("downloads"),
        to_date(b.get("createdAt")),
        to_date(b.get("updatedAt")),
    )


def main():
    if not SOURCE.exists():
        raise SystemExit(f"Missing {SOURCE}. Run the pipeline first: python pipeline")

    rows = []
    with open(SOURCE, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                book = json.loads(line)
                if book.get("id"):          # a book without an ID cannot be stored
                    rows.append(to_row(book))

    TARGET.unlink(missing_ok=True)           # rebuild from scratch every time
    conn = sqlite3.connect(TARGET)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT OR REPLACE INTO books VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    conn.close()
    print(f"Wrote {count} books to {TARGET}")


if __name__ == "__main__":
    main()