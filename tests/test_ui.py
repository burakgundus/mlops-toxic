"""Serving and isolation contracts for the local browser workspace."""

from fastapi.testclient import TestClient

from src.api.main import app


def test_ui_and_assets_available_even_before_model_is_ready() -> None:
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'lang="tr"' in response.text
    assert "connect-src 'self'" in response.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert client.get("/ui-assets/app.js").status_code == 200
    assert client.get("/ui-assets/styles.css").status_code == 200


def test_static_assets_cannot_expose_source_files() -> None:
    client = TestClient(app)
    assert client.get("/ui-assets/%2e%2e/main.py").status_code == 404
    assert client.get("/ui-assets/main.py").status_code == 404
    assert client.get("/docs").status_code == 200
    assert "/predict/batch" in client.get("/openapi.json").json()["paths"]
