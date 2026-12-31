import json

import httpx
import pytest

from app.llm.client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaHTTPError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from app.llm.config import AssistantSettings


def settings() -> AssistantSettings:
    return AssistantSettings(
        ollama_base_url="http://ollama.test:11434",
        model_name="test-model:small",
        request_timeout_seconds=2,
        num_ctx=1024,
        num_predict=64,
        temperature=0,
    )


def test_ollama_client_parses_non_streaming_chat_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://ollama.test:11434/api/chat"
        payload = json.loads(request.content)
        assert payload["model"] == "test-model:small"
        assert payload["stream"] is False
        assert payload["options"] == {
            "num_ctx": 1024,
            "num_predict": 64,
            "temperature": 0,
        }
        return httpx.Response(
            200,
            json={
                "model": "test-model:small",
                "message": {"role": "assistant", "content": "  Supported answer.  "},
                "done": True,
                "prompt_eval_count": 21,
                "eval_count": 7,
            },
        )

    client = OllamaClient(settings(), transport=httpx.MockTransport(handler))

    result = client.generate(
        [{"role": "user", "content": "question with evidence"}]
    )

    assert result.content == "Supported answer."
    assert result.prompt_eval_count == 21
    assert result.eval_count == 7


def test_ollama_client_translates_connection_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("unavailable", request=request)

    client = OllamaClient(settings(), transport=httpx.MockTransport(handler))

    with pytest.raises(OllamaConnectionError):
        client.generate([{"role": "user", "content": "question"}])


def test_ollama_client_translates_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    client = OllamaClient(settings(), transport=httpx.MockTransport(handler))

    with pytest.raises(OllamaTimeoutError):
        client.generate([{"role": "user", "content": "question"}])


def test_ollama_client_rejects_non_success_response() -> None:
    client = OllamaClient(
        settings(),
        transport=httpx.MockTransport(
            lambda request: httpx.Response(500, text="internal details")
        ),
    )

    with pytest.raises(OllamaHTTPError) as error:
        client.generate([{"role": "user", "content": "question"}])

    assert error.value.status_code == 500
    assert "internal details" not in str(error.value)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not-json"),
        httpx.Response(200, json={"done": True}),
        httpx.Response(200, json={"message": {"content": 12}}),
        httpx.Response(200, json={"message": {"content": "  "}}),
    ],
)
def test_ollama_client_rejects_malformed_response(
    response: httpx.Response,
) -> None:
    client = OllamaClient(
        settings(),
        transport=httpx.MockTransport(lambda request: response),
    )

    with pytest.raises(OllamaResponseError):
        client.generate([{"role": "user", "content": "question"}])
