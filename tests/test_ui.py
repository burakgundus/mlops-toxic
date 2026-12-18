"""Serving and isolation contracts for the local browser workspace."""

from fastapi.testclient import TestClient

from src.api.main import app


def test_turkish_batch_order_and_limits() -> None:
    client = TestClient(app)
    path = "/predict/tr/batch"
    pair = [{"text": "Teşekkürler."}, {"text": "Sen tam bir aptalsın."}]
    expected = [client.post("/predict/tr", json=item).json() for item in pair]
    assert client.post(path, json={"comments": pair * 50}).json()["results"] == expected * 50
    for invalid in ([], pair * 51):
        assert client.post(path, json={"comments": invalid}).status_code == 422
    assert client.post(path, json={"comments": pair + [{"text": "  "}]}).status_code == 400


def test_turkish_panel_serves_the_trained_binary_pilot() -> None:
    client = TestClient(app)
    assert 'id="tr-form"' in client.get("/").text
    assert "/predict/tr" in client.get("/ui-assets/turkish.js").text
    for text in ("Yardımın için teşekkürler.", "Sen tam bir aptalsın."):
        response = client.post("/predict/tr", json={"text": text})
        assert response.status_code == 200
        result = response.json()
        assert set(result) == {"offensive_score", "threshold", "flagged"}
        assert 0 <= result["offensive_score"] <= 1
        assert 0.5336 < result["threshold"] < 0.5337
        assert result["flagged"] == (result["offensive_score"] >= result["threshold"])
    assert client.post("/predict/tr", json={"text": "  "}).status_code == 400
    assert client.post("/predict/tr", json={"text": "x" * 20001}).status_code == 422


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
