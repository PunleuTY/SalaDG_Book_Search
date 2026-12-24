# SalaDG Book Search — Technical Report

This document is the single end-to-end technical description of the project: the problem, data collection, stored files, preprocessing, inverted index, retrieval methods, web application, evaluation setup, results, and limitations.

## 1. Executive summary

SalaDG Book Search is a metadata-based Information Retrieval (IR) system for educational books on the MoEyS Sala Digital portal ([sala.moeys.gov.kh](https://sala.moeys.gov.kh/)). It collects book metadata from the Sala Digital GraphQL API, cleans and enriches the records, builds a Khmer/English inverted index, ranks books with TF-IDF and BM25, applies curated bilingual query expansion, and exposes the results through a FastAPI backend and React/Vite website.

The final default ranker is **field-weighted BM25 with bilingual expansion**. On the 50-query frozen evaluation set, the improved default reaches **NDCG@10 = 0.8935** and **MAP@10 = 0.4363**, compared with `0.8466` and `0.3847` for the baseline rerun on the same 6,905-book corpus.

## 2. Problem and objectives

Sala Digital provides thousands of educational books, but users often know only a subject, grade, or topic rather than an exact title. Investigation of the portal found weak matching and formatting sensitivity:

- `លំហាត់គណិតវិទ្យាទី12` returns no result even though grade 12 mathematics exercise books exist.
- `គីមីវិទ្យាថ្នាក់ទី១០` returns grade 10 chemistry books, but `គីមីវិទ្យាទី១០` returns nothing.

The project addresses this with:

- Metadata search over titles, categories, subcategories, tags, and extracted grades.
- Khmer and English normalization and bilingual query expansion.
- Ranked retrieval with TF-IDF/cosine similarity and BM25.
- Grade, language, and category filters.
- A website that shows ranked results, book details, and an in-page PDF preview dialog with download links.
- A reproducible evaluation using 50 queries and human relevance judgments.

**In scope:** metadata collection, cleaning, grade extraction, NLP preprocessing, inverted indexing, TF-IDF, BM25, bilingual expansion, evaluation, and the search website.

**Out of scope:** full-text PDF indexing, OCR, neural embeddings, semantic vector search, and external search engines such as Elasticsearch.

## 3. End-to-end flow

```text
Sala Digital GraphQL API (getAllBooks; 25 records/page)
        |
        v  286 pages -> 7,144 raw records
pipeline/fetch.py
  -> data/raw/books.jsonl (7,144)
  -> data/raw/checkpoint.json (next offset 287)
        |
        v  7,144 -> 6,905 records (239 dropped; 96.65% retained)
pipeline/clean.py
  -> data/processed/books_cleaned.jsonl (6,905)
        |
        v  6,905 -> 6,905 records (2,149 known grades, 4,756 unknown)
pipeline/grade.py
  -> data/processed/books_graded.jsonl (6,905)
        |
        +-------------------------------+
        |                               |
        v                               v
preprocess/                          scripts/build_sqlite.py
  -> books_tokenized.jsonl (6,905 docs, 149,581 tokens)  -> data/books.sqlite (6,905 rows)
  -> vocabulary.json (5,760 terms)
  -> inverted_index.json (111,543 posting pairs)
  -> document_stats.json (avg 21.66 tokens/doc)
        |                               |
        +---------------+---------------+
                        |
                        v
retrieval/ (query processing, expansion, TF-IDF, BM25)
                        |
                        v
backend/main.py (FastAPI API, SQLite lookups, PDF streaming)
                        |
                        v
frontend/ (React + Vite search interface and PDF dialog)

evaluation/ also loads the same index and retrieval engine, then scores
`evaluation/queries.csv` against `evaluation/qrels.csv`.
```

## 4. Dataset

### 4.1 Collection method

Data is collected by `pipeline/fetch.py` from the Sala Digital GraphQL endpoint using the `getAllBooks` query. The fetched fields include book ID, title, views, downloads, thumbnail, creation/update timestamps, file URL, organization/owner IDs, slug, language, category, subcategories, and tags.

Collection details:

- Default endpoint: `https://api.saladigital.org/api/private`.
- Page size: 25 records per request.
- Pagination: incrementing offset until the API total is reached or an empty page is returned.
- Reliability: retries with configurable delays, `429` rate-limit handling using `Retry-After`, and a 30-second request timeout.
- Resumability: the next offset is saved in `data/raw/checkpoint.json`.
- Preservation: raw API records are appended to `data/raw/books.jsonl` before cleaning.

Fetch audit for the current snapshot:

| Metric                   | Value                                         |
| ------------------------ | --------------------------------------------- |
| Page size                | 25 records/request                            |
| Raw records fetched      | 7,144                                         |
| Requests / pages         | 286 (285 full pages of 25 + final page of 19) |
| Raw record IDs           | 7,144 unique; 0 duplicate IDs                 |
| Malformed raw JSON lines | 0                                             |
| Checkpoint after fetch   | `{"offset": 287}` (next page offset)          |
| Raw artifact             | `data/raw/books.jsonl` (7,144 lines)          |

The fetch loop stops after the final page when `offset * limit > total`; the checkpoint value `287` is therefore consistent with 286 pages and 7,144 raw records. The fetch stage itself does not deduplicate or drop records; every valid API record is written to the raw JSONL file.

### 4.2 Stage-to-stage record counts

| Stage              | Input                     | Output / kept        | Removed     | Output artifact                           |
| ------------------ | ------------------------- | -------------------- | ----------- | ----------------------------------------- |
| Fetch              | API (286 pages × 25/page) | 7,144 raw records    | 0           | `data/raw/books.jsonl`, `checkpoint.json` |
| Clean              | 7,144 raw records         | 6,905 clean records  | 239 (3.35%) | `data/processed/books_cleaned.jsonl`      |
| Grade extraction   | 6,905 clean records       | 6,905 graded records | 0           | `data/processed/books_graded.jsonl`       |
| Preprocess + index | 6,905 graded records      | 6,905 tokenized docs | 0 docs      | `books_tokenized.jsonl`, `data/index/*`   |
| SQLite build       | 6,905 graded records      | 6,905 rows           | 0 rows      | `data/books.sqlite`                       |

**Document retention:** `7,144 → 6,905 = 96.65%` retained. Cleaning is the only stage that removes books; grade extraction, preprocessing, indexing, and SQLite building keep all 6,905 records. `data/report.json` is currently empty (`{}`), so historical retry/duration counters are unavailable; the counts below were recomputed from the saved JSONL, index, SQLite, and link-cache artifacts.

### 4.3 Cleaning and link-validation audit

`pipeline/clean.py` performs:

- Unicode NFC normalization, control-character removal, whitespace normalization, and trimming of all string fields.
- Flattening nested `category`, `subcategories`, and `tags` objects into searchable lists such as `category_title_kh`, `category_title_en`, `subcategories_kh`, `subcategories_en`, and `tags`.
- Filling missing categories with curated category rules and missing subcategories with fallback values `មិនមាន` / `Other`.
- PDF URL normalization: HTML unescaping, backslash-to-slash conversion, spaces to `%20`, removal of duplicated `https://upload.weteka.org` prefixes, collapse of `books//`, scheme repair, and lowercase scheme/host/extension.
- PDF link validation: `HEAD` first, then a `GET` with `Range: bytes=0-1023`; valid responses are `200`/`206` with PDF or octet-stream content type. Results are cached in `data/cache/file_links.json` with a 7-day TTL.
- Recovery candidates for invalid links: possible book, organization, and upload URL patterns are generated and checked before a record is dropped.
- Dropping records whose PDF link is missing, invalid, or unrecoverable; cleaned output is written atomically through a temporary file.

Cleaning attrition:

| Cleaning outcome            |   Records | Notes                                                |
| --------------------------- | --------: | ---------------------------------------------------- |
| Raw input                   |     7,144 | 0 malformed JSON lines; 0 non-object records         |
| Missing PDF link            |         0 | No raw record lacked a `file` value                  |
| Invalid PDF URL format      |         0 | Every raw `file` normalized to an http(s) `.pdf` URL |
| Valid-format input          |     7,144 | 100% of raw records reached link validation          |
| Unique normalized PDF URLs  |     7,019 | 125 records share duplicate PDF URLs                 |
| Original URL valid          |     6,888 | 6,880 unique valid URLs; kept directly               |
| Original URL invalid        |       256 | 139 unique URLs: 65 HTTP 404 + 74 network errors     |
| Recovered via candidate URL |        17 | 1,271 candidate URLs checked; 17 valid               |
| Dropped as unreachable      |       239 | Record level: 174 network errors + 65 HTTP 404       |
| **Final kept**              | **6,905** | **96.65% of raw records**                            |

Link cache and URL changes:

- `data/cache/file_links.json` contains **8,289 unique URLs** (7,019 original URLs + 1,271 recovery candidates − 1 overlap): **6,897 valid** and **1,392 invalid**.
- **83** raw records had PDF URL normalization changes; 17 of these were kept via recovery and 66 were later dropped.
- **17** records were recovered with a working candidate URL; after cleaning, **0** records have an invalid PDF URL.

Cleaning enrichments:

| Operation                       | Count | Result                                             |
| ------------------------------- | ----: | -------------------------------------------------- |
| PDF URL strings normalized      |    83 | Includes duplicate-host-prefix and `books//` fixes |
| Categories filled               |    99 | Missing category IDs: 99 before → 0 after          |
| Subcategories filled            |    58 | Missing subcategory lists: 58 before → 0 after     |
| PDF URLs recovered              |    17 | 17 kept records received a working candidate URL   |
| Invalid PDF URLs after cleaning |     0 | All 6,905 kept records have valid `.pdf` URLs      |

Language distribution before and after cleaning:

| Language  |       Raw |   Cleaned | Dropped |
| --------- | --------: | --------: | ------: |
| `KH`      |     6,624 |     6,402 |     222 |
| `EN`      |       510 |       495 |      15 |
| `CN`      |         8 |         7 |       1 |
| missing   |         2 |         1 |       1 |
| **Total** | **7,144** | **6,905** | **239** |

### 4.4 Grade extraction audit

`pipeline/grade.py` extracts grade or education level using Khmer/Arabic numeral normalization and regex rules:

- Normalizes NFC text, lowercases, converts Khmer digits to Arabic digits, removes invisible characters, and normalizes dash variants.
- Priority: title first, then combined metadata text (tags and subcategories).
- Numeric grades 1–12, including ranges and multi-grade values such as `7 | 8 | 9` (112 records have multi-grade values).
- Degree labels (`bachelor`, `master`, `phd`) and school-level labels (`preschool`, `primary`, `lower_secondary`, `upper_secondary`, `secondary`).
- If no rule matches, the value is recorded as `unknown`; `unknown` is not indexed as a searchable grade term and is stored as `NULL` in SQLite.

Grade extraction keeps all records (`6,905 → 6,905`, 0 removed). All 6,905 input records lacked a pre-existing grade field; the output contains 2,149 known grades and 4,756 `unknown` values.

| Grade source                    |   Records | Share of 6,905 |
| ------------------------------- | --------: | -------------: |
| Title                           |     1,430 |         20.71% |
| Metadata (tags + subcategories) |       174 |          2.52% |
| School level                    |       504 |          7.30% |
| Degree                          |        41 |          0.59% |
| **Known / derived total**       | **2,149** |     **31.12%** |
| `unknown`                       |     4,756 |         68.88% |
| **Total**                       | **6,905** |    **100.00%** |

| Grade family        |   Records | Notes                                                |
| ------------------- | --------: | ---------------------------------------------------- |
| Numeric grades 1–12 |     1,604 | Includes 112 multi-grade records                     |
| School level        |       504 | preschool, primary, lower/upper secondary, secondary |
| Degree              |        41 | bachelor, master, phd                                |
| `unknown`           |     4,756 | Not indexed; stored as `NULL` in SQLite              |
| **Total**           | **6,905** |                                                      |

Most frequent grade values: `12` (289), `9` (187), `primary` (150), `8` (129), `7` (126), `10` (121), `upper_secondary` (118), `3` (117), `11` (114), and `2` (109).

### 4.5 Text preprocessing and index build audit

`python -m preprocess` reads `books_graded.jsonl` and produces the tokenized records and index files:

- Input: 6,905 graded records → output: 6,905 tokenized records.
- Skipped records: **0**; empty documents: **0**; documents dropped: **0**.
- Text steps: Unicode NFC normalization, lowercasing, Khmer numeral-to-Arabic conversion, punctuation/symbols to spaces, Khmer segmentation with KhmerNLTK, and English/number extraction with a regex.
- Stopword removal is enabled by default in the full build: English `a, an, the, i, he, she, they` and Khmer `គឺ, ដែល, នេះ, នោះ, ដោយ, ដើម្បី`.
- Grade values are split into individual tokens; `unknown` is skipped and multi-grade values become multiple tokens.

| Searchable field    | Docs with tokens | Token occurrences |
| ------------------- | ---------------: | ----------------: |
| `title`             |            6,905 |            49,515 |
| `category_title_kh` |            6,905 |            13,251 |
| `category_title_en` |            6,905 |            10,767 |
| `subcategories_kh`  |            6,905 |            18,372 |
| `subcategories_en`  |            6,905 |            16,775 |
| `tags`              |            6,905 |            38,377 |
| `grade`             |            2,149 |             2,524 |
| **Total**           |                  |       **149,581** |

Index build results:

| Metric                            |          Value |
| --------------------------------- | -------------: |
| Indexed documents                 |          6,905 |
| Unique vocabulary terms           |          5,760 |
| Posting pairs                     |        111,543 |
| Total tokens                      |        149,581 |
| Average document length           |   21.66 tokens |
| Minimum / maximum document length | 6 / 140 tokens |
| Empty documents                   |              0 |
| Index consistency validation      |           PASS |

`scripts/build_sqlite.py` reads the same 6,905 graded records and inserts **6,905 rows** into `data/books.sqlite` (0 skipped); 2,149 rows have a non-null grade, and all 6,905 rows have a PDF URL and thumbnail URL.

### 4.6 Current dataset statistics

Current `/data/processed/books_graded.jsonl` snapshot:

| Metric                     |      Value |
| -------------------------- | ---------: |
| Raw API records fetched    |      7,144 |
| Valid cleaned/graded books |      6,905 |
| Documents with PDF URL     |      6,905 |
| Documents with thumbnail   |      6,905 |
| Categories represented     |         11 |
| Total tag assignments      |     16,617 |
| Average tags per book      |       2.41 |
| Known/derived grade values |      2,149 |
| `unknown` grade values     |      4,756 |
| Total recorded views       | 32,620,866 |
| Total recorded downloads   |    669,821 |

Language distribution:

| Language code | Books |
| ------------- | ----: |
| `KH`          | 6,402 |
| `EN`          |   495 |
| `CN`          |     7 |
| missing       |     1 |

Full category distribution:

| Category                  |     Books |      Share |
| ------------------------- | --------: | ---------: |
| Social sciences           |     2,158 |     31.25% |
| Science                   |     1,677 |     24.29% |
| General Work              |       722 |     10.46% |
| Language                  |       687 |      9.95% |
| Literature                |       578 |      8.37% |
| Technology                |       452 |      6.55% |
| Geography and History     |       238 |      3.45% |
| Philosophy and Psychology |       143 |      2.07% |
| Religion                  |       124 |      1.80% |
| Art and Recreation        |        94 |      1.36% |
| Digital Literacy          |        32 |      0.46% |
| **Total**                 | **6,905** | **100.0%** |

The current 6,905-book snapshot differs from the archived 6,911-book baseline snapshot: 14 distinct baseline books referenced by 18 qrels rows are absent. That difference is disclosed in the evaluation and treated as a limitation.

### 4.7 Evaluation dataset

The evaluation collection is stored in `evaluation/`:

- `evaluation/queries.csv`: 50 queries with `query_id`, `query`, `category`, and `intent`.
- `evaluation/qrels.csv`: human judgments with `query_id`, `book_id`, `relevance` (0, 1, or 2), `reviewer`, and `reason`.

Query distribution:

| Category        | Queries |
| --------------- | ------: |
| `khmer`         |      10 |
| `english`       |      10 |
| `kh_to_en`      |      10 |
| `subject_grade` |      10 |
| `en_to_kh`      |       5 |
| `variation`     |       5 |

Judgment distribution:

| Relevance              |      Rows |
| ---------------------- | --------: |
| 2 — highly relevant    |     1,278 |
| 1 — partially relevant |       302 |
| 0 — not relevant       |       539 |
| **Total**              | **2,119** |

The actual completed qrels were judged by Sam Sotheara (1,854 pairs) and Song Kimleangchhay (265 pairs). Most pairs were reviewed by one assessor; no independent overlap and inter-annotator agreement study is available. Q050 is a negative-control query with no known relevant book and scores zero by design.

## 5. Storage map and index location

Runtime data, generated indexes, database, and evaluation outputs live under `data/`, which is git-ignored. Committed reports and selected artifacts live under `evaluation/`.

| Path                                    | Format      | Contents                                                              |
| --------------------------------------- | ----------- | --------------------------------------------------------------------- |
| `data/raw/books.jsonl`                  | JSONL       | Raw API book records                                                  |
| `data/raw/checkpoint.json`              | JSON        | Next fetch offset                                                     |
| `data/cache/file_links.json`            | JSON        | Cached PDF-link validation results                                    |
| `data/processed/books_cleaned.jsonl`    | JSONL       | Flattened, normalized, link-validated records                         |
| `data/processed/books_graded.jsonl`     | JSONL       | Cleaned records plus extracted `grade`                                |
| `data/processed/books_tokenized.jsonl`  | JSONL       | `{id, tokens: {field: [terms]}}`                                      |
| `data/index/vocabulary.json`            | JSON        | Document count and term dictionary with `term_id`, `df`, `cf`         |
| `data/index/inverted_index.json`        | JSON        | `term_id -> {book_id: {tf, fields}}` postings                         |
| `data/index/document_stats.json`        | JSON        | `book_id -> {length, field_lengths}`                                  |
| `data/books.sqlite`                     | SQLite      | Read-only application database for metadata, filters, and book lookup |
| `data/evaluation/summary.csv`           | CSV         | Final metric averages by experiment/category                          |
| `data/evaluation/per_query.csv`         | CSV         | Per-query metrics and judged fractions                                |
| `data/evaluation/score_manifest.json`   | JSON        | Corpus/query/index hashes and run configuration                       |
| `evaluation/improved/`                  | CSV/JSON    | Committed copies of final improved-run artifacts                      |
| `evaluation/baseline/`                  | CSV/JSON/MD | Archived baseline-run artifacts                                       |
| `evaluation/FINAL_EVALUATION_REPORT.md` | Markdown    | Final evaluation methodology and results                              |

### 5.1 Index format and build

`python -m preprocess` reads `books_graded.jsonl` and builds:

1. **Tokenized records** — each field is stored as an array of normalized tokens.
2. **Vocabulary** — all unique terms sorted and assigned integer IDs, with document frequency (`df`) and collection frequency (`cf`).
3. **Inverted index** — for each term ID, maps each matching book ID to total term frequency (`tf`) and per-field term counts (`fields`).
4. **Document statistics** — overall token length and per-field lengths for every book; average document length is computed from these stats.

The preprocessing pipeline writes to a temporary workspace, validates that tokenized lengths and posting counts match the index, and publishes files with backup/rollback protection. `preprocess.load_index()` loads and validates the three index files before retrieval.

Current index statistics:

| Metric                            |          Value |
| --------------------------------- | -------------: |
| Indexed documents                 |          6,905 |
| Unique vocabulary terms           |          5,760 |
| Total posting pairs               |        111,543 |
| Total tokens                      |        149,581 |
| Average document length           |   21.66 tokens |
| Minimum / maximum document length | 6 / 140 tokens |

## 6. Text preprocessing and indexing methods

Searchable fields (`preprocess/preprocess.py::FIELDS`):

1. `title`
2. `category_title_kh`
3. `category_title_en`
4. `subcategories_kh`
5. `subcategories_en`
6. `tags`
7. `grade`

Preprocessing steps:

- Unicode NFC normalization.
- Lowercasing and Khmer numeral-to-Arabic numeral conversion (`០–៩` → `0–9`).
- Punctuation and symbols converted to spaces; runs of whitespace collapsed.
- Khmer character runs segmented into words using KhmerNLTK (`khmernltk.word_tokenize`).
- English words and numbers extracted with a regex tokenizer.
- English/Khmer stopword removal is enabled by default for the complete preprocessing build (`python -m preprocess`); `--no-remove-stopwords` disables it.
- Grade values split into individual tokens; `unknown` is skipped; multi-grade values such as `7 | 8 | 9` become `7`, `8`, `9`.

The same normalization and tokenization functions are applied to documents and queries, so both sides use the same vocabulary.

## 7. Retrieval methods

### 7.1 Query processing and bilingual expansion

`retrieval/query.py` normalizes and tokenizes the user query using the document preprocessing pipeline. `retrieval/expansion.py` then looks up each query token in the curated dictionary at `retrieval/bilingual-data/bilingual_dictionary.json`.

Current dictionary entries are Khmer subject terms and a few spelling variants, for example:

```json
{
  "គណិតវិទ្យា": ["mathematics", "math"],
  "វិទ្យាសាស្ត្រ": ["science"],
  "រូបវិទ្យា": ["physics"],
  "គីមីវិទ្យា": ["chemistry"],
  "ជីវវិទ្យា": ["biology"],
  "ភាសា": ["language"],
  "អក្សរសិល្ប៍": ["literature"],
  "ប្រវត្តិ": ["history"],
  "អង់គ្លេស": ["english"],
  "អូឡាំព្យាដ": ["អូឡាំពិច", "olympiad", "olympic"],
  "អូឡាំពិច": ["អូឡាំព្យាដ", "olympiad", "olympic"]
}
```

The dictionary is expanded bidirectionally at runtime. Expanded terms are scored separately from the original query terms and added with `expansion_weight = 0.75`, so they improve recall without outweighing exact matches to original terms. Grade-marker words such as `ថ្នាក់` and `ទី` are deliberately not expanded because they caused topic drift.

### 7.2 TF-IDF with cosine similarity

Implemented in `retrieval/tfidf.py` as the baseline ranker:

```text
idf(t) = ln(N / df(t))
weighted_tf(t, d) = sum over fields of field_weight(field) * tf(t, d, field)
```

The query and document vectors use these TF-IDF weights, and documents are ranked by cosine similarity. Repeated query terms are counted with their query frequency.

### 7.3 BM25

Implemented in `retrieval/bm25.py` and selected as the final default:

```text
idf(t) = ln((N - df(t) + 0.5) / (df(t) + 0.5) + 1)
score += idf(t) * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avgdl))
```

- Default parameters: `k1 = 1.5`, `b = 0.75`.
- `dl` is the metadata document length in tokens; `avgdl` is the corpus average from `document_stats.json`.
- Field weighting replaces raw `tf` with a weighted pseudo-frequency over fields: `sum(field_weight[field] * count_in_field)`.
- Repeated query terms are treated as one query term in BM25.

Final default field weights:

| Field               | Weight |
| ------------------- | -----: |
| `title`             |    2.0 |
| `category_title_kh` |    1.5 |
| `category_title_en` |    1.5 |
| `subcategories_kh`  |    1.2 |
| `subcategories_en`  |    1.2 |
| `grade`             |    2.5 |
| `tags`              |    1.0 |

`retrieval/search.py::search()` runs the selected ranker on the original query tokens, scores expanded tokens with the same ranker, adds the expanded score times `0.75`, sorts by descending score, and returns `(book_id, score)` pairs. The default is `algorithm="bm25"`, expansion enabled, and the weights above. The historical baseline can be reproduced with `field_weights={}` and `expansion_weight=0.5`.

### 7.4 What happens to a search result

1. The frontend sends `GET /api/search?q=<query>&page=1&page_size=10` plus optional `language`, `category`, and `grade` filters.
2. `backend/main.py` calls `search(q, index, top_k=index.document_count, expand=True)` and filters the ranked IDs with the in-memory filter table.
3. The ordered IDs are paginated; book details are looked up in `data/books.sqlite` and returned as JSON.
4. The React frontend renders result cards with title, language, category, grade, views/downloads counts, PDF action, and a detail link.
5. Clicking **View PDF** opens `PdfDialog` on the same page and embeds the backend PDF stream in an iframe. **Download** uses the redirect endpoint.
6. The book detail page at `#/book/<book_id>` shows full metadata and the same PDF actions.

The backend exposes `/api/browse` for no-query browsing: `popular` order is by view count (`views`), and `new` order is by creation timestamp. Downloads are stored and displayed, but a dedicated download-count-based recommender is not implemented.

## 8. Application storage and interfaces

### 8.1 SQLite database

`scripts/build_sqlite.py` rebuilds `data/books.sqlite` from `books_graded.jsonl`. The `books` table stores: `book_id`, `title`, `language`, `category_en`, `category_kh`, `subcategories_en`, `subcategories_kh`, `tags`, `grade`, `thumbnail_url`, `pdf_url`, `views`, `downloads`, `created_at`, and `updated_at`. List fields are stored as JSON text; timestamps are normalized UTC ISO strings.

The FastAPI process opens SQLite in read-only URI mode. It also keeps a small in-memory filter table containing language, category, parsed grade set, views, and creation time for every indexed book.

### 8.2 API endpoints

| Endpoint                                | Purpose                                         |
| --------------------------------------- | ----------------------------------------------- |
| `GET /api/health`                       | Health check and indexed document count         |
| `GET /api/search`                       | Ranked search with filters and pagination       |
| `GET /api/browse`                       | Popular/newest list with filters and pagination |
| `GET /api/filters`                      | Available languages, categories, and grades     |
| `GET /api/books/{book_id}`              | Detailed book metadata                          |
| `GET /api/books/{book_id}/pdf/view`     | Stream PDF inline from the source               |
| `GET /api/books/{book_id}/pdf/download` | Redirect to source PDF download                 |

### 8.3 Frontend

The React/Vite interface provides the search bar, query suggestions, subject, language, and grade filters, popular/newest browse modes, pagination, book cards, book detail pages, and the embedded PDF dialog (`src/PdfDialog.jsx`). The PDF dialog supports close button, Escape key, backdrop click, body scroll locking, and responsive full-screen mobile layout.

## 9. Evaluation

### 9.1 Procedure and metric definitions

Evaluation uses the frozen files `evaluation/queries.csv` and `evaluation/qrels.csv` with `PYTHONHASHSEED=0` for deterministic tie behavior. `evaluation/metrics.py::evaluate()` computes, for each query and cutoff `K`:

- **Precision@K**: hits at `K` divided by `K`.
- **Recall@K**: hits divided by the number of known highly relevant books (`relevance >= 2`) in the frozen qrels.
- **F1@K**: harmonic mean of per-query precision and recall.
- **AP@K / MAP@K**: truncated average precision, with all known relevant books as the denominator; MAP is the macro average over queries.
- **NDCG@K**: graded NDCG using gains `0, 1, 3` for labels `0, 1, 2`, discount `log2(rank + 1)`, normalized by the ideal judged ranking.
- **judged_fraction**: average fraction of retrieved documents that have human judgments.

Overall results are macro averages over the 50 queries. NDCG@10 is the primary comparison criterion; K=5 and K=10 are reported (K=20 is not emphasized).

### 9.2 Configurations and frozen-qrels handling

The baseline configurations are TF-IDF and BM25 with expansion off/on. The final comparison adds weighted variants, `bm25_b0`, `bm25_k1_08`, `bm25_ew075` (expansion weight 0.75 only), `tfidf_improved`, and `bm25_improved` (the final default).

Because the improved ranker can retrieve candidates outside the original depth-20 pool, scoring uses:

```bash
PYTHONHASHSEED=0 python -m evaluation score --frozen-qrels
```

Frozen judgments are kept unchanged; any newly retrieved document without a judgment is counted as non-relevant and recorded through `judged_fraction`. This is conservative and is an important limitation of the result.

### 9.3 Main results

**K = 10**

| Configuration                                                            |       P@10 |       R@10 |      F1@10 |     MAP@10 |    NDCG@10 |
| ------------------------------------------------------------------------ | ---------: | ---------: | ---------: | ---------: | ---------: |
| Historical baseline: BM25 + expansion, old 6,911-book corpus             |     0.7220 |     0.4069 |     0.4288 |     0.3725 |     0.8407 |
| Baseline rerun: BM25 + expansion, current 6,905-book corpus              |     0.7280 |     0.4242 |     0.4381 |     0.3847 |     0.8466 |
| **Improved default: field-weighted BM25 + grade field + expansion 0.75** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

**K = 5**

| Configuration                                                            |        P@5 |        R@5 |       F1@5 |      MAP@5 |     NDCG@5 |
| ------------------------------------------------------------------------ | ---------: | ---------: | ---------: | ---------: | ---------: |
| Historical baseline: BM25 + expansion, old 6,911-book corpus             |     0.7720 |     0.2617 |     0.3096 |     0.2476 |     0.8481 |
| Baseline rerun: BM25 + expansion, current 6,905-book corpus              |     0.7840 |     0.2732 |     0.3224 |     0.2583 |     0.8540 |
| **Improved default: field-weighted BM25 + grade field + expansion 0.75** | **0.8360** | **0.2991** | **0.3483** | **0.2983** | **0.9146** |

Gains versus the current-corpus baseline rerun:

- **K=10:** P +0.0360 (+4.9%), R +0.0267 (+6.3%), F1 +0.0241 (+5.5%), MAP +0.0516 (+13.4%), NDCG +0.0469 (+5.5%).
- **K=5:** P +0.0520, R +0.0259, F1 +0.0259, MAP +0.0400, NDCG +0.0606.

### 9.4 Category results at K = 10

| Category        | NDCG@10 baseline rerun | NDCG@10 improved | Δ NDCG@10 | Δ MAP@10 |
| --------------- | ---------------------: | ---------------: | --------: | -------: |
| All             |                 0.8466 |           0.8935 |   +0.0469 |  +0.0516 |
| English         |                 0.8863 |           0.9060 |   +0.0197 |  +0.0042 |
| English → Khmer |                 0.5423 |           0.8037 |   +0.2613 |  +0.2304 |
| Khmer           |                 0.9307 |           0.9491 |   +0.0184 |  +0.0104 |
| Khmer → English |                 0.8585 |           0.8510 |   −0.0075 |  −0.0028 |
| Subject + grade |                 0.9227 |           0.9652 |   +0.0424 |  +0.1063 |
| Variation       |                 0.7273 |           0.7886 |   +0.0614 |  +0.0498 |

The largest gain is English-to-Khmer retrieval. Khmer-to-English decreases slightly; grade and field weighting strongly improve subject-grade queries.

### 9.5 Full K = 10 configuration comparison

| Experiment          |       P@10 |       R@10 |      F1@10 |     MAP@10 |    NDCG@10 |
| ------------------- | ---------: | ---------: | ---------: | ---------: | ---------: |
| `tfidf_False`       |     0.6600 |     0.3365 |     0.3642 |     0.3027 |     0.7573 |
| `tfidf_True`        |     0.7360 |     0.4071 |     0.4280 |     0.3744 |     0.8534 |
| `bm25_False`        |     0.6900 |     0.3802 |     0.4041 |     0.3516 |     0.7958 |
| `bm25_True`         |     0.7280 |     0.4242 |     0.4381 |     0.3847 |     0.8466 |
| `tfidf_weighted`    |     0.7080 |     0.3823 |     0.4040 |     0.3517 |     0.8296 |
| `bm25_weighted`     |     0.7400 |     0.4308 |     0.4415 |     0.4048 |     0.8498 |
| `bm25_b0`           |     0.7240 |     0.4041 |     0.4281 |     0.3731 |     0.8317 |
| `bm25_k1_08`        |     0.7360 |     0.4382 |     0.4462 |     0.3956 |     0.8607 |
| `bm25_ew075`        |     0.7460 |     0.4432 |     0.4530 |     0.4093 |     0.8741 |
| `tfidf_improved`    |     0.6960 |     0.3937 |     0.4071 |     0.3592 |     0.8290 |
| **`bm25_improved`** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

### 9.6 Evaluation limitations

- **Frozen qrels are not exhaustive:** the judgments come from the original depth-20 candidate pool, not from every relevant book in the 6,905-book catalog. A newly retrieved relevant book without a judgment is counted as non-relevant.
- **Judged fraction:** the improved default has an average judged fraction of `0.982` at K=10 (54 of 966 depth-20 candidates are unjudged across the run).
- **Corpus mismatch:** 14 books referenced by 18 qrels rows are missing from the current corpus; they remain in qrels denominators but cannot be ranked.
- **Same-query exploratory tuning:** field weights and expansion weight were selected using these 50 queries. No held-out test set or significance test is available, so results demonstrate improvement on this evaluation set rather than guaranteed generalization.
- **Human judgment coverage:** most pairs were judged by one reviewer; no inter-annotator agreement or exhaustive catalog audit is available.
- **Recall/F1 interpretation:** many queries have more than 10 known relevant books (median 22.5), so recall@10 has a structural top-10 ceiling of about 51% even for a perfect ranker; `R@10 = 0.4509` is about 88% of that ceiling.

## 10. Reproducing the system and evaluation

```bash
# dependencies
uv sync

# 1. Build data, index, and SQLite database
python -m pipeline
python -m preprocess
python scripts/build_sqlite.py

# 2. Run backend (terminal 1)
uvicorn backend.main:app --reload --port 8000

# 3. Run frontend (terminal 2)
cd frontend
npm install
npm run dev
# open http://localhost:5173

# 4. Evaluation
PYTHONHASHSEED=0 python -m evaluation inspect
PYTHONHASHSEED=0 python -m evaluation score --frozen-qrels
python -m unittest evaluation.test_metrics
```

Useful Python call:

```python
from preprocess import load_index
from retrieval import search

index = load_index()
results = search("Grade 12 Physics", index, algorithm="bm25", expand=True, top_k=10)
```

The final run's manifest records corpus SHA-256 `58430466cf6fbb7367c2a31e18663c39ba618ee3fa11635cdffcaa184b05d749`, queries SHA-256 `3084a1358c40ecbd75bc843d2826f36402a7e77750155fdee8e69f59c2a347f2`, and qrels SHA-256 `57f5f722878bffb29aaf8728d5fab6775b0808dc822fe72845c967ef97beba5d`.

## 11. Related documents

- `README.md` — project overview, submission guide, demo screenshots, quick start, test queries, evaluation map, and headline results.
- `doc/DATASET.md` — dataset-focused documentation: source, fetch audit, cleaning/removal counts, grade extraction, index counts, file formats, and qrels relationship.
- `doc/CODEBASE.md` — file-by-file codebase guide and module interfaces.
- `doc/PROJECT.md` — original project design and scope narrative.
- `evaluation/FINAL_EVALUATION_REPORT.md` — detailed final evaluation report.
- `evaluation/BASELINE_EVALUATION_REPORT.md` — archived original baseline.
- `evaluation/RESULTS.md` — generated evaluation summary.
