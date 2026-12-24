# IR evaluation — Sam Sotheara

Starter implementation for repository commit d3bbd78. No actual corpus or judgments were included in the source archive. The six query examples are provisional, not a completed 50-query dataset.

From repository root (PowerShell):

```powershell
uv sync
uv run python -m unittest evaluation.test_metrics
# Obtain a shared frozen dataset/index from teammates first; if unavailable:
uv run python -m pipeline
uv run python -m preprocess
uv run python -m evaluation inspect
```

Review `data/evaluation/catalog.csv` and expand `evaluation/queries.csv` to approximately 50 realistic queries with documented intent. Suggested category counts: khmer 10, english 10, kh_to_en 10, en_to_kh 5, subject_grade 10, variation 5. Cross-language intent permits relevant books in either language; separately analyze returned metadata language if needed. Include no-result queries and independent metadata candidates. Freeze corpus and index, agree on grading rules, and use the same snapshot for everyone.

```powershell
$env:PYTHONHASHSEED = '0'
uv run python -m evaluation pool
```

Distribute `data/evaluation/judgments_template.csv` by reviewer. Candidate list merges top 20 of all eight configurations and hides scores/ranks. Fill relevance (0 unrelated, 1 partial, 2 highly relevant), reason and reviewer; overlap some judgments independently and adjudicate disagreements. Add independently discovered relevant candidates from catalog, especially for zero-result queries. Consolidate to `evaluation/qrels.csv` with one row per query/book, including explicit zeros. Never use machine scores as labels. No-result queries with no pooled documents need at least one manually judged corpus candidate. Record true no-known-relevant queries separately and interpret their zero scores accordingly.

```powershell
uv run python -m evaluation score
uv run python -m evaluation score --threshold 1 --out data/evaluation
```

The second command overwrites score outputs: copy strict results elsewhere first. Default binary threshold 2; NDCG uses exponential gain. AP@K denominator is all known relevant books, and MAP@K averages AP@K; this is truncated AP, not full MAP. Precision divides by K even when fewer results are returned. No-known-relevant queries score zero. Recall is pooled recall, not exhaustive corpus recall. Score rejects missing pooled judgments. Extra independently judged documents are allowed. Manifest checks corpus, query and index hashes, configuration and hash seed; use a fixed seed because retrieval does not explicitly break score ties. Do not change preprocessing or index between pooling and scoring. Source changes should also be frozen and Git commit recorded in final report.

Outputs: per_query.csv, summary.csv (overall/category macro averages), score_manifest.json. All generated outputs under data/ are ignored by Git. Commit curated queries, judgments and final aggregate report separately when ready. The eight configs include 2x2 ranking/expansion, weighted variants, BM25 b=0 and k1=0.8. Weighted values are hypotheses, not tuned results. Use held-out queries for parameter tuning or disclose exploratory evaluation. The expansion toggle tests the existing implementation only, not isolated normalization effects. Review cross-language results and retrieval errors, then document conclusions without assuming BM25 wins.

## Post-audit final run

The final engine adds indexed `grade` (weight 2.5), selected field weights, `expansion_weight=0.75`, and curated dictionary entries; BM25 remains the default. Score the frozen qrels with `python -m evaluation score --frozen-qrels` (new configs can retrieve unjudged candidates, which are counted as non-relevant and reported in `judged_fraction`). K=5 and K=10 are reported. The original 6,911-corpus baseline report is archived in `BASELINE_EVALUATION_REPORT.md`; updated results are in `FINAL_EVALUATION_REPORT.md`, `RESULTS.md`, and `improved/`.
