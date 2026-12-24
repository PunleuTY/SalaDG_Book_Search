# Sala Digital — IR evaluation results

Actual run: 50 queries; cutoff K=10; binary relevance ≥ 2. NDCG uses graded gains 0, 1, 3. Same corpus and index across runs.

## Evaluation methodology

The test collection contains 6,911 Sala Digital book metadata records and 50 queries: 10 Khmer, 10 English, 10 Khmer-to-English, 5 English-to-Khmer, 10 subject-grade, and 5 variation/edge-case queries. Human assessors judged a depth-20 candidate pool from the tested retrieval configurations, with one additional candidate for Q050. The 2,119 query-document judgments comprise 1,278 highly relevant (2), 302 partially relevant (1), and 539 not relevant (0) labels. Sam Sotheara judged 1,854 pairs (44 queries); Song Kimleangchhay judged 265 pairs (6 queries). The original task allocation involved five members, but only these two people performed the assessments. No independent overlapping assessments were conducted.

The eight configurations were evaluated at K=5, 10, and 20, yielding 1,200 per-query metric records. The binary relevance threshold is 2; graded NDCG uses gains 0, 1, and 3. Precision divides hits by K, recall divides by the number of known highly relevant books, F1 is the harmonic mean of per-query precision and recall, and truncated AP divides the sum of precision at relevant ranks by the total known relevant books. MAP and other overall metrics are macro-averaged over queries. NDCG discounts gains by log2(rank+1) and normalizes against the ideal judged ranking. NDCG@10 is used as the primary comparison criterion for graded top-ten ranking quality; this choice is for interpretation of the completed run, not a preregistered criterion.

## Overall comparison

| Configuration         |    P@K |    R@K |   F1@K |  MAP@K | NDCG@K |
| --------------------- | -----: | -----: | -----: | -----: | -----: |
| TF-IDF, expansion off | 0.6280 | 0.3085 | 0.3396 | 0.2889 | 0.7326 |
| TF-IDF, expansion on  | 0.7040 | 0.3643 | 0.3962 | 0.3330 | 0.8220 |
| BM25, expansion off   | 0.6780 | 0.3665 | 0.3917 | 0.3403 | 0.7883 |
| BM25, expansion on    | 0.7220 | 0.4069 | 0.4288 | 0.3725 | 0.8407 |
| tfidf_weighted        | 0.6940 | 0.3650 | 0.3902 | 0.3367 | 0.8158 |
| bm25_weighted         | 0.7280 | 0.4127 | 0.4284 | 0.3838 | 0.8356 |
| bm25_b0               | 0.7120 | 0.3878 | 0.4151 | 0.3507 | 0.8155 |
| bm25_k1_08            | 0.7200 | 0.4105 | 0.4307 | 0.3765 | 0.8449 |

![NDCG comparison](charts/ranking_ndcg10.png)

## Expansion effect by query category

Positive delta means the expanded run scored higher.

| Algorithm | Category      | Δ MAP@K | Δ NDCG@K |
| --------- | ------------- | ------: | -------: |
| tfidf     | ALL           | +0.0441 |  +0.0894 |
| tfidf     | en_to_kh      | +0.3979 |  +0.6891 |
| tfidf     | english       | +0.0084 |  +0.0280 |
| tfidf     | kh_to_en      | -0.0083 |  -0.0078 |
| tfidf     | khmer         | -0.0024 |  -0.0044 |
| tfidf     | subject_grade | -0.0158 |  -0.0086 |
| tfidf     | variation     | +0.0795 |  +0.1907 |
| bm25      | ALL           | +0.0322 |  +0.0524 |
| bm25      | en_to_kh      | +0.1831 |  +0.3302 |
| bm25      | english       | -0.0001 |  -0.0017 |
| bm25      | kh_to_en      | +0.0497 |  +0.0442 |
| bm25      | khmer         | -0.0022 |  -0.0028 |
| bm25      | subject_grade | +0.0021 |  +0.0057 |
| bm25      | variation     | +0.0399 |  +0.1033 |

![Expansion effect](charts/expansion_by_category.png)

Expansion improved overall NDCG@10 for TF-IDF by 0.0894 (+12.21% relative) and BM25 by 0.0524 (+6.65% relative). English-to-Khmer queries showed the largest gains, but still remain the weakest category for standard expanded BM25. Khmer-only performance declined slightly for both rankers. These are measured category-level differences; translation noise is a hypothesis rather than an established cause of every decline.

## Exploratory field weights and BM25 parameters

| Experiment     | Reference  | Δ MAP@K | Δ NDCG@K |
| -------------- | ---------- | ------: | -------: |
| tfidf_weighted | tfidf_True | +0.0037 |  -0.0062 |
| bm25_weighted  | bm25_True  | +0.0113 |  -0.0051 |
| bm25_b0        | bm25_True  | -0.0218 |  -0.0252 |
| bm25_k1_08     | bm25_True  | +0.0041 |  +0.0042 |

Disabling length normalization reduces NDCG@10 by 0.0252. Weighted BM25 improves MAP@10 by 0.0113 but reduces NDCG@10 by 0.0051. Reducing k1 to 0.8 yields the highest observed NDCG@10 (0.8449), only 0.0042 above standard expanded BM25. These same-query experiments do not establish significance or generalization.

## Provisional recommendation

Highest core NDCG@10: BM25, expansion on (0.8407). Use this as a starting point for selecting the default engine; check Precision, MAP, category trade-offs and representative errors before finalizing. No statistical significance is claimed.

## Query-level diagnostics

Five lowest and highest NDCG queries for each winning core configuration (ties ordered by query ID). Inspect retrieved titles to explain these cases; numerical scores alone do not establish the cause.

### BM25, expansion on

| Group   | Query                           | Intent                                                                     | NDCG@K |
| ------- | ------------------------------- | -------------------------------------------------------------------------- | -----: |
| Lowest  | Q050: zzqv987xyz                | Unrelated synthetic string expected to have no relevant books              | 0.0000 |
| Lowest  | Q036: Grade 7 Mathematics       | Grade 7 mathematics including Khmer metadata                               | 0.1233 |
| Lowest  | Q035: Grade 12 Biology          | Grade 12 biology including Khmer metadata                                  | 0.4768 |
| Lowest  | Q033: ការបណ្តុះបណ្តាលគ្រូបង្រៀន | Teacher training and professional development resources in either language | 0.4801 |
| Lowest  | Q005: វិទ្យាសាស្ត្រថ្នាក់ទី៩    | Grade 9 science                                                            | 0.5821 |
| Highest | Q003: គណិតវិទ្យាទី១២            | Grade 12 mathematics resources including English-title metadata            | 1.0000 |
| Highest | Q006: គណិតវិទ្យា 12             | Grade 12 mathematics                                                       | 1.0000 |
| Highest | Q008: ភូមិវិទ្យា                | Geography learning and teaching resources                                  | 1.0000 |
| Highest | Q011: ភាសាខ្មែរ                 | Khmer language learning resources                                          | 1.0000 |
| Highest | Q012: បរិស្ថាន                  | Environmental education and environmental issues                           | 1.0000 |

## Performance across cutoffs (overall macro averages)

| Configuration      |   K | Precision | Recall |     F1 |    MAP |   NDCG |
| ------------------ | --: | --------: | -----: | -----: | -----: | -----: |
| TF-IDF             |   5 |    0.7000 | 0.2026 | 0.2489 | 0.1999 | 0.7604 |
| TF-IDF             |  10 |    0.6280 | 0.3085 | 0.3396 | 0.2889 | 0.7326 |
| TF-IDF             |  20 |    0.5740 | 0.4906 | 0.4533 | 0.4223 | 0.7195 |
| TF-IDF + expansion |   5 |    0.7800 | 0.2294 | 0.2868 | 0.2272 | 0.8503 |
| TF-IDF + expansion |  10 |    0.7040 | 0.3643 | 0.3962 | 0.3330 | 0.8220 |
| TF-IDF + expansion |  20 |    0.6100 | 0.5467 | 0.4925 | 0.4761 | 0.7917 |
| BM25               |   5 |    0.7080 | 0.2349 | 0.2790 | 0.2280 | 0.7888 |
| BM25               |  10 |    0.6780 | 0.3665 | 0.3917 | 0.3403 | 0.7883 |
| BM25               |  20 |    0.6450 | 0.5995 | 0.5377 | 0.5233 | 0.8023 |
| BM25 + expansion   |   5 |    0.7720 | 0.2617 | 0.3096 | 0.2476 | 0.8481 |
| BM25 + expansion   |  10 |    0.7220 | 0.4069 | 0.4288 | 0.3725 | 0.8407 |
| BM25 + expansion   |  20 |    0.6660 | 0.6325 | 0.5615 | 0.5598 | 0.8380 |
| Weighted TF-IDF    |   5 |    0.7600 | 0.2411 | 0.2858 | 0.2346 | 0.8379 |
| Weighted TF-IDF    |  10 |    0.6940 | 0.3650 | 0.3902 | 0.3367 | 0.8158 |
| Weighted TF-IDF    |  20 |    0.6180 | 0.5547 | 0.4996 | 0.4836 | 0.7968 |
| Weighted BM25      |   5 |    0.7840 | 0.2788 | 0.3198 | 0.2635 | 0.8456 |
| Weighted BM25      |  10 |    0.7280 | 0.4127 | 0.4284 | 0.3838 | 0.8356 |
| Weighted BM25      |  20 |    0.6780 | 0.6581 | 0.5727 | 0.5826 | 0.8436 |
| BM25 (b=0)         |   5 |    0.7400 | 0.2337 | 0.2829 | 0.2267 | 0.8157 |
| BM25 (b=0)         |  10 |    0.7120 | 0.3878 | 0.4151 | 0.3507 | 0.8155 |
| BM25 (b=0)         |  20 |    0.6730 | 0.6232 | 0.5627 | 0.5395 | 0.8281 |
| BM25 (k1=0.8)      |   5 |    0.7840 | 0.2660 | 0.3154 | 0.2514 | 0.8614 |
| BM25 (k1=0.8)      |  10 |    0.7200 | 0.4105 | 0.4307 | 0.3765 | 0.8449 |
| BM25 (k1=0.8)      |  20 |    0.6710 | 0.6395 | 0.5669 | 0.5707 | 0.8447 |

![Cutoff comparison](charts/cutoff_comparison.png)

For standard BM25 with expansion, precision declines from 0.7720 to 0.6660 as K rises from 5 to 20, while pooled recall increases from 0.2617 to 0.6325. F1 increases from 0.3096 to 0.5615. This is an observed precision–recall trade-off.

## Detailed error analysis

The diagnostic run covers six selected queries, three BM25 configurations, 18 query-level records and 150 ranked records (top ten for each nonempty run). All 18 metric records reproduce the corresponding original per-query metrics exactly. All 150 returned labels agree with the combined human assessment files.

| Query                     | BM25 off | BM25 on | BM25 on, k1=0.8 | Top-ten labels (2 / 1 / 0), BM25 on |
| ------------------------- | -------: | ------: | --------------: | ----------------------------------: |
| Q036 Grade 7 Mathematics  |   0.0954 |  0.1233 |          0.2467 |                           1 / 0 / 9 |
| Q035 Grade 12 Biology     |   0.0663 |  0.4768 |          0.6033 |                           6 / 0 / 4 |
| Q033 Teacher training     |   0.4801 |  0.4801 |          0.4801 |                           1 / 9 / 0 |
| Q005 Grade 9 Science      |   0.5821 |  0.5821 |          0.5821 |                          0 / 10 / 0 |
| Q003 Grade 12 Mathematics |   1.0000 |  1.0000 |          1.0000 |                          10 / 0 / 0 |
| Q050 Negative control     |   0.0000 |  0.0000 |          0.0000 |                          No results |

- **Q036 — subject and grade mismatches:** Original tokens are `grade`, `7`, `mathematics`; expansion adds `math` and `គណិតវិទ្យា`. Standard expanded BM25 ranks ENGLISH grade7 and English Grade 7 first and second (both label 0), while Discovering Geometry Workbook1 For Grade 7-9 is third (label 2). A Grade 12 mathematics resource appears sixth (label 0). Lowering k1 moves the geometry book to first, but still retrieves only one highly relevant book. The uploaded BM25 scorer adds independent term contributions; search merges original and expanded scores without requiring both grade and subject. This supports the observed mismatch mechanism, although exact per-term contributions were not exported. Consider subject-aware ranking and explicit grade recognition with support for multi-grade and unknown-grade books.
- **Q035 — successful but incomplete expansion:** Adding `ជីវវិទ្យា` increases highly relevant top-ten results from one to six and NDCG from 0.0663 to 0.4768. The tuned run moves a Grade 12 biology book to rank one, but irrelevant English textbooks remain. Expansion mitigates language mismatch without enforcing subject constraints.
- **Q033 — dictionary coverage gap:** Processed tokens `ការបណ្តុះបណ្តាល` and `គ្រូបង្រៀន` produce no expanded terms. All three configurations have one highly relevant result (the teacher-training reform publication) followed by nine partially relevant teacher resources. Phrase-level mappings for teacher education and professional development are proposed, but have not been tested.
- **Q005 — related rather than exact subject:** All ten retrieved books are graded 1, including Grade 9 physics, chemistry, biology and mathematics. Neither of the two judged highly relevant titles, `វិទ្យាសាស្ត្រ ថ្នាក់ទី៩` and `សៀវភៅវិទ្យាសាស្ត្រ ថ្នាក់ទី៩`, appears in the top ten. Hence binary precision and recall are zero while graded NDCG is 0.5821. Consider prioritizing exact science subject/title matches and defining how constituent science subjects should be judged.
- **Q003 — successful cross-language retrieval:** All top-ten results are graded 2 in each configuration. Expanded BM25 ranks Math Student Book K12 first. P@10=1.0, R@10=0.25, NDCG@10=1.0; perfect top-ten ranking does not imply exhaustive recall.
- **Q050 — negative control:** All three diagnosed BM25 configurations return zero books; the metric convention assigns zero to queries without known relevant documents. This is expected behavior, not a retrieval error. The other five configurations were not inspected for actual returned counts in these diagnostic files.

## Judgment quality and limitations

The original labels were preserved. A check of ten equivalent or near-equivalent query pairs found 18 label disagreements on shared documents: Q001/Q002 (8 of 44), Q017/Q027 (7 of 29), Q034/Q049 (2 of 25), and Q004/Q048 (1 of 48); the other six comparisons had no disagreements. These are flags for human review, not proof of errors and not a formal inter-assessor agreement study. No adjudication is claimed. If assessors revise labels, regenerate qrels, rerun scoring and diagnostics, then update this report. The two-reviewer reconstruction of qrels matches the scoring manifest SHA-256 exactly. The earlier uploaded five-attribution qrels has the same relevance labels but different reviewer attribution and should not replace the locally generated two-assessor qrels.

The unequal workload may introduce assessor bias. The corpus consists of metadata rather than full-text PDFs. Reported judgment coverage is complete for the tested rankings, not for the entire corpus. The representative diagnostic queries are selected examples, not a random sample. The same 50 queries were used to explore tuning and assess performance; no held-out test set or statistical significance analysis is available. Q050 is retained in the primary averages for reproducibility; excluding it as a secondary descriptive sensitivity check changes standard expanded BM25 NDCG@10 from 0.8407 to 0.8579 (49 queries), without changing the ordering at K=10 because all configurations score zero on Q050.

## Limitations and interpretation

Recall and AP use the known relevant books in the judged pool, not an exhaustive corpus-wide set. MAP@K is truncated AP with all known relevant books in the denominator. Queries with no known relevant books score zero; inspect Q050 separately as a negative control. Field weights and BM25 parameter comparisons on these same queries are exploratory, not held-out validation. The expansion toggle tests the existing dictionary implementation, not an isolated grade-normalization experiment. The diagnostic findings above address observed error cases; flagged judgment differences still require assessor review or explicit acknowledgment as unresolved.

## Reproducibility

- Corpus SHA-256: `51faef6e88630240a50fb5c72e307bc069ad7792c59cc3b33340a456ec1719d1`
- Query SHA-256: `3084a1358c40ecbd75bc843d2826f36402a7e77750155fdee8e69f59c2a347f2`
- Qrels SHA-256: `57f5f722878bffb29aaf8728d5fab6775b0808dc822fe72845c967ef97beba5d`
- PYTHONHASHSEED: `0`
- Record Python version, dependency versions and Git commit alongside this report.

## Final recommendation and handover

Use standard BM25 with bilingual expansion as the provisional default (NDCG@10 0.8407; k1=1.5 and b=0.75 in the uploaded ranking code). The tuned k1=0.8 run has the highest observed NDCG@10, but the advantage is small and exploratory. Weighted BM25 is an alternative if binary precision or MAP is prioritized. Future work should test subject/grade constraints and phrase-aware bilingual expansion on independently judged held-out queries. Do not claim that the default has already been changed in the deployed application.

Before submission: record the actual Python version, dependency versions and Git commit from the experiment environment; ask Sam and Song to review the flagged judgments; confirm the deployed configuration with the ranking/application owners.

Sources: original RESULTS.md, summary.csv, per_query.csv, score_manifest.json, error_analysis_queries.csv, error_analysis_ranked.csv, combined Sam_review.csv and Song_review.csv, review_required_corrected.csv, and the uploaded retrieval source code.
