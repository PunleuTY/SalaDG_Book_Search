# SalaDG Book Search

An Information Retrieval (IR) system for searching educational books from
[Sala Digital](https://sala.moeys.gov.kh/) using book metadata instead of full
PDF text. The project supports Khmer and English queries, Khmer-English
cross-language search, ranked retrieval with TF-IDF and BM25, and a web
interface for viewing and downloading books.

## Problem

Sala Digital hosts thousands of Khmer educational books, but finding a specific
book by subject, grade, or topic is still difficult. Our investigation of the
MoEyS Sala Digital portal ([sala.moeys.gov.kh](https://sala.moeys.gov.kh/))
found that its search is basic and fixed: `លំហាត់គណិតវិទ្យាទី12` returns nothing
even though grade 12 mathematics exercise books exist, while
`គីមីវិទ្យាថ្នាក់ទី១០` returns grade 10 chemistry books but `គីមីវិទ្យាទី១០` returns
nothing. Metadata is mixed between Khmer and English and formatted
inconsistently, and full-text PDF search is out of scope.

**Information needed:** A user with a learning or teaching task (subject,
grade, or topic) needs a ranked list of relevant books with direct source links.

**Basic search:** Users enter keywords and receive ranked books.

**Advanced search:** Filter by grade, suggest books based on keyword, category,
view count, and download count, and handle vocabulary mismatch (synonyms,
spelling variants, and colloquial terms).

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
   frequency per field and per-document/field length statistics. Indexed fields
   are title, Khmer/English category and subcategory, tags, and extracted grade.
3. **Ranked retrieval** — implement TF-IDF with cosine similarity as the
   baseline and BM25 (with tunable `k1` and `b`) as the primary candidate.
   Both support configurable field weights. The default BM25 configuration
   weights title (`2.0`), categories (`1.5`), subcategories (`1.2`), grade
   (`2.5`), and tags (`1.0`) to emphasize specific fields over incidental
   metadata.
4. **Bilingual query expansion** — a curated bidirectional Khmer-English
   dictionary expands query terms (for example `គណិតវិទ្យា` → `mathematics`,
   `math`). Expanded terms are scored separately with a lower weight
   (`expansion_weight=0.75`) so they never outrank matches on the original
   query terms. Common teacher-training and grade-marker words are deliberately
   not expanded because they caused topic drift in experiments.
5. **Evaluation** — 50 representative queries across six categories, human
   relevance judgments (0–2), and metrics (P@K, R@K, F1, MAP@K, NDCG@K)
   compare the baseline and improved configurations at K=5 and K=10.
6. **Search application** — a FastAPI backend connects the IR engine to
   SQLite and a React/Vite frontend for searching, filtering, browsing,
   pagination, and viewing/downloading PDFs.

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

## Results

Evaluated on 50 queries with the frozen 2,119 pooled judgments; binary
relevance threshold is label `2` and NDCG uses graded gains `0, 1, 3`. Reported
at `K = 5` and `K = 10`. The historical baseline (6,911 books) is preserved in
[`evaluation/BASELINE_EVALUATION_REPORT.md`](evaluation/BASELINE_EVALUATION_REPORT.md).
The current corpus has 6,905 books after rebuilding and adding the `grade`
field, so the table also includes a baseline rerun on the current corpus/index
for an apples-to-apples comparison.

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

Relative to the current-corpus baseline rerun, the improved default increases
K=10 MAP by 13.4% and NDCG by 5.5% (P@10 +0.0360, R@10 +0.0267). At K=5,
P@5 improves by +0.0520 and NDCG@5 by +0.0606. The largest category gain is
English-to-Khmer retrieval (NDCG@10 0.5423 → 0.8037); Khmer-to-English is
essentially unchanged (0.8585 → 0.8510). The improved ranking is now the
default in `retrieval.search`.

The website goes one step further: `search_grouped()` uses the same field weights but
scores equivalent Khmer and English terms as one concept. On a 6,886-book copy of the
corpus, NDCG@10 is 0.904 against 0.895 for the improved default. See
[`doc/2026-12-24-ranking-improvement.md`](doc/2026-12-24-ranking-improvement.md).

Full methodology, configuration results, and limitations are in
[`evaluation/FINAL_EVALUATION_REPORT.md`](evaluation/FINAL_EVALUATION_REPORT.md).
The evaluation uses frozen qrels from the original pool; newly retrieved
unjudged candidates are treated as non-relevant and this limitation is
documented in the report.

## Demo

![SalaDG Book Search website](public/website.png)

![In-page PDF preview dialog](public/book_preview.png)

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

Search methods in the app:

| Method | Behaviour |
| --- | --- |
| BM25 (default) | Ranked. Khmer and English equivalents count as one concept (`search_grouped()`) |
| TF-IDF | Ranked with cosine similarity |
| Boolean | Exact matching with uppercase `AND`, `OR`, `NOT` and parentheses, for example `mathematics AND NOT physics`. Most viewed books first |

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
# defaults: evaluated field weights and expansion_weight=0.75;
# pass field_weights={}, expansion_weight=0.5 for the historical baseline.
```

The FastAPI search endpoint is available at:

```text
GET /api/search?q=Grade%2012%20Physics&page=1&page_size=10
```

Optional parameters: `method` (`bm25`, `tfidf` or `boolean`), `language`, `category`, `grade`. Other endpoints:
`/api/browse`, `/api/books/{book_id}`, `/api/books/{book_id}/pdf/view`,
`/api/books/{book_id}/pdf/download`, `/api/filters`, `/api/health`.

### Reproducing the evaluation

```bash
PYTHONHASHSEED=0 python -m evaluation inspect
PYTHONHASHSEED=0 python -m evaluation score --frozen-qrels
python -m unittest evaluation.test_metrics
```

Generated metric files are written to `data/evaluation/`. The archived
baseline reports are in `evaluation/BASELINE_EVALUATION_REPORT.md` and
`evaluation/baseline/`; the updated results are in `evaluation/RESULTS.md` and
`evaluation/FINAL_EVALUATION_REPORT.md`. `--frozen-qrels` evaluates
configurations that can retrieve candidates outside the original judged pool;
those unjudged candidates are scored as non-relevant.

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

## Contributor

- [Srey Sitharath](https://github.com/Sitharath-s)
- [Ty Punleu](https://github.com/PunleuTY)
- [Phon Seaklang](https://github.com/Seaklang)
- [Sam Sotheara](https://github.com/Sotheara437)
- [Song Kimleangchhay](https://github.com/Leangchhay1523)
