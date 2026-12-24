import json
import math
import sqlite3
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse, StreamingResponse

from preprocess import load_index
from retrieval import BooleanQueryError, boolean_search, search, search_grouped

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "books.sqlite"

app = FastAPI(title="Khmer Book Search")

index = load_index()  


def connect():
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)  # read-only
    conn.row_factory = sqlite3.Row
    return conn


def get_books(ids):
    """Look up books by ID in SQLite. Returns {book_id: book}."""
    if not ids:
        return {}
    marks = ",".join("?" * len(ids))
    conn = connect()
    try:
        rows = conn.execute(f"SELECT * FROM books WHERE book_id IN ({marks})", ids).fetchall()
    finally:
        conn.close()
    return {row["book_id"]: dict(row) for row in rows}


def clean(book):
    """Lists are stored as JSON text in SQLite; turn them back into real lists."""
    for key in ("subcategories_en", "subcategories_kh", "tags"):
        book[key] = json.loads(book[key] or "[]")
    return book


def load_filter_table():
    """Small in-memory table used to filter results and to order the browse list."""
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT book_id, language, category_en, grade, views, created_at FROM books"
        ).fetchall()
    finally:
        conn.close()
    table = {}
    for row in rows:
        grades = {g.strip() for g in (row["grade"] or "").split("|") if g.strip()}
        table[row["book_id"]] = {
            "language": row["language"],
            "category": row["category_en"],
            "grades": grades,
            "views": row["views"] or 0,
            "created_at": row["created_at"] or "",
        }
    return table


FILTER_TABLE = load_filter_table()

# Browse orders (no search word): built once at startup
POPULAR_ORDER = sorted(FILTER_TABLE, key=lambda b: FILTER_TABLE[b]["views"], reverse=True)
NEWEST_ORDER = sorted(FILTER_TABLE, key=lambda b: FILTER_TABLE[b]["created_at"], reverse=True)


def matches(book_id, language, category, grade):
    info = FILTER_TABLE.get(book_id)
    if info is None:
        return False
    if language and info["language"] != language:
        return False
    if category and info["category"] != category:
        return False
    if grade and grade not in info["grades"]:   # "7 | 8 | 9" matches 7, 8 or 9
        return False
    return True


@app.get("/api/health")
def health():
    return {"status": "ok", "books_indexed": index.document_count}


@app.get("/api/filters")
def filter_options():
    """Values for the website's dropdown menus, read from the real data."""
    languages = set()
    categories = set()
    grades = set()
    for info in FILTER_TABLE.values():
        if info["language"]:
            languages.add(info["language"])
        if info["category"]:
            categories.add(info["category"])
        grades.update(info["grades"])

    def grade_order(g):
        # numbers first (1, 2, ... 12), then words like "bachelor"
        return (0, int(g), "") if g.isdigit() else (1, 0, g)

    return {
        "languages": sorted(languages),
        "categories": sorted(categories),
        "grades": sorted(grades, key=grade_order),
    }


def make_page(query, ids_with_scores, page, page_size):
    """Cut one page out of an ordered list and attach book details from SQLite."""
    total = len(ids_with_scores)
    start = (page - 1) * page_size
    page_items = ids_with_scores[start:start + page_size]
    books = get_books([book_id for book_id, _ in page_items])

    items = []
    for position, (book_id, score) in enumerate(page_items, start=start + 1):
        book = books.get(book_id)
        if book is None:
            continue
        items.append({
            "rank": position,
            "score": None if score is None else round(score, 3),
            "book": clean(book),
        })

    return {
        "query": query,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": math.ceil(total / page_size),
        "results": items,
    }


@app.get("/api/search")
def search_books(
    q: str = Query(..., min_length=1, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    language: Optional[str] = None,
    category: Optional[str] = None,
    grade: Optional[str] = None,
    method: str = Query("bm25", pattern="^(bm25|tfidf|boolean)$"),
):
    if not q.strip():
        raise HTTPException(status_code=400, detail="Enter a search word")
    # 1. find matching books with the chosen method
    if method == "boolean":
        try:
            found = boolean_search(q, index)
        except BooleanQueryError as error:
            raise HTTPException(status_code=400, detail=str(error))
        # Boolean results have no relevance score, so show the most viewed first
        ranked = [(b, None) for b in POPULAR_ORDER if b in found]
    elif method == "tfidf":
        ranked = search(q, index, algorithm="tfidf", top_k=index.document_count)
    else:
        ranked = search_grouped(q, index, top_k=index.document_count)
    # 2. keep only books that match the filters (order is unchanged)
    ranked = [(b, s) for b, s in ranked if matches(b, language, category, grade)]
    # 3 + 4. cut out the page and fetch its details
    return make_page(q, ranked, page, page_size)


@app.get("/api/browse")
def browse_books(
    sort: str = Query("popular", pattern="^(popular|new)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    language: Optional[str] = None,
    category: Optional[str] = None,
    grade: Optional[str] = None,
):
    """List books with no search word, most popular or newest first."""
    order = NEWEST_ORDER if sort == "new" else POPULAR_ORDER
    ids = [(b, None) for b in order if matches(b, language, category, grade)]
    return make_page("", ids, page, page_size)


@app.get("/api/books/{book_id}")
def book_detail(book_id: str):
    book = get_books([book_id]).get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return clean(book)


def pdf_url_for(book_id):
    """Find a book's PDF address in the database. Never uses addresses typed by the visitor."""
    book = get_books([book_id]).get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    url = book.get("pdf_url")
    if not url or not url.startswith("https://"):
        raise HTTPException(status_code=404, detail="PDF not available for this book")
    return url


@app.get("/api/books/{book_id}/pdf/view")
def view_pdf(book_id: str):
    """Fetch the PDF from Sala and show it in the browser (inline) instead of downloading."""
    url = pdf_url_for(book_id)
    client = httpx.Client(timeout=30)
    try:
        upstream = client.send(client.build_request("GET", url), stream=True)
    except httpx.HTTPError as e:
        client.close()
        print("PDF fetch failed:", type(e).__name__, e)
        raise HTTPException(status_code=502, detail="Could not reach the PDF server")

    if upstream.status_code != 200:
        upstream.close()
        client.close()
        raise HTTPException(status_code=404, detail="PDF file not found at the source")

    def stream():
        try:
            yield from upstream.iter_bytes()  # pass the file along piece by piece
        finally:
            upstream.close()
            client.close()

    headers = {"Content-Disposition": f'inline; filename="{book_id}.pdf"'}
    if "content-length" in upstream.headers:
        headers["Content-Length"] = upstream.headers["content-length"]
    return StreamingResponse(stream(), media_type="application/pdf", headers=headers)


@app.get("/api/books/{book_id}/pdf/download")
def download_pdf(book_id: str):
    return RedirectResponse(pdf_url_for(book_id), status_code=302)