from fastapi.testclient import TestClient

from taxgram.api import app


def test_health_endpoint() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "taxgram"


def test_candidate_graph_contains_extracted_form1040_nodes_and_edges() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    data = response.json()
    assert len(data["nodes"]) == 344
    assert len(data["edges"]) > 71
    assert all(edge["verification_status"] == "extracted" for edge in data["edges"])


def test_unknown_graph_node_returns_404() -> None:
    response = TestClient(app).get("/v1/graph/not-present/upstream")
    assert response.status_code == 404


def test_graph_traversal_excludes_unreviewed_edges_by_default() -> None:
    response = TestClient(app).get("/v1/graph/form1040:2025:line:9/upstream?tax_year=2025")
    assert response.status_code == 200
    assert response.json()["edges"] == []


def test_graph_exploration_can_include_unreviewed_candidate_edges() -> None:
    response = TestClient(app).get("/v1/graph/form1040:2025:line:9/upstream?tax_year=2025&include_unreviewed=true")
    assert response.status_code == 200
    assert response.json()["edges"]


def test_2025_source_candidates_endpoint_returns_unverified_candidates() -> None:
    response = TestClient(app).get("/v1/sources/candidates?tax_year=2025")
    assert response.status_code == 200
    data = response.json()
    assert data["tax_year"] == 2025
    assert len(data["sources"]) == 12
    assert sum(item["category"] == "schedule" for item in data["sources"]) == 10
    assert all(item["verification_status"] == "discovered" for item in data["sources"])


def test_unsupported_source_catalogue_tax_year_returns_404() -> None:
    response = TestClient(app).get("/v1/sources/candidates?tax_year=2024")
    assert response.status_code == 404


def test_2025_form_1040_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/1040/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 189
    line_9 = next(field for field in data["fields"] if field["line_code"] == "9")
    assert set(line_9["dependencies"]) == {"1z", "2b", "3b", "4b", "5b", "6b", "7a", "8"}


def test_2025_tax_ontology_exposes_source_scoped_extracted_concepts() -> None:
    response = TestClient(app).get("/v1/ontology/2025")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "extracted_not_reviewed"
    assert len(data["concepts"]) == 21
    assert all(concept["source_ids"] for concept in data["concepts"])


def test_2025_schedule1_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-1/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 71
    line_10 = next(field for field in data["fields"] if field["line_code"] == "10")
    assert set(line_10["dependencies"]) == {"1", "2a", "3", "4", "5", "6", "7", "9"}


def test_schedule1_output_lines_are_connected_to_form1040_fields() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    edges = response.json()["edges"]
    mappings = [edge for edge in edges if edge["relationship"] == "POPULATES_FIELD"]
    assert {(edge["source"], edge["target"]) for edge in mappings} == {
        ("schedule1:2025:line:10", "form1040:2025:line:8"),
        ("schedule1:2025:line:26", "form1040:2025:line:10"),
    }


def test_2025_schedule2_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-2/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 60
    line_3 = next(field for field in data["fields"] if field["line_code"] == "3")
    assert line_3["dependencies"] == ["1z", "2"]


def test_schedule2_output_lines_are_connected_to_form1040_fields() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    assert {(edge["source"], edge["target"]) for edge in mappings} == {
        ("schedule1:2025:line:10", "form1040:2025:line:8"),
        ("schedule1:2025:line:26", "form1040:2025:line:10"),
        ("schedule2:2025:line:3", "form1040:2025:line:17"),
        ("schedule2:2025:line:21", "form1040:2025:line:23"),
    }
