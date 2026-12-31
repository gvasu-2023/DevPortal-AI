"""Small non-streaming Ollama chat client."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import httpx

from app.llm.config import AssistantSettings


class OllamaError(Exception):
    """Base class for expected Ollama request failures."""


class OllamaConnectionError(OllamaError):
    """Raised when the Ollama service cannot be reached."""


class OllamaTimeoutError(OllamaError):
    """Raised when Ollama does not respond before the configured timeout."""


class OllamaHTTPError(OllamaError):
    """Raised when Ollama responds with a non-success status."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"Ollama returned HTTP {status_code}.")


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns an invalid chat response."""


@dataclass(frozen=True)
class OllamaGeneration:
    """Parsed content and optional usage counts from one Ollama response."""

    content: str
    prompt_eval_count: int | None = None
    eval_count: int | None = None


class OllamaClient:
    """Send one non-streaming chat request to the configured Ollama API."""

    def __init__(
        self,
        settings: AssistantSettings,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self._transport = transport

    def generate(
        self,
        messages: Sequence[Mapping[str, str]],
    ) -> OllamaGeneration:
        """Generate a chat response and translate transport/format failures."""
        payload = {
            "model": self.settings.model_name,
            "messages": list(messages),
            "stream": False,
            "options": self.settings.generation_options,
        }
        try:
            with httpx.Client(
                timeout=self.settings.request_timeout_seconds,
                transport=self._transport,
            ) as client:
                response = client.post(
                    f"{self.settings.ollama_base_url}/api/chat",
                    json=payload,
                )
        except httpx.TimeoutException:
            raise OllamaTimeoutError(
                "The local assistant model timed out."
            ) from None
        except httpx.RequestError:
            raise OllamaConnectionError(
                "The local assistant model could not be reached."
            ) from None

        if not response.is_success:
            raise OllamaHTTPError(response.status_code)

        try:
            body = response.json()
        except ValueError:
            raise OllamaResponseError(
                "The local assistant model returned invalid JSON."
            ) from None

        if not isinstance(body, dict):
            raise OllamaResponseError(
                "The local assistant model returned an invalid response."
            )

        message = body.get("message")
        if not isinstance(message, dict):
            raise OllamaResponseError(
                "The local assistant model response had no message."
            )

        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise OllamaResponseError(
                "The local assistant model response had no answer content."
            )

        return OllamaGeneration(
            content=content.strip(),
            prompt_eval_count=_optional_nonnegative_int(
                body.get("prompt_eval_count")
            ),
            eval_count=_optional_nonnegative_int(body.get("eval_count")),
        )


def _optional_nonnegative_int(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None
