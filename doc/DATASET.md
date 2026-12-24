# SalaDG Book Search — Dataset and Source Details

This document is the dataset-specific reference for the project. It explains where the book data comes from, how it is fetched, every transformation and removal count between pipeline stages, the final dataset snapshot, the stored file formats, and how the evaluation queries and human relevance labels relate to the dataset.

All counts below were verified against the current runtime artifacts in `data/` (recomputed from `books.jsonl`, `books_cleaned.jsonl`, `books_graded.jsonl`, `books_tokenized.jsonl`, the link cache, the index files, and `books.sqlite`). The companion documents are [README.md](../README.md), [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md), and [CODEBASE.md](CODEBASE.md).

## 1. Snapshot at a glance

| Item                            |                                           Value |
| ------------------------------- | ----------------------------------------------: |
| Source portal                   | [sala.moeys.gov.kh](https://sala.moeys.gov.kh/) |
| Source API                      |       `https://api.saladigital.org/api/private` |
| GraphQL operation               |                                   `getAllBooks` |
| Raw API records fetched         |                                           7,144 |
| Valid cleaned and graded books  |                                           6,905 |
| Records removed during cleaning |                                     239 (3.35%) |
| Document retention              |                                          96.65% |
| Categories represented          |                                              11 |
| Languages                       |               KH 6,402; EN 495; CN 7; missing 1 |
| Books with a known grade        |                                  2,149 (31.12%) |
| Books with `unknown` grade      |                                  4,756 (68.88%) |
| Books with PDF URL              |                                    6,905 (100%) |
| Books with thumbnail URL        |                                    6,905 (100%) |
| Average tags per book           |             2.41 (16,617 total tag assignments) |
| Total recorded views            |                                      32,620,866 |
| Total recorded downloads        |                                         669,821 |
| Indexed documents               |                                           6,905 |
| Vocabulary terms                |                                           5,760 |
| Posting pairs                   |                                         111,543 |
| Total indexed tokens            |                                         149,581 |
| Evaluation queries              |                                              50 |
| Human relevance rows (qrels)    |                                           2,119 |

## 2. Where the data comes from

The data is metadata for educational books published on the Sala Digital portal. It is fetched by `pipeline/fetch.py` from the Sala Digital GraphQL endpoint using the `getAllBooks` query.

The fetched book fields are:

- `id`, `title`, `slug`, `language`
- `views`, `downloads`
- `thumbnail`, `file`
- `createdAt`, `updatedAt`
- `orgId`, `ownerId`
- `category` (`id` and `title { kh en }`)
- `subcategories` (`title { kh en }`)
- `tags` (`id` and `title`)

The raw data contains metadata only; full PDF text is not downloaded or indexed. The PDF and thumbnail URLs point to files hosted by the source service.

### 2.1 Collection mechanics

- Page size: 25 records per request.
- Pagination: incrementing offset until the API total is reached or an empty page is returned.
- Reliability: retries with configurable delays, `429` rate-limit handling using `Retry-After`, and a 30-second request timeout.
- Resumability: the next page offset is written to `data/raw/checkpoint.json`.
- Preservation: every valid API record is appended to `data/raw/books.jsonl` before any cleaning.

### 2.2 Fetch audit for the current snapshot

| Metric                   |                                         Value |
| ------------------------ | --------------------------------------------: |
| Page size                |                            25 records/request |
| Raw records fetched      |                                         7,144 |
| Requests/pages           | 286 (285 full pages of 25 + final page of 19) |
| Raw record IDs           |                 7,144 unique; 0 duplicate IDs |
| Malformed raw JSON lines |                                             0 |
| Non-object raw records   |                                             0 |
| Checkpoint after fetch   |          `{"offset": 287}` (next page offset) |
| Raw artifact             |          `data/raw/books.jsonl` (7,144 lines) |

The fetch loop stops after the final page when `offset * limit > total`; the checkpoint value `287` is consistent with 286 pages and 7,144 raw records. The fetch stage does not deduplicate or drop valid API records.

## 3. Stage-to-stage record counts

| Stage              | Input                      |        Output / kept |     Removed | Output artifact                                                            |
| ------------------ | -------------------------- | -------------------: | ----------: | -------------------------------------------------------------------------- |
| Fetch              | API (286 pages at 25/page) |    7,144 raw records |           0 | `data/raw/books.jsonl`, `data/raw/checkpoint.json`                         |
| Clean              | 7,144 raw records          |  6,905 clean records | 239 (3.35%) | `data/processed/books_cleaned.jsonl`                                       |
| Grade extraction   | 6,905 clean records        | 6,905 graded records |           0 | `data/processed/books_graded.jsonl`                                        |
| Text preprocessing | 6,905 graded records       | 6,905 tokenized docs |      0 docs | `data/processed/books_tokenized.jsonl`                                     |
| Index build        | 6,905 tokenized docs       |   6,905 indexed docs |      0 docs | `data/index/vocabulary.json`, `inverted_index.json`, `document_stats.json` |
| SQLite build       | 6,905 graded records       |           6,905 rows |      0 rows | `data/books.sqlite`                                                        |

Cleaning is the only stage that removes books. Grade extraction, preprocessing, indexing, and SQLite loading keep all 6,905 surviving records.

## 4. Cleaning and link-validation audit

`pipeline/clean.py` performs the following operations:

- Unicode NFC normalization, control-character removal, whitespace normalization, and trimming of all string fields.
- Flattening nested `category`, `subcategories`, and `tags` objects into searchable lists such as `category_title_kh`, `category_title_en`, `subcategories_kh`, `subcategories_en`, and `tags`.
- Filling missing categories with curated category rules and missing subcategories with fallback values `មិនមាន` / `Other`.
- PDF URL normalization: HTML unescaping, backslash-to-slash conversion, spaces to `%20`, removal of duplicated `https://upload.weteka.org` prefixes, collapse of `books//`, scheme repair, and lowercase scheme/host/extension.
- PDF link validation: `HEAD` first, then a `GET` with `Range: bytes=0-1023`; valid responses are `200`/`206` with PDF or octet-stream content type. Results are cached in `data/cache/file_links.json` with a 7-day TTL.
- Recovery candidates for invalid links: possible book, organization, and upload URL patterns are generated and checked before a record is dropped.
- Dropping records whose PDF link is missing, invalid, or unrecoverable; cleaned output is written atomically through a temporary file.

### 4.1 Cleaning attrition

| Cleaning outcome            | Records | Notes                                                |
| --------------------------- | ------: | ---------------------------------------------------- |
| Raw input                   |   7,144 | 0 malformed JSON lines; 0 non-object records         |
| Missing PDF link            |       0 | No raw record lacked a `file` value                  |
| Invalid PDF URL format      |       0 | Every raw `file` normalized to an http(s) `.pdf` URL |
| Valid-format input          |   7,144 | 100% of raw records reached link validation          |
| Unique normalized PDF URLs  |   7,019 | 125 records share duplicate PDF URLs                 |
| Original URL valid          |   6,888 | 6,880 unique valid URLs; kept directly               |
| Original URL invalid        |     256 | 139 unique URLs: 65 HTTP 404 + 74 network errors     |
| Recovered via candidate URL |      17 | 1,271 candidate URLs checked; 17 valid               |
| Dropped as unreachable      |     239 | Record level: 174 network errors + 65 HTTP 404       |
| Final kept                  |   6,905 | 96.65% of raw records                                |

### 4.2 Link cache and recovery summary

- `data/cache/file_links.json` contains **8,289 unique URLs** (7,019 original URLs + 1,271 recovery candidates − 1 overlap): **6,897 valid** and **1,392 invalid**.
- `83` raw records had PDF URL normalization changes; 17 of these were kept via recovery and 66 were later dropped.
- `17` records were recovered with a working candidate URL.
- After cleaning, `0` records have an invalid PDF URL.

### 4.3 Cleaning enrichments

| Operation                       | Count | Result                                             |
| ------------------------------- | ----: | -------------------------------------------------- |
| PDF URL strings normalized      |    83 | Includes duplicate-host-prefix and `books//` fixes |
| Categories filled               |    99 | Missing category IDs: 99 before → 0 after          |
| Subcategories filled            |    58 | Missing subcategory lists: 58 before → 0 after     |
| PDF URLs recovered              |    17 | 17 kept records received a working candidate URL   |
| Invalid PDF URLs after cleaning |     0 | All 6,905 kept records have valid `.pdf` URLs      |

### 4.4 Language distribution before and after cleaning

| Language  |       Raw |   Cleaned | Dropped |
| --------- | --------: | --------: | ------: |
| `KH`      |     6,624 |     6,402 |     222 |
| `EN`      |       510 |       495 |      15 |
| `CN`      |         8 |         7 |       1 |
| missing   |         2 |         1 |       1 |
| **Total** | **7,144** | **6,905** | **239** |

## 5. Grade extraction audit

`pipeline/grade.py` extracts grade or education-level information using Khmer/Arabic numeral normalization and regex rules:

- Normalize NFC text, lowercase, convert Khmer digits to Arabic digits, remove invisible characters, and normalize dash variants.
- Priority: title first, then combined metadata text (tags and subcategories).
- Numeric grades 1–12, including ranges and multi-grade values such as `7 | 8 | 9`.
- Degree labels (`bachelor`, `master`, `phd`) and school-level labels (`preschool`, `primary`, `lower_secondary`, `upper_secondary`, `secondary`).
- If no rule matches, the value is recorded as `unknown`; `unknown` is not indexed as a searchable grade term and is stored as `NULL` in SQLite.

Grade extraction keeps all 6,905 records (0 removed). All 6,905 input records lacked a pre-existing grade field; the output contains 2,149 known grades and 4,756 `unknown` values.

### 5.1 Where the known grades came from

| Grade source                    |   Records | Share of 6,905 |
| ------------------------------- | --------: | -------------: |
| Title                           |     1,430 |         20.71% |
| Metadata (tags + subcategories) |       174 |          2.52% |
| School level                    |       504 |          7.30% |
| Degree                          |        41 |          0.59% |
| **Known / derived total**       | **2,149** |     **31.12%** |
| `unknown`                       |     4,756 |         68.88% |
| **Total**                       | **6,905** |    **100.00%** |

### 5.2 Grade types

| Grade family        |   Records | Notes                                                |
| ------------------- | --------: | ---------------------------------------------------- |
| Numeric grades 1–12 |     1,604 | Includes 112 multi-grade records                     |
| School level        |       504 | preschool, primary, lower/upper secondary, secondary |
| Degree              |        41 | bachelor, master, phd                                |
| `unknown`           |     4,756 | Not indexed; stored as `NULL` in SQLite              |
| **Total**           | **6,905** |                                                      |

Most frequent grade values: `12` (289), `9` (187), `primary` (150), `8` (129), `7` (126), `10` (121), `upper_secondary` (118), `3` (117), `11` (114), and `2` (109).

## 6. Text preprocessing and index audit

`python -m preprocess` reads `books_graded.jsonl` and produces the tokenized records and index files:

- Input: 6,905 graded records → output: 6,905 tokenized records.
- Skipped records: **0**; empty documents: **0**; documents dropped: **0**.
- Text steps: Unicode NFC normalization, lowercasing, Khmer numeral-to-Arabic conversion, punctuation/symbols to spaces, Khmer segmentation with KhmerNLTK, and English/number extraction with a regex.
- Stopword removal is enabled by default in the full build: English `a, an, the, i, he, she, they` and Khmer `គឺ, ដែល, នេះ, នោះ, ដោយ, ដើម្បី`.
- Grade values are split into individual tokens; `unknown` is skipped and multi-grade values become multiple tokens.

### 6.1 Tokens by field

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

### 6.2 Index and SQLite results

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
| SQLite `books` rows               |          6,905 |
| SQLite rows with non-null grade   |          2,149 |

`scripts/build_sqlite.py` inserts 6,905 rows into `data/books.sqlite` (0 skipped). All 6,905 rows have a PDF URL and thumbnail URL.

## 7. Final dataset snapshot

### 7.1 Overall metrics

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

### 7.2 Language distribution

| Language code | Books |
| ------------- | ----: |
| `KH`          | 6,402 |
| `EN`          |   495 |
| `CN`          |     7 |
| missing       |     1 |

### 7.3 Category distribution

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

## 8. Data files and formats

All runtime data lives under `data/`, which is intentionally git-ignored.

| Path                                   | Format | Contents                                                     |
| -------------------------------------- | ------ | ------------------------------------------------------------ |
| `data/raw/books.jsonl`                 | JSONL  | Preserved raw API book records; 7,144 lines                  |
| `data/raw/checkpoint.json`             | JSON   | Next fetch offset; currently `{"offset": 287}`               |
| `data/cache/file_links.json`           | JSON   | Cached PDF link validation results; 8,289 URLs               |
| `data/processed/books_cleaned.jsonl`   | JSONL  | Flattened, normalized, link-validated books; 6,905 lines     |
| `data/processed/books_graded.jsonl`    | JSONL  | Cleaned books plus `grade`; 6,905 lines                      |
| `data/processed/books_tokenized.jsonl` | JSONL  | `{id, tokens: {field: [terms]}}`; 6,905 lines                |
| `data/index/vocabulary.json`           | JSON   | `document_count` and term entries with `term_id`, `df`, `cf` |
| `data/index/inverted_index.json`       | JSON   | Posting map `term_id → book_id → {tf, fields}`               |
| `data/index/document_stats.json`       | JSON   | `book_id → {length, field_lengths}`                          |
| `data/books.sqlite`                    | SQLite | Read-only application database with 6,905 `books` rows       |

Raw records contain nested `category`, `subcategories`, and `tags` objects. Cleaned records add flattened fields such as `category_id`, `category_title_kh`, `category_title_en`, `subcategories_kh`, `subcategories_en`, `tag_ids`, `tags`, and `search_text`. Graded records add `grade`. Tokenized records store the preprocessed field tokens used for the index.

## 9. Evaluation dataset and human judgments

The evaluation collection is stored in `../evaluation/`:

| Artifact               | Path                                                                                                                                               | Contents                                                                          |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| Test queries           | [`../evaluation/queries.csv`](../evaluation/queries.csv)                                                                                           | 50 queries with `query_id`, `query`, `category`, `intent`                         |
| Human relevance labels | [`../evaluation/qrels.csv`](../evaluation/qrels.csv)                                                                                               | 2,119 judgment rows with `query_id`, `book_id`, `relevance`, `reviewer`, `reason` |
| Review rubric          | [`../evaluation/REVIEW_GUIDE.md`](../evaluation/REVIEW_GUIDE.md)                                                                                   | Grading rules and reviewer instructions                                           |
| Final results report   | [`../evaluation/FINAL_EVALUATION_REPORT.md`](../evaluation/FINAL_EVALUATION_REPORT.md)                                                             | Final methodology, tables, and limitations                                        |
| Archived baseline      | [`../evaluation/BASELINE_EVALUATION_REPORT.md`](../evaluation/BASELINE_EVALUATION_REPORT.md), [`../evaluation/baseline/`](../evaluation/baseline/) | Original baseline snapshot and artifacts                                          |
| Final artifacts        | [`../evaluation/improved/`](../evaluation/improved/)                                                                                               | Final run metrics and manifest                                                    |
| Summary report         | [`../evaluation/RESULTS.md`](../evaluation/RESULTS.md)                                                                                             | Generated comparison tables and charts list                                       |

Query distribution:

| Category      | Queries |
| ------------- | ------: |
| khmer         |      10 |
| english       |      10 |
| kh_to_en      |      10 |
| subject_grade |      10 |
| en_to_kh      |       5 |
| variation     |       5 |

Human relevance distribution:

| Relevance              |      Rows |
| ---------------------- | --------: |
| 2 — highly relevant    |     1,278 |
| 1 — partially relevant |       302 |
| 0 — not relevant       |       539 |
| **Total**              | **2,119** |

The qrels combine human judgments from Sam Sotheara (1,854 rows) and Song Kimleangchhay (265 rows). Q050 is a negative-control query with no relevant books.

### 9.1 Snapshot mismatch limitation

The current 6,905-book snapshot differs from the archived 6,911-book baseline snapshot: 14 distinct baseline books referenced by 18 qrels rows are absent. Those rows remain in the frozen qrels and affect recall/NDCG denominators, but the books cannot be retrieved from the current corpus. This is disclosed in `../evaluation/FINAL_EVALUATION_REPORT.md` and treated as an evaluation limitation.

## 10. Reproducing the dataset and limitations

From the repository root:

```bash
uv sync
uv run python -m pipeline
uv run python -m preprocess
uv run python scripts/build_sqlite.py
```

- `python -m pipeline` fetches from the live GraphQL API, cleans and validates links, and extracts grades. It needs network access and may take several minutes because PDF links are checked.
- `python -m preprocess` builds tokenized records, vocabulary, inverted index, and document statistics.
- `scripts/build_sqlite.py` builds the SQLite database used by the backend.
- A fresh Git clone does not include `data/` because runtime data is ignored; run the build steps before starting the backend.
- The fetch and link-validation counts depend on the live source API and file hosts, so a future rebuild can produce slightly different counts. The figures in this document describe the current local snapshot.
- `data/report.json` is currently empty (`{}`), so historical retry/duration counters were not retained; record counts in this document were recomputed from the saved artifacts.
