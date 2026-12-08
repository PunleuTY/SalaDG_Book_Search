import argparse, csv, json
from pathlib import Path
from collections import Counter

CORE = ['tfidf_False','tfidf_True','bm25_False','bm25_True']
METRICS = ['precision','recall','f1','map_at_k','ndcg']
NAMES = dict(zip(CORE,['TF-IDF, expansion off','TF-IDF, expansion on','BM25, expansion off','BM25, expansion on']))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results',type=Path,default=Path('data/evaluation'))
    p.add_argument('--out',type=Path,default=Path('evaluation/RESULTS.md'))
    p.add_argument('--k',type=int,choices=[5,10,20],default=10)
    a=p.parse_args(); k=a.k
    manifest=json.loads((a.results/'score_manifest.json').read_text(encoding='utf-8'))
    rows=[r for r in read(a.results/'summary.csv') if int(r['k'])==k]
    lookup={(r['experiment'],r['category']):r for r in rows}
    overall=[r for r in rows if r['category']=='ALL']
    if not all((e,'ALL') in lookup for e in CORE): raise ValueError('Missing core configurations')
    n=lookup[CORE[0],'ALL']['queries']; threshold=manifest['threshold']
    lines=['# Sala Digital — IR evaluation results','',f'Actual run: {n} queries; cutoff K={k}; binary relevance ≥ {threshold}. NDCG uses graded gains 0, 1, 3. Same corpus and index across runs.','', '## Overall comparison','', '| Configuration | P@K | R@K | F1@K | MAP@K | NDCG@K |','|---|---:|---:|---:|---:|---:|']
    for r in overall:
        lines.append('| '+NAMES.get(r['experiment'],r['experiment'])+' | '+' | '.join(f'{float(r[m]):.4f}' for m in METRICS)+' |')
    lines += ['', '## Expansion effect by query category','', 'Positive delta means the expanded run scored higher.','', '| Algorithm | Category | Δ MAP@K | Δ NDCG@K |','|---|---|---:|---:|']
    cats=sorted({r['category'] for r in rows})
    for algo in ('tfidf','bm25'):
        for c in cats:
            off,on=lookup[algo+'_False',c],lookup[algo+'_True',c]
            lines.append(f'| {algo} | {c} | {float(on["map_at_k"])-float(off["map_at_k"]):+.4f} | {float(on["ndcg"])-float(off["ndcg"]):+.4f} |')
    lines += ['', '## Exploratory field weights and BM25 parameters','', '| Experiment | Reference | Δ MAP@K | Δ NDCG@K |','|---|---|---:|---:|']
    for e,base in [('tfidf_weighted','tfidf_True'),('bm25_weighted','bm25_True'),('bm25_b0','bm25_True'),('bm25_k1_08','bm25_True')]:
        r,b=lookup[e,'ALL'],lookup[base,'ALL']; lines.append(f'| {e} | {base} | {float(r["map_at_k"])-float(b["map_at_k"]):+.4f} | {float(r["ndcg"])-float(b["ndcg"]):+.4f} |')
    best=max(float(lookup[e,'ALL']['ndcg']) for e in CORE)
    winners=[e for e in CORE if abs(float(lookup[e,'ALL']['ndcg'])-best)<1e-12]
    lines+=['','## Provisional recommendation','',f'Highest core NDCG@{k}: '+', '.join(NAMES[e] for e in winners)+f' ({best:.4f}). Use this as a starting point for selecting the default engine; check Precision, MAP, category trade-offs and representative errors before finalizing. No statistical significance is claimed.','', '## Query-level diagnostics','', 'Five lowest and highest NDCG queries for each winning core configuration (ties ordered by query ID). Inspect retrieved titles to explain these cases; numerical scores alone do not establish the cause.','']
    per=[r for r in read(a.results/'per_query.csv') if int(r['k'])==k]
    queries={r['query_id']:r for r in read(Path('evaluation/queries.csv'))}
    for e in winners:
        rs=sorted([r for r in per if r['experiment']==e],key=lambda r:(float(r['ndcg']),r['query_id']))
        lines+=['### '+NAMES[e],'','| Group | Query | Intent | NDCG@K |','|---|---|---|---:|']
        for group,sub in [('Lowest',rs[:5]),('Highest',sorted(rs,key=lambda r:(-float(r['ndcg']),r['query_id']))[:5])]:
            for r in sub:
                q=queries[r['query_id']]; lines.append(f'| {group} | {r["query_id"]}: {q["query"]} | {q["intent"]} | {float(r["ndcg"]):.4f} |')
        lines.append('')
    lines+=['## Limitations and interpretation','','Recall and AP use the known relevant books in the judged pool, not an exhaustive corpus-wide set. MAP@K is truncated AP with all known relevant books in the denominator. Queries with no known relevant books score zero; inspect Q050 separately as a negative control. Field weights and BM25 parameter comparisons on these same queries are exploratory, not held-out validation. The expansion toggle tests the existing dictionary implementation, not an isolated grade-normalization experiment. Add the team’s observed error causes and adjudication notes before submission.','','## Reproducibility','',f'- Corpus SHA-256: `{manifest["corpus"]}`',f'- Query SHA-256: `{manifest["queries"]}`',f'- Qrels SHA-256: `{manifest["qrels"]}`',f'- PYTHONHASHSEED: `{manifest["pythonhashseed"]}`','- Record Python version, dependency versions and Git commit alongside this report.','']
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text('\n'.join(lines),encoding='utf-8'); print('Wrote',a.out)
if __name__=='__main__': main()
