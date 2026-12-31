
#!/usr/bin/env python3
"""Reproducible retrieval benchmark runner comparing lexical and dense paths."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

import yaml
from sqlalchemy.orm import Session


BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


from app.database import get_engine, init_db  # noqa: E402
from app.rag.chunking import (  # noqa: E402
    DEFAULT_TARGET_TOKENS,
    build_chunking_config_id,
)
from app.rag.eligibility import EXCLUDED_ADVERSARIAL_DOC_IDS  # noqa: E402
from app.rag.embeddings import (  # noqa: E402
    CANDIDATE_BGE_SMALL,
    CANDIDATE_MINILM,
    BaseEmbedder,
    DeterministicFakeEmbedder,
    SentenceTransformerEmbedder,
)
from app.rag.evaluation import (  # noqa: E402
    ALLOWED_GRADES,
    QueryMetrics,
    aggregate_query_metrics,
    dedupe_doc_ids,
    hit_rate_at_k,
    judgment_coverage_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    unjudged_count_at_k,
)
from app.rag.ingestion import (  # noqa: E402
    DEFAULT_CORPUS_DIR,
    compute_manifest_hash,
    ingest_corpus,
)
from app.rag.retrieval import dense_search, lexical_search  # noqa: E402


DEFAULT_DATASET_PATH = (
    BACKEND_DIR / "benchmarks" / "retrieval_v1.json"
)


def load_and_validate_dataset(dataset_path: Path) -> dict:
    """Load and strictly validate a retrieval benchmark JSON dataset."""
    data = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    if not isinstance(data, dict):
        raise ValueError(
            "Benchmark dataset must be a JSON object."
        )

    for required in (
        "dataset_name",
        "dataset_version",
        "corpus_version",
        "k_values",
        "queries",
    ):
        if required not in data:
            raise ValueError(
                f"Benchmark dataset missing required key '{required}'."
            )

    k_values = data["k_values"]

    if (
        not isinstance(k_values, list)
        or not k_values
        or not all(
            isinstance(k, int)
            and not isinstance(k, bool)
            and k > 0
            for k in k_values
        )
    ):
        raise ValueError(
            "k_values must be a non-empty list of positive integers."
        )

    queries = data["queries"]

    if not isinstance(queries, list) or not queries:
        raise ValueError(
            "queries must be a non-empty list."
        )

    seen_ids: set[str] = set()

    for idx, query in enumerate(queries):
        if not isinstance(query, dict):
            raise ValueError(
                f"Query at index {idx} must be an object."
            )

        query_id = str(
            query.get("query_id") or ""
        ).strip()

        query_text = str(
            query.get("query") or ""
        ).strip()

        relevance = query.get("relevance")

        if not query_id or not query_text:
            raise ValueError(
                f"Query at index {idx} missing query_id or query."
            )

        if query_id in seen_ids:
            raise ValueError(
                f"Duplicate query_id '{query_id}'."
            )

        seen_ids.add(query_id)

        if not isinstance(relevance, dict) or not relevance:
            raise ValueError(
                f"Query '{query_id}' must have non-empty relevance dict."
            )

        for doc_id, grade in relevance.items():
            if doc_id in EXCLUDED_ADVERSARIAL_DOC_IDS:
                raise ValueError(
                    f"Adversarial fixture '{doc_id}' must not appear "
                    f"in normal retrieval benchmark query '{query_id}'."
                )

            if (
                isinstance(grade, bool)
                or not isinstance(grade, int)
                or grade not in ALLOWED_GRADES
            ):
                raise ValueError(
                    f"Query '{query_id}' has invalid relevance "
                    f"grade {grade} for '{doc_id}'."
                )

    return data


def _evaluate_mode(
    db: Session,
    queries: list[dict],
    k_values: tuple[int, ...],
    *,
    mode: str,
    embedder: BaseEmbedder | None = None,
    chunking_config_id: str | None = None,
) -> dict:
    max_k = max(k_values)

    per_query_metrics: list[QueryMetrics] = []
    per_query_records: list[dict] = []

    for query in queries:
        query_id = query["query_id"]
        query_text = query["query"]
        relevance = query["relevance"]

        start_time = time.perf_counter()

        if mode == "lexical":
            result = lexical_search(
                db,
                query_text,
                top_k=max_k,
            )

        elif mode == "dense":
            assert embedder is not None

            result = dense_search(
                db,
                query_text,
                embedder=embedder,
                top_k=max_k,
                chunking_config_id=chunking_config_id,
            )

        else:
            raise ValueError(
                f"Unsupported mode: {mode}"
            )

        latency_ms = (
            time.perf_counter() - start_time
        ) * 1000.0

        ranked_doc_ids = [
            item.doc_id for item in result.results
        ]

        precision_k = {
            k: round(
                precision_at_k(ranked_doc_ids, relevance, k),
                6,
            )
            for k in k_values
        }

        recall_k = {
            k: round(
                recall_at_k(ranked_doc_ids, relevance, k),
                6,
            )
            for k in k_values
        }

        ndcg_k = {
            k: round(
                ndcg_at_k(ranked_doc_ids, relevance, k),
                6,
            )
            for k in k_values
        }

        hit_rate_k = {
            k: round(
                hit_rate_at_k(ranked_doc_ids, relevance, k),
                6,
            )
            for k in k_values
        }

        coverage_k = {
            k: round(
                judgment_coverage_at_k(
                    ranked_doc_ids,
                    relevance,
                    k,
                ),
                6,
            )
            for k in k_values
        }

        unjudged_k = {
            k: unjudged_count_at_k(
                ranked_doc_ids,
                relevance,
                k,
            )
            for k in k_values
        }

        reciprocal_rank_value = round(
            reciprocal_rank(ranked_doc_ids, relevance),
            6,
        )

        query_metrics = QueryMetrics(
            query_id=query_id,
            precision_at_k=precision_k,
            recall_at_k=recall_k,
            ndcg_at_k=ndcg_k,
            hit_rate_at_k=hit_rate_k,
            judgment_coverage_at_k=coverage_k,
            reciprocal_rank=reciprocal_rank_value,
            latency_ms=round(latency_ms, 3),
        )

        per_query_metrics.append(query_metrics)

        per_query_records.append(
            {
                "query_id": query_id,
                "category": query.get("category", ""),
                "retrieved_doc_ids": ranked_doc_ids,
                "unique_retrieved_doc_ids": dedupe_doc_ids(ranked_doc_ids),
                "reciprocal_rank": (
                    query_metrics.reciprocal_rank
                ),
                "precision_at_k": {
                    str(k): value
                    for k, value in precision_k.items()
                },
                "recall_at_k": {
                    str(k): value
                    for k, value in recall_k.items()
                },
                "ndcg_at_k": {
                    str(k): value
                    for k, value in ndcg_k.items()
                },
                "hit_rate_at_k": {
                    str(k): value
                    for k, value in hit_rate_k.items()
                },
                "latency_ms": query_metrics.latency_ms,
                "judgment_coverage_at_k": {
                    str(k): value
                    for k, value in coverage_k.items()
                },
                "unjudged_count_at_k": {
                    str(k): value
                    for k, value in unjudged_k.items()
                },
            }
        )

    return {
        "aggregate": aggregate_query_metrics(
            per_query_metrics,
            k_values,
        ),
        "per_query": per_query_records,
    }


def run_benchmark(
    *,
    dataset_path: Path = DEFAULT_DATASET_PATH,
    corpus_dir: Path = DEFAULT_CORPUS_DIR,
    embedder: BaseEmbedder | None = None,
    target_tokens: int = DEFAULT_TARGET_TOKENS,
    run_lexical: bool = True,
) -> dict:
    """Run reproducible lexical and/or dense benchmark in a temp SQLite DB."""

    dataset = load_and_validate_dataset(dataset_path)

    # Read and validate the frozen corpus manifest.
    manifest_path = corpus_dir / "manifest.yaml"

    manifest_data = yaml.safe_load(
        manifest_path.read_text(encoding="utf-8")
    )

    if not isinstance(manifest_data, dict):
        raise ValueError(
            "Corpus manifest must contain a YAML object."
        )

    manifest_version = str(
        manifest_data.get("corpus_version") or ""
    ).strip()

    dataset_corpus_version = str(
        dataset.get("corpus_version") or ""
    ).strip()

    if not manifest_version:
        raise ValueError(
            "Corpus manifest is missing corpus_version."
        )

    if dataset_corpus_version != manifest_version:
        raise ValueError(
            "Benchmark dataset corpus_version mismatch: "
            f"dataset declares '{dataset_corpus_version}', "
            f"manifest declares '{manifest_version}'."
        )

    # Hash the exact benchmark dataset bytes used in this run.
    dataset_sha256 = hashlib.sha256(
        dataset_path.read_bytes()
    ).hexdigest()

    k_values = tuple(
        sorted(set(dataset["k_values"]))
    )

    chunking_config_id = build_chunking_config_id(
        target_tokens=target_tokens
    )

    manifest_hash = compute_manifest_hash(
        manifest_path
    )

    with tempfile.TemporaryDirectory(
        prefix="devportal_bench_"
    ) as temporary_directory:

        db_path = (
            Path(temporary_directory) / "benchmark.db"
        )

        benchmark_engine = get_engine(
            f"sqlite:///{db_path}"
        )

        try:
            init_db(benchmark_engine)

            with Session(benchmark_engine) as db:
                ingestion_start = time.perf_counter()

                report = ingest_corpus(
                    db,
                    corpus_dir=corpus_dir,
                    embedder=embedder,
                    target_tokens=target_tokens,
                )

                ingest_seconds = round(
                    time.perf_counter() - ingestion_start,
                    3,
                )

                if report.status != "completed":
                    raise RuntimeError(
                        "Benchmark corpus ingestion failed: "
                        f"{report.outcomes}"
                    )

                results: dict[str, dict] = {}

                if run_lexical:
                    results["lexical"] = _evaluate_mode(
                        db,
                        dataset["queries"],
                        k_values,
                        mode="lexical",
                    )

                if embedder is not None:
                    results["dense"] = _evaluate_mode(
                        db,
                        dataset["queries"],
                        k_values,
                        mode="dense",
                        embedder=embedder,
                        chunking_config_id=chunking_config_id,
                    )

        finally:
            benchmark_engine.dispose()

    return {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "dataset_name": dataset["dataset_name"],
        "dataset_version": dataset["dataset_version"],
        "corpus_version": dataset["corpus_version"],
        "dataset_sha256": dataset_sha256,
        "manifest_hash": manifest_hash,
        "chunking_config_id": chunking_config_id,
        "target_tokens": target_tokens,
        "k_values": list(k_values),
        "model_id": (
            embedder.model_id if embedder else None
        ),
        "model_revision": (
            embedder.model_revision if embedder else None
        ),
        "embedder_type": (
            type(embedder).__name__ if embedder else None
        ),
        "ingest_seconds": ingest_seconds,
        "documents_seen": report.documents_seen,
        "eligible_documents": report.eligible_documents,
        "excluded_documents": report.excluded_documents,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
    )

    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=DEFAULT_CORPUS_DIR,
    )

    parser.add_argument(
        "--target-tokens",
        type=int,
        default=DEFAULT_TARGET_TOKENS,
    )

    parser.add_argument(
        "--model-id",
        type=str,
        default=None,
        choices=[
            CANDIDATE_MINILM,
            CANDIDATE_BGE_SMALL,
        ],
        help=(
            "Run dense retrieval with one approved real "
            "embedding model."
        ),
    )

    parser.add_argument(
        "--model-revision",
        type=str,
        default=None,
    )

    parser.add_argument(
        "--use-fake-embedder",
        action="store_true",
        help=(
            "Use DeterministicFakeEmbedder "
            "for offline smoke testing."
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
    )

    args = parser.parse_args()

    embedder: BaseEmbedder | None = None

    if args.use_fake_embedder:
        embedder = DeterministicFakeEmbedder(
            model_id=args.model_id or CANDIDATE_MINILM,
            dimension=384,
        )

    elif args.model_id:
        embedder = SentenceTransformerEmbedder(
            model_id=args.model_id,
            model_revision=args.model_revision,
        )

    output_data = run_benchmark(
        dataset_path=args.dataset,
        corpus_dir=args.corpus_dir,
        embedder=embedder,
        target_tokens=args.target_tokens,
        run_lexical=True,
    )

    serialized = json.dumps(
        output_data,
        indent=2,
    )

    if args.output:
        args.output.write_text(
            serialized,
            encoding="utf-8",
            newline="\n",
        )
        print(
            f"Benchmark results written to {args.output}"
        )

    else:
        print(serialized)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
