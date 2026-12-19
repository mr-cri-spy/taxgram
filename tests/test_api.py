from fastapi.testclient import TestClient

from taxgram.api import app


def test_health_endpoint() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "taxgram"


def test_empty_graph_endpoint_is_explicitly_empty() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    assert response.json() == {"nodes": [], "edges": []}


def test_unknown_graph_node_returns_404() -> None:
    response = TestClient(app).get("/v1/graph/not-present/upstream")
    assert response.status_code == 404
