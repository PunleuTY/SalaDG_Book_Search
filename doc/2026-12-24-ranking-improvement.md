# Ranking improvement: grouped BM25

Corpus: 6,886 books, index rebuilt with the `grade` field. Metrics at K=10.
Reproduce with `python -m evaluation.compare_grouped`. The final evaluation report uses
a 6,905-book corpus, so its values differ slightly.

## Problem

"Grade 7 Mathematics" returned English textbooks. The word "grade" occurs in only 57 books, in titles and
tags, so BM25 gave it a very high IDF. Khmer equivalents were also scored as separate terms.

## Change

1. Equivalent terms form one concept with one shared document frequency.
2. "grade" and "ថ្នាក់" are equivalent when a grade number (1-12) follows.
3. Spellings of "olympiad" found in the catalogue are treated as equivalent.

The grade field and field weights come from the improved default in `search()`. The website's
BM25 method, `search_grouped()`, combines them with the changes above.

## Results

| | Baseline BM25 | Improved `search()` | Grouped `search_grouped()` |
|---|---:|---:|---:|
| Precision | 0.728 | 0.764 | 0.778 |
| Recall | 0.424 | 0.451 | 0.472 |
| F1 | 0.438 | 0.462 | 0.478 |
| MAP | 0.385 | 0.436 | 0.452 |
| NDCG | 0.848 | 0.895 | 0.904 |
| NDCG, English-to-Khmer queries | 0.542 | 0.804 | 0.964 |
| NDCG, English queries | 0.893 | 0.913 | 0.884 |
| Catalogue check P@10, English phrasing | 0.486 | 0.614 | 0.920 |
| Catalogue check P@10, Khmer phrasing | 0.896 | 0.898 | 0.893 |

The catalogue check uses 110 subject-and-grade queries that are not in the 50-query set.

## Limitations

- The problem was diagnosed on the same 50 queries, so the gain on them is optimistic. The NDCG
  difference between `search()` and `search_grouped()` is small and was not tested for significance.
- 25 books returned by the grouped ranking have no human judgment and count as not relevant
  (7 for `search()`).
- Catalogue-check labels come from metadata, not people, and the subject and grade are also
  indexed fields.
- Grouped ranking scores lower on "Mathematics" (Q002) and on English-language subject queries
  written in Khmer (Q031, Q032).
