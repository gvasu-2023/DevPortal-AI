"""Environment-backed Ollama and evidence-budget configuration."""

from dataclasses import dataclass
import os
from urllib.parse import urlsplit


DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "llama3.2:3b"


class AssistantConfigurationError(ValueError):
    """Raised when assistant environment configuration is invalid."""


@dataclass(frozen=True)
class AssistantSettings:
    """Runtime configuration for local generation and bounded evidence."""

    ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL
    model_name: str = DEFAULT_OLLAMA_MODEL
    request_timeout_seconds: float = 120.0
    num_ctx: int = 4096
    num_predict: int = 384
    temperature: float = 0.1
    max_evidence_chunks: int = 5
    max_evidence_chars: int = 12000

    def __post_init__(self) -> None:
        base_url = self.ollama_base_url.strip().rstrip("/")
        try:
            parsed_url = urlsplit(base_url)
            hostname = parsed_url.hostname
        except ValueError:
            raise AssistantConfigurationError(
                "OLLAMA_BASE_URL must be a valid HTTP(S) URL."
            ) from None

        if (
            parsed_url.scheme not in {"http", "https"}
            or not hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise AssistantConfigurationError(
                "OLLAMA_BASE_URL must be an HTTP(S) URL without credentials, "
                "query parameters, or a fragment."
            )
        if not self.model_name.strip():
            raise AssistantConfigurationError("OLLAMA_MODEL must not be empty.")
        if not 0 < self.request_timeout_seconds <= 600:
            raise AssistantConfigurationError(
                "OLLAMA_REQUEST_TIMEOUT_SECONDS must be between 0 and 600."
            )
        if not 512 <= self.num_ctx <= 32768:
            raise AssistantConfigurationError(
                "OLLAMA_NUM_CTX must be between 512 and 32768."
            )
        if not 1 <= self.num_predict <= 8192:
            raise AssistantConfigurationError(
                "OLLAMA_NUM_PREDICT must be between 1 and 8192."
            )
        if not 0 <= self.temperature <= 2:
            raise AssistantConfigurationError(
                "OLLAMA_TEMPERATURE must be between 0 and 2."
            )
        if not 1 <= self.max_evidence_chunks <= 50:
            raise AssistantConfigurationError(
                "ASSISTANT_MAX_EVIDENCE_CHUNKS must be between 1 and 50."
            )
        if not 256 <= self.max_evidence_chars <= 100000:
            raise AssistantConfigurationError(
                "ASSISTANT_MAX_EVIDENCE_CHARS must be between 256 and 100000."
            )

        object.__setattr__(self, "ollama_base_url", base_url)
        object.__setattr__(self, "model_name", self.model_name.strip())

    @classmethod
    def from_env(cls) -> "AssistantSettings":
        """Load validated settings from environment variables."""
        try:
            return cls(
                ollama_base_url=os.getenv(
                    "OLLAMA_BASE_URL",
                    DEFAULT_OLLAMA_BASE_URL,
                ),
                model_name=os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL),
                request_timeout_seconds=float(
                    os.getenv("OLLAMA_REQUEST_TIMEOUT_SECONDS", "120")
                ),
                num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "4096")),
                num_predict=int(os.getenv("OLLAMA_NUM_PREDICT", "384")),
                temperature=float(os.getenv("OLLAMA_TEMPERATURE", "0.1")),
                max_evidence_chunks=int(
                    os.getenv("ASSISTANT_MAX_EVIDENCE_CHUNKS", "5")
                ),
                max_evidence_chars=int(
                    os.getenv("ASSISTANT_MAX_EVIDENCE_CHARS", "12000")
                ),
            )
        except (TypeError, ValueError, OverflowError) as exc:
            if isinstance(exc, AssistantConfigurationError):
                raise
            raise AssistantConfigurationError(
                "Assistant environment configuration is invalid."
            ) from None

    @property
    def generation_options(self) -> dict[str, int | float]:
        """Return the deterministic, bounded Ollama generation options."""
        return {
            "num_ctx": self.num_ctx,
            "num_predict": self.num_predict,
            "temperature": self.temperature,
        }
