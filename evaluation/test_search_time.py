from time import perf_counter
from pathlib import Path
from statistics import mean, median
from random import Random

from preprocess import load_index
from retrieval import search

index = load_index(Path("data/index_latency"))

query = "Mathematics"

configs = [
    ("TF-IDF", "tfidf", False),
    ("TF-IDF + Expansion", "tfidf", True),
    ("BM25", "bm25", False),
    ("BM25 + Expansion", "bm25", True),
]

times = {name: [] for name, _, _ in configs}

# Warm-up
for name, algorithm, expand in configs:
    search(
        query, index,
        algorithm=algorithm,
        expand=expand,
        top_k=10
    )

# Measure 10 times
rng = Random(42)

for _ in range(10):
    order = configs.copy()
    rng.shuffle(order)

    for name, algorithm, expand in order:
        start = perf_counter()

        search(
            query, index,
            algorithm=algorithm,
            expand=expand,
            top_k=10
        )

        elapsed = (perf_counter() - start) * 1000
        times[name].append(elapsed)

# Display results
for name, measurements in times.items():
    print(f"\n{name}")
    print(f"Mean:   {mean(measurements):.3f} ms")
    print(f"Median: {median(measurements):.3f} ms")
    print(f"Min:    {min(measurements):.3f} ms")
    print(f"Max:    {max(measurements):.3f} ms")