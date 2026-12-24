# Sala Digital — IR evaluation results

Final run: 50 queries; cutoffs K=5 and K=10; binary relevance ≥ 2. NDCG uses
graded gains 0, 1, 3. Historical baseline artifacts are preserved in
`evaluation/BASELINE_EVALUATION_REPORT.md` and `evaluation/baseline/`.
Corpus/index: current 6,905-book corpus with grade-field indexing; frozen
original qrels (2,119 judgments).

## Overall comparison (K=10)

| Configuration | P@10 | R@10 | F1@10 | MAP@10 | NDCG@10 |
|---|---:|---:|---:|---:|---:|
| tfidf_False | 0.6600 | 0.3365 | 0.3642 | 0.3027 | 0.7573 |
| tfidf_True | 0.7360 | 0.4071 | 0.4280 | 0.3744 | 0.8534 |
| bm25_False | 0.6900 | 0.3802 | 0.4041 | 0.3516 | 0.7958 |
| bm25_True (baseline rerun) | 0.7280 | 0.4242 | 0.4381 | 0.3847 | 0.8466 |
| tfidf_weighted | 0.7080 | 0.3823 | 0.4040 | 0.3517 | 0.8296 |
| bm25_weighted | 0.7400 | 0.4308 | 0.4415 | 0.4048 | 0.8498 |
| bm25_b0 | 0.7240 | 0.4041 | 0.4281 | 0.3731 | 0.8317 |
| bm25_k1_08 | 0.7360 | 0.4382 | 0.4462 | 0.3956 | 0.8607 |
| bm25_ew075 | 0.7460 | 0.4432 | 0.4530 | 0.4093 | 0.8741 |
| tfidf_improved | 0.6960 | 0.3937 | 0.4071 | 0.3592 | 0.8290 |
| **bm25_improved (final default)** | **0.7640** | **0.4509** | **0.4622** | **0.4363** | **0.8935** |

## Overall comparison (K=5)

| Configuration | P@5 | R@5 | F1@5 | MAP@5 | NDCG@5 |
|---|---:|---:|---:|---:|---:|
| tfidf_False | 0.7040 | 0.2122 | 0.2583 | 0.2056 | 0.7667 |
| tfidf_True | 0.8080 | 0.2626 | 0.3163 | 0.2562 | 0.8748 |
| bm25_False | 0.7080 | 0.2372 | 0.2809 | 0.2332 | 0.7876 |
| bm25_True (baseline rerun) | 0.7840 | 0.2732 | 0.3224 | 0.2583 | 0.8540 |
| tfidf_weighted | 0.7800 | 0.2525 | 0.2992 | 0.2439 | 0.8515 |
| bm25_weighted | 0.7880 | 0.2821 | 0.3236 | 0.2746 | 0.8546 |
| bm25_b0 | 0.7640 | 0.2562 | 0.3051 | 0.2471 | 0.8366 |
| bm25_k1_08 | 0.7880 | 0.2751 | 0.3223 | 0.2616 | 0.8690 |
| bm25_ew075 | 0.8160 | 0.2833 | 0.3374 | 0.2767 | 0.8923 |
| tfidf_improved | 0.7760 | 0.2645 | 0.3068 | 0.2529 | 0.8567 |
| **bm25_improved (final default)** | **0.8360** | **0.2991** | **0.3483** | **0.2983** | **0.9146** |

## Before vs. after (K=10)

| Source | P@10 | R@10 | MAP@10 | NDCG@10 |
|---|---:|---:|---:|---:|
| Historical baseline, BM25 + expansion (old 6,911 corpus) | 0.7220 | 0.4069 | 0.3725 | 0.8407 |
| Current-corpus baseline rerun (`bm25_True`) | 0.7280 | 0.4242 | 0.3847 | 0.8466 |
| **Improved default (`bm25_improved`)** | **0.7640** | **0.4509** | **0.4363** | **0.8935** |

Versus the current-corpus baseline rerun: P@10 +0.0360, R@10 +0.0267,
F1@10 +0.0241, MAP@10 +0.0516 (+13.4%), NDCG@10 +0.0469 (+5.5%). At K=5:
P@5 +0.0520, R@5 +0.0259, MAP@5 +0.0400, NDCG@5 +0.0606.

## Category changes (K=10)

| Category | NDCG@10 baseline | NDCG@10 improved | Δ NDCG | Δ MAP |
|---|---:|---:|---:|---:|
| ALL | 0.8466 | 0.8935 | +0.0469 | +0.0516 |
| english | 0.8863 | 0.9060 | +0.0197 | +0.0042 |
| en_to_kh | 0.5423 | 0.8037 | +0.2613 | +0.2304 |
| khmer | 0.9307 | 0.9491 | +0.0184 | +0.0104 |
| kh_to_en | 0.8585 | 0.8510 | -0.0075 | -0.0028 |
| subject_grade | 0.9227 | 0.9652 | +0.0424 | +0.1063 |
| variation | 0.7273 | 0.7886 | +0.0614 | +0.0498 |

## Interpretation and limitations

The selected default is field-weighted BM25 with indexed grade metadata,
`expansion_weight=0.75`, `k1=1.5`, and `b=0.75`. It improves P@K, R@K, F1,
MAP, and NDCG at both K=5 and K=10 on the current corpus; the largest gain is
English-to-Khmer retrieval. Khmer-to-English is essentially unchanged with a
small NDCG decline. No held-out validation or significance test was performed.

Qrels are frozen from the original baseline pool; new configurations can
retrieve unjudged documents, which are scored as non-relevant (average judged
fraction 0.982 at K=10 for the improved run). The current 6,905-book corpus is
missing 14 books referenced by 18 qrel rows from the old 6,911-book snapshot;
those judgments remain in recall/NDCG denominators but cannot be retrieved.
See `FINAL_EVALUATION_REPORT.md` for methodology and reproducibility details.
