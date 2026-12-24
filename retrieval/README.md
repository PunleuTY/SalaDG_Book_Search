# Ranking Algorithms & Retrieval

This component covers Task 3: query processing, TF-IDF (baseline), BM25 (primary
candidate), field-aware ranking, and Khmer-English bilingual query expansion. It
reads the index built by `preprocess` and exposes a single `search()` function for
the backend and evaluation code to call.

It depends only on `preprocess.IndexData` — no FastAPI or SQLite imports — so it can
be tested and run without the website.

## How to use

```python
from preprocess import load_index
from retrieval import search

index = load_index()
results = search("Grade 12 Physics", index, algorithm="bm25", top_k=10)
# [(book_id, score), ...], sorted by score descending
```

## Pipeline position

```text
books_graded.jsonl -> preprocess -> vocabulary.json, inverted_index.json, document_stats.json
                                              |
                                              v
                                     preprocess.load_index()
                                              |
                                              v
                          retrieval.search(query, index, ...)
                                              |
                      process_query -> expand_query -> tfidf_score / bm25_score
```

Other components should call only `search()`, `search_grouped()` and `boolean_search()`. Everything else in
this package is an implementation detail behind it.

## Query processing (`query.py`)

`process_query(raw_query, remove_stopwords=True)` tokenizes a query with
`preprocess.preprocess_text()` — the exact function used when the index was built —
so a query term and a document term always normalize to the same string. It never
touches the index; it only turns a string into tokens. Returns a `ProcessedQuery`
with `.original` (the raw string) and `.tokens` (the processed list), so both remain
available for expansion and debugging.

## TF-IDF + cosine similarity (`tfidf.py`, baseline)

Standard vector space model. For each term, `idf(t) = ln(N / df(t))`. Document and
query vectors are built from `tf(t, d) * idf(t)`, and documents are ranked by cosine
similarity between the query vector and each candidate document vector.

Because the index only stores term-to-document postings (not a reverse
document-to-term lookup), computing a document's full vector norm for cosine
similarity requires one pass over the entire vocabulary per query
(`_document_norms`). This is the slower of the two algorithms (~15-25ms per query
against the real 6,886-document corpus) but still well within interactive latency
for this corpus size.

`field_weights` (optional `{field_name: weight}`) multiplies a term's per-field count
before summing into its document-level term frequency, using the `fields` breakdown
already stored in each posting.

## BM25 (`bm25.py`, primary candidate)

```text
score(d, t) = idf(t) * (tf(t,d) * (k1+1)) / (tf(t,d) + k1 * (1 - b + b * (|d| / avgdl)))
idf(t) = ln((N - df(t) + 0.5) / (df(t) + 0.5) + 1)
```

Repeated query terms are treated as a single term (the standard Okapi BM25
formulation sums over distinct query terms, not weighted by query-side term
frequency). `k1` controls term-frequency saturation (diminishing returns for
repeated terms); `b` controls how strongly document length is penalized relative to
`avgdl` — both configurable, not hardcoded, since the task spec calls for
experimenting with both.

**Field weighting** uses the same `field_weights` mechanism as TF-IDF, but combined
differently: each field's raw term count is multiplied by its weight and summed into
one pseudo term frequency *before* BM25 saturation and length normalization are
applied — using the document's overall length, not a separate per-field length. This
is a simplified field-weighted BM25, not the full per-field-length-normalized
academic BM25F formulation; it matches what the task spec actually asks for (overall
document length normalization + field-aware term weighting as two separable
concerns) without the added complexity of per-field average lengths.

No full-corpus pass is needed (unlike TF-IDF's norm calculation), so BM25 runs
roughly 40x faster per query in practice (~0.3-0.4ms against the real corpus).

## Bilingual query expansion (`expansion.py`)

TF-IDF and BM25 only match literal tokens — a Khmer query term and its English
translation are unrelated strings with zero overlap, so a relevant document in the
"other" language is never found without help. `expand_query(query_tokens)` looks up
each token in a curated bidirectional dictionary (`data/bilingual_dictionary.json`)
and returns additional equivalent terms, to be scored and merged in separately (never
with equal weight to the original terms — see `search.py` below).

Two design decisions worth knowing before changing this file:

1. **Dictionary keys are limited to subjects confirmed to survive Khmer segmentation
   as a single token.** KhmerNLTK does not consistently keep subject compounds
   whole — it splits "ភូមិវិទ្យា" (geography) into "ភូមិ"+"វិទ្យា", for example — so a
   term that looks correct on paper may never actually appear as a vocabulary entry.
   Verify a candidate term's `df` in a real `load_index()` before adding it.
2. **Grade markers (`ថ្នាក់`, `ទី`, `grade`) are deliberately *not* expanded into one
   another.** This was implemented, tested, and then removed: `ទី` alone appears in
   33% of the corpus (it is a generic Khmer ordinal particle used in dates and
   volume numbers, not specifically grades) and `ថ្នាក់` in 24% — expanding either
   flooded a test query with ~1,900 irrelevant documents. The grade *number* itself
   already bridges Khmer and Arabic numerals for free, inside `process_query`'s
   normalization — no dictionary entry is needed for that part.

## Unified interface (`search.py`)

```python
search(query, index, algorithm="bm25", field_weights=DEFAULT_FIELD_WEIGHTS,
       expand=True, expansion_weight=0.75, top_k=10, **algorithm_kwargs)
```

Defaults are the evaluated final configuration: BM25 with field weights
`title=2.0`, Khmer/English category `1.5`, Khmer/English subcategory `1.2`,
`grade=2.5`, and `tags=1.0`; `expansion_weight=0.75`. Pass
`field_weights={}` and `expansion_weight=0.5` to reproduce the historical
baseline behavior.

1. Validates `algorithm` (`"tfidf"` or `"bm25"`), raising `ValueError` otherwise.
2. Processes the query, scores it with the chosen algorithm.
3. If `expand=True`, expands the query, scores the expanded terms *separately*
   through the same algorithm, and adds that result into the running score
   multiplied by `expansion_weight` (default `0.75`) — so a document found only
   through translation can never outrank one matching the user's actual words. This
   is what the task spec means by not giving expanded terms equal importance.
4. Sorts by score descending and returns the top `top_k` as `[(book_id, score), ...]`.

`algorithm_kwargs` forwards extra parameters to the chosen scoring function (e.g.
`k1=1.2, b=0.5` for BM25) without cluttering `search()`'s own signature.

**Demonstrated end-to-end effect** (query `"Grade 12 Physics"` against the real
corpus): TF-IDF alone ranked the only genuine Khmer "Physics Grade 12" match at rank
14 (buried behind English "Grade 12" language textbooks that share no actual physics
content). BM25 alone moved it to rank 6. BM25 with expansion enabled moved it to
**rank 1**. Neither algorithm alone fully solves this failure mode — BM25's length
normalization/saturation helps, but the real fix for cross-language misses is
expansion, and the two improvements compound.

## Application ranking (`grouped.py`, `search_grouped()`)

The website uses `search_grouped()`. It treats equivalent terms (`mathematics`, `math`,
`គណិតវិទ្យា`) as one BM25 term with a shared document frequency, and does the same for
`grade` and `ថ្នាក់` when a grade number follows. It uses the same field weights as
`search()`, which is unchanged so that the evaluation report remains reproducible.

## Boolean retrieval (`boolean.py`)

`boolean_search(query, index)` returns an unranked set of book IDs. It supports
uppercase `AND`, `OR`, `NOT` and parentheses. Neighbouring words are joined with AND.
Malformed queries raise `BooleanQueryError`. No query expansion is applied.

## Known limitations

- `FIELDS` indexed by `preprocess` covers title, category, subcategories, tags,
  and grade — it does not include `author`, `preparedBy`, or `organization`, even
  though the project doc lists those as searchable. Field weighting here can only
  act on the fields actually in the index.
- The bilingual dictionary contains curated subject mappings (mathematics, science,
  physics, chemistry, biology, language, literature, history, English, and
  Olympiad spelling variants). Geography was investigated and excluded — see the
  segmentation note above.
- Quantitative TF-IDF vs. BM25 and field-weighting experiments are recorded in
  `evaluation/FINAL_EVALUATION_REPORT.md`; the defaults in `search.py` reflect the
  selected BM25 field-weighted configuration. The results are same-query
  exploratory comparisons on a frozen judged pool, not held-out validation.

## Tests

```bash
.venv/bin/python -m unittest discover -s retrieval/tests -t .
```

48 tests across all modules, using a small hand-verified 5-document fixture
(`retrieval/tests/fixtures.py`) rather than the real corpus, so expected values are
exact and the suite runs in about a second.
