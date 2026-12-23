"""Ranking metrics. `ranking` is a list of job ids, best first; `labels` maps job id -> 0..3.

Precision@K and Recall@K treat a job as relevant when its label >= threshold.
NDCG@K uses the graded labels: gain = 2^label - 1, discount = log2(position + 1),
normalised by the best possible ordering of ALL labelled jobs (ideal DCG).
"""

import math


def _relevant(labels: dict[str, int], threshold: int) -> set[str]:
    return {job for job, value in labels.items() if value >= threshold}


def precision_at_k(ranking: list[str], labels: dict[str, int], k: int, threshold: int) -> float:
    """Share of the top K that is relevant (divides by K, even if fewer jobs exist)."""
    if k < 1:
        raise ValueError("k must be at least 1")
    relevant = _relevant(labels, threshold)
    return sum(1 for job in ranking[:k] if job in relevant) / k


def recall_at_k(ranking: list[str], labels: dict[str, int], k: int, threshold: int) -> float:
    """Share of all relevant jobs that appear in the top K (0 if nothing is relevant)."""
    if k < 1:
        raise ValueError("k must be at least 1")
    relevant = _relevant(labels, threshold)
    if not relevant:
        return 0.0
    return sum(1 for job in ranking[:k] if job in relevant) / len(relevant)


def dcg_at_k(gains_in_order: list[int], k: int) -> float:
    return sum((2 ** label - 1) / math.log2(position + 1)
               for position, label in enumerate(gains_in_order[:k], start=1))


def ndcg_at_k(ranking: list[str], labels: dict[str, int], k: int) -> float:
    if k < 1:
        raise ValueError("k must be at least 1")
    ideal = dcg_at_k(sorted(labels.values(), reverse=True), k)
    if ideal == 0:
        return 0.0
    return dcg_at_k([labels.get(job, 0) for job in ranking], k) / ideal
