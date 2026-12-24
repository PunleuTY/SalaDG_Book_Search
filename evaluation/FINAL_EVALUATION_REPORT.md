# Sala Digital — IR evaluation results

Final run: 50 queries; primary cutoffs K=5 and K=10; binary relevance ≥ 2.
NDCG uses graded gains 0, 1, 3. The historical baseline on the original
6,911-record snapshot is preserved unchanged in
[`BASELINE_EVALUATION_REPORT.md`](BASELINE_EVALUATION_REPORT.md) and
[`baseline/`](baseline/).

## What changed

After the baseline audit, four retrieval/indexing changes were evaluated:

1. **Grade field indexing** — added `grade` to the indexed `FIELDS` in
   `preprocess/preprocess.py`. Multi-grade values (`7 | 8 | 9`) tokenize into
   individual grade numbers, and the value `unknown` is skipped.
2. **Field-weighted BM25 defaults** — `title=2.0`, Khmer/English category
   titles `=1.5`, Khmer/English subcategories `=1.2`, `grade=2.5`, `tags=1.0`.
3. **Higher expansion weight** — raised `expansion_weight` from `0.5` to
   `0.75`, still below `1.0` so expanded terms cannot outweigh original query
   terms.
4. **Curated dictionary additions** — added `អង់គ្លេស → english` and Olympiad
   spelling variants `អូឡាំព្យាដ` / `អូឡាំពិច → olympiad, olympic`. Candidate
   expansions that hurt retrieval in testing (for example grade-marker words
   and unrelated life-skills terms) were rejected.

The current corpus/index contains 6,905 books. It differs slightly from the
original 6,911-book baseline snapshot (14 baseline books are absent, and the
index now includes the grade field). Therefore the primary comparison is
against a **rerun of the unmodified baseline configuration on the current
corpus/index**, with the historical baseline reported separately.

## Historical baseline (archived, original 6,911-book corpus, K=10)

| Configuration | P@10 | R@10 | F1@10 | MAP@10 | NDCG@10 |
|---|---:|---:|---:|---:|---:|
| TF-IDF, expansion off | 0.6280 | 0.3085 | 0.3396 | 0.2889 | 0.7326 |
| TF-IDF, expansion on | 0.7040 | 0.3643 | 0.3962 | 0.3330 | 0.8220 |
| BM25, expansion off | 0.6780 | 0.3665 | 0.3917 | 0.3403 | 0.7883 |
| **BM25, expansion on** | **0.7220** | **0.4069** | **0.4288** | **0.3725** | **0.8407** |
| TF-IDF, weighted + expansion | 0.6940 | 0.3650 | 0.3902 | 0.3367 | 0.8158 |
| BM25, weighted + expansion | 0.7280 | 0.4127 | 0.4284 | 0.3838 | 0.8356 |
| BM25, `b=0` + expansion | 0.7120 | 0.3878 | 0.4151 | 0.3507 | 0.8155 |
| BM25, `k1=0.8` + expansion | 0.7200 | 0.4105 | 0.4307 | 0.3765 | 0.8449 |

Archived baseline K=5 for BM25 + expansion: P 0.7720, R 0.2617, F1 0.3096,
MAP 0.2476, NDCG 0.8481.

## Updated results (current 6,905-book corpus/index)

### Main comparison

| Configuration | K | P@K | R@K | F1@K | MAP@K | NDCG@K |
|---|---:|---:|---:|---:|---:|---:|
| Baseline rerun: BM25 + expansion (`field_weights={}`, `expansion_weight=0.5`) | 5 | 0.7840 | 0.2732 | 0.3224 | 0.2583 | 0.8540 |
| **Improved default: field-weighted BM25 + grade field + `expansion_weight=0.75`** | 5 | **0.8360** | **0.2991** | **0.3483** | **0.2983** | **0.9146** |
| Baseline rerun: BM25 + expansion (`field_weights={}`, `expansion_weight=0.5`) | 10 | 0.7280 | 0.4242 | 0.4381 | 0.3847 | 0.8466 |
| **Improved default: field-weighted BM25 + grade field + `expansion_weight=0.75`** | 10 | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

Gains versus the current-corpus baseline rerun:

- **K=5**: P +0.0520, R +0.0259, F1 +0.0259, MAP +0.0400 (+15.5%),
  NDCG +0.0606 (+7.1%).
- **K=10**: P +0.0360 (+4.9%), R +0.0267 (+6.3%), F1 +0.0241 (+5.5%),
  MAP +0.0516 (+13.4%), NDCG +0.0469 (+5.5%).

Versus the historical baseline (6,911 books, K=10), the improved default gains
P@10 +0.0420, R@10 +0.0440, MAP@10 +0.0638, and NDCG@10 +0.0528.

### K=10 by category (BM25 baseline rerun → improved default)

| Category | NDCG@10 baseline | NDCG@10 improved | Δ NDCG@10 | Δ MAP@10 |
|---|---:|---:|---:|---:|
| All | 0.8466 | 0.8935 | +0.0469 | +0.0516 |
| English | 0.8863 | 0.9060 | +0.0197 | +0.0042 |
| English → Khmer | 0.5423 | 0.8037 | +0.2613 | +0.2304 |
| Khmer | 0.9307 | 0.9491 | +0.0184 | +0.0104 |
| Khmer → English | 0.8585 | 0.8510 | -0.0075 | -0.0028 |
| Subject + grade | 0.9227 | 0.9652 | +0.0424 | +0.1063 |
| Variation | 0.7273 | 0.7886 | +0.0614 | +0.0498 |

The largest gain is English-to-Khmer retrieval; Khmer-to-English shows a small
decline. Grade-field and field-weighted scoring strongly improve the
subject-grade category.

## Full configuration results (current corpus/index, K=10)

| Experiment | P@10 | R@10 | F1@10 | MAP@10 | NDCG@10 |
|---|---:|---:|---:|---:|---:|
| tfidf_False | 0.6600 | 0.3365 | 0.3642 | 0.3027 | 0.7573 |
| tfidf_True | 0.7360 | 0.4071 | 0.4280 | 0.3744 | 0.8534 |
| bm25_False | 0.6900 | 0.3802 | 0.4041 | 0.3516 | 0.7958 |
| bm25_True | 0.7280 | 0.4242 | 0.4381 | 0.3847 | 0.8466 |
| tfidf_weighted | 0.7080 | 0.3823 | 0.4040 | 0.3517 | 0.8296 |
| bm25_weighted | 0.7400 | 0.4308 | 0.4415 | 0.4048 | 0.8498 |
| bm25_b0 | 0.7240 | 0.4041 | 0.4281 | 0.3731 | 0.8317 |
| bm25_k1_08 | 0.7360 | 0.4382 | 0.4462 | 0.3956 | 0.8607 |
| bm25_ew075 | 0.7460 | 0.4432 | 0.4530 | 0.4093 | 0.8741 |
| tfidf_improved | 0.6960 | 0.3937 | 0.4071 | 0.3592 | 0.8290 |
| **bm25_improved** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

K=5 values for every configuration are in `data/evaluation/summary.csv` and
`evaluation/RESULTS.md`. The expansion-weight-only change (`bm25_ew075`)
already improves NDCG@10 from 0.8466 to 0.8741; adding field weights and grade
indexing raises it further to 0.8935. The TF-IDF improved config does not
surpass BM25, so BM25 remains the default algorithm.

## Evaluation methodology and limitations

- **Frozen judgments**: the 50 queries and 2,119 judgments are unchanged from
  the original assessment (labels 2/1/0). The original pool was built from
  older configurations at depth 20; the new configurations can retrieve
  documents outside that pool.
- **Unjudged candidates**: `python -m evaluation score --frozen-qrels` keeps
  frozen qrels and treats unjudged retrieved documents as relevance 0.
  The improved default has an average judged fraction of 0.982 at K=10
  (54 of 966 depth-20 candidates are unjudged across the run), so gains may be
  conservative or could change if new candidates were judged.
- **Corpus snapshot mismatch**: 14 distinct books referenced by 18 qrel rows
  are absent from the current 6,905-book corpus. They remain in the frozen
  qrels (affecting recall/NDCG denominators where relevant), but cannot be
  retrieved. This affects both baseline and improved runs on the current
  corpus.
- **Metric definitions**: precision = hits / K; recall = hits / known relevant
  books in qrels; F1 is per-query harmonic mean; AP uses known relevant count
  as denominator; NDCG normalizes by the ideal judged ranking with gains
  0/1/3. Overall values are macro-averaged over queries; Q050 has no relevant
  documents and scores zero as a negative control.
- **Exploratory same-query comparison**: field weights and expansion weight
  were selected on these same 50 queries. No held-out test set or statistical
  significance test is available; results demonstrate improvement on this
  evaluation set, not generalization guarantees.
- **Judgment quality caveats** are unchanged from the baseline report
  (assessor workload and label-disagreement flags remain for human review).

## Reproducibility

```bash
PYTHONHASHSEED=0 python -m preprocess
PYTHONHASHSEED=0 python -m evaluation score --frozen-qrels
python -m unittest evaluation.test_metrics
```

- Corpus SHA-256: `58430466cf6fbb7367c2a31e18663c39ba618ee3fa11635cdffcaa184b05d749`
- Queries SHA-256 (unchanged): `3084a1358c40ecbd75bc843d2826f36402a7e77750155fdee8e69f59c2a347f2`
- Qrels SHA-256 (unchanged): `57f5f722878bffb29aaf8728d5fab6775b0808dc822fe72845c967ef97beba5d`
- PYTHONHASHSEED: `0`
- Python: 3.11.0
- Git commit at run time: `111aeb21e650a9790921cd0c89ab35a0afb752e8` (before uncommitted final code/docs changes)

Artifacts from the final run are copied in `evaluation/improved/`; the
pre-change baseline artifacts remain in `evaluation/baseline/`.
