from collections.abc import Iterator
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.generator import generate_project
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


def _generate(tmp_path: Path, service_name: str = "payments-api") -> Path:
    generate_project(
        output_base=tmp_path,
        service_name=service_name,
        owner="Payments Team",
        description="Manages payment intents.",
        python_version="3.12",
    )
    return tmp_path / service_name


def test_list_scorecard_checks_returns_six_checks(client: TestClient) -> None:
    response = client.get("/scorecards/checks")

    assert response.status_code == 200
    checks = response.json()
    assert [item["check_id"] for item in checks] == [
        "readme_present",
        "tests_present",
        "dockerfile_present",
        "ci_workflow_present",
        "dependency_manifest_present",
        "basic_secret_hygiene",
    ]
    assert all(item["name"] and item["description"] for item in checks)


def test_evaluate_generated_project_returns_all_passed(
    client: TestClient,
    tmp_path: Path,
) -> None:
    _generate(tmp_path)

    response = client.post("/scorecards/evaluate", json={"service_name": "payments-api"})

    assert response.status_code == 200
    data = response.json()
    assert data["project_name"] == "payments-api"
    assert data["passed_count"] == 6
    assert data["total_count"] == 6
    assert data["all_passed"] is True
    assert len(data["checks"]) == 6
    assert "not a comprehensive security audit" in data["disclaimer"]


def test_evaluate_returns_failed_checks_without_failing_the_request(
    client: TestClient,
    tmp_path: Path,
) -> None:
    project_dir = _generate(tmp_path)
    (project_dir / "Dockerfile").unlink()

    response = client.post("/scorecards/evaluate", json={"service_name": "payments-api"})

    assert response.status_code == 200
    data = response.json()
    assert data["all_passed"] is False
    assert data["passed_count"] == 5
    dockerfile = next(item for item in data["checks"] if item["check_id"] == "dockerfile_present")
    assert dockerfile["passed"] is False
    assert dockerfile["reason"] == "Dockerfile is missing."


def test_evaluate_returns_404_when_project_directory_is_missing(client: TestClient) -> None:
    response = client.post("/scorecards/evaluate", json={"service_name": "missing-api"})

    assert response.status_code == 404


@pytest.mark.parametrize(
    "service_name",
    ["../escape", "con", "Bad_Name"],
)
def test_evaluate_returns_422_for_unsafe_service_names(
    client: TestClient,
    service_name: str,
) -> None:
    response = client.post("/scorecards/evaluate", json={"service_name": service_name})

    assert response.status_code == 422


def test_evaluate_rejects_filesystem_path_payload(client: TestClient) -> None:
    response = client.post(
        "/scorecards/evaluate",
        json={"project_path": "C:/Windows/System32"},
    )

    assert response.status_code == 422


def test_evaluate_returns_422_for_symlinked_project(
    client: TestClient,
    tmp_path: Path,
) -> None:
    outside = tmp_path / "outside-project"
    outside.mkdir()
    link = tmp_path / "linked-api"
    try:
        os.symlink(outside, link, target_is_directory=True)
    except OSError:
        pytest.skip("Creating a directory symlink is not permitted in this environment.")

    response = client.post("/scorecards/evaluate", json={"service_name": "linked-api"})

    assert response.status_code == 422
