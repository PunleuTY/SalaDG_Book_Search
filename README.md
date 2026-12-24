# SalaDG Book Search

An Information Retrieval (IR) system for searching educational books from
[Sala Digital](https://sala.moeys.gov.kh/) using book metadata instead of full
PDF text. The project supports Khmer and English queries, Khmer-English
cross-language search, ranked retrieval with TF-IDF and BM25, and a web
interface for viewing and downloading books.

## Problem

Sala Digital hosts thousands of Khmer educational books, but finding a specific
book by subject, grade, or title is difficult when:

- Book metadata is mixed between Khmer and English, so a Khmer query often
  cannot match an English title (and vice versa).
- Users search by concepts such as subject + grade (for example
  `គណិតវិទ្យាទី១២` or `Grade 12 Physics`), which appear in different metadata
  fields and in different formats (Khmer/Arabic numerals, spacing variations).
- Full-text PDF search is out of scope, so retrieval must work from short,
  inconsistent metadata records.
- The project must show evidence of search quality, not just isolated examples.

## Solution

We built an end-to-end metadata-based IR system:

1. **Data pipeline** — fetch all book metadata from the Sala Digital GraphQL
   API (`getAllBooks`) with pagination, retries, checkpoints, and raw response
   preservation. Cleaning normalizes text, validates and recovers PDF links,
   and extracts grades from titles and metadata. Outputs are stored as JSONL
   files and in a SQLite `books` table.
2. **Preprocessing and indexing** — normalize Khmer Unicode and numerals,
   segment Khmer words with KhmerNLTK, tokenize English, remove stopwords, and
   build a vocabulary plus a persistent inverted index that stores term
   frequency per field and per-document/field length statistics.
3. **Ranked retrieval** — implement TF-IDF with cosine similarity as the
   baseline and BM25 (with tunable `k1` and `b`) as the primary candidate.
   Both support configurable field weights and operate on the same index.
4. **Bilingual query expansion** — a curated bidirectional Khmer-English
   dictionary expands query terms (for example `គណិតវិទ្យា` → `mathematics`,
   `math`). Expanded terms are scored separately with a lower weight
   (`expansion_weight=0.5`) so they never outrank matches on the original
   query terms.
5. **Evaluation** — 50 representative queries across six categories, human
   relevance judgments (0–2), and metrics (P@K, R@K, F1, MAP@K, NDCG@K)
   compare eight configurations.
6. **Search application** — a FastAPI backend connects the IR engine to
   SQLite and a React/Vite frontend for searching, filtering, browsing,
   pagination, and viewing/downloading PDFs.

### Methods used

| Stage                       | Method / Technique                                                                                                                                                      |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Data collection             | GraphQL `getAllBooks`, offset pagination, retry with backoff, checkpoint file, raw JSONL                                                                                |
| Cleaning and transformation | Unicode NFC normalization, whitespace/control-character cleanup, URL normalization and HEAD/GET validation, link recovery candidates, rule/regex-based grade extraction |
| Text preprocessing          | Khmer NFC normalization, Khmer/Arabic numeral normalization, Khmer word segmentation (`khmer-nltk`), English lowercasing/tokenization, stopword removal                 |
| Indexing                    | Vocabulary with integer term IDs, TF/DF/CF, inverted index with per-field postings, document lengths and per-field lengths                                              |
| Query processing            | Same preprocessing as documents, preserved original query, optional bilingual expansion                                                                                 |
| Bilingual expansion         | Curated bidirectional dictionary, weighted expansion (`0.5`), toggleable for experiments                                                                                |
| Ranking                     | TF-IDF + cosine similarity (baseline); BM25 with `k1=1.5`, `b=0.75` defaults, configurable field weights                                                                |
| Evaluation                  | 50 queries (6 categories), pooled relevance judgments (0–2), TF-IDF vs BM25 with/without expansion, field weights, BM25 parameter variants                              |

## Results

Evaluated on the same corpus, index, queries, and relevance judgments. Reported
at `K = 10`; binary relevance threshold is label `2` and NDCG uses graded gains
`0, 1, 3`. Full methodology, per-category deltas, error analysis, and
limitations are in [`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md).

| Configuration                |       P@10 |       R@10 |      F1@10 |     MAP@10 |    NDCG@10 |
| ---------------------------- | ---------: | ---------: | ---------: | ---------: | ---------: |
| TF-IDF, expansion off        |     0.6280 |     0.3085 |     0.3396 |     0.2889 |     0.7326 |
| TF-IDF, expansion on         |     0.7040 |     0.3643 |     0.3962 |     0.3330 |     0.8220 |
| BM25, expansion off          |     0.6780 |     0.3665 |     0.3917 |     0.3403 |     0.7883 |
| **BM25, expansion on**       | **0.7220** | **0.4069** | **0.4288** | **0.3725** | **0.8407** |
| TF-IDF, weighted + expansion |     0.6940 |     0.3650 |     0.3902 |     0.3367 |     0.8158 |
| BM25, weighted + expansion   |     0.7280 |     0.4127 |     0.4284 |     0.3838 |     0.8356 |
| BM25, `b=0` + expansion      |     0.7120 |     0.3878 |     0.4151 |     0.3507 |     0.8155 |
| BM25, `k1=0.8` + expansion   |     0.7200 |     0.4105 |     0.4307 |     0.3765 |     0.8449 |

Standard BM25 with bilingual expansion is the provisional default ranking
configuration (`NDCG@10 = 0.8407`, `MAP@10 = 0.3725`). Expansion gives the
largest gain on English-to-Khmer queries (`+0.3302` NDCG@10 for BM25).
Field-weighting and BM25 parameter results are exploratory on the same
queries; the `k1=0.8` NDCG advantage is small (0.0042) and not held-out
validated.

## How to search

### Through the website

1. Build the data, index, and database (run once, then after data changes):

   ```bash
   uv sync
   python -m pipeline
   python -m preprocess
   python scripts/build_sqlite.py
   ```

2. Start the backend from the project root:

   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```

3. Start the frontend in a second terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. Open the Vite URL (normally `http://localhost:5173`). Enter a query, use the
   subject/language/grade filters, and open a book card to view book details or
   view/download the PDF.

Example queries:

- Khmer: `គណិតវិទ្យា`, `វិទ្យាសាស្ត្រថ្នាក់ទី៩`
- English: `Mathematics`, `Physics Grade 12`
- Cross-language: `គណិតវិទ្យាទី១២`, `Grade 12 Chemistry`

### From Python

```python
from preprocess import load_index
from retrieval import search

index = load_index()
results = search("Grade 12 Physics", index, algorithm="bm25", expand=True, top_k=10)
# results: [(book_id, score), ...] sorted by descending score
```

The FastAPI search endpoint is available at:

```text
GET /api/search?q=Grade%2012%20Physics&page=1&page_size=10
```

Optional filters: `language`, `category`, `grade`. Other endpoints:
`/api/browse`, `/api/books/{book_id}`, `/api/books/{book_id}/pdf/view`,
`/api/books/{book_id}/pdf/download`, `/api/filters`, `/api/health`.

### Reproducing the evaluation

```bash
PYTHONHASHSEED=0 python -m evaluation inspect
PYTHONHASHSEED=0 python -m evaluation score
python -m unittest evaluation.test_metrics
```

Generated metric files are written to `data/evaluation/`. The committed
reports are in `evaluation/`.

## Project layout

```text
backend/       FastAPI search, browse, book details, and PDF endpoints
data/          Runtime data, database, evaluation outputs (gitignored)
doc/           Project design (PROJECT.md, TASK.md) and codebase guide
evaluation/    Metrics, evaluation CLI, queries, judgments, reports, charts
frontend/      React + Vite search interface
pipeline/      GraphQL fetch, cleaning, grade extraction pipeline
preprocess/    Khmer/English preprocessing, vocabulary, inverted index
retrieval/     TF-IDF, BM25, query processing, bilingual expansion
scripts/       SQLite build script
utils/         Shared configuration, logging, and reporting helpers
```

For a detailed walkthrough of every module, data format, and interface, see
[`doc/CODEBASE.md`](doc/CODEBASE.md).
