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
    assert len(data["nodes"]) == 894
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
    assert len(data["sources"]) == 14
    assert sum(item["category"] == "schedule" for item in data["sources"]) == 12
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
        ("schedule1a:2025:line:38", "form1040:2025:line:13b"),
        ("schedule2:2025:line:3", "form1040:2025:line:17"),
        ("schedule2:2025:line:21", "form1040:2025:line:23"),
        ("schedule3:2025:line:8", "form1040:2025:line:20"),
        ("schedule3:2025:line:15", "form1040:2025:line:31"),
        ("schedulea:2025:line:17", "form1040:2025:line:12e"),
        ("schedulec:2025:line:31", "schedule1:2025:line:3"),
        ("scheduled:2025:line:16", "form1040:2025:line:7a"),
        ("scheduled:2025:line:21", "form1040:2025:line:7a"),
        ("schedulee:2025:line:41", "schedule1:2025:line:5"),
        ("scheduleb:2025:line:4", "form1040:2025:line:2b"),
        ("scheduleb:2025:line:6", "form1040:2025:line:3b"),
        ("schedule8812:2025:line:14", "form1040:2025:line:19"),
        ("schedule8812:2025:line:27", "form1040:2025:line:28"),
        ("schedule-se:2025:line:12", "schedule2:2025:line:4"),
        ("schedule-se:2025:line:13", "schedule1:2025:line:15"),
        ("schedulef:2025:line:34", "schedule1:2025:line:6"),
        ("schedulef:2025:line:34", "schedule-se:2025:line:1a"),
    }


def test_2025_schedule1a_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-1a/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 52
    line_38 = next(field for field in data["fields"] if field["line_code"] == "38")
    assert set(line_38["dependencies"]) == {"13", "21", "30", "37"}


def test_schedule1a_output_is_connected_to_form1040_line_13b() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    assert ("schedule1a:2025:line:38", "form1040:2025:line:13b") in {
        (edge["source"], edge["target"]) for edge in mappings
    }


def test_2025_schedule2_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-2/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 62
    line_21 = next(field for field in data["fields"] if field["line_code"] == "21")
    assert set(line_21["dependencies"]) == {
        "4", "7", "8", "9", "11", "12", "13", "14", "15", "16", "18", "19"
    }


def test_schedule2_outputs_are_connected_to_form1040_tax_lines() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("schedule2:2025:line:3", "form1040:2025:line:17") in pairs
    assert ("schedule2:2025:line:21", "form1040:2025:line:23") in pairs


def test_2025_schedule3_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-3/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 35
    line_15 = next(field for field in data["fields"] if field["line_code"] == "15")
    assert set(line_15["dependencies"]) == {"9", "10", "11", "12", "14"}


def test_schedule3_outputs_are_connected_to_form1040_credit_and_payment_lines() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("schedule3:2025:line:8", "form1040:2025:line:20") in pairs
    assert ("schedule3:2025:line:15", "form1040:2025:line:31") in pairs


def test_2025_schedule_a_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-a/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 30
    line_17 = next(field for field in data["fields"] if field["line_code"] == "17")
    assert set(line_17["dependencies"]) == {"4", "7", "10", "14", "15", "16.amount"}


def test_schedule_a_itemized_deduction_is_connected_to_form1040_line_12e() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    assert ("schedulea:2025:line:17", "form1040:2025:line:12e") in {
        (edge["source"], edge["target"]) for edge in mappings
    }


def test_2025_schedule_c_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-c/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 71
    line_31 = next(field for field in data["fields"] if field["line_code"] == "31")
    assert set(line_31["dependencies"]) == {"29", "30"}


def test_schedule_c_net_profit_is_connected_to_schedule1_business_income() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    assert ("schedulec:2025:line:31", "schedule1:2025:line:3") in {
        (edge["source"], edge["target"]) for edge in mappings
    }


def test_2025_schedule_d_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-d/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 49
    line_16 = next(field for field in data["fields"] if field["line_code"] == "16")
    assert set(line_16["dependencies"]) == {"7", "15"}


def test_schedule_d_gain_loss_outputs_are_connected_to_form1040_line_7a() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("scheduled:2025:line:16", "form1040:2025:line:7a") in pairs
    assert ("scheduled:2025:line:21", "form1040:2025:line:7a") in pairs


def test_2025_schedule_e_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-e/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 147
    line_41 = next(field for field in data["fields"] if field["line_code"] == "41")
    assert set(line_41["dependencies"]) == {"26", "32", "37", "39", "40"}


def test_schedule_e_total_is_connected_to_schedule1_line_5() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    assert ("schedulee:2025:line:41", "schedule1:2025:line:5") in {
        (edge["source"], edge["target"]) for edge in mappings
    }


def test_2025_schedule_b_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-b/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 12
    line_4 = next(field for field in data["fields"] if field["line_code"] == "4")
    assert set(line_4["dependencies"]) == {"2", "3"}


def test_schedule_b_interest_and_dividend_totals_feed_form1040() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("scheduleb:2025:line:4", "form1040:2025:line:2b") in pairs
    assert ("scheduleb:2025:line:6", "form1040:2025:line:3b") in pairs


def test_2025_schedule8812_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-8812/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 33
    line_27 = next(field for field in data["fields"] if field["line_code"] == "27")
    assert set(line_27["dependencies"]) == {"17", "26"}


def test_schedule8812_child_and_additional_credit_outputs_feed_form1040() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("schedule8812:2025:line:14", "form1040:2025:line:19") in pairs
    assert ("schedule8812:2025:line:27", "form1040:2025:line:28") in pairs


def test_2025_schedule_se_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-se/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 25
    line_12 = next(field for field in data["fields"] if field["line_code"] == "12")
    assert set(line_12["dependencies"]) == {"10", "11"}


def test_schedule_se_outputs_feed_schedule2_and_schedule1() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("schedule-se:2025:line:12", "schedule2:2025:line:4") in pairs
    assert ("schedule-se:2025:line:13", "schedule1:2025:line:15") in pairs


def test_2025_schedule_f_field_catalog_is_extracted_and_valid() -> None:
    response = TestClient(app).get("/v1/forms/schedule-f/2025/fields")
    assert response.status_code == 200
    data = response.json()
    assert data["catalog_status"] == "extracted_not_reviewed"
    assert len(data["fields"]) == 84
    line_34 = next(field for field in data["fields"] if field["line_code"] == "34")
    assert set(line_34["dependencies"]) == {"9", "33"}


def test_schedule_f_profit_flows_to_schedule1_and_schedule_se() -> None:
    response = TestClient(app).get("/v1/graph")
    assert response.status_code == 200
    mappings = [edge for edge in response.json()["edges"] if edge["relationship"] == "POPULATES_FIELD"]
    pairs = {(edge["source"], edge["target"]) for edge in mappings}
    assert ("schedulef:2025:line:34", "schedule1:2025:line:6") in pairs
    assert ("schedulef:2025:line:34", "schedule-se:2025:line:1a") in pairs


def test_graph_execution_plan_reports_unreviewed_candidate_blockers() -> None:
    response = TestClient(app).get("/v1/execution/plan/form1040:2025:line:9?tax_year=2025")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "blocked"
    assert data["execution_performed"] is False
    codes = {blocker["code"] for blocker in data["blockers"]}
    assert "unreviewed_field_catalog" in codes
    assert "unreviewed_source_definition" in codes
    assert "unreviewed_calculation_edge" in codes


def test_graph_execution_plan_returns_blockers_for_known_candidate() -> None:
    response = TestClient(app).get("/v1/execution/plan/form1040:2025:line:9?tax_year=2025")
    assert response.status_code == 200
    data = response.json()
    assert data["target"] == "form1040:2025:line:9"
    assert data["status"] == "blocked"
    assert data["execution_performed"] is False
    codes = {item["code"] for item in data["blockers"]}
    assert "unreviewed_field_catalog" in codes
    assert "unreviewed_source_definition" in codes
    assert "unreviewed_calculation_edge" in codes


def test_graph_execution_plan_returns_404_for_unknown_target() -> None:
    response = TestClient(app).get("/v1/execution/plan/not-a-tax-field")
    assert response.status_code == 404
