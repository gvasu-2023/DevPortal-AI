import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client() -> TestClient:
    """Provide an API client backed by an isolated test database."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()


def sample_service() -> dict:
    """Return valid sample service data."""
    return {
        "name": "Payment Service",
        "owner": "Platform Team",
        "repository_url": "https://github.com/example/payment-service",
        "technology_stack": "Python, FastAPI",
        "status": "active",
        "documentation_url": "https://docs.example.com/payment-service",
    }


def test_list_services_returns_empty_list(client: TestClient) -> None:
    response = client.get("/services")

    assert response.status_code == 200
    assert response.json() == []


def test_create_service_returns_created_service(client: TestClient) -> None:
    response = client.post("/services", json=sample_service())

    assert response.status_code == 201
    assert response.json()["name"] == "Payment Service"
    assert response.json()["owner"] == "Platform Team"
    assert response.json()["technology_stack"] == "Python, FastAPI"
    assert response.json()["status"] == "active"
    assert response.json()["id"] > 0
    assert response.json()["created_at"] is not None


def test_list_services_returns_registered_services(
    client: TestClient,
) -> None:
    client.post("/services", json=sample_service())

    response = client.get("/services")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Payment Service"


def test_get_service_returns_service_by_id(client: TestClient) -> None:
    created = client.post("/services", json=sample_service())
    service_id = created.json()["id"]

    response = client.get(f"/services/{service_id}")

    assert response.status_code == 200
    assert response.json()["id"] == service_id
    assert response.json()["name"] == "Payment Service"


def test_get_service_returns_404_for_missing_id(
    client: TestClient,
) -> None:
    response = client.get("/services/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Service not found."


def test_create_service_rejects_duplicate_name(
    client: TestClient,
) -> None:
    client.post("/services", json=sample_service())

    response = client.post("/services", json=sample_service())

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "A service with this name already exists."
    )


def test_update_service_replaces_service_details(
    client: TestClient,
) -> None:
    created = client.post("/services", json=sample_service())
    service_id = created.json()["id"]

    updated_data = {
        "name": "Updated Payment Service",
        "owner": "Backend Team",
        "repository_url": "https://github.com/example/updated-payment",
        "technology_stack": "Python, FastAPI, SQLAlchemy",
        "status": "maintenance",
        "documentation_url": "https://docs.example.com/updated-payment",
    }

    response = client.put(
        f"/services/{service_id}",
        json=updated_data,
    )

    assert response.status_code == 200
    assert response.json()["id"] == service_id
    assert response.json()["name"] == "Updated Payment Service"
    assert response.json()["owner"] == "Backend Team"
    assert response.json()["status"] == "maintenance"


def test_update_service_returns_404_for_missing_id(
    client: TestClient,
) -> None:
    response = client.put(
        "/services/999",
        json=sample_service(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Service not found."


def test_update_service_rejects_duplicate_name(
    client: TestClient,
) -> None:
    first = sample_service()
    second = sample_service()
    second["name"] = "Inventory Service"

    client.post("/services", json=first)
    second_created = client.post("/services", json=second)

    response = client.put(
        f"/services/{second_created.json()['id']}",
        json=first,
    )

    assert response.status_code == 409


def test_create_service_rejects_empty_required_field(
    client: TestClient,
) -> None:
    invalid_data = sample_service()
    invalid_data["name"] = "   "

    response = client.post("/services", json=invalid_data)

    assert response.status_code == 422


def test_create_service_rejects_unsupported_url_scheme(
    client: TestClient,
) -> None:
    invalid_data = sample_service()
    invalid_data["repository_url"] = "ftp://example.com/repository"

    response = client.post("/services", json=invalid_data)

    assert response.status_code == 422