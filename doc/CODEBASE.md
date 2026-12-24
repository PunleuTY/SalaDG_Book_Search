# Codebase Guide

This document explains how the SalaDG Book Search codebase is organized, how
data flows through the system, and which modules own each part of the
Information Retrieval pipeline. High-level motivation, usage, and evaluation
results are in the root [`README.md`](../README.md).

## Architecture and data flow

```text
Sala Digital GraphQL API
        |
        v
pipeline/fetch.py      -> data/raw/books.jsonl + checkpoint.json
        |
        v
pipeline/clean.py      -> data/processed/books_cleaned.jsonl
        |
        v
pipeline/grade.py      -> data/processed/books_graded.jsonl
        |
        +------------------------------+
        |                              |
        v                              v
preprocess/ (NLP + index)      scripts/build_sqlite.py
        |                              |
        v                              v
data/index/*.json              data/books.sqlite
        |                              |
        +--------------+---------------+
                       |
                       v
              retrieval/ (search engine)
                       |
                       v
              backend/main.py (FastAPI)
                       |
                       v
              frontend/ (React + Vite)
```

Evaluation sits beside retrieval and consumes the same index, corpus, and
queries:

```text
evaluation/queries.csv + evaluation/qrels.csv
        + preprocess.load_index()
        + retrieval.search()
        |
        v
evaluation/metrics.py -> evaluation reports + data/evaluation/*.csv
```

## Directory overview

### `pipeline/` — data collection and preparation

| File          | Responsibility                                                                                                                                                                                                                                                                                                           |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `fetch.py`    | `BookFetcher` sends GraphQL `getAllBooks` requests with offset pagination. Handles retries, rate limiting (429), timeouts, checkpoints, and appends raw records to JSONL.                                                                                                                                                |
| `clean.py`    | `BookCleaner` normalizes text (NFC, whitespace, control characters), flattens category/subcategory/tag structures, fills missing categories from rules, validates PDF URLs, checks links (cached for 7 days), tries recovery URL patterns, drops unrecoverable link records, and atomically replaces the cleaned output. |
| `grade.py`    | `GradeExtractor` extracts grade/education-level information from titles, tags, and subcategories using regexes and Khmer/Arabic numeral normalization. Falls back to degree or school-level labels (`primary`, `upper_secondary`, `phd`, etc.) or `unknown`.                                                             |
| `pipeline.py` | `Pipeline` runs fetch → clean → grade sequentially.                                                                                                                                                                                                                                                                      |
| `__main__.py` | Entry point for `python -m pipeline`.                                                                                                                                                                                                                                                                                    |

Current fetched fields: `id`, `title`, `views`, `downloads`, `thumbnail`,
`createdAt`, `file`, `orgId`, `slug`, `ownerId`, `updatedAt`, `language`,
`category`, `subcategories`, `tags`.

Outputs:

- `data/raw/books.jsonl`, `data/raw/checkpoint.json`
- `data/processed/books_cleaned.jsonl`
- `data/processed/books_graded.jsonl`
- `data/cache/file_links.json`
- `data/report.json` (stage reports appended by `utils/report.py`)

### `preprocess/` — NLP preprocessing and indexing

Searchable fields (`FIELDS` in `preprocess/preprocess.py`): `title`,
`category_title_kh`, `category_title_en`, `subcategories_kh`,
`subcategories_en`, `tags`, and `grade`. The literal grade value `unknown` is
skipped during indexing; multi-grade values such as `7 | 8 | 9` are tokenized
into their individual grade numbers.

| File                | Responsibility                                                                                                                                                                                         |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `normalize.py`      | NFC normalization, lowercase, Khmer digits to Arabic digits, punctuation/symbols replaced with spaces.                                                                                                 |
| `tokenize.py`       | Splits Khmer runs and segments them with `khmer-nltk`; tokenizes English words and numbers with regex.                                                                                                 |
| `stopwords.py`      | Small English/Khmer stopword lists; `filter_stopwords` can be enabled or disabled.                                                                                                                     |
| `preprocess.py`     | `preprocess_text` (shared by documents and queries), `preprocess_record` (per-field tokens), `preprocess_file`.                                                                                        |
| `vocabulary.py`     | `build_vocabulary` writes `vocabulary.json` with term IDs, document frequency (DF), and collection frequency (CF). Handles duplicates and empty documents.                                             |
| `inverted_index.py` | `build_inverted_index` writes `inverted_index.json` (term ID → book ID → `{tf, fields}`) and `document_stats.json` (`length`, `field_lengths`). Includes consistency validation.                       |
| `integration.py`    | `run_preprocessing_pipeline` orchestrates tokenization → vocabulary → index with a lock, temporary workspace, validation, and rollback-safe publication. `load_index()` returns an `IndexData` object. |
| `__main__.py`       | Entry point for `python -m preprocess` with stage options and stopword flags.                                                                                                                          |

Default outputs in `data/index/`:

- `vocabulary.json`
- `inverted_index.json`
- `document_stats.json`
- plus tokenized documents `data/processed/books_tokenized.jsonl`

`IndexData` exposes: `vocabulary`, `postings`, `document_stats`,
`document_count`, `average_document_length`, `get_postings(term_id)`, and
`get_document_stats(book_id)`.

### `retrieval/` — ranking and query processing

| File           | Responsibility                                                                                                                                                                                                                                                                                                                                                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `query.py`     | `process_query` calls `preprocess.preprocess_text` so document and query terms normalize identically; returns `ProcessedQuery(original, tokens)`.                                                                                                                                                                                                                                                                                    |
| `expansion.py` | `expand_query` uses a curated bidirectional dictionary in `retrieval/bilingual-data/bilingual_dictionary.json` to produce Khmer/English equivalents.                                                                                                                                                                                                                                                                                 |
| `tfidf.py`     | TF-IDF scoring with `idf = ln(N / df)`, cosine similarity, and optional per-field term weights.                                                                                                                                                                                                                                                                                                                                      |
| `bm25.py`      | BM25 scoring with `idf = ln((N - df + 0.5) / (df + 0.5) + 1)`, configurable `k1` and `b`, document length from metadata document stats, and optional field-weighted pseudo-TF.                                                                                                                                                                                                                                                       |
| `search.py`    | Unified `search(query, index, algorithm, field_weights, expand, expansion_weight, top_k, **algorithm_kwargs)` returning ranked `(book_id, score)` pairs. Expanded terms are scored separately and added with `expansion_weight` (default `0.75`). Defaults apply the evaluated field weights (`title=2.0`, categories `1.5`, subcategories `1.2`, grade `2.5`, tags `1.0`); pass `field_weights={}` for unweighted baseline scoring. |
| `__init__.py`  | Exports `process_query`, `expand_query`, `tfidf_score`, `bm25_score`, `search`.                                                                                                                                                                                                                                                                                                                                                      |

### `scripts/build_sqlite.py` — database build

Reads `data/processed/books_graded.jsonl` and rebuilds `data/books.sqlite`
with a `books` table and indexes on language/category. Schema columns:
`book_id`, `title`, `language`, `category_en`, `category_kh`,
`subcategories_en`, `subcategories_kh`, `tags`, `grade`, `thumbnail_url`,
`pdf_url`, `views`, `downloads`, `created_at`, `updated_at`. Converted
timestamps are UTC ISO strings; list fields are stored as JSON text. Run it
after the pipeline (and after regenerating the graded dataset).

### `backend/` — FastAPI application

`backend/main.py` loads the index and a cached filter table at startup, and
provides:

| Endpoint                                | Purpose                                                                                                                     |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/search`                       | Ranked search using BM25 + expansion (`top_k=index.document_count`), filters (`language`, `category`, `grade`), pagination. |
| `GET /api/browse`                       | List books sorted by popularity (`views`) or newest (`created_at`), with filters and pagination.                            |
| `GET /api/books/{book_id}`              | Book details from SQLite.                                                                                                   |
| `GET /api/books/{book_id}/pdf/view`     | Streams the PDF inline from Sala Digital.                                                                                   |
| `GET /api/books/{book_id}/pdf/download` | Redirects to the PDF source URL.                                                                                            |
| `GET /api/filters`                      | Available language, category, and grade filter values.                                                                      |
| `GET /api/health`                       | Returns `{"status": "ok", "books_indexed": N}`.                                                                             |

The backend reads SQLite in read-only mode. It assumes `data/books.sqlite` and
the index in `data/index/` already exist.

### `frontend/` — React + Vite interface

- `src/App.jsx` — search page: search bar, hint queries, subject/language/grade
  sidebar filters, popular/newest browse modes, result cards with cover,
  title, language, category, grade, views, downloads, PDF buttons, pagination,
  and no-results/error states.
- `src/BookPage.jsx` — book detail view opened at `#/book/<book_id>` with
  metadata and PDF actions.
- `src/PdfDialog.jsx` — modal PDF viewer rendered through a portal with an
  embedded iframe, close button, Escape/backdrop closing, scroll lock, and
  download link.
- `src/labels.js` — display labels for languages and grade values.
- `vite.config.js` — dev server proxies `/api` to `http://localhost:8000`.
- `src/index.css` — styling.

### `evaluation/` — evaluation framework and reports

| File                                                                       | Responsibility                                                                                                                                                                                                                      |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `queries.csv`                                                              | 50 evaluation queries with `query_id`, `query`, `category`, `intent`. Categories: `khmer`, `english`, `kh_to_en`, `en_to_kh`, `subject_grade`, `variation`.                                                                         |
| `qrels.csv`                                                                | Human relevance judgments (`query_id`, `book_id`, `relevance` 0–2, `reviewer`, `reason`).                                                                                                                                           |
| `metrics.py`                                                               | `evaluate(ranked, judgments, k, threshold)` returning precision, recall, F1, truncated AP, NDCG, and judged fraction.                                                                                                               |
| `__main__.py`                                                              | CLI with stages `inspect`, `pool`, and `score`; pools to depth 20, scores configs at K = 5 and 10, checks corpus/query/index hashes, and supports `--frozen-qrels` for scoring newly retrieved unjudged candidates as non-relevant. |
| `test_metrics.py`                                                          | Unit tests for metric calculations.                                                                                                                                                                                                 |
| `diagnose_queries.py`                                                      | Error analysis for selected queries and configurations.                                                                                                                                                                             |
| `report_results.py`                                                        | Builds report tables and charts.                                                                                                                                                                                                    |
| `review_tools.py`                                                          | Consolidates distributed reviewer CSVs into `qrels.csv` with validation.                                                                                                                                                            |
| `FINAL_EVALUATION_REPORT.md`, `RESULTS.md`, `README.md`, `REVIEW_GUIDE.md` | Methodology, results, and review workflow documentation.                                                                                                                                                                            |

Generated outputs (gitignored) go to `data/evaluation/`: `summary.csv`,
`per_query.csv`, `score_manifest.json`, error-analysis CSV files, and
`review_required.csv`. Committed reviewer exports are under
`data/evaluation/reviewer_csv/`.

Evaluated configurations: baseline 2x2 TF-IDF/BM25 with expansion off/on,
exploratory weighted variants, `bm25_b0`, `bm25_k1_08`, `bm25_ew075`,
`tfidf_improved`, and `bm25_improved`. The improved default uses indexed
`grade`, field weights `title=2.0`, categories `=1.5`, subcategories `=1.2`,
`grade=2.5`, `tags=1.0`, and `expansion_weight=0.75`. Primary comparison is the
current-corpus baseline rerun versus `bm25_improved`; the archived 6,911-book
baseline is in `evaluation/BASELINE_EVALUATION_REPORT.md` and
`evaluation/baseline/`, while final artifacts are in `evaluation/improved/`.

### `utils/` — shared helpers

- `config.py` — paths, GraphQL URL, pagination/retry/timeout/link-check
  settings (overridable through environment variables), category metadata, and
  category keyword rules.
- `log.py` — `PipelineLogger` progress output.
- `report.py` — `append_report` writes JSON stage reports atomically.

### `doc/`

- `PROJECT.md` — full project design, scope, architecture, and stack.
- `TASK.md` — team responsibilities and task assignment.
- `CODEBASE.md` — this guide.

## Runtime setup and commands

```bash
uv sync

# 1. Collect and prepare data
python -m pipeline

# 2. Build tokens, vocabulary, and inverted index
python -m preprocess

# 3. Build SQLite database
python scripts/build_sqlite.py

# 4. Run backend
uvicorn backend.main:app --reload --port 8000

# 5. Run frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Tests and evaluation

```bash
python -m unittest evaluation.test_metrics
PYTHONHASHSEED=0 python -m evaluation inspect
PYTHONHASHSEED=0 python -m evaluation score --frozen-qrels
```

Note: `data/` and any directory named `tests/` are currently ignored by
`.gitignore`, so runtime artifacts and test directories must be generated or
tracked explicitly as needed.

## Data formats

- Raw records (`data/raw/books.jsonl`): one JSON object per API book record.
- Cleaned records (`books_cleaned.jsonl`): flattened fields, normalized text,
  `category_id`, `category_title_kh`, `category_title_en`,
  `subcategories_kh`, `subcategories_en`, `tag_ids`, `search_text`.
- Graded records (`books_graded.jsonl`): cleaned record plus `grade`.
- Tokenized records (`books_tokenized.jsonl`): `{id, tokens: {field: [terms]}}`.
- `vocabulary.json`: `{document_count, vocabulary: {term: {term_id, df, cf}}}`.
- `inverted_index.json`: `{term_id: {book_id: {tf, fields}}}`.
- `document_stats.json`: `{book_id: {length, field_lengths}}`.
