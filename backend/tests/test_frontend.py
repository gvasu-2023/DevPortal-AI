from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_serves_frontend_html() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "DevPortal AI" in body
    assert "Service Catalog" in body
    assert 'href="/static/styles.css"' in body
    assert 'src="/static/app.js"' in body
    assert 'id="service-list"' in body
    assert 'id="service-form"' in body


def test_static_css_is_served() -> None:
    response = client.get("/static/styles.css")

    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
    assert ".catalog-layout" in response.text


def test_static_js_is_served() -> None:
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "/services" in response.text
    assert "innerHTML" not in response.text
