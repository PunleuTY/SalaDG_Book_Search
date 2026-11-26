"""IR metrics: strict binary relevance (2), graded NDCG (0–2)."""
from math import log2


def evaluate(ranked, judgments, k, threshold=2):
    if k <= 0 or threshold not in (1, 2):
        raise ValueError('Invalid k or threshold')
    if len(set(ranked)) != len(ranked) or any(v not in (0, 1, 2) for v in judgments.values()):
        raise ValueError('Duplicate ranking or invalid judgment')
    relevant = sum(v >= threshold for v in judgments.values())
    hits = 0
    ap = 0.0
    grades = []
    for rank, doc in enumerate(ranked[:k], 1):
        grade = judgments.get(doc, 0)
        grades.append(grade)
        if grade >= threshold:
            hits += 1
            ap += hits / rank
    p = hits / k
    r = hits / relevant if relevant else 0.0
    def dcg(values):
        return sum((2**v - 1) / log2(i + 2) for i, v in enumerate(values))
    ideal = dcg(sorted(judgments.values(), reverse=True)[:k])
    return {'precision': p, 'recall': r, 'f1': 2*p*r/(p+r) if p+r else 0.0,
            'ap': ap/relevant if relevant else 0.0,
            'ndcg': dcg(grades)/ideal if ideal else 0.0,
            'judged_fraction': sum(d in judgments for d in ranked[:k])/len(grades) if grades else 1.0}
