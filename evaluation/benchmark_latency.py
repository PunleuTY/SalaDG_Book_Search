"""Run from project root: uv run python -m evaluation.benchmark_latency."""
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns
import math


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    try:
        return subprocess.check_output(['git', *args], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def stats(values):
    avg = mean(values)
    return dict(measurements=len(values), mean_ms=avg, p50_ms=median(values),
                p95_ms=sorted(values)[math.ceil(.95 * len(values)) - 1],
                min_ms=min(values), max_ms=max(values), estimated_qps=1000 / avg)


def charts(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows = read_csv(out / 'latency_summary.csv')
    overall = [r for r in rows if r['category'] == 'ALL']
    names = [r['experiment'] for r in overall]
    chart_dir = out / 'latency_charts'
    chart_dir.mkdir(exist_ok=True)
    for key, title, filename in [('mean_ms', 'Mean search latency', 'mean_latency.png'),
                                 ('p95_ms', 'P95 search latency', 'p95_latency.png')]:
        fig, ax = plt.subplots(figsize=(10, 6))
        vals = [float(r[key]) for r in overall]
        bars = ax.barh(names, vals)
        ax.invert_yaxis()
        ax.bar_label(bars, fmt='%.2f', padding=3)
        ax.set_xlim(0, max(vals) * 1.22)
        ax.set(xlabel='Milliseconds (lower is better)', title=title + ' @10')
        fig.tight_layout(); fig.savefig(chart_dir / filename, dpi=180); plt.close(fig)
    categories = list(dict.fromkeys(r['category'] for r in rows if r['category'] != 'ALL'))
    lookup = {(r['experiment'], r['category']): float(r['mean_ms']) for r in rows}
    fig, ax = plt.subplots(figsize=(12, 7))
    width = .8 / len(names)
    for i, name in enumerate(names):
        ax.bar([j-.4+(i+.5)*width for j in range(len(categories))],
               [lookup[name, c] for c in categories], width=width, label=name)
    ax.set_xticks(range(len(categories)), categories, rotation=25, ha='right')
    ax.set(ylabel='Mean latency (ms)', title='Search latency by query category @10')
    ax.legend(fontsize=8, ncol=2); fig.tight_layout()
    fig.savefig(chart_dir / 'latency_by_category.png', dpi=180); plt.close(fig)
    print('Charts:', chart_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index-dir', type=Path, default=Path('data/index_latency'))
    parser.add_argument('--queries', type=Path, default=Path('evaluation/queries.csv'))
    parser.add_argument('--out', type=Path, default=Path('data/evaluation'))
    parser.add_argument('--repetitions', type=int, default=10)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--charts-only', action='store_true')
    args = parser.parse_args()
    if args.charts_only:
        charts(args.out)
        return
    if args.repetitions < 1:
        parser.error('--repetitions must be positive')
    from evaluation.__main__ import CONFIGS
    from preprocess import load_index
    from retrieval import search
    queries = read_csv(args.queries)
    if not queries or len({q['query_id'] for q in queries}) != len(queries):
        raise ValueError('Expected nonempty queries with unique query IDs')
    if any(not q['query'].strip() or not q['category'].strip() or q['category'] == 'ALL' for q in queries):
        raise ValueError('Empty query or invalid category')
    if not CONFIGS or len({c[0] for c in CONFIGS}) != len(CONFIGS):
        raise ValueError('Invalid configuration IDs')
    args.out.mkdir(parents=True, exist_ok=True)
    output_names = ['latency_raw.csv', 'latency_per_query.csv', 'latency_summary.csv', 'latency_manifest.json', 'latency_rankings.csv']
    if any((args.out / name).exists() for name in output_names):
        raise FileExistsError('Latency outputs already exist. Use --out with a new directory to preserve them.')
    index_hashes = {p.name: sha(p) for p in sorted(args.index_dir.glob('*.json'))}
    query_hash = sha(args.queries)
    code_paths = [p for folder in ('preprocess', 'retrieval') for p in Path(folder).rglob('*') if p.is_file() and p.suffix in ('.py', '.json', '.txt', '.csv') and '__pycache__' not in p.parts]
    code_paths += [Path('evaluation/__main__.py'), Path(__file__), Path('uv.lock')]
    code_hashes = {str(p): sha(p) for p in sorted(set(code_paths)) if p.exists()}
    index = load_index(args.index_dir)
    pairs = [(q, cfg) for q in queries for cfg in CONFIGS]
    rng = random.Random(args.seed)
    print(f'{len(queries)} queries | {len(CONFIGS)} configurations | {len(pairs)*args.repetitions} measured searches', flush=True)
    raw, rankings = [], []
    expected = {}
    changed_rankings = 0
    def run(q, cfg):
        name, algo, expand, kwargs = cfg
        return search(q['query'], index, algorithm=algo, expand=expand, top_k=10, **kwargs)
    start_time = datetime.now(timezone.utc).isoformat()
    order = pairs.copy(); rng.shuffle(order)
    for q, cfg in order:
        result = run(q, cfg)
        key = (q['query_id'], cfg[0])
        expected[key] = tuple(doc for doc, _ in result)
        for rank, (doc, score) in enumerate(result, 1):
            rankings.append(dict(experiment=cfg[0], query_id=q['query_id'], category=q['category'], rank=rank, book_id=doc, score=score))
    print(f'Warm-up completed: {len(pairs)} searches', flush=True)
    for repetition in range(1, args.repetitions + 1):
        order = pairs.copy(); rng.shuffle(order)
        for q, cfg in order:
            name, algo, expand, kwargs = cfg
            query = q['query']
            start = perf_counter_ns()
            result = search(query, index, algorithm=algo, expand=expand, top_k=10, **kwargs)
            elapsed = (perf_counter_ns() - start) / 1_000_000
            # All bookkeeping is outside the timed interval.
            changed_rankings += tuple(doc for doc, _ in result) != expected[q['query_id'], name]
            raw.append(dict(experiment=name, query_id=q['query_id'], category=q['category'], repetition=repetition, latency_ms=elapsed))
        print(f'Repetition {repetition}/{args.repetitions} completed', flush=True)
    if query_hash != sha(args.queries) or index_hashes != {p.name: sha(p) for p in sorted(args.index_dir.glob('*.json'))}:
        raise RuntimeError('Inputs changed during benchmark')
    by_query, by_group = defaultdict(list), defaultdict(list)
    for row in raw:
        e, q, c, v = (row[k] for k in ('experiment', 'query_id', 'category', 'latency_ms'))
        by_query[e, q, c].append(v)
        by_group[e, c].append(v); by_group[e, 'ALL'].append(v)
    per_query = [dict(experiment=cfg[0], query_id=q['query_id'], category=q['category'], **stats(by_query[cfg[0], q['query_id'], q['category']])) for cfg in CONFIGS for q in queries]
    categories = list(dict.fromkeys(q['category'] for q in queries))
    summary = [dict(experiment=cfg[0], category=c, queries=sum(c == 'ALL' or q['category'] == c for q in queries), **stats(by_group[cfg[0], c])) for cfg in CONFIGS for c in ['ALL', *categories]]
    manifest = dict(started_utc=start_time, finished_utc=datetime.now(timezone.utc).isoformat(), git_commit=git('rev-parse','HEAD'), git_status=git('status','--short'), python=sys.version, platform=platform.platform(), processor=platform.processor(), logical_cpus=os.cpu_count(), pythonhashseed=os.getenv('PYTHONHASHSEED'), index_dir=str(args.index_dir), index=index_hashes, documents=len(index.document_stats), query_file=str(args.queries), queries=query_hash, query_count=len(queries), configs=CONFIGS, code_hashes=code_hashes, top_k=10, repetitions=args.repetitions, seed=args.seed, warmup_searches=len(pairs), measured_searches=len(raw), p95_method='nearest rank ceil(0.95*n)', timing='perf_counter_ns around search only; sequential warm-index calls', ranking_changes=changed_rankings)
    write_csv(args.out/'latency_raw.csv', raw)
    write_csv(args.out/'latency_per_query.csv', per_query)
    write_csv(args.out/'latency_summary.csv', summary)
    # Allow an empty ranking file if no search returns any result.
    if rankings:
        write_csv(args.out/'latency_rankings.csv', rankings)
    else:
        (args.out/'latency_rankings.csv').write_text('experiment,query_id,category,rank,book_id,score\n', encoding='utf-8')
    (args.out/'latency_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('\nConfiguration                 Mean ms      P50 ms      P95 ms')
    for r in summary:
        if r['category'] == 'ALL':
            print(f"{r['experiment']:25} {r['mean_ms']:11.3f} {r['p50_ms']:11.3f} {r['p95_ms']:11.3f}")
    print(f'\nMeasured searches: {len(raw)} | Ranking changes: {changed_rankings}')
    print('Saved latency outputs to', args.out)


if __name__ == '__main__':
    main()
