# Sala Digital — Final IR Evaluation Report

**Final evaluation update: 24 December 2026**

## Executive summary

This evaluation compares 11 TF-IDF and BM25 configurations using 50 queries, 2,119 frozen relevance judgments, and cutoffs K=5 and K=10. On the current 6,905-book effectiveness index, Improved BM25 is the strongest configuration on all five reported metrics at both cutoffs (NDCG@10 0.8935; MAP@10 0.4363). A separate warm-index latency benchmark on 6,911 books measures a mean of 5.477 ms and P95 of 20.542 ms for Improved BM25. The separate index snapshots and runtimes prevent a strictly matched effectiveness–efficiency comparison; the recommendation is supported by the two experiments considered separately.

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
   `0.75`, still below `1.0` to downweight individual expanded-term contributions
   relative to original terms (not a guarantee about their combined score).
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

K=5 values for every configuration follow below and are also available in
`data/evaluation/summary.csv` and `evaluation/RESULTS.md`. The expansion-weight-only change (`bm25_ew075`)
already improves NDCG@10 from 0.8466 to 0.8741; the improved field-weight configuration (including a grade weight)
raises it further to 0.8935. The rerun configurations share the updated
index and dictionary, so the effect of grade indexing or dictionary changes
cannot be isolated by this comparison. The TF-IDF improved config does not
surpass BM25, so BM25 remains the default algorithm.


### Full configuration results (K=5)

| Experiment | P@5 | R@5 | F1@5 | MAP@5 | NDCG@5 |
|---|---:|---:|---:|---:|---:|
| tfidf_False | 0.7040 | 0.2122 | 0.2583 | 0.2056 | 0.7667 |
| tfidf_True | 0.8080 | 0.2626 | 0.3163 | 0.2562 | 0.8748 |
| bm25_False | 0.7080 | 0.2372 | 0.2809 | 0.2332 | 0.7876 |
| bm25_True | 0.7840 | 0.2732 | 0.3224 | 0.2583 | 0.8540 |
| tfidf_weighted | 0.7800 | 0.2525 | 0.2992 | 0.2439 | 0.8515 |
| bm25_weighted | 0.7880 | 0.2821 | 0.3236 | 0.2746 | 0.8546 |
| bm25_b0 | 0.7640 | 0.2562 | 0.3051 | 0.2471 | 0.8366 |
| bm25_k1_08 | 0.7880 | 0.2751 | 0.3223 | 0.2616 | 0.8690 |
| bm25_ew075 | 0.8160 | 0.2833 | 0.3374 | 0.2767 | 0.8923 |
| tfidf_improved | 0.7760 | 0.2645 | 0.3068 | 0.2529 | 0.8567 |
| bm25_improved | 0.8360 | 0.2991 | 0.3483 | 0.2983 | 0.9146 |

![NDCG@10 across configurations](charts/final/ranking_ndcg10.png)

![NDCG at K=5 and K=10](charts/final/cutoff_comparison.png)

![BM25 baseline rerun and improved by query category](charts/final/bm25_by_category.png)

## Search latency and retrieval efficiency

### Benchmark methodology

The 24 December 2026 benchmark (`evaluation/benchmark_latency.py`) used a separate 6,911-document index at `data/index_latency`, the same 50 query file (matching SHA-256) and the same 11 configuration definitions (matching manifest entries). It loaded the index once, executed one warm-up pass of 550 query/configuration pairs, then 10 shuffled repetitions of those pairs (500 measurements per configuration, 5,500 in total). The order was randomized using seed 42. The timed interval is the sequential `search()` call with `top_k=10`, using `perf_counter_ns()` converted to milliseconds; bookkeeping, initial index loading, output writing, UI/network overhead and concurrent serving are excluded. Query processing performed within `search()` is included. P50 is the median and P95 is the nearest-rank percentile, using rank ceil(0.95 × n). Lower values are better. The benchmark reported zero changes in returned document-ID order relative to each pair's warm-up result; this is not a comparison between algorithms or index snapshots and does not check score equality.

### Overall latency results (K=10, 500 measurements per configuration)

| Configuration | Mean (ms) | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|
| tfidf_False | 53.427 | 43.233 | 110.954 |
| tfidf_True | 87.995 | 77.252 | 205.066 |
| bm25_False | 3.266 | 1.671 | 12.091 |
| bm25_True | 3.867 | 2.206 | 14.310 |
| tfidf_weighted | 218.400 | 196.347 | 457.983 |
| bm25_weighted | 5.361 | 3.171 | 18.897 |
| bm25_b0 | 3.887 | 2.117 | 14.402 |
| bm25_k1_08 | 3.898 | 2.084 | 15.327 |
| bm25_ew075 | 4.003 | 2.170 | 15.605 |
| tfidf_improved | 225.206 | 204.837 | 470.793 |
| bm25_improved | 5.477 | 3.195 | 20.542 |

![Mean search latency](charts/final/mean_latency.png)

![P95 search latency](charts/final/p95_latency.png)

![Mean search latency by query category](charts/final/latency_by_category.png)

- Unexpanded BM25 has the lowest mean latency (3.266 ms), approximately 16.36× lower than unexpanded TF-IDF in this implementation.
- Improved BM25 has a mean of 5.477 ms versus 225.206 ms for Improved TF-IDF (a 41.12× speedup in mean latency). Its median is 3.195 ms and its P95 is 20.542 ms.
- Compared with BM25 + expansion, Improved BM25 adds 1.610 ms to mean latency (41.6% increase). Its P95 remains below 21 ms in this test, but this is not an end-to-end service guarantee.
- Subject + grade queries are the slowest category for Improved BM25 (mean 12.598 ms; P95 29.385 ms), compared with English queries (mean 1.380 ms; P95 4.169 ms). This motivates profiling longer or higher-candidate-count queries; the benchmark does not isolate the cause.

## Effectiveness and efficiency considered together

The following table juxtaposes the effectiveness results from the 6,905-book index and latency from the separate 6,911-book index. It is a descriptive comparison, not a matched-index trade-off experiment.

| Configuration | NDCG@10 (6,905 books) | MAP@10 (6,905 books) | Mean ms (6,911 books) | P95 ms (6,911 books) |
|---|---:|---:|---:|---:|
| tfidf_False | 0.7573 | 0.3027 | 53.427 | 110.954 |
| tfidf_True | 0.8534 | 0.3744 | 87.995 | 205.066 |
| bm25_False | 0.7958 | 0.3516 | 3.266 | 12.091 |
| bm25_True | 0.8466 | 0.3847 | 3.867 | 14.310 |
| tfidf_weighted | 0.8296 | 0.3517 | 218.400 | 457.983 |
| bm25_weighted | 0.8498 | 0.4048 | 5.361 | 18.897 |
| bm25_b0 | 0.8317 | 0.3731 | 3.887 | 14.402 |
| bm25_k1_08 | 0.8607 | 0.3956 | 3.898 | 15.327 |
| bm25_ew075 | 0.8741 | 0.4093 | 4.003 | 15.605 |
| tfidf_improved | 0.8290 | 0.3592 | 225.206 | 470.793 |
| bm25_improved | 0.8935 | 0.4363 | 5.477 | 20.542 |

Improved BM25 is recommended as the default because it leads all tested effectiveness metrics at both cutoffs while remaining fast in the separate latency benchmark. The simpler BM25 configurations are faster; BM25 with expansion weight 0.75 is a useful alternative if latency is prioritized. No general claim that BM25 is always faster than TF-IDF is warranted: the measured difference depends on these implementations, index and hardware. No deployment latency target or concurrent-load requirement has been established.

## Query-level error analysis (current effectiveness run, K=10)

Relative to the BM25 + expansion rerun, Improved BM25 improves NDCG for 20 of 50 queries, reduces it for 6, and leaves 24 unchanged (absolute difference tolerance 1e-9). The following cases are extracted from the current `per_query.csv`; the older December 8 error-analysis CSV is historical and is not treated as current ranked-document evidence.

| Query | Category | Baseline NDCG@10 | Improved NDCG@10 | Interpretation |
|---|---|---:|---:|---|
| Q035 | en_to_kh | 0.4923 | 1.0000 | Largest observed improvement. |
| Q025 | kh_to_en | 0.5471 | 0.4901 | Largest decline; improved top-10 judged fraction 0.70, so incomplete judgments are a caveat. |
| Q036 | en_to_kh | 0.1233 | 0.2467 | Low improved score (0.2467); P@10=0.10 and R@10=0.125. Inspect current ranked results before assigning a cause. |
| Q050 | variation | 0.0000 | 0.0000 | No-known-relevant negative control; zero by convention. |

Future error analysis should inspect the actual current ranked metadata, tokenization and expansion terms for these queries. The available latest effectiveness per-query data contain scores but not the corresponding ranked document list; the latency ranking file belongs to a different index and cannot establish causes of effectiveness failures.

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

- **Separate latency snapshot and runtime**: effectiveness uses the 6,905-book index and reports Python 3.11.0, seed 0 and commit `111aeb21e650a9790921cd0c89ab35a0afb752e8`; latency uses 6,911 books, Python 3.12.10, seed 42 and commit `5e967c7867e274f4512f1678aaaa5254cde7700d`, with untracked benchmark files at run time. The index hashes differ, although query hash and configurations match. The latency index's relationship to the historical baseline is not established merely by its matching document count. For a directly matched trade-off, rerun latency against the exact effectiveness index, verify its hashes and archive the outputs separately.
- **Timing scope**: one machine, sequential warm searches; cold-start, concurrency, API/network and UI times were not measured. Estimated QPS in the latency CSV is 1000 / mean_ms, not measured load-test throughput.
- **Causal attribution**: the original and current index snapshots differ; the current baseline rerun shares the current grade index and dictionary with improved configurations. The report cannot independently estimate the effects of indexing and dictionary changes without a controlled ablation.

## Conclusion and future work

Improved BM25 (field weights including grade=2.5, expansion weight=0.75, k1=1.5 and b=0.75) is the recommended default for the evaluated system. It improves NDCG@10 from 0.8466 to 0.8935 and MAP@10 from 0.3847 to 0.4363 relative to the current-index baseline rerun. The independent latency benchmark reports 5.477 ms mean and 20.542 ms P95. Future work should validate on held-out queries, extend relevance judgments to unjudged retrieved books, inspect Khmer-to-English failures, run controlled indexing/dictionary ablations, and repeat the latency test using the exact effectiveness index and production-like load.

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


### Latency reproduction (PowerShell, project root)

The recorded run used Windows 11, Python 3.12.10, an Intel processor with 12 logical CPUs, `PYTHONHASHSEED=42`, seed 42, `data/index_latency` and 10 repetitions. Use the exact original index files and matching code hashes from the archived manifest to reproduce the run. The following uses a new output directory to avoid overwriting the original files:

```powershell
$env:PYTHONHASHSEED = '42'
uv run python -m evaluation.benchmark_latency --index-dir data/index_latency --repetitions 10 --seed 42 --out data/evaluation_latency_reproduction
uv run python -m evaluation.benchmark_latency --charts-only --out data/evaluation_latency_reproduction
```

Archived benchmark evidence: [`latency/latency_summary.csv`](latency/latency_summary.csv), [`latency/latency_manifest.json`](latency/latency_manifest.json), [`latency/latency_raw.csv`](latency/latency_raw.csv), [`latency/latency_per_query.csv`](latency/latency_per_query.csv), and [`latency/latency_rankings.csv`](latency/latency_rankings.csv). The six report charts are in `charts/final/`; three effectiveness charts were regenerated from the current summary, and three latency charts are the original benchmark charts. Earlier charts are preserved separately.

### Artifact verification for this report update

The supplied current summary matches the archived improved summary byte-for-byte. All summary metric means were checked against the supplied per-query CSV; all latency means, medians and P95 values were checked against the 5,500 supplied raw samples. There are exactly 10 measured samples for each of the 550 configuration/query pairs. The uploaded benchmark script SHA-256 matches its recorded code hash. This is an artifact consistency check, not an independent rerun of the search engine or a rejudgment of relevance. The archived historical scores and reported corpus/judgment counts are taken from the supplied evaluation report and manifests.
