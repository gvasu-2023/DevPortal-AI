
"""Configurable CPU embedding abstraction for DevPortal AI RAG.

Approved benchmark candidates (never loaded simultaneously):
- sentence-transformers/all-MiniLM-L6-v2 (384 dimensions)
- BAAI/bge-small-en-v1.5 (384 dimensions)

Unit tests use DeterministicFakeEmbedder so ordinary tests do not require
network access or large model downloads.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import gc
import hashlib
import re
import threading

import numpy as np


CANDIDATE_MINILM = "sentence-transformers/all-MiniLM-L6-v2"
CANDIDATE_BGE_SMALL = "BAAI/bge-small-en-v1.5"
DEFAULT_EMBEDDING_MODEL = CANDIDATE_MINILM


class ModelUnavailableError(RuntimeError):
    """Raised when a requested real embedding model cannot be loaded."""


@dataclass(frozen=True)
class EmbeddingModelSpec:
    """Metadata for an approved embedding model candidate."""

    model_id: str
    expected_dimension: int
    query_prefix: str = ""


APPROVED_EMBEDDING_MODELS: dict[str, EmbeddingModelSpec] = {
    CANDIDATE_MINILM: EmbeddingModelSpec(
        model_id=CANDIDATE_MINILM,
        expected_dimension=384,
        query_prefix="",
    ),
    CANDIDATE_BGE_SMALL: EmbeddingModelSpec(
        model_id=CANDIDATE_BGE_SMALL,
        expected_dimension=384,
        query_prefix=(
            "Represent this sentence for searching relevant passages: "
        ),
    ),
}


# Single-slot cache keyed by (model_id, model_revision).
# Only one real embedding model is intentionally retained at a time.
_SINGLE_MODEL_CACHE_KEY: tuple[str, str] | None = None
_SINGLE_MODEL_CACHE_INSTANCE: object | None = None

# RLock is required because _load() and clear_model_cache() can acquire
# the same lock while an embedding operation already holds it.
_MODEL_CACHE_LOCK = threading.RLock()


def clear_model_cache() -> None:
    """Release the cached SentenceTransformer model safely."""
    global _SINGLE_MODEL_CACHE_KEY, _SINGLE_MODEL_CACHE_INSTANCE

    with _MODEL_CACHE_LOCK:
        _SINGLE_MODEL_CACHE_KEY = None
        _SINGLE_MODEL_CACHE_INSTANCE = None
        gc.collect()


def validate_model_id(model_id: str) -> EmbeddingModelSpec:
    """Validate that model_id is one of the approved candidates."""
    cleaned = (model_id or "").strip()
    spec = APPROVED_EMBEDDING_MODELS.get(cleaned)

    if spec is None:
        allowed = ", ".join(sorted(APPROVED_EMBEDDING_MODELS))
        raise ValueError(
            f"Unsupported embedding model '{cleaned}'. "
            f"Approved models: {allowed}."
        )

    return spec


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize a 1D or 2D float32 array without dividing by zero."""
    arr = np.asarray(vectors, dtype="<f4")

    if not np.all(np.isfinite(arr)):
        raise ValueError("Vector contains NaN or infinite values.")

    if arr.ndim == 1:
        norm = float(np.linalg.norm(arr))

        if norm > 0.0:
            return (arr / norm).astype("<f4", copy=False)

        return arr

    if arr.ndim == 2:
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        safe_norms = np.where(norms > 0.0, norms, 1.0)

        return (arr / safe_norms).astype("<f4", copy=False)

    raise ValueError(f"Expected 1D or 2D array, got shape {arr.shape}.")


def validate_embedding_matrix(
    matrix: np.ndarray,
    *,
    expected_count: int,
    expected_dimension: int,
    require_normalized: bool = True,
) -> np.ndarray:
    """Validate embedding matrix shape, dtype, finiteness, and normalization."""
    arr = np.asarray(matrix, dtype="<f4")

    if arr.ndim != 2:
        raise ValueError(
            f"Expected 2D embedding matrix, got shape {arr.shape}."
        )

    if arr.shape != (expected_count, expected_dimension):
        raise ValueError(
            f"Embedding dimension mismatch: expected "
            f"({expected_count}, {expected_dimension}), got {arr.shape}."
        )

    if not np.all(np.isfinite(arr)):
        raise ValueError(
            "Embedding matrix contains NaN or infinite values."
        )

    if require_normalized and expected_count > 0:
        norms = np.linalg.norm(arr, axis=1)
        non_zero = norms > 0.0

        if np.any(non_zero) and not np.allclose(
            norms[non_zero],
            1.0,
            atol=1e-3,
        ):
            raise ValueError(
                "Embedding matrix contains non-normalized vectors."
            )

    return arr


def vector_to_blob(
    vector: np.ndarray,
    expected_dimension: int,
    *,
    require_normalized: bool = True,
) -> bytes:
    """Serialize a 1D embedding vector to little-endian float32 bytes."""
    arr = np.asarray(vector, dtype="<f4")

    if arr.shape != (expected_dimension,):
        raise ValueError(
            f"Expected vector shape ({expected_dimension},), "
            f"got {arr.shape}."
        )

    if not np.all(np.isfinite(arr)):
        raise ValueError("Vector contains NaN or infinite values.")

    if require_normalized:
        norm = float(np.linalg.norm(arr))

        if norm > 0.0 and not np.isclose(norm, 1.0, atol=1e-3):
            raise ValueError(
                "Vector must be L2-normalized before storage "
                f"(norm={norm:.6f})."
            )

    return arr.tobytes()



def blob_to_vector(blob: bytes, expected_dimension: int) -> np.ndarray:
    """Deserialize and validate an L2-normalized float32 embedding vector."""
    expected_bytes = expected_dimension * 4

    if len(blob) != expected_bytes:
        raise ValueError(
            f"Vector blob size mismatch: expected {expected_bytes} bytes "
            f"for dim={expected_dimension}, got {len(blob)}."
        )

    vec = np.frombuffer(blob, dtype="<f4").copy()

    if not np.all(np.isfinite(vec)):
        raise ValueError(
            "Deserialized vector contains NaN or infinite values."
        )

    norm = float(np.linalg.norm(vec))
    if not np.isclose(norm, 1.0, atol=1e-3):
        raise ValueError(
            "Deserialized vector must be L2-normalized "
            f"(norm={norm:.6f})."
        )

    return vec



class BaseEmbedder(ABC):
    """Abstract interface for single-model CPU embedding generation."""

    model_id: str
    model_revision: str
    dimension: int

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Return an L2-normalized (N, D) float32 matrix."""

    @abstractmethod
    def embed_query(self, query: str) -> np.ndarray:
        """Return an L2-normalized (D,) float32 vector."""


class DeterministicFakeEmbedder(BaseEmbedder):
    """Deterministic hashed bag-of-tokens embedder for offline unit tests.

    Produces reproducible L2-normalized float32 vectors where lexically
    similar texts have higher cosine similarity. Never downloads models.
    """

    _TOKEN_RE = re.compile(r"[a-z0-9]+")

    def __init__(
        self,
        model_id: str = CANDIDATE_MINILM,
        dimension: int | None = None,
        model_revision: str = "fake-deterministic-v1",
    ) -> None:
        spec = APPROVED_EMBEDDING_MODELS.get(model_id)

        if dimension is None:
            dimension = spec.expected_dimension if spec else 64

        if dimension <= 0:
            raise ValueError("dimension must be positive.")

        if not (model_revision or "").strip():
            raise ValueError("model_revision must be non-empty.")

        self.model_id = model_id
        self.model_revision = model_revision.strip()
        self.dimension = dimension

    def _encode_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dimension, dtype="<f4")
        tokens = self._TOKEN_RE.findall((text or "").lower())

        if not tokens:
            return vec

        for token in tokens:
            digest = hashlib.sha256(
                f"{self.model_id}:{self.model_revision}:{token}".encode(
                    "utf-8"
                )
            ).digest()

            bucket = (
                int.from_bytes(digest[:4], "little") % self.dimension
            )
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[bucket] += sign

        return l2_normalize(vec)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype="<f4")

        matrix = np.vstack(
            [self._encode_one(text) for text in texts]
        ).astype("<f4")

        return validate_embedding_matrix(
            matrix,
            expected_count=len(texts),
            expected_dimension=self.dimension,
            require_normalized=True,
        )

    def embed_query(self, query: str) -> np.ndarray:
        return l2_normalize(self._encode_one(query))


class SentenceTransformerEmbedder(BaseEmbedder):
    """Lazy-loading CPU SentenceTransformer wrapper with single-model caching."""

    def __init__(
        self,
        model_id: str = DEFAULT_EMBEDDING_MODEL,
        model_revision: str | None = None,
    ) -> None:
        spec = validate_model_id(model_id)

        self.model_id = spec.model_id
        self.model_revision = (
            (model_revision or "").strip() or "unspecified"
        )
        self.dimension = spec.expected_dimension
        self._query_prefix = spec.query_prefix

    def _load(self):
        """Load or retrieve the single cached model safely."""
        global _SINGLE_MODEL_CACHE_KEY, _SINGLE_MODEL_CACHE_INSTANCE

        with _MODEL_CACHE_LOCK:
            cache_key = (self.model_id, self.model_revision)

            if (
                _SINGLE_MODEL_CACHE_KEY == cache_key
                and _SINGLE_MODEL_CACHE_INSTANCE is not None
            ):
                return _SINGLE_MODEL_CACHE_INSTANCE

            # Release the previous model before loading another model.
            if _SINGLE_MODEL_CACHE_INSTANCE is not None:
                clear_model_cache()

            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise ModelUnavailableError(
                    "sentence-transformers is not installed in this "
                    "environment. Install the pinned dependency before "
                    "running real embeddings."
                ) from exc

            kwargs = {"device": "cpu"}

            if self.model_revision != "unspecified":
                kwargs["revision"] = self.model_revision

            try:
                model = SentenceTransformer(
                    self.model_id,
                    **kwargs,
                )
            except Exception as exc:
                raise ModelUnavailableError(
                    f"Failed to load embedding model '{self.model_id}' "
                    f"(revision='{self.model_revision}'): {exc}"
                ) from exc

            actual_dim = int(
                model.get_sentence_embedding_dimension()
            )

            if actual_dim != self.dimension:
                raise ValueError(
                    f"Model '{self.model_id}' reported dimension "
                    f"{actual_dim}, expected {self.dimension}."
                )

            _SINGLE_MODEL_CACHE_KEY = cache_key
            _SINGLE_MODEL_CACHE_INSTANCE = model

            return model

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype="<f4")

        with _MODEL_CACHE_LOCK:
            model = self._load()

            raw = model.encode(
                texts,
                batch_size=16,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

            matrix = l2_normalize(
                np.asarray(raw, dtype="<f4")
            )

            return validate_embedding_matrix(
                matrix,
                expected_count=len(texts),
                expected_dimension=self.dimension,
                require_normalized=True,
            )

    def embed_query(self, query: str) -> np.ndarray:
        with _MODEL_CACHE_LOCK:
            model = self._load()

            prepared = (
                f"{self._query_prefix}{query}"
                if self._query_prefix
                else query
            )

            raw = model.encode(
                [prepared],
                batch_size=1,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

            matrix = l2_normalize(
                np.asarray(raw, dtype="<f4")
            )

            validated = validate_embedding_matrix(
                matrix,
                expected_count=1,
                expected_dimension=self.dimension,
                require_normalized=True,
            )

            return validated[0]
