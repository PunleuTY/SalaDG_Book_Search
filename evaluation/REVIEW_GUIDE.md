# Evaluation handoff — start here

This is an overlay for the uploaded SalaDG_Book_Search project. Copy the `evaluation/` and `data/` folders into the existing project root (merge folders, do not delete existing files). The original retrieval engine, 50 queries, index, candidate pool and metric implementation are unchanged.

## 1. Freeze the dataset

The uploaded corpus has 6,911 books. The existing candidate pool has 2,232 query–book pairs, for 49 queries. Its manifest SHA-256 hashes match the supplied queries, corpus and all three index files. Do not rebuild or fetch new data during evaluation. Q050 is a synthetic negative control and returned no pooled candidates; we added one real, independently selected book to the review set for Q050, without assigning a label. Thus there are 2,233 required judgments. The original pool is preserved.

Query categories: khmer 10, english 10, kh_to_en 10, en_to_kh 5, subject_grade 10, variation 5. Cross-language categories allow either document language to satisfy the intent; language is not a required constraint unless the intent specifically says so. The corpus has 6,412 KH, 491 EN, 7 CN and 1 missing-language record. These are metadata language codes, not verified PDF language.

## 2. Review books (all five members)

Open `data/evaluation/review_team.html` in Chrome or Edge. It works offline and contains the actual catalog and query pool. Send the same file to teammates. Each selects their name, reviews their ten assigned queries, chooses a label for each book, optionally adds a reason, and exports their CSV. Export after every session; local browser drafts may be lost or inaccessible when moving the file. Alternatively use the five CSV templates in `data/evaluation/reviewer_csv/`, keeping IDs intact and saving UTF-8 CSV.

| Reviewer | Queries | Required pairs |
|---|---:|---:|
| Sam Sotheara | 10 | 491 |
| Song Kimleangchhay | 10 | 489 |
| Srey Sitharath | 10 | 449 |
| Ty Punleu | 10 | 405 |
| Phon Seaklang | 10 | 399 |

### Relevance rubric

- 2: clear subject/topic match and requested grade (if any), including multi-grade resources that explicitly cover the requested grade. Textbooks, teacher guides and exercises count when the intent permits.
- 1: related material that provides some value but misses a constraint, e.g. relevant subject with uncertain grade, or general teaching resources for a specific teacher education topic.
- 0: irrelevant topic, clearly wrong required grade/subject with no useful connection, or spurious numeric/term match. Do not assign 0 just because metadata is incomplete; use evidence and discuss ambiguous cases.
- Grade extracted by the pipeline is only a hint. Check title and tags; explicit grade in the title may be more reliable than the derived grade. 4,757 records have `unknown` grade.
- For broad topic queries, do not require a particular grade. For cross-language queries, do not penalize a relevant book merely because it is in the query's language.
- For Q050, inspect the catalog for possible literal matches, then judge the independent candidate. Record whether you found any known relevant book. It is not a regular educational query.
- Use the independent catalog search on each query to find missed relevant books; add them to the review list. Search both Khmer and English terms, and grade variants. It is a literal metadata check, not another ranking algorithm. Record search terms and limitations in the report. The pool is not an exhaustive corpus-wide ground truth.
- Calibrate together first on a few pairs. Independently double-review a small sample (e.g. 5 pairs per member) from the CSVs, record original disagreements separately, discuss and reconcile before consolidation. No model score, automated label or algorithm identity should be used as human relevance evidence. Keep the adjudication notes.

## 3. Consolidate completed judgments

Create `data/evaluation/completed/` and put the five exported CSVs there, plus optional adjudicated extra CSVs. From the project root (PowerShell):

```powershell
uv run python -m evaluation.review_tools "data/evaluation/completed/*.csv"
```

The script validates IDs, 0/1/2 labels, reviewer names (nonempty), duplicates/conflicts and completeness. It refuses to write qrels if required labels are missing. It accepts extra independent catalog judgments. Review the printed coverage and label counts. The output is `evaluation/qrels.csv`. Back up existing nonempty qrels before replacing them (`--force` is explicit).

## 4. Score the existing eight configurations

Use the same frozen dataset, same query file and hash seed as the supplied pool. Run from the original project root with the project's working Python environment (install dependencies via `uv sync` if necessary).

```powershell
$env:PYTHONHASHSEED = '0'
uv run python -m unittest evaluation.test_metrics
uv run python -m evaluation score
uv run python -m evaluation.report_results
```

The score command reruns the team's real engine and checks the original manifest and pool coverage. If it reports a changed snapshot or unjudged candidates, do not bypass validation. Check Python/dependency versions and project source; regenerate a new pool in a separate directory and judge new pairs if necessary. Do not overwrite already completed judgments. The ZIP does not contain saved ranked runs, only the union of candidates, so scores cannot be reconstructed from the candidate pool alone.

Results: `data/evaluation/per_query.csv`, `summary.csv`, `score_manifest.json`; the report command writes `evaluation/RESULTS.md`. It uses real metric outputs only and contains overall scores, per-category expansion deltas, field/parameter comparisons, and highest/lowest query diagnostics. Add team error analysis and final conclusions. Use K=10 as a practical primary cutoff (a proposed choice); existing score output includes K=5, 10, 20. Run report_results with `--k 5` or `--k 20` and different `--out` paths as needed.

Core configurations: TF-IDF with cosine similarity and BM25, both with expansion off/on. Additional configurations: weighted TF-IDF, weighted BM25, BM25 b=0, BM25 k1=0.8. The existing BM25 defaults are k1=1.5, b=0.75; expansion weight is 0.5. The tests on the same queries are exploratory, not held-out tuning. The dictionary is limited to eight Khmer keys; expansion on/off does not isolate grade normalization.

Strict binary relevance threshold is 2; graded NDCG uses gains 0, 1, 3. Recall and MAP@K are relative to known judged relevant documents, not exhaustive. AP@K divides by all known relevant documents. No-known-relevant queries score zero; discuss Q050 separately. For sensitivity analysis with threshold 1, first preserve strict outputs:

```powershell
New-Item -ItemType Directory -Force data/evaluation/strict
Copy-Item data/evaluation/summary.csv,data/evaluation/per_query.csv,data/evaluation/score_manifest.json data/evaluation/strict/
uv run python -m evaluation score --threshold 1
uv run python -m evaluation.report_results --out evaluation/RESULTS_threshold1.md
```

## 5. Final analysis checklist

- Compare overall MAP@10, NDCG@10, precision, recall and F1; include the 5 and 20 cutoffs in an appendix.
- Compare Khmer, English, both cross-language categories, combined subject/grade and variations separately. Explain where expansion helps or hurts. Use the actual titles and query token output to support error explanations; do not infer a cause from a score alone.
- Investigate low scores for incorrect subject, wrong grade, missing dictionary entries, tokenization, or metadata limitations; document evidence for each.
- Recommend a default ranker based on measured results, not the assumption that BM25 wins. Disclose the chosen primary metric and same-set exploratory parameter tests.
- Keep queries.csv, qrels.csv, report, original manifest and actual result CSVs; `data/` may be Git-ignored, so copy final summaries to a tracked report folder or explicitly agree with the team on what to commit. Record the engine Git commit, dependency versions and exact corpus/index snapshot. Do not commit private `.venv` or the large raw corpus unnecessarily.

## Status of this handoff

The five original unit tests passed, candidate count and hashes were verified, and the extra negative-control candidate is from the real corpus. The human labels are intentionally blank. The complete retrieval run and real scores remain unverified here because the required KhmerNLTK dependency is unavailable in this runtime (the ZIP contains a Windows virtual environment). Do not present the handoff as a completed human evaluation. The final recommendation and findings depend on your team's judgments and actual score outputs.
