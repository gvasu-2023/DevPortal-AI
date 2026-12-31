
"""Reusable document-level retrieval evaluation metrics.

Only explicitly judged documents participate in relevance metrics.
Missing document IDs are unjudged, not implicitly non-relevant.

Relevance grades:
- 0: Explicitly judged not relevant.
- 1: Marginally relevant.
- 2: Relevant.
- 3: Highly relevant.

Unjudged retrieved documents are excluded from the judged-only ranking.
Judgment coverage is reported separately to expose incomplete judgments.
"""

from dataclasses import dataclass, field
import math


ALLOWED_GRADES: frozenset[int] = frozenset({0, 1, 2, 3})


@dataclass(frozen=True)
class QueryMetrics:
    """Computed metrics for a single query at fixed K values."""

    query_id: str
    precision_at_k: dict[int, float]
    recall_at_k: dict[int, float]
    ndcg_at_k: dict[int, float]
    hit_rate_at_k: dict[int, float]
    reciprocal_rank: float
    latency_ms: float
    judgment_coverage_at_k: dict[int, float] = field(default_factory=dict)


def dedupe_doc_ids(ranked_doc_ids: list[str]) -> list[str]:
    """Collapse repeated doc_ids while preserving first-seen rank order."""
    return list(dict.fromkeys(ranked_doc_ids))


def validate_relevance_grades(relevance_grades: dict[str, int]) -> None:
    """Ensure all relevance grades lie on the documented 0-3 scale."""
    if not isinstance(relevance_grades, dict):
        raise ValueError("relevance_grades must be a dictionary.")

    for doc_id, grade in relevance_grades.items():
        if not isinstance(doc_id, str) or not doc_id.strip():
            raise ValueError("Relevance document IDs must be non-empty strings.")
        if isinstance(grade, bool) or not isinstance(grade, int):
            raise ValueError(
                f"Relevance grade for '{doc_id}' must be an int, "
                f"got {type(grade).__name__}."
            )
        if grade not in ALLOWED_GRADES:
            raise ValueError(
                f"Relevance grade for '{doc_id}' must be in 0..3, got {grade}."
            )


def _judged_top_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
) -> list[str]:
    if k <= 0:
        raise ValueError("k must be positive.")
    validate_relevance_grades(relevance_grades)
    return [
        doc_id
        for doc_id in dedupe_doc_ids(ranked_doc_ids)[:k]
        if doc_id in relevance_grades
    ]


def judgment_coverage_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
) -> float:
    """Fraction of retrieved top-k documents with explicit judgments."""
    if k <= 0:
        raise ValueError("k must be positive.")
    validate_relevance_grades(relevance_grades)
    top_k = dedupe_doc_ids(ranked_doc_ids)[:k]
    if not top_k:
        return 0.0
    judged_count = sum(doc_id in relevance_grades for doc_id in top_k)
    return judged_count / len(top_k)


def unjudged_count_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
) -> int:
    """Count retrieved top-k documents without explicit judgments."""
    if k <= 0:
        raise ValueError("k must be positive.")
    validate_relevance_grades(relevance_grades)
    return sum(
        doc_id not in relevance_grades
        for doc_id in dedupe_doc_ids(ranked_doc_ids)[:k]
    )


def precision_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
    *,
    min_relevant_grade: int = 1,
) -> float:
    """Precision among explicitly judged documents retrieved within top-k."""
    judged = _judged_top_k(ranked_doc_ids, relevance_grades, k)
    if not judged:
        return 0.0
    relevant = sum(
        relevance_grades[doc_id] >= min_relevant_grade for doc_id in judged
    )
    return relevant / len(judged)


def recall_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
    *,
    min_relevant_grade: int = 1,
) -> float:
    """Recall over explicitly judged relevant documents."""
    judged = _judged_top_k(ranked_doc_ids, relevance_grades, k)
    total_relevant = sum(
        grade >= min_relevant_grade for grade in relevance_grades.values()
    )
    if total_relevant == 0:
        return 0.0
    relevant_retrieved = sum(
        relevance_grades[doc_id] >= min_relevant_grade for doc_id in judged
    )
    return relevant_retrieved / total_relevant


def reciprocal_rank(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    *,
    min_relevant_grade: int = 1,
) -> float:
    """Reciprocal rank within the explicitly judged retrieved documents."""
    validate_relevance_grades(relevance_grades)
    judged = [
        doc_id
        for doc_id in dedupe_doc_ids(ranked_doc_ids)
        if doc_id in relevance_grades
    ]
    for rank, doc_id in enumerate(judged, start=1):
        if relevance_grades[doc_id] >= min_relevant_grade:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
) -> float:
    """Compute nDCG using only explicitly judged retrieved documents."""
    judged = _judged_top_k(ranked_doc_ids, relevance_grades, k)
    dcg = sum(
        (2**relevance_grades[doc_id] - 1) / math.log2(rank + 1)
        for rank, doc_id in enumerate(judged, start=1)
    )
    ideal_grades = sorted(
        (grade for grade in relevance_grades.values() if grade > 0),
        reverse=True,
    )[:k]
    idcg = sum(
        (2**grade - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(ideal_grades, start=1)
    )
    return dcg / idcg if idcg else 0.0


def hit_rate_at_k(
    ranked_doc_ids: list[str],
    relevance_grades: dict[str, int],
    k: int,
    *,
    min_relevant_grade: int = 1,
) -> float:
    judged = _judged_top_k(ranked_doc_ids, relevance_grades, k)
    return float(
        any(
            relevance_grades[doc_id] >= min_relevant_grade
            for doc_id in judged
        )
    )


def mean_reciprocal_rank(per_query_rr: list[float]) -> float:
    """Aggregate reciprocal rank across a query set."""
    if not per_query_rr:
        return 0.0
    return sum(per_query_rr) / len(per_query_rr)


def aggregate_query_metrics(
    per_query: list[QueryMetrics],
    k_values: tuple[int, ...],
) -> dict[str, object]:
    """Aggregate per-query retrieval metrics and judgment coverage."""
    if not per_query:
        return {
            "query_count": 0,
            "mrr": 0.0,
            "mean_latency_ms": 0.0,
            "precision_at_k": {str(k): 0.0 for k in k_values},
            "recall_at_k": {str(k): 0.0 for k in k_values},
            "ndcg_at_k": {str(k): 0.0 for k in k_values},
            "hit_rate_at_k": {str(k): 0.0 for k in k_values},
            "judgment_coverage_at_k": {str(k): 0.0 for k in k_values},
        }

    n = len(per_query)
    return {
        "query_count": n,
        "mrr": round(
            mean_reciprocal_rank(
                [q.reciprocal_rank for q in per_query]
            ),
            6,
        ),
        "mean_latency_ms": round(
            sum(q.latency_ms for q in per_query) / n, 3
        ),
        "precision_at_k": {
            str(k): round(
                sum(q.precision_at_k[k] for q in per_query) / n, 6
            )
            for k in k_values
        },
        "recall_at_k": {
            str(k): round(
                sum(q.recall_at_k[k] for q in per_query) / n, 6
            )
            for k in k_values
        },
        "ndcg_at_k": {
            str(k): round(
                sum(q.ndcg_at_k[k] for q in per_query) / n, 6
            )
            for k in k_values
        },
        "hit_rate_at_k": {
            str(k): round(
                sum(q.hit_rate_at_k[k] for q in per_query) / n, 6
            )
            for k in k_values
        },
        "judgment_coverage_at_k": {
            str(k): round(
                sum(q.judgment_coverage_at_k.get(k, 0.0)
                    for q in per_query) / n,
                6,
            )
            for k in k_values
        },
    }
