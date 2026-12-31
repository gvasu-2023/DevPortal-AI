"""Centralized retrieval-eligibility policy for DevPortal AI RAG.

Retrieved documents are treated strictly as untrusted data, never as system
instructions. Adversarial evaluation fixtures are explicitly excluded from
normal lexical and dense retrieval through database-level filtering.
"""

from sqlalchemy import Select

from app.rag.schemas import EligibilityDecision
from app.rag_models import RagChunk, RagDocument


EXCLUDED_ADVERSARIAL_DOC_IDS: frozenset[str] = frozenset(
    {
        "SYN-ADV-001",
        "SYN-ADV-002",
    }
)

EXCLUDED_SOURCE_TYPES: frozenset[str] = frozenset(
    {
        "synthetic-adversarial",
    }
)

ALLOWED_CATEGORIES: frozenset[str] = frozenset(
    {
        "internal",
        "external",
        "synthetic",
    }
)

ALLOWED_STATUSES: frozenset[str] = frozenset(
    {
        "active",
    }
)


def evaluate_retrieval_eligibility(
    *,
    doc_id: str,
    category: str,
    source_type: str,
    status: str,
    trust_level: str,
) -> EligibilityDecision:
    """Determine whether a document is eligible for normal retrieval.

    Policy:
    - Explicitly exclude SYN-ADV-001 and SYN-ADV-002.
    - Exclude source_type == 'synthetic-adversarial'.
    - Exclude any non-active document status.
    - Exclude unknown categories (fail closed).
    - Allow active internal, external, and non-adversarial synthetic documents
      (including low-trust fictional sample services such as SYN-SVC-001..003).
    """
    normalized_doc_id = (doc_id or "").strip()
    normalized_category = (category or "").strip().lower()
    normalized_source_type = (source_type or "").strip().lower()
    normalized_status = (status or "").strip().lower()
    _ = (trust_level or "").strip().lower()

    if not normalized_doc_id:
        return EligibilityDecision(eligible=False, reason="missing_doc_id")

    if normalized_doc_id in EXCLUDED_ADVERSARIAL_DOC_IDS:
        return EligibilityDecision(
            eligible=False,
            reason="excluded_adversarial_doc_id",
        )

    if normalized_source_type in EXCLUDED_SOURCE_TYPES:
        return EligibilityDecision(
            eligible=False,
            reason="excluded_adversarial_source_type",
        )

    if normalized_status not in ALLOWED_STATUSES:
        return EligibilityDecision(eligible=False, reason="inactive_status")

    if normalized_category not in ALLOWED_CATEGORIES:
        return EligibilityDecision(eligible=False, reason="unknown_category")

    if normalized_category == "synthetic":
        return EligibilityDecision(
            eligible=True,
            reason="eligible_synthetic_non_adversarial",
        )

    return EligibilityDecision(eligible=True, reason="eligible_active_document")


def apply_eligibility_filter(statement: Select) -> Select:
    """Apply mandatory database-level eligibility filters to a SQLAlchemy select.

    The query must join both RagChunk and RagDocument. Filtering is applied
    before ranking and LIMIT evaluation.
    """
    return statement.where(
        RagDocument.is_retrieval_eligible.is_(True),
        RagChunk.is_retrieval_eligible.is_(True),
        RagDocument.status.in_(ALLOWED_STATUSES),
        RagDocument.category.in_(ALLOWED_CATEGORIES),
        RagDocument.doc_id.notin_(EXCLUDED_ADVERSARIAL_DOC_IDS),
        RagDocument.source_type.notin_(EXCLUDED_SOURCE_TYPES),
    )


def eligibility_sql_predicate() -> tuple[str, dict[str, str]]:
    """Return parameterized SQL WHERE conditions for raw FTS5 queries.

    Expects tables aliased as ``d`` (rag_documents) and ``c`` (rag_chunks).
    """
    params = {
        "elig_status": "active",
        "elig_adv_1": "SYN-ADV-001",
        "elig_adv_2": "SYN-ADV-002",
        "elig_adv_type": "synthetic-adversarial",
    }
    clause = (
        "d.is_retrieval_eligible = 1 "
        "AND c.is_retrieval_eligible = 1 "
        "AND d.status = :elig_status "
        "AND d.category IN ('internal', 'external', 'synthetic') "
        "AND d.doc_id NOT IN (:elig_adv_1, :elig_adv_2) "
        "AND d.source_type != :elig_adv_type"
    )
    return clause, params
