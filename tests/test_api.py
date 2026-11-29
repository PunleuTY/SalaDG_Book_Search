from fastapi.testclient import TestClient

from backend.main import app, index
from retrieval.search import search

client = TestClient(app)


def get_json(url, **params):
    response = client.get(url, params=params)
    assert response.status_code == 200, response.text
    return response.json()


# ---------- basics ----------

def test_health():
    data = get_json("/api/health")
    assert data["status"] == "ok"
    assert data["books_indexed"] > 0


def test_filters_list():
    data = get_json("/api/filters")
    assert "KH" in data["languages"]
    assert len(data["categories"]) == 11
    assert "12" in data["grades"]


# ---------- search ----------

def test_search_returns_books():
    data = get_json("/api/search", q="mathematics")
    assert data["total"] > 0
    assert 0 < len(data["results"]) <= 10
    assert all(item["book"]["title"] for item in data["results"])


def test_search_khmer_query():
    data = get_json("/api/search", q="គណិតវិទ្យា")
    assert data["total"] > 0


def test_search_keeps_engine_order():
    """The API must show books in exactly the order the search engine ranks them."""
    expected = [b for b, _ in search("mathematics", index, top_k=index.document_count, expand=True)]
    data = get_json("/api/search", q="mathematics", page_size=10)
    assert [item["book"]["book_id"] for item in data["results"]] == expected[:10]


def test_search_no_match():
    data = get_json("/api/search", q="xyzxyzxyz")
    assert data["total"] == 0
    assert data["results"] == []


def test_search_empty_query_rejected():
    assert client.get("/api/search", params={"q": ""}).status_code == 422


# ---------- filters ----------

def test_language_filter():
    everything = get_json("/api/search", q="mathematics")
    khmer = get_json("/api/search", q="mathematics", language="KH")
    assert 0 < khmer["total"] <= everything["total"]
    assert all(item["book"]["language"] == "KH" for item in khmer["results"])


def test_grade_filter():
    data = get_json("/api/search", q="mathematics", grade="12")
    assert data["total"] > 0
    for item in data["results"]:
        grades = [g.strip() for g in item["book"]["grade"].split("|")]
        assert "12" in grades


def test_category_filter():
    data = get_json("/api/search", q="mathematics", category="Science")
    assert data["total"] > 0
    assert all(item["book"]["category_en"] == "Science" for item in data["results"])


# ---------- pages ----------

def test_pagination_continues_the_ranking():
    page1 = get_json("/api/search", q="mathematics", page=1, page_size=3)
    page2 = get_json("/api/search", q="mathematics", page=2, page_size=3)
    assert [item["rank"] for item in page1["results"]] == [1, 2, 3]
    assert [item["rank"] for item in page2["results"]] == [4, 5, 6]
    ids1 = {item["book"]["book_id"] for item in page1["results"]}
    ids2 = {item["book"]["book_id"] for item in page2["results"]}
    assert ids1.isdisjoint(ids2)


def test_page_zero_rejected():
    assert client.get("/api/search", params={"q": "mathematics", "page": 0}).status_code == 422


# ---------- browse (home page list) ----------

def test_browse_popular_is_sorted_by_views():
    data = get_json("/api/browse", sort="popular", page_size=20)
    views = [item["book"]["views"] for item in data["results"]]
    assert views == sorted(views, reverse=True)


def test_browse_newest_is_sorted_by_date():
    data = get_json("/api/browse", sort="new", page_size=20)
    dates = [item["book"]["created_at"] for item in data["results"]]
    assert dates == sorted(dates, reverse=True)


def test_browse_wrong_sort_rejected():
    assert client.get("/api/browse", params={"sort": "banana"}).status_code == 422


# ---------- book details and PDF ----------

def first_book(**params):
    return get_json("/api/search", q="mathematics", **params)["results"][0]["book"]


def test_book_detail():
    book = first_book()
    detail = get_json(f"/api/books/{book['book_id']}")
    assert detail["title"] == book["title"]
    assert isinstance(detail["tags"], list)


def test_unknown_book_is_404():
    assert client.get("/api/books/doesnotexist").status_code == 404


def test_pdf_download_redirects_to_https():
    book = first_book()
    assert book["pdf_url"]
    response = client.get(f"/api/books/{book['book_id']}/pdf/download", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"].startswith("https://")


def test_pdf_of_unknown_book_is_404():
    assert client.get("/api/books/doesnotexist/pdf/view").status_code == 404
    assert client.get("/api/books/doesnotexist/pdf/download", follow_redirects=False).status_code == 404