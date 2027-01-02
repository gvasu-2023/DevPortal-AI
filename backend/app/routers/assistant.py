"""API route for evidence-grounded assistant answers."""

from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.llm.client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaHTTPError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from app.llm.config import AssistantConfigurationError, AssistantSettings
from app.llm.service import AssistantAnswer, answer_question
from app.rag.chunking import DEFAULT_TARGET_TOKENS
from app.rag.embeddings import (
    DEFAULT_EMBEDDING_MODEL,
    BaseEmbedder,
    ModelUnavailableError,
)
from app.rag.retrieval import (
    DEFAULT_TOP_K,
    MAX_TOP_K,
    MissingEmbeddingIndexError,
)
from app.routers.retrieval import get_embedder_factory


router = APIRouter(
    prefix="/assistant",
    tags=["Assistant"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]
EmbedderFactory = Annotated[
    Callable[[str, str | None], BaseEmbedder],
    Depends(get_embedder_factory),
]


def get_ollama_client() -> OllamaClient:
    """Create a request-scoped client from validated environment settings."""
    try:
        return OllamaClient(AssistantSettings.from_env())
    except AssistantConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Assistant model configuration is unavailable.",
        ) from None


OllamaClientDependency = Annotated[
    OllamaClient,
    Depends(get_ollama_client),
]


class AssistantAnswerRequest(BaseModel):
    """Question and one selected T09 retrieval configuration."""

    question: str = Field(min_length=1, max_length=1000)
    retrieval_mode: Literal["lexical", "dense"] = "lexical"
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=MAX_TOP_K)
    model_id: str = Field(
        default=DEFAULT_EMBEDDING_MODEL,
        min_length=1,
        max_length=200,
    )
    model_revision: str | None = Field(default=None, max_length=120)
    target_tokens: int = Field(default=DEFAULT_TARGET_TOKENS, ge=1, le=4096)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("question must contain non-whitespace text.")
        return cleaned


class AssistantCitationResponse(BaseModel):
    """Citation generated from one actual retrieved result."""

    doc_id: str
    title: str
    chunk_id: str
    section: str
    corpus_version: str
    retrieval_mode: str
    score: float
    category: str
    source_type: str
    trust_level: str


class RetrievalRunMetadata(BaseModel):
    retrieval_mode: Literal["lexical", "dense"]
    top_k: int
    retrieved_count: int
    evidence_count: int
    retrieval_model_id: str | None
    retrieval_model_revision: str | None
    chunking_config_id: str | None
    candidate_count: int | None


class GenerationRunMetadata(BaseModel):
    status: Literal[
        "generated",
        "no_evidence",
        "evidence_budget_exceeded",
        "refused",
        "invalid_model_output",
        "citation_validation_failed",
    ]
    request_sent: bool
    elapsed_ms: float | None
    prompt_eval_count: int | None
    eval_count: int | None
    options: dict[str, int | float]


class AssistantAnswerResponse(BaseModel):
    answer: str
    citations: list[AssistantCitationResponse]
    retrieval: RetrievalRunMetadata
    model_id: str
    prompt_id: str
    prompt_version: str
    generation: GenerationRunMetadata


def _to_response(result: AssistantAnswer) -> AssistantAnswerResponse:
    return AssistantAnswerResponse(
        answer=result.answer,
        citations=[
            AssistantCitationResponse(**citation)
            for citation in result.citations
        ],
        retrieval=RetrievalRunMetadata(**result.retrieval),
        model_id=result.model_id,
        prompt_id=result.prompt_id,
        prompt_version=result.prompt_version,
        generation=GenerationRunMetadata(**result.generation),
    )


@router.post(
    "/answer",
    response_model=AssistantAnswerResponse,
    status_code=status.HTTP_200_OK,
)
def create_assistant_answer(
    request: AssistantAnswerRequest,
    db: DatabaseSession,
    ollama_client: OllamaClientDependency,
    embedder_factory: EmbedderFactory,
) -> AssistantAnswerResponse:
    """Retrieve eligible T09 evidence and generate a grounded answer."""
    try:
        result = answer_question(
            db=db,
            question=request.question,
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            ollama_client=ollama_client,
            embedder_factory=embedder_factory,
            model_id=request.model_id,
            model_revision=request.model_revision,
            target_tokens=request.target_tokens,
        )
    except OllamaTimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="The local assistant model timed out.",
        ) from None
    except OllamaConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local assistant model is unavailable.",
        ) from None
    except OllamaHTTPError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The local assistant model returned an unsuccessful response.",
        ) from None
    except OllamaResponseError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The local assistant model returned an invalid response.",
        ) from None
    except MissingEmbeddingIndexError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested dense retrieval index is unavailable.",
        ) from None
    except ModelUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The requested embedding model is unavailable.",
        ) from None
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dense retrieval is unavailable.",
        ) from None

    return _to_response(result)
