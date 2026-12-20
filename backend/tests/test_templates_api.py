from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.generator import REQUIRED_FILES
from app.main import app
from app.routers.templates import get_output_base_dir


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide an API client with an isolated temporary output directory."""
    app.dependency_overrides[get_output_base_dir] = lambda: tmp_path
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_output_base_dir, None)


def test_list_templates_returns_fastapi_service(client: TestClient) -> None:
    response = client.get("/templates")

    assert response.status_code == 200
    templates = response.json()
    assert len(templates) == 1
    assert templates[0]["template_id"] == "fastapi-service"
    assert templates[0]["generated_files"] == list(REQUIRED_FILES)
    assert "3.12" in templates[0]["allowed_python_versions"]


def test_generate_project_endpoint_returns_201_and_valid_report(
    client: TestClient,
    tmp_path: Path,
) -> None:
    payload = {
        "template_id": "fastapi-service",
        "service_name": "payments-api",
        "owner": "Payments Team",
        "description": "Manages payment intents.",
        "python_version": "3.12",
    }

    response = client.post("/templates/generate", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["template_id"] == "fastapi-service"
    assert data["service_name"] == "payments-api"
    assert data["owner"] == "Payments Team"
    assert data["description"] == "Manages payment intents."
    assert data["python_version"] == "3.12"
    assert data["files"] == list(REQUIRED_FILES)
    assert data["validation"]["valid"] is True
    assert all(check["passed"] for check in data["validation"]["checks"])
    assert (tmp_path / "payments-api" / "app" / "main.py").is_file()


def test_generate_project_endpoint_returns_404_for_unknown_template(
    client: TestClient,
) -> None:
    response = client.post(
        "/templates/generate",
        json={
            "template_id": "does-not-exist",
            "service_name": "sample-api",
            "owner": "Platform Team",
        },
    )

    assert response.status_code == 404


def test_generate_project_endpoint_returns_409_for_existing_directory(
    client: TestClient,
    tmp_path: Path,
) -> None:
    (tmp_path / "duplicate-api").mkdir()

    response = client.post(
        "/templates/generate",
        json={
            "template_id": "fastapi-service",
            "service_name": "duplicate-api",
            "owner": "Platform Team",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {
            "template_id": "fastapi-service",
            "service_name": "../escape",
            "owner": "Platform Team",
        },
        {
            "template_id": "fastapi-service",
            "service_name": "con",
            "owner": "Platform Team",
        },
        {
            "template_id": "fastapi-service",
            "service_name": "valid-api",
            "owner": "   ",
        },
        {
            "template_id": "fastapi-service",
            "service_name": "valid-api",
            "owner": "Platform Team",
            "python_version": "2.7",
        },
    ],
)
def test_generate_project_endpoint_returns_422_for_invalid_input(
    client: TestClient,
    payload: dict[str, str],
) -> None:
    response = client.post("/templates/generate", json=payload)

    assert response.status_code == 422
