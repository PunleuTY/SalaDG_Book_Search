"""Inspect corpus, pool candidates, and evaluate fixed configurations."""
import argparse
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from .metrics import evaluate

CUTOFFS = (5, 10)


def baseline(**extra):
    return {'field_weights': {}, 'expansion_weight': 0.5, **extra}


CONFIGS = [(f'{a}_{e}', a, e, baseline()) for a in ('tfidf', 'bm25') for e in (False, True)]
WEIGHTS = {'title': 3, 'category_title_kh': 2, 'category_title_en': 2,
           'subcategories_kh': 1.5, 'subcategories_en': 1.5, 'tags': 1}
FINAL_WEIGHTS = {'title': 2.0, 'category_title_kh': 1.5, 'category_title_en': 1.5,
                 'subcategories_kh': 1.2, 'subcategories_en': 1.2, 'tags': 1.0, 'grade': 2.5}
CONFIGS += [
    ('tfidf_weighted', 'tfidf', True, baseline(field_weights=WEIGHTS)),
    ('bm25_weighted', 'bm25', True, baseline(field_weights=WEIGHTS)),
    ('bm25_b0', 'bm25', True, baseline(b=0)),
    ('bm25_k1_08', 'bm25', True, baseline(k1=0.8)),
    ('bm25_ew075', 'bm25', True, {'field_weights': {}, 'expansion_weight': 0.75}),
    ('tfidf_improved', 'tfidf', True, {'field_weights': FINAL_WEIGHTS, 'expansion_weight': 0.75}),
    ('bm25_improved', 'bm25', True, {'field_weights': FINAL_WEIGHTS, 'expansion_weight': 0.75}),
]


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f'No rows for {path}')
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['inspect', 'pool', 'score'])
    p.add_argument('--corpus', type=Path, default=Path('data/processed/books_graded.jsonl'))
    p.add_argument('--queries', type=Path, default=Path('evaluation/queries.csv'))
    p.add_argument('--qrels', type=Path, default=Path('evaluation/qrels.csv'))
    p.add_argument('--out', type=Path, default=Path('data/evaluation'))
    p.add_argument('--index-dir', type=Path)
    p.add_argument('--threshold', type=int, choices=[1,2], default=2)
    p.add_argument('--frozen-qrels', action='store_true',
                   help='Score against frozen qrels even if new configurations retrieve unjudged candidates')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    books = {}
    with args.corpus.open(encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():
                book = json.loads(line)
                if book['id'] in books:
                    raise ValueError('Duplicate corpus ID')
                books[book['id']] = book
    if args.stage == 'inspect':
        print('Books:', len(books))
        for key in ('language', 'grade', 'category_title_en'):
            print(key, Counter(str(b.get(key)) for b in books.values()))
        write_csv(args.out/'catalog.csv', [dict(book_id=i, title=b.get('title'), language=b.get('language'), grade=b.get('grade'), category=b.get('category_title_en'), tags=json.dumps(b.get('tags'), ensure_ascii=False)) for i,b in books.items()])
        return
    from preprocess import load_index
    from preprocess.integration import DEFAULT_INDEX_DIR
    from retrieval import search
    index_dir = args.index_dir or DEFAULT_INDEX_DIR
    index = load_index(index_dir)
    if set(books) != set(index.document_stats):
        raise ValueError('Corpus/index IDs differ; rebuild index')
    queries = read_csv(args.queries)
    ids = {q['query_id'] for q in queries}
    if not queries or len(ids) != len(queries) or any(not q['query'].strip() or not q['intent'].strip() for q in queries):
        raise ValueError('Queries require unique IDs, query and intent')
    manifest = {'corpus': digest(args.corpus), 'queries': digest(args.queries), 'index': {f.name:digest(f) for f in sorted(index_dir.glob('*.json'))}, 'configs': CONFIGS, 'pool_depth':20, 'pythonhashseed': os.getenv('PYTHONHASHSEED')}
    manifest = json.loads(json.dumps(manifest))
    if args.stage == 'score' and not args.frozen_qrels:
        if not (args.out/'manifest.json').exists() or json.loads((args.out/'manifest.json').read_text(encoding='utf-8')) != manifest:
            raise ValueError('Snapshot/config changed since pooling')
    runs = []
    pools = defaultdict(set)
    depth = 20 if args.stage == 'pool' else max(CUTOFFS)
    for q in queries:
        for name, algo, expand, kwargs in CONFIGS:
            ranked = search(q['query'], index, algorithm=algo, expand=expand, top_k=depth, **kwargs)
            docs = [doc for doc, _ in ranked]
            runs.append((q, name, docs))
            pools[q['query_id']].update(docs)
    if args.stage == 'pool':
        rows = []
        for j,q in enumerate(queries):
            for doc in sorted(pools[q['query_id']]):
                b = books[doc]
                rows.append(dict(query_id=q['query_id'], book_id=doc, relevance='', reviewer=['Sam Sotheara','Song Kimleangchhay','Srey Sitharath','Ty Punleu','Phon Seaklang'][j%5], reason='', query=q['query'], intent=q['intent'], title=b.get('title'), language=b.get('language'), grade=b.get('grade'), category=b.get('category_title_en'), subcategories=json.dumps([b.get('subcategories_kh'),b.get('subcategories_en')],ensure_ascii=False), tags=json.dumps(b.get('tags'),ensure_ascii=False)))
        if (args.out/'judgments_template.csv').exists():
            raise ValueError('Template exists; use a new output directory to avoid overwriting')
        write_csv(args.out/'judgments_template.csv', rows)
        (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        print('Candidate pairs:',len(rows))
        return
    judgments = defaultdict(dict)
    for row in read_csv(args.qrels):
        q,doc = row['query_id'],row['book_id']
        if q not in ids or doc in judgments[q] or row['relevance'] not in ('0','1','2'):
            raise ValueError(f'Invalid or duplicate judgment: {q}, {doc}')
        if doc not in books and not args.frozen_qrels:
            raise ValueError(f'Judgment doc not in corpus: {q}, {doc}')
        judgments[q][doc] = int(row['relevance'])
    for q in ids:
        if not args.frozen_qrels and not pools[q] <= judgments[q].keys():
            raise ValueError(f'Unjudged pooled candidates for {q}')
        if not judgments[q]:
            raise ValueError(f'{q}: no judgments; manually inspect corpus and add candidates')
    rows = []
    for q,name,docs in runs:
        for k in CUTOFFS:
            rows.append(dict(experiment=name,query_id=q['query_id'],category=q['category'],k=k,**evaluate(docs,judgments[q['query_id']],k,args.threshold)))
    write_csv(args.out/'per_query.csv', rows)
    groups = defaultdict(list)
    for row in rows:
        for category in ('ALL',row['category']):
            groups[row['experiment'],category,row['k']].append(row)
    write_csv(args.out/'summary.csv',[dict(experiment=e,category=c,k=k,queries=len(rs),**{('map_at_k' if m=='ap' else m):mean(r[m] for r in rs) for m in ('precision','recall','f1','ap','ndcg','judged_fraction')}) for (e,c,k),rs in groups.items()])
    (args.out/'score_manifest.json').write_text(json.dumps({**manifest,'threshold':args.threshold,'qrels':digest(args.qrels)},indent=2),encoding='utf-8')
    print('Wrote per_query.csv and summary.csv')

if __name__ == '__main__':
    main()
