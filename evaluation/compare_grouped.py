"""Compare the website's grouped BM25 with the baseline and improved BM25.

Run from the project root: python -m evaluation.compare_grouped
1. Human judgments: the 50 queries and qrels.csv. Unjudged books count as not relevant.
2. Catalogue check: subject + grade queries that are not in queries.csv. A book is
   relevant when its catalogue subject and extracted grade both match. These labels
   are automatic, not human, and the subject is also an indexed field.
"""
import json
from collections import defaultdict
from functools import partial
from pathlib import Path
from statistics import mean

from preprocess import load_index
from preprocess.normalize import normalize_text
from retrieval import search, search_grouped

from .__main__ import read_csv
from .metrics import evaluate

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = {"Mathematics": "គណិតវិទ្យា", "Physics": "រូបវិទ្យា", "Chemistry": "គីមីវិទ្យា",
            "Biology": "ជីវវិទ្យា", "History": "ប្រវត្តិវិទ្យា", "Geography": "ភូមិវិទ្យា"}


def catalogue_queries(books, used):
    for english, khmer in SUBJECTS.items():
        for grade in range(7, 13):
            relevant = {b["id"] for b in books if english in (b["subcategories_en"] or [])
                        and str(grade) in [g.strip() for g in b["grade"].split("|")]}
            if len(relevant) < 5:
                continue
            for language, text in (("English", f"Grade {grade} {english}"), ("English", f"{english} grade {grade}"),
                                   ("Khmer", f"{khmer}ថ្នាក់ទី{grade}"), ("Khmer", f"{khmer} ទី{grade}")):
                if normalize_text(text).replace(" ", "") not in used:
                    yield language, text, relevant


def main():
    index = load_index()
    queries = read_csv(ROOT / "evaluation/queries.csv")
    judgments = defaultdict(dict)
    for row in read_csv(ROOT / "evaluation/qrels.csv"):
        judgments[row["query_id"]][row["book_id"]] = int(row["relevance"])
    with (ROOT / "data/processed/books_graded.jsonl").open(encoding="utf-8") as source:
        books = [json.loads(line) for line in source if line.strip()]
    used = {normalize_text(q["query"]).replace(" ", "") for q in queries}
    extra = list(catalogue_queries(books, used))

    engines = {
        "Baseline BM25 + expansion": partial(search, field_weights={}, expansion_weight=0.5),
        "Improved BM25 (search)": search,
        "Grouped BM25 (search_grouped)": search_grouped,
    }
    for name, engine in engines.items():
        rows, categories, unjudged = [], defaultdict(list), 0
        for q in queries:
            ranked = [book_id for book_id, _ in engine(q["query"], index, top_k=10)]
            known = judgments[q["query_id"]]
            unjudged += sum(book_id not in known for book_id in ranked)
            rows.append(evaluate(ranked, known, 10))
            categories[q["category"]].append(rows[-1]["ndcg"])
        print(f"\n{name} ({index.document_count} books)")
        print("  Human judgments @10:", {m: round(mean(r[m] for r in rows), 3)
                                        for m in ("precision", "recall", "f1", "ap", "ndcg")}, "unjudged:", unjudged)
        print("  NDCG@10 by category:", {c: round(mean(v), 3) for c, v in categories.items()})
        checks = defaultdict(list)
        for language, text, relevant in extra:
            hits = sum(book_id in relevant for book_id, _ in engine(text, index, top_k=10))
            checks[language].append(hits / 10)
        print(f"  Catalogue check P@10 ({len(extra)} queries):", {k: round(mean(v), 3) for k, v in checks.items()})


if __name__ == "__main__":
    main()
