# Sala Digital — IR evaluation results

Actual run: 50 queries; cutoff K=10; binary relevance ≥ 2. NDCG uses graded gains 0, 1, 3. Same corpus and index across runs.

## Overall comparison

| Configuration | P@K | R@K | F1@K | MAP@K | NDCG@K |
|---|---:|---:|---:|---:|---:|
| TF-IDF, expansion off | 0.6280 | 0.3085 | 0.3396 | 0.2889 | 0.7326 |
| TF-IDF, expansion on | 0.7040 | 0.3643 | 0.3962 | 0.3330 | 0.8220 |
| BM25, expansion off | 0.6780 | 0.3665 | 0.3917 | 0.3403 | 0.7883 |
| BM25, expansion on | 0.7220 | 0.4069 | 0.4288 | 0.3725 | 0.8407 |
| tfidf_weighted | 0.6940 | 0.3650 | 0.3902 | 0.3367 | 0.8158 |
| bm25_weighted | 0.7280 | 0.4127 | 0.4284 | 0.3838 | 0.8356 |
| bm25_b0 | 0.7120 | 0.3878 | 0.4151 | 0.3507 | 0.8155 |
| bm25_k1_08 | 0.7200 | 0.4105 | 0.4307 | 0.3765 | 0.8449 |

## Expansion effect by query category

Positive delta means the expanded run scored higher.

| Algorithm | Category | Δ MAP@K | Δ NDCG@K |
|---|---|---:|---:|
| tfidf | ALL | +0.0441 | +0.0894 |
| tfidf | en_to_kh | +0.3979 | +0.6891 |
| tfidf | english | +0.0084 | +0.0280 |
| tfidf | kh_to_en | -0.0083 | -0.0078 |
| tfidf | khmer | -0.0024 | -0.0044 |
| tfidf | subject_grade | -0.0158 | -0.0086 |
| tfidf | variation | +0.0795 | +0.1907 |
| bm25 | ALL | +0.0322 | +0.0524 |
| bm25 | en_to_kh | +0.1831 | +0.3302 |
| bm25 | english | -0.0001 | -0.0017 |
| bm25 | kh_to_en | +0.0497 | +0.0442 |
| bm25 | khmer | -0.0022 | -0.0028 |
| bm25 | subject_grade | +0.0021 | +0.0057 |
| bm25 | variation | +0.0399 | +0.1033 |

## Exploratory field weights and BM25 parameters

| Experiment | Reference | Δ MAP@K | Δ NDCG@K |
|---|---|---:|---:|
| tfidf_weighted | tfidf_True | +0.0037 | -0.0062 |
| bm25_weighted | bm25_True | +0.0113 | -0.0051 |
| bm25_b0 | bm25_True | -0.0218 | -0.0252 |
| bm25_k1_08 | bm25_True | +0.0041 | +0.0042 |

## Provisional recommendation

Highest core NDCG@10: BM25, expansion on (0.8407). Use this as a starting point for selecting the default engine; check Precision, MAP, category trade-offs and representative errors before finalizing. No statistical significance is claimed.

## Query-level diagnostics

Five lowest and highest NDCG queries for each winning core configuration (ties ordered by query ID). Inspect retrieved titles to explain these cases; numerical scores alone do not establish the cause.

### BM25, expansion on

| Group | Query | Intent | NDCG@K |
|---|---|---|---:|
| Lowest | Q050: zzqv987xyz | Unrelated synthetic string expected to have no relevant books | 0.0000 |
| Lowest | Q036: Grade 7 Mathematics | Grade 7 mathematics including Khmer metadata | 0.1233 |
| Lowest | Q035: Grade 12 Biology | Grade 12 biology including Khmer metadata | 0.4768 |
| Lowest | Q033: ការបណ្តុះបណ្តាលគ្រូបង្រៀន | Teacher training and professional development resources in either language | 0.4801 |
| Lowest | Q005: វិទ្យាសាស្ត្រថ្នាក់ទី៩ | Grade 9 science | 0.5821 |
| Highest | Q003: គណិតវិទ្យាទី១២ | Grade 12 mathematics resources including English-title metadata | 1.0000 |
| Highest | Q006: គណិតវិទ្យា 12 | Grade 12 mathematics | 1.0000 |
| Highest | Q008: ភូមិវិទ្យា | Geography learning and teaching resources | 1.0000 |
| Highest | Q011: ភាសាខ្មែរ | Khmer language learning resources | 1.0000 |
| Highest | Q012: បរិស្ថាន | Environmental education and environmental issues | 1.0000 |

## Limitations and interpretation

Recall and AP use the known relevant books in the judged pool, not an exhaustive corpus-wide set. MAP@K is truncated AP with all known relevant books in the denominator. Queries with no known relevant books score zero; inspect Q050 separately as a negative control. Field weights and BM25 parameter comparisons on these same queries are exploratory, not held-out validation. The expansion toggle tests the existing dictionary implementation, not an isolated grade-normalization experiment. Add the team’s observed error causes and adjudication notes before submission.

## Reproducibility

- Corpus SHA-256: `51faef6e88630240a50fb5c72e307bc069ad7792c59cc3b33340a456ec1719d1`
- Query SHA-256: `3084a1358c40ecbd75bc843d2826f36402a7e77750155fdee8e69f59c2a347f2`
- Qrels SHA-256: `57f5f722878bffb29aaf8728d5fab6775b0808dc822fe72845c967ef97beba5d`
- PYTHONHASHSEED: `0`
- Record Python version, dependency versions and Git commit alongside this report.
