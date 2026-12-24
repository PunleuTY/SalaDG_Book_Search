# SalaDG Book Search

An Information Retrieval (IR) system for searching educational books from [Sala Digital](https://sala.moeys.gov.kh/) using book metadata instead of full PDF text. The project supports Khmer and English queries, Khmer-English cross-language search, ranked retrieval with TF-IDF and BM25, and a web interface for viewing and downloading books.

## Submission guide

| Requirement                          | Where to inspect                                                                                                                                                                            |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Source code                          | [`backend/`](backend/), [`frontend/`](frontend/), [`pipeline/`](pipeline/), [`preprocess/`](preprocess/), [`retrieval/`](retrieval/), [`evaluation/`](evaluation/), [`scripts/`](scripts/)  |
| Run instructions (backend + website) | [Run the system](#run-the-system)                                                                                                                                                           |
| Dataset and source details           | [Dataset and source details](#dataset-and-source-details) and [`doc/DATASET.md`](doc/DATASET.md)                                                                                            |
| Test queries and expectations        | [Test queries and expected behavior](#test-queries-and-expected-behavior)                                                                                                                   |
| Human relevance labels (qrels)       | [`evaluation/qrels.csv`](evaluation/qrels.csv), [`evaluation/REVIEW_GUIDE.md`](evaluation/REVIEW_GUIDE.md), and [Relevance labels and evaluation map](#relevance-labels-and-evaluation-map) |
| Evaluation results                   | [Results](#results), [`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md), and [`evaluation/RESULTS.md`](evaluation/RESULTS.md)                                 |
| Slides                               | `CADTY4T1 - IR Project Slide.pptx` (submitted with the project; not needed to run the code)                                                                                                 |

## Problem

Sala Digital hosts thousands of Khmer educational books, but finding a specific book by subject, grade, or topic is still difficult. Our investigation of the MoEyS Sala Digital portal ([sala.moeys.gov.kh](https://sala.moeys.gov.kh/)) found that its search is basic and fixed: `លំហាត់គណិតវិទ្យាទី12` returns nothing even though grade 12 mathematics exercise books exist, while `គីមីវិទ្យាថ្នាក់ទី១០` returns grade 10 chemistry books but `គីមីវិទ្យាទី១០` returns nothing. Metadata is mixed between Khmer and English and formatted inconsistently, and full-text PDF search is out of scope.

**Information needed:** A user with a learning or teaching task (subject, grade, or topic) needs a ranked list of relevant books with direct source links.

**Basic search:** Users enter keywords and receive ranked books.

**Advanced search:** Filter by grade, suggest books based on keyword, category, view count, and download count, and handle vocabulary mismatch (synonyms, spelling variants, and colloquial terms).

## Solution

We built an end-to-end metadata-based IR system:

1. **Data pipeline** — fetch all book metadata from the Sala Digital GraphQL API (`getAllBooks`) with pagination, retries, checkpoints, and raw response preservation. Cleaning normalizes text, validates and recovers PDF links, and extracts grades from titles and metadata. Outputs are stored as JSONL files and in a SQLite `books` table.
2. **Preprocessing and indexing** — normalize Khmer Unicode and numerals, segment Khmer words with KhmerNLTK, tokenize English, remove stopwords, and build a vocabulary plus a persistent inverted index that stores term frequency per field and per-document/field length statistics. Indexed fields are title, Khmer/English category and subcategory, tags, and extracted grade.
3. **Ranked retrieval** — implement TF-IDF with cosine similarity as the baseline and BM25 (with tunable `k1` and `b`) as the primary candidate. Both support configurable field weights. The default BM25 configuration weights title (`2.0`), categories (`1.5`), subcategories (`1.2`), grade (`2.5`), and tags (`1.0`) to emphasize specific fields over incidental metadata.
4. **Bilingual query expansion** — a curated bidirectional Khmer-English dictionary expands query terms (for example `គណិតវិទ្យា` → `mathematics`, `math`). Expanded terms are scored separately with a lower weight (`expansion_weight=0.75`) so they never outrank matches on the original query terms. Common teacher-training and grade-marker words are deliberately not expanded because they caused topic drift in experiments.
5. **Evaluation** — 50 representative queries across six categories, human relevance judgments (0–2), and metrics (P@K, R@K, F1, MAP@K, NDCG@K) compare the baseline and improved configurations at K=5 and K=10.
6. **Search application** — a FastAPI backend connects the IR engine to SQLite and a React/Vite frontend for searching, filtering, browsing, pagination, and viewing/downloading PDFs.

### Methods used

| Stage                       | Method / Technique                                                                                                                                                                   |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Data collection             | GraphQL `getAllBooks`, offset pagination, retry with backoff, checkpoint file, raw JSONL                                                                                             |
| Cleaning and transformation | Unicode NFC normalization, whitespace/control-character cleanup, URL normalization and HEAD/GET validation, link recovery candidates, rule/regex-based grade extraction              |
| Text preprocessing          | Khmer NFC normalization, Khmer/Arabic numeral normalization, Khmer word segmentation (`khmer-nltk`), English lowercasing/tokenization, stopword removal                              |
| Indexing                    | Vocabulary with integer term IDs, TF/DF/CF, inverted index with per-field postings for title, categories, subcategories, tags, and grade; document lengths and per-field lengths     |
| Query processing            | Same preprocessing as documents, preserved original query, optional bilingual expansion                                                                                              |
| Bilingual expansion         | Curated bidirectional dictionary, weighted expansion (`0.75`), toggleable for experiments; grade markers intentionally excluded                                                      |
| Ranking                     | TF-IDF + cosine similarity (baseline); BM25 with `k1=1.5`, `b=0.75`, and evaluated field weights (title 2.0, categories 1.5, subcategories 1.2, grade 2.5, tags 1.0)                 |
| Evaluation                  | 50 queries (6 categories), frozen pooled judgments (0–2), TF-IDF vs BM25 with/without expansion, expansion weight, field weights, and field-weighted BM25 comparison at K=5 and K=10 |

## Dataset and source details

The detailed dataset document is [`doc/DATASET.md`](doc/DATASET.md). It records the source API and fields, collection mechanics, every stage-to-stage count, cleaning/removal breakdown, grade-extraction sources and types, preprocessing and index statistics, storage formats, and the relation to the human relevance labels.

The current dataset is collected from the Sala Digital GraphQL API (`getAllBooks`, `https://api.saladigital.org/api/private`) using 25 records per page. The submitted snapshot contains:

| Pipeline stage     | Verified count                                                           |
| ------------------ | ------------------------------------------------------------------------ |
| Fetch              | 286 API pages → 7,144 raw records (`data/raw/books.jsonl`)               |
| Clean              | 7,144 → 6,905 records; 239 removed (3.35%); 17 PDF URLs recovered        |
| Grade extraction   | 6,905 → 6,905 records; 2,149 known grades, 4,756 `unknown`               |
| Preprocess + index | 6,905 tokenized docs; 149,581 tokens; 5,760 terms; 111,543 posting pairs |
| SQLite             | 6,905 rows in `data/books.sqlite`                                        |

Cleaning removed 239 records with unreachable PDF links (174 network errors + 65 HTTP 404) after recovery checks; no records had missing or invalid-format PDF URLs. Other cleaning enrichments were 99 filled categories, 58 filled subcategories, and 83 normalized PDF URLs. The final snapshot has 11 categories, languages `KH` 6,402 / `EN` 495 / `CN` 7 / missing 1, 2.41 tags per book on average, 32,620,866 views, and 669,821 downloads; all 6,905 records have a PDF URL and thumbnail. The 6,905-book snapshot differs from the archived 6,911-book baseline by 14 distinct baseline books referenced by 18 qrels rows (disclosed as an evaluation limitation).

## Test queries and expected behavior

Use these queries in the website search box or through `GET /api/search?q=<query>`. Expectations are for the submitted 6,905-book index with the default field-weighted BM25 + bilingual expansion settings; exact scores can change if the live API is rebuilt, but the relevance behavior should match the human labels in [`evaluation/qrels.csv`](evaluation/qrels.csv).

| Query                    | Type             | Expected result                                                                          | Qrels evidence |
| ------------------------ | ---------------- | ---------------------------------------------------------------------------------------- | -------------- |
| `គណិតវិទ្យា`             | Khmer            | Mathematics books; top 10 results are all judged relevant (relevance 2)                  | Q001           |
| `Mathematics`            | English          | Mathematics books; top 3 are judged relevant; 7 of top 10 are relevance 2                | Q002           |
| `គណិតវិទ្យាទី១២`         | Khmer → English  | Grade 12 mathematics books, including English-title metadata; top 10 are all relevance 2 | Q003           |
| `Grade 12 Physics`       | English → Khmer  | Grade 12 physics books, including Khmer-title metadata; top 10 are all relevance 2       | Q004           |
| `វិទ្យាសាស្ត្រថ្នាក់ទី៩` | Subject + grade  | Grade 9 science books; top 2 are judged relevant (relevance 2)                           | Q005           |
| `គណិតវិទ្យា 12`          | Variation        | Grade 12 mathematics books; top 10 are all relevance 2                                   | Q006           |
| `គីមីវិទ្យាថ្នាក់ទី១០`   | Subject + grade  | Grade 10 chemistry books; top 10 are all relevance 2                                     | Q040           |
| `zzqv987xyz`             | Negative control | 0 results; no relevant book is expected                                                  | Q050           |

Example top results from the current index include `Curricula Upper Secondary Education: Math 2006` for `គណិតវិទ្យា`, `Math Student Book K12` (grade 12) for `គណិតវិទ្យាទី១២`, and `រូបវិទ្យា ថ្នាក់ទី ១២` (grade 12) for `Grade 12 Physics`. For a quick API check after starting the backend:

```bash
curl "http://localhost:8000/api/search?q=Grade%2012%20Physics&page=1&page_size=5"
```

## Results

Evaluated on 50 queries with the frozen 2,119 pooled judgments; binary relevance threshold is label `2` and NDCG uses graded gains `0, 1, 3`. Reported at `K = 5` and `K = 10`. The historical baseline (6,911 books) is preserved in [`evaluation/BASELINE_EVALUATION_REPORT.md`](evaluation/BASELINE_EVALUATION_REPORT.md). The current corpus has 6,905 books after rebuilding and adding the `grade` field, so the table also includes a baseline rerun on the current corpus/index for an apples-to-apples comparison.

### K = 10

| Configuration                                                                      |       P@10 |       R@10 |      F1@10 |     MAP@10 |    NDCG@10 |
| ---------------------------------------------------------------------------------- | ---------: | ---------: | ---------: | ---------: | ---------: |
| Historical baseline: BM25 + expansion (old 6,911-book corpus)                      |     0.7220 |     0.4069 |     0.4288 |     0.3725 |     0.8407 |
| Current-corpus baseline rerun: BM25 + expansion, `expansion_weight=0.5`            |     0.7280 |     0.4242 |     0.4381 |     0.3847 |     0.8466 |
| **Improved default: BM25 + grade field + field weights + `expansion_weight=0.75`** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

### K = 5

| Configuration                                                                      |        P@5 |        R@5 |       F1@5 |      MAP@5 |     NDCG@5 |
| ---------------------------------------------------------------------------------- | ---------: | ---------: | ---------: | ---------: | ---------: |
| Historical baseline: BM25 + expansion (old 6,911-book corpus)                      |     0.7720 |     0.2617 |     0.3096 |     0.2476 |     0.8481 |
| Current-corpus baseline rerun: BM25 + expansion, `expansion_weight=0.5`            |     0.7840 |     0.2732 |     0.3224 |     0.2583 |     0.8540 |
| **Improved default: BM25 + grade field + field weights + `expansion_weight=0.75`** | **0.8360** | **0.2991** | **0.3483** | **0.2983** | **0.9146** |

Relative to the current-corpus baseline rerun, the improved default increases K=10 MAP by 13.4% and NDCG by 5.5% (P@10 +0.0360, R@10 +0.0267). At K=5, P@5 improves by +0.0520 and NDCG@5 by +0.0606. The largest category gain is English-to-Khmer retrieval (NDCG@10 0.5423 → 0.8037); Khmer-to-English is essentially unchanged (0.8585 → 0.8510). The improved ranking is now the default in `retrieval.search`.

Full methodology, configuration results, and limitations are in [`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md). The evaluation uses frozen qrels from the original pool; newly retrieved unjudged candidates are treated as non-relevant and this limitation is documented in the report.

## Relevance labels and evaluation map

Human relevance judgments for the 50 evaluation queries are stored in [`evaluation/qrels.csv`](evaluation/qrels.csv) (2,119 rows). Each row contains `query_id`, `book_id`, `relevance`, `reviewer`, and `reason`; `book_id` maps to `book_id` in `data/books.sqlite` / `data/processed/books_graded.jsonl`. Relevance is graded as **2 = highly relevant**, **1 = partially relevant**, and **0 = not relevant**. The scoring threshold for binary P/R/F1/MAP is relevance 2; NDCG uses graded gains `0, 1, 3` for labels `0, 1, 2`. The rubric and reviewer instructions are in [`evaluation/REVIEW_GUIDE.md`](evaluation/REVIEW_GUIDE.md).

| Artifact                        | Path                                                                                         | Purpose                                                                                                            |
| ------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Test query set                  | [`evaluation/queries.csv`](evaluation/queries.csv)                                           | 50 queries with category and intent (10 khmer, 10 english, 10 kh_to_en, 10 subject_grade, 5 en_to_kh, 5 variation) |
| Human relevance labels (qrels)  | [`evaluation/qrels.csv`](evaluation/qrels.csv)                                               | 2,119 graded judgments from Sam Sotheara (1,854) and Song Kimleangchhay (265); Q050 is a negative control          |
| Review guide                    | [`evaluation/REVIEW_GUIDE.md`](evaluation/REVIEW_GUIDE.md)                                   | Label scale and reviewer instructions                                                                              |
| Final evaluation report         | [`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md)             | Method, main comparison, category results, limitations                                                             |
| Archived baseline report        | [`evaluation/BASELINE_EVALUATION_REPORT.md`](evaluation/BASELINE_EVALUATION_REPORT.md)       | Original 6,911-book baseline and artifacts under [`evaluation/baseline/`](evaluation/baseline/)                    |
| Final run artifacts             | [`evaluation/improved/`](evaluation/improved/)                                               | `summary_improved.csv`, `per_query_improved.csv`, `score_manifest_improved.json`                                   |
| Generated result summary/charts | [`evaluation/RESULTS.md`](evaluation/RESULTS.md), [`evaluation/charts/`](evaluation/charts/) | Comparison tables and NDCG/expansion charts                                                                        |
| Dataset and source details      | [`doc/DATASET.md`](doc/DATASET.md), [`doc/TECHNICAL_REPORT.md`](doc/TECHNICAL_REPORT.md)     | Full dataset audit and end-to-end technical report                                                                 |

Qrel judgments are frozen relative to the original candidate pool: the current 6,905-book snapshot is missing 14 distinct baseline books referenced by 18 qrels rows, and new configurations can retrieve unjudged candidates (counted as non-relevant under `--frozen-qrels`). These limitations are reported in the evaluation reports.

## Demo

![SalaDG Book Search website](public/website.png)

![In-page PDF preview dialog](public/book_preview.png)

## Run the system

### Prerequisites

- Python 3.11 or newer and [uv](https://docs.astral.sh/uv/) (recommended; install with `python -m pip install uv` if needed).
- Node.js 18+ and npm for the frontend.
- Internet access when rebuilding data (Sala GraphQL API and PDF link validation) and when viewing PDFs.

**Fresh-clone note:** `data/` is git-ignored. A fresh Git clone does not contain the index or SQLite database, so run the build steps in section 1 before starting the backend. If `data/books.sqlite`, `data/index/`, and processed JSONL files already exist, you may skip directly to section 2.

### 1. Install Python dependencies and build data, index, and SQLite

From the repository root:

```bash
uv sync
uv run python -m pipeline
uv run python -m preprocess
uv run python scripts/build_sqlite.py
```

- `python -m pipeline` fetches from the Sala Digital GraphQL API, cleans and validates PDF links, and extracts grades. It requires network access and can take several minutes because PDF links are checked.
- `python -m preprocess` builds `data/processed/books_tokenized.jsonl` and the files under `data/index/`.
- `scripts/build_sqlite.py` builds `data/books.sqlite`.
- For the current snapshot, expected outputs are 7,144 raw records, 6,905 cleaned/graded records, 5,760 vocabulary terms, and 6,905 SQLite rows. A live API rebuild may produce slightly different counts if the source changes.
- If you are not using `uv`, activate your Python environment (for example `.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on macOS/Linux) and run the same commands without the `uv run` prefix.

### 2. Start the backend (terminal 1)

From the repository root:

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

Verify the backend:

```bash
curl http://localhost:8000/api/health
# Expected current snapshot: {"status":"ok","books_indexed":6905}
```

On PowerShell use `Invoke-RestMethod http://localhost:8000/api/health`. Interactive API documentation is at `http://localhost:8000/docs`. Keep this terminal running.

### 3. Start the website (terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests to `http://localhost:8000` (see `frontend/vite.config.js`), so the backend must remain running. Optional checks: `npm run lint` and `npm run build`.

### 4. Smoke test

Search for `គណិតវិទ្យា` or `Grade 12 Physics` in the website, use the language/category/grade filters, open a book detail page, and click **View PDF** (requires internet access to the Sala PDF host). The expected behaviors for these and other queries are listed under [Test queries and expected behavior](#test-queries-and-expected-behavior).

API example:

```bash
curl "http://localhost:8000/api/search?q=Grade%2012%20Physics&page=1&page_size=5"
```

### Python example

```python
from preprocess import load_index
from retrieval import search

index = load_index()
results = search("Grade 12 Physics", index, algorithm="bm25", expand=True, top_k=10)
# results: [(book_id, score), ...] sorted by descending score
# defaults: evaluated field weights and expansion_weight=0.75;
# pass field_weights={}, expansion_weight=0.5 for the historical baseline.
```

Other backend endpoints: `/api/search` (optional `language`, `category`, `grade` filters), `/api/browse`, `/api/books/{book_id}`, `/api/books/{book_id}/pdf/view`, `/api/books/{book_id}/pdf/download`, `/api/filters`, and `/api/health`.

### Reproduce the evaluation

```bash
PYTHONHASHSEED=0 uv run python -m evaluation inspect
PYTHONHASHSEED=0 uv run python -m evaluation score --frozen-qrels
uv run python -m unittest evaluation.test_metrics
```

On PowerShell set the seed first with `$env:PYTHONHASHSEED = '0'`, then run the evaluation commands with `uv run`.

Generated metric files are written to `data/evaluation/`. The archived baseline reports are in [`evaluation/BASELINE_EVALUATION_REPORT.md`](evaluation/BASELINE_EVALUATION_REPORT.md) and [`evaluation/baseline/`](evaluation/baseline/); the updated results are in [`evaluation/RESULTS.md`](evaluation/RESULTS.md) and [`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md). `--frozen-qrels` evaluates configurations that can retrieve candidates outside the original judged pool; those unjudged candidates are scored as non-relevant.

## Project layout

```text
backend/       FastAPI search, browse, book details, and PDF endpoints
data/          Runtime data, database, evaluation outputs (gitignored)
doc/           Dataset guide, end-to-end technical report, and codebase guide
evaluation/    Metrics, evaluation CLI, queries, judgments, reports, charts
frontend/      React + Vite search interface
pipeline/      GraphQL fetch, cleaning, grade extraction pipeline
preprocess/    Khmer/English preprocessing, vocabulary, inverted index
retrieval/     TF-IDF, BM25, query processing, bilingual expansion
scripts/       SQLite build script
utils/         Shared configuration, logging, and reporting helpers
```

For the dataset-focused source and processing details—fetch counts, cleaning removals, grade extraction, index statistics, file formats, and qrels relationship—see [`doc/DATASET.md`](doc/DATASET.md). For the complete end-to-end technical report—problem, dataset, storage, indexing, retrieval, evaluation, and limitations—see [`doc/TECHNICAL_REPORT.md`](doc/TECHNICAL_REPORT.md). For a file-by-file walkthrough, see [`doc/CODEBASE.md`](doc/CODEBASE.md).

## Contributor

- [Srey Sitharath](https://github.com/Sitharath-s)
- [Ty Punleu](https://github.com/PunleuTY)
- [Phon Seaklang](https://github.com/Seaklang)
- [Sam Sotheara](https://github.com/Sotheara437)
- [Song Kimleangchhay](https://github.com/Leangchhay1523)
