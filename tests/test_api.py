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


def test_2025_source_candidates_endpoint_returns_unverified_candidates() -> None:
    response = TestClient(app).get("/v1/sources/candidates?tax_year=2025")
    assert response.status_code == 200
    data = response.json()
    assert data["tax_year"] == 2025
    assert len(data["sources"]) == 2
    assert all(item["verification_status"] == "discovered" for item in data["sources"])


def test_unsupported_source_catalogue_tax_year_returns_404() -> None:
    response = TestClient(app).get("/v1/sources/candidates?tax_year=2024")
    assert response.status_code == 404


def test_2025_form_1040_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/1040/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 71
    line_9 = next(field for field in data["fields"] if field["line_code"] == "9")
    assert set(line_9["dependencies"]) == {"1z", "2b", "3b", "4b", "5b", "6b", "7a", "8"}
