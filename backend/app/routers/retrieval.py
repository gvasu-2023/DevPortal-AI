from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.chunking import DEFAULT_TARGET_TOKENS, build_chunking_config_id
from app.rag.embeddings import (
    APPROVED_EMBEDDING_MODELS,
    DEFAULT_EMBEDDING_MODEL,
    BaseEmbedder,
    ModelUnavailableError,
    SentenceTransformerEmbedder,
    validate_model_id,
)
from app.rag.retrieval import (
    DEFAULT_TOP_K,
    MAX_TOP_K,
    MissingEmbeddingIndexError,
    dense_search,
    lexical_search,
)
from app.rag.schemas import RetrievalResponseData


router = APIRouter(
    prefix="/retrieval",
    tags=["Retrieval"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def _default_embedder_factory(
    model_id: str,
    model_revision: str | None = None,
) -> BaseEmbedder:
    return SentenceTransformerEmbedder(
        model_id=model_id,
        model_revision=model_revision,
    )


def get_embedder_factory() -> Callable[..., BaseEmbedder]:
    """Injectable factory creating a single CPU embedder for dense search."""
    return _default_embedder_factory


EmbedderFactory = Annotated[
    Callable[..., BaseEmbedder],
    Depends(get_embedder_factory),
]


class EmbeddingModelResponse(BaseModel):
    model_id: str
    expected_dimension: int
    is_default: bool


class LexicalSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=MAX_TOP_K)


class DenseSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=MAX_TOP_K)
    model_id: str = Field(default=DEFAULT_EMBEDDING_MODEL, min_length=1, max_length=200)
    model_revision: str | None = Field(default=None, max_length=120)
    target_tokens: int = Field(default=DEFAULT_TARGET_TOKENS, ge=1, le=4096)


class RetrievedChunkResponse(BaseModel):
    doc_id: str
    title: str
    chunk_id: str
    section: str
    score: float
    text: str
    category: str
    source_type: str
    trust_level: str
    corpus_version: str
    retrieval_mode: str


class RetrievalSearchResponse(BaseModel):
    query: str
    mode: str
    top_k: int
    model_id: str | None
    results: list[RetrievedChunkResponse]


def _to_response(data: RetrievalResponseData) -> RetrievalSearchResponse:
    return RetrievalSearchResponse(
        query=data.query,
        mode=data.mode,
        top_k=data.top_k,
        model_id=data.model_id,
        results=[
            RetrievedChunkResponse(
                doc_id=item.doc_id,
                title=item.title,
                chunk_id=item.chunk_id,
                section=item.section,
                score=item.score,
                text=item.text,
                category=item.category,
                source_type=item.source_type,
                trust_level=item.trust_level,
                corpus_version=item.corpus_version,
                retrieval_mode=item.retrieval_mode,
            )
            for item in data.results
        ],
    )


@router.get(
    "/models",
    response_model=list[EmbeddingModelResponse],
    status_code=status.HTTP_200_OK,
)
def list_approved_embedding_models() -> list[EmbeddingModelResponse]:
    """Return approved embedding model candidates (loaded independently)."""
    return [
        EmbeddingModelResponse(
            model_id=spec.model_id,
            expected_dimension=spec.expected_dimension,
            is_default=spec.model_id == DEFAULT_EMBEDDING_MODEL,
        )
        for spec in APPROVED_EMBEDDING_MODELS.values()
    ]


@router.post(
    "/lexical",
    response_model=RetrievalSearchResponse,
    status_code=status.HTTP_200_OK,
)
def search_lexical(
    request: LexicalSearchRequest,
    db: DatabaseSession,
) -> RetrievalSearchResponse:
    """Run independent SQLite FTS5 lexical retrieval."""
    try:
        data = lexical_search(db, query=request.query, top_k=request.top_k)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None
    return _to_response(data)


@router.post(
    "/dense",
    response_model=RetrievalSearchResponse,
    status_code=status.HTTP_200_OK,
)
def search_dense(
    request: DenseSearchRequest,
    db: DatabaseSession,
    embedder_factory: EmbedderFactory,
) -> RetrievalSearchResponse:
    """Run independent NumPy cosine-similarity dense retrieval."""
    try:
        spec = validate_model_id(request.model_id)
        chunking_config_id = build_chunking_config_id(
            target_tokens=request.target_tokens
        )
        embedder = embedder_factory(spec.model_id, request.model_revision)
        data = dense_search(
            db,
            query=request.query,
            embedder=embedder,
            top_k=request.top_k,
            chunking_config_id=chunking_config_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None
    except MissingEmbeddingIndexError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    return _to_response(data)
