import json
import sqlite3
from pathlib import Path
from fastapi.responses import RedirectResponse
from fastapi import FastAPI, HTTPException, Query

from preprocess import load_index
from retrieval.search import search

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "books.sqlite"

app = FastAPI(title="Khmer Book Search")

index = load_index()  


def get_books(ids):
    """Look up books by ID in SQLite. Returns {book_id: book}."""
    if not ids:
        return {}
    marks = ",".join("?" * len(ids))
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)  # read-only
    conn.row_factory = sqlite3.Row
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


@app.get("/api/health")
def health():
    return {"status": "ok", "books_indexed": index.document_count}


@app.get("/api/search")
def search_books(q: str = Query(..., min_length=1), top_k: int = 10):
    ranked = search(q, index, top_k=top_k, expand=False)    #wait punlue to push the biligual.py to replace the expand
    books = get_books([book_id for book_id, _ in ranked])   # SQLite: {id: book}

    items = []
    for rank, (book_id, score) in enumerate(ranked, start=1):  
        book = books.get(book_id)
        if book is None:
            continue
        items.append({"rank": rank, "score": round(score, 3), "book": clean(book)})
    return {"query": q, "results": items}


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
    return RedirectResponse(pdf_url_for(book_id), status_code=302)


@app.get("/api/books/{book_id}/pdf/download")
def download_pdf(book_id: str):
    return RedirectResponse(pdf_url_for(book_id), status_code=302)