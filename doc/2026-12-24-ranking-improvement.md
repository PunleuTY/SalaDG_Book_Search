# Ranking improvement: grouped BM25

Corpus: 6,886 books. Metrics at K=10. Reproduce with `python -m evaluation.compare_grouped`.
The evaluation report used a 6,911-book snapshot, so its baseline differs slightly (0.8407 against 0.839 here).

## Problem

"Grade 7 Mathematics" returned English textbooks. The word "grade" occurs in only 57 books, so BM25
gave it a very high IDF. Khmer equivalents were also scored as separate terms.

## Change

1. Equivalent terms form one concept with one shared document frequency.
2. "grade" and "ថ្នាក់" are equivalent when a grade number (1-12) follows.
3. Title and category matches weigh more. The weights are those already defined in `evaluation/__main__.py`.
4. Spellings of "olympiad" found in the catalogue are treated as equivalent.

## Results

| | BM25 + expansion | Grouped BM25 |
|---|---:|---:|
| Precision | 0.720 | 0.780 |
| Recall | 0.405 | 0.465 |
| F1 | 0.427 | 0.476 |
| MAP | 0.371 | 0.452 |
| NDCG | 0.839 | 0.904 |
| NDCG, English-to-Khmer queries | 0.526 | 0.951 |
| Catalogue check P@10, English phrasing | 0.432 | 0.895 |
| Catalogue check P@10, Khmer phrasing | 0.872 | 0.878 |

The catalogue check uses 110 subject-and-grade queries that are not in the 50-query set.

## Limitations

- The problem was diagnosed on the same 50 queries, so the gain on them is optimistic.
- Change 4 was prompted by a test query (Q025). Without it, NDCG is 0.892.
- 16 returned books have no human judgment and are counted as not relevant.
- Catalogue-check labels come from metadata, not people, and the subject is also an indexed field.
- "Mathematics" (Q002) and "Constitutional law" (Q024) score lower than before. Five of the books
  returned for Q002 are unjudged.
- Teacher training (Q033) is unchanged at 0.480.
