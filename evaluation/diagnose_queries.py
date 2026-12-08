import csv
import json
import os
from collections import defaultdict
from pathlib import Path

from evaluation.__main__ import CONFIGS, digest, read_csv, write_csv
from evaluation.metrics import evaluate
from preprocess import load_index
from preprocess.integration import DEFAULT_INDEX_DIR
from retrieval import search
from retrieval.query import process_query
from retrieval.expansion import expand_query


def main():
    folder = Path('data/evaluation')
    corpus = Path('data/processed/books_graded.jsonl')
    queries_path = Path('evaluation/queries.csv')
    qrels_path = Path('evaluation/qrels.csv')
    manifest = json.loads((folder / 'score_manifest.json').read_text(encoding='utf-8'))
    snapshot = {
        'corpus': digest(corpus), 'queries': digest(queries_path),
        'qrels': digest(qrels_path),
        'index': {p.name: digest(p) for p in sorted(DEFAULT_INDEX_DIR.glob('*.json'))},
        'pythonhashseed': os.getenv('PYTHONHASHSEED'),
        'configs': json.loads(json.dumps(CONFIGS)),
    }
    for name, value in snapshot.items():
        if manifest.get(name) != value:
            raise ValueError(f'{name} differs from scoring snapshot; do not compare mismatched runs')
    books = {}
    with corpus.open(encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():
                book = json.loads(line)
                books[book['id']] = book
    queries = {r['query_id']: r for r in read_csv(queries_path)}
    judgments = defaultdict(dict)
    for row in read_csv(qrels_path):
        judgments[row['query_id']][row['book_id']] = int(row['relevance'])
    expected = {(r['experiment'], r['query_id']): float(r['ndcg'])
                for r in read_csv(folder / 'per_query.csv') if int(r['k']) == 10}
    index = load_index(DEFAULT_INDEX_DIR)
    rows, diagnostics = [], []
    selected = ['Q036', 'Q035', 'Q033', 'Q005', 'Q003', 'Q050']
    threshold = manifest['threshold']
    for qid in selected:
        q = queries[qid]
        tokens = process_query(q['query']).tokens
        for name, algo, expand, kwargs in CONFIGS:
            if name not in ('bm25_False', 'bm25_True', 'bm25_k1_08'):
                continue
            expanded = expand_query(tokens) if expand else []
            ranked = search(q['query'], index, algorithm=algo, expand=expand, top_k=20, **kwargs)
            docs = [doc for doc, _ in ranked]
            metrics = evaluate(docs, judgments[qid], 10, threshold)
            if abs(metrics['ndcg'] - expected[name, qid]) > 1e-9:
                raise ValueError(f'Ranking metric changed for {name} {qid}; check environment')
            diagnostics.append(dict(query_id=qid, query=q['query'], intent=q['intent'], experiment=name,
                original_tokens=json.dumps(tokens, ensure_ascii=False),
                expanded_tokens=json.dumps(expanded, ensure_ascii=False),
                returned_top20=len(ranked), known_highly_relevant=sum(v==2 for v in judgments[qid].values()),
                **metrics))
            for rank, (doc, score) in enumerate(ranked[:10], 1):
                b = books[doc]
                rows.append(dict(query_id=qid, query=q['query'], intent=q['intent'], experiment=name,
                    rank=rank, book_id=doc, title=b.get('title'), grade=b.get('grade'),
                    language=b.get('language'), category=b.get('category_title_en'),
                    tags=json.dumps(b.get('tags'), ensure_ascii=False), score=score,
                    relevance=judgments[qid].get(doc, 'UNJUDGED')))
    write_csv(folder / 'error_analysis_ranked.csv', rows)
    write_csv(folder / 'error_analysis_queries.csv', diagnostics)
    for row in diagnostics:
        print(f"{row['query_id']} {row['experiment']}: NDCG@10={row['ndcg']:.4f}, returned={row['returned_top20']}")
    print('Wrote data/evaluation/error_analysis_ranked.csv and error_analysis_queries.csv')


if __name__ == '__main__':
    main()
