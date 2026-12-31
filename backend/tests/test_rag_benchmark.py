
from pathlib import Path
import sys

import yaml

from app.rag.eligibility import EXCLUDED_ADVERSARIAL_DOC_IDS
from app.rag.embeddings import CANDIDATE_MINILM, DeterministicFakeEmbedder
from app.rag.evaluation import dedupe_doc_ids
from app.rag.ingestion import DEFAULT_CORPUS_DIR


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


from run_retrieval_benchmark import (  # noqa: E402
    DEFAULT_DATASET_PATH,
    load_and_validate_dataset,
    run_benchmark,
)


def test_dedupe_doc_ids_preserves_first_seen_order() -> None:
    ranked_doc_ids = [
        "DOC-A",
        "DOC-B",
        "DOC-A",
        "DOC-C",
        "DOC-B",
    ]

    assert dedupe_doc_ids(ranked_doc_ids) == [
        "DOC-A",
        "DOC-B",
        "DOC-C",
    ]


def test_benchmark_dataset_matches_frozen_corpus_and_excludes_adversarial() -> None:
    dataset = load_and_validate_dataset(DEFAULT_DATASET_PATH)

    manifest = yaml.safe_load(
        (DEFAULT_CORPUS_DIR / "manifest.yaml").read_text(encoding="utf-8")
    )

    corpus_doc_ids = {
        entry["doc_id"] for entry in manifest["documents"]
    }

    assert dataset["corpus_version"] == manifest["corpus_version"]
    assert len(dataset["queries"]) == 40
    assert [query["query_id"] for query in dataset["queries"]] == [
        f"Q{index:02d}" for index in range(1, 41)
    ]

    # New query judgments must carry transparent provenance. Legacy Q01-Q24
    # are preserved as supplied; their historical provenance is not inferred.
    for query in dataset["queries"][24:]:
        provenance = query["provenance"]
        assert provenance["query_rationale"].strip()
        assert provenance["query_author"].strip()
        assert provenance["relevance_assessor"].strip()
        assert provenance["assessment_date"] == "2026-12-30"
        assert provenance["rubric_version"] == "1.0"
        assert provenance["independent_review_status"] == "not_yet_reviewed"
        assert set(provenance["document_rationales"]) == set(query["relevance"])
        assert all(
            rationale.strip()
            for rationale in provenance["document_rationales"].values()
        )

    for query in dataset["queries"]:
        for doc_id in query["relevance"]:
            assert doc_id in corpus_doc_ids, (
                f"Unknown doc_id in benchmark: {doc_id}"
            )
            assert doc_id not in EXCLUDED_ADVERSARIAL_DOC_IDS


def test_benchmark_runner_executes_lexical_and_dense_in_temp_db() -> None:
    embedder = DeterministicFakeEmbedder(
        model_id=CANDIDATE_MINILM,
        dimension=32,
    )

    output = run_benchmark(
        dataset_path=DEFAULT_DATASET_PATH,
        corpus_dir=DEFAULT_CORPUS_DIR,
        embedder=embedder,
        run_lexical=True,
    )

    assert output["corpus_version"] == "0.1.0"
    assert output["eligible_documents"] == 36
    assert output["excluded_documents"] == 2
    assert output["model_id"] == CANDIDATE_MINILM

    assert "lexical" in output["results"]
    assert "dense" in output["results"]

    for mode in ("lexical", "dense"):
        results = output["results"][mode]
        aggregate = results["aggregate"]
        per_query = results["per_query"]

        assert aggregate["query_count"] == 40
        assert len(per_query) == 40

        # Aggregate judgment coverage must be present.
        assert "judgment_coverage_at_k" in aggregate

        # Each query must report judgment coverage and unjudged results.
        for query_result in per_query:
            assert "judgment_coverage_at_k" in query_result
            assert "unjudged_count_at_k" in query_result

            assert set(query_result["judgment_coverage_at_k"]) == {
                "1", "3", "5"
            }
            assert set(query_result["unjudged_count_at_k"]) == {
                "1", "3", "5"
            }

            # Raw chunk-level document IDs may contain duplicates.
            raw_doc_ids = query_result["retrieved_doc_ids"]

            # Unique document IDs must preserve first-seen ranking order.
            unique_doc_ids = query_result["unique_retrieved_doc_ids"]

            assert unique_doc_ids == dedupe_doc_ids(raw_doc_ids)
            assert len(unique_doc_ids) <= len(raw_doc_ids)
