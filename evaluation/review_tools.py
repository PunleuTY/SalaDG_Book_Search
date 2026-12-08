"""Validate and consolidate human judgments from the distributed review sheets."""
import argparse
import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(rows)

def consolidate(files, template, queries, corpus):
    expected = {(r['query_id'], r['book_id']) for r in read(template)}
    query_ids = {r['query_id'] for r in read(queries)}
    with corpus.open(encoding='utf-8-sig') as f:
        book_ids = {json.loads(line)['id'] for line in f if line.strip()}
    merged = {}; blanks = 0
    for file in files:
        for row in read(file):
            q, b = row['query_id'].strip(), row['book_id'].strip()
            key = q, b
            if q not in query_ids or b not in book_ids:
                raise ValueError(f'{file}: unknown query/book ID: {key}')
            label = row['relevance'].strip()
            if not label:
                blanks += 1; continue
            if label not in ('0','1','2') or not row.get('reviewer','').strip():
                raise ValueError(f'{file}: invalid judgment or missing reviewer: {key}')
            row = {k: row.get(k,'').strip() for k in ('query_id','book_id','relevance','reviewer','reason')}
            if key in merged:
                old = merged[key]
                if old['relevance'] != label:
                    raise ValueError(f'Disagreement {key}: {old["relevance"]} vs {label}. Resolve with team before merging.')
                for field in ('reviewer','reason'):
                    if row[field] and row[field] not in old[field].split(' | '):
                        old[field] = ' | '.join(filter(None,[old[field],row[field]]))
            else:
                merged[key] = row
    missing = expected - merged.keys()
    no_judgment = query_ids - {q for q,b in merged}
    print(f'Pooled pairs covered: {len(expected)-len(missing)}/{len(expected)}; labeled pairs: {len(merged)}; blank rows read: {blanks}')
    if missing or no_judgment:
        counts = Counter(q for q,b in missing)
        print('Missing by query:', dict(sorted(counts.items())))
        raise ValueError(f'{len(missing)} required pairs are unjudged; queries without any judgments: {sorted(no_judgment)}. No qrels written.')
    return [merged[key] for key in sorted(merged)]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files', type=Path, nargs='+', help='Completed reviewer CSV files (not blank templates)')
    p.add_argument('--out', type=Path, default=ROOT/'evaluation/qrels.csv')
    p.add_argument('--force', action='store_true', help='Replace existing nonempty qrels')
    a = p.parse_args()
    try:
        files = sorted({match for f in a.files for match in (f.parent.glob(f.name) if '*' in f.name else [f])})
        if not files: raise ValueError('No review files found')
        rows = consolidate(files, ROOT/'data/evaluation/review_required.csv', ROOT/'evaluation/queries.csv', ROOT/'data/processed/books_graded.jsonl')
        if a.out.exists() and read(a.out) and not a.force:
            raise ValueError('Existing qrels are nonempty. Back them up, then use --force if intended.')
        write(a.out, rows, ['query_id','book_id','relevance','reviewer','reason'])
        print(f'Wrote {len(rows)} judgments to {a.out}; label counts: {dict(Counter(r["relevance"] for r in rows))}')
    except (ValueError, KeyError, OSError) as e:
        p.exit(1, f'ERROR: {e}\n')
if __name__ == '__main__': main()
