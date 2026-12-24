# IR evaluation

This folder contains the completed evaluation dataset, human relevance labels, metrics, and reports for SalaDG Book Search.

## Current status

- **Queries:** [`queries.csv`](queries.csv) contains 50 queries with category and intent: 10 `khmer`, 10 `english`, 10 `kh_to_en`, 10 `subject_grade`, 5 `en_to_kh`, and 5 `variation`. Q050 (`zzqv987xyz`) is a negative control with no relevant book.
- **Human judgments:** [`qrels.csv`](qrels.csv) contains 2,119 rows with columns `query_id`, `book_id`, `relevance`, `reviewer`, and `reason`.
  - Relevance `2` = highly relevant (1,278 rows)
  - Relevance `1` = partially relevant (302 rows)
  - Relevance `0` = not relevant (539 rows)
  - Reviewers: Sam Sotheara (1,854 rows) and Song Kimleangchhay (265 rows)
- **Review rubric:** [`REVIEW_GUIDE.md`](REVIEW_GUIDE.md).
- **Final results:** [`FINAL_EVALUATION_REPORT.md`](FINAL_EVALUATION_REPORT.md), [`RESULTS.md`](RESULTS.md), and [`improved/`](improved/).
- **Historical baseline:** [`BASELINE_EVALUATION_REPORT.md`](BASELINE_EVALUATION_REPORT.md) and [`baseline/`](baseline/).

The current corpus has 6,905 books after rebuilding and grade-field indexing. The archived baseline used a 6,911-book snapshot; 14 distinct baseline books referenced by 18 qrels rows are absent from the current corpus. Those rows stay in the frozen qrels and are treated as a documented limitation.

## Evaluation protocol

- Binary relevance threshold for P@K, R@K, F1@K, AP@K, and MAP@K is relevance `2`.
- NDCG@K uses graded gains `0, 1, 3` for labels `0, 1, 2`.
- Metrics are computed per query and macro-averaged over all 50 queries.
- Final reporting uses `K = 5` and `K = 10`.
- `PYTHONHASHSEED=0` is used for deterministic tie behavior.
- The improved configuration can retrieve documents outside the original depth-20 candidate pool. `--frozen-qrels` keeps the original judgments unchanged and treats newly retrieved unjudged documents as non-relevant; the average judged fraction is reported as a limitation.

## Reproduce

From the repository root:

```bash
uv sync
uv run python -m pipeline
uv run python -m preprocess
uv run python scripts/build_sqlite.py

PYTHONHASHSEED=0 uv run python -m evaluation inspect
PYTHONHASHSEED=0 uv run python -m evaluation score --frozen-qrels
uv run python -m unittest evaluation.test_metrics
```

On PowerShell set `$env:PYTHONHASHSEED = '0'` before the evaluation commands. Generated metric files are written under `data/evaluation/`. The committed final copies are in [`improved/`](improved/), and the archived baseline copies are in [`baseline/`](baseline/).

## Final results summary

| Configuration (K=10) | P@10 | R@10 | F1@10 | MAP@10 | NDCG@10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical baseline: BM25 + expansion, old 6,911-book corpus | 0.7220 | 0.4069 | 0.4288 | 0.3725 | 0.8407 |
| Current-corpus baseline rerun: BM25 + expansion | 0.7280 | 0.4242 | 0.4381 | 0.3847 | 0.8466 |
| **Improved default: field-weighted BM25 + grade field + expansion 0.75** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

At K=5, the improved default reaches P@5 `0.8360`, R@5 `0.2991`, F1@5 `0.3483`, MAP@5 `0.2983`, and NDCG@5 `0.9146`. Full tables, category results, and limitations are in [`FINAL_EVALUATION_REPORT.md`](FINAL_EVALUATION_REPORT.md) and [`RESULTS.md`](RESULTS.md).
