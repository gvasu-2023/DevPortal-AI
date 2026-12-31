
import math

import pytest

from app.rag.evaluation import (
    QueryMetrics,
    aggregate_query_metrics,
    hit_rate_at_k,
    judgment_coverage_at_k,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    unjudged_count_at_k,
)


def test_metrics_on_perfect_ranking() -> None:
    grades = {"DOC-A": 3, "DOC-B": 1, "DOC-C": 0}
    ranked = ["DOC-A", "DOC-B", "DOC-C"]

    assert precision_at_k(ranked, grades, k=2) == pytest.approx(1.0)
    assert recall_at_k(ranked, grades, k=2) == pytest.approx(1.0)
    assert reciprocal_rank(ranked, grades) == pytest.approx(1.0)
    assert ndcg_at_k(ranked, grades, k=2) == pytest.approx(1.0)
    assert hit_rate_at_k(ranked, grades, k=1) == pytest.approx(1.0)
    assert judgment_coverage_at_k(ranked, grades, k=2) == 1.0


def test_unjudged_documents_are_not_treated_as_grade_zero() -> None:
    grades = {"DOC-A": 3, "DOC-B": 0}
    ranked = ["DOC-X", "DOC-A", "DOC-Y", "DOC-B"]

    # Only DOC-A is judged in the first two retrieved positions.
    assert precision_at_k(ranked, grades, k=2) == 1.0
    assert recall_at_k(ranked, grades, k=2) == 1.0
    assert reciprocal_rank(ranked, grades) == 1.0
    assert hit_rate_at_k(ranked, grades, k=2) == 1.0
    assert judgment_coverage_at_k(ranked, grades, k=2) == 0.5
    assert unjudged_count_at_k(ranked, grades, k=2) == 1


def test_explicitly_non_relevant_document_is_counted_as_judged() -> None:
    grades = {"DOC-A": 0, "DOC-B": 3}
    ranked = ["DOC-A", "DOC-B"]

    assert precision_at_k(ranked, grades, k=2) == 0.5
    assert recall_at_k(ranked, grades, k=2) == 1.0
    assert reciprocal_rank(ranked, grades) == 0.5
    assert judgment_coverage_at_k(ranked, grades, k=2) == 1.0


def test_metrics_with_duplicate_and_unjudged_documents() -> None:
    grades = {"DOC-A": 3, "DOC-B": 1}
    ranked = ["DOC-C", "DOC-C", "DOC-A", "DOC-D"]

    # DOC-C and DOC-D are unjudged. DOC-A is the only judged result.
    assert precision_at_k(ranked, grades, k=3) == 1.0
    assert recall_at_k(ranked, grades, k=3) == 0.5
    assert reciprocal_rank(ranked, grades) == 1.0
    assert hit_rate_at_k(ranked, grades, k=1) == 0.0
    assert hit_rate_at_k(ranked, grades, k=3) == 1.0
    assert judgment_coverage_at_k(ranked, grades, k=3) == pytest.approx(1 / 3)
    assert unjudged_count_at_k(ranked, grades, k=3) == 2

    # Unjudged documents are excluded from the judged-only ranking.
    # DOC-A becomes rank 1; DOC-B remains in the ideal ranking.
    expected_ndcg = 7.0 / (
        7.0 + 1.0 / math.log2(3)
    )

    assert ndcg_at_k(ranked, grades, k=3) == pytest.approx(expected_ndcg)


def test_metrics_when_no_relevant_docs_exist() -> None:
    grades = {"DOC-A": 0}
    ranked = ["DOC-A", "DOC-B"]

    assert precision_at_k(ranked, grades, k=2) == 0.0
    assert recall_at_k(ranked, grades, k=2) == 0.0
    assert reciprocal_rank(ranked, grades) == 0.0
    assert ndcg_at_k(ranked, grades, k=2) == 0.0
    assert hit_rate_at_k(ranked, grades, k=2) == 0.0


def test_aggregate_metrics_and_mrr() -> None:
    assert mean_reciprocal_rank([1.0, 0.5, 0.0]) == pytest.approx(0.5)

    q1 = QueryMetrics(
        query_id="Q1",
        precision_at_k={1: 1.0, 3: 1 / 3},
        recall_at_k={1: 1.0, 3: 1.0},
        ndcg_at_k={1: 1.0, 3: 1.0},
        hit_rate_at_k={1: 1.0, 3: 1.0},
        reciprocal_rank=1.0,
        latency_ms=1.0,
        judgment_coverage_at_k={1: 1.0, 3: 2 / 3},
    )
    q2 = QueryMetrics(
        query_id="Q2",
        precision_at_k={1: 0.0, 3: 1 / 3},
        recall_at_k={1: 0.0, 3: 1.0},
        ndcg_at_k={1: 0.0, 3: 0.5},
        hit_rate_at_k={1: 0.0, 3: 1.0},
        reciprocal_rank=0.5,
        latency_ms=3.0,
        judgment_coverage_at_k={1: 0.0, 3: 1.0},
    )

    agg = aggregate_query_metrics([q1, q2], (1, 3))
    assert agg["query_count"] == 2
    assert agg["mrr"] == pytest.approx(0.75)
    assert agg["mean_latency_ms"] == pytest.approx(2.0)
    assert agg["hit_rate_at_k"]["3"] == pytest.approx(1.0)
    assert agg["judgment_coverage_at_k"]["1"] == pytest.approx(0.5)
    assert agg["judgment_coverage_at_k"]["3"] == pytest.approx(5 / 6)


def test_metrics_reject_invalid_k_and_grades() -> None:
    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A": 1}, k=0)
    with pytest.raises(ValueError):
        recall_at_k(["A"], {"A": 1}, k=0)
    with pytest.raises(ValueError):
        ndcg_at_k(["A"], {"A": 1}, k=-1)
    with pytest.raises(ValueError):
        hit_rate_at_k(["A"], {"A": 1}, k=0)
    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A": 4}, k=1)
    with pytest.raises(ValueError):
        judgment_coverage_at_k(["A"], {"A": True}, k=1)
