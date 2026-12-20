from taxgram.graph_seed import build_form1040_candidate_graph
from taxgram.models import VerificationStatus


def test_form1040_candidate_graph_is_provenance_complete_and_unreviewed() -> None:
    graph = build_form1040_candidate_graph()
    assert len(graph.nodes) == 893
    assert len(graph.edges) > 71
    assert graph.validate() == []
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in graph.edges)


def test_candidate_dependencies_are_visible_only_when_explicitly_requested() -> None:
    graph = build_form1040_candidate_graph()
    target = "form1040:2025:line:9"
    reviewed_only = graph.upstream(target, tax_year=2025)
    candidates = graph.upstream(target, tax_year=2025, include_unreviewed=True)
    assert reviewed_only.edges == ()
    assert len(candidates.edges) > 0


def test_2025_ontology_is_source_backed_and_tax_year_scoped() -> None:
    from taxgram.ontology import build_2025_form1040_ontology

    ontology = build_2025_form1040_ontology()
    assert ontology.validate() == []
    assert len(ontology.concepts) == 21
    assert all(concept.tax_years == (2025,) for concept in ontology.concepts)
    assert all(concept.status is VerificationStatus.EXTRACTED for concept in ontology.concepts)


def test_schedule1_candidate_fields_and_cross_form_edges_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule1:2025:")]
    assert len(schedule_fields) == 71
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert len(mappings) == 20
    assert all(edge.source_ids for edge in mappings)
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule1a_candidate_fields_and_form1040_lineage_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule1a:2025:")]
    assert len(schedule_fields) == 52
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert ("schedule1a:2025:line:38", "form1040:2025:line:13b") in {
        (edge.source, edge.target) for edge in mappings
    }
    input_edges = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert ("form1040:2025:line:11b", "schedule1a:2025:line:1") in {
        (edge.source, edge.target) for edge in input_edges
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + input_edges)


def test_schedule2_candidate_fields_and_form1040_tax_mappings_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule2:2025:")]
    assert len(schedule_fields) == 61
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("schedule2:2025:line:3", "form1040:2025:line:17"),
        ("schedule2:2025:line:21", "form1040:2025:line:23"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule3_candidate_fields_and_form1040_credit_payment_mappings_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule3:2025:")]
    assert len(schedule_fields) == 35
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("schedule3:2025:line:8", "form1040:2025:line:20"),
        ("schedule3:2025:line:15", "form1040:2025:line:31"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule_a_candidate_fields_and_form1040_lineage_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedulea:2025:")]
    assert len(schedule_fields) == 30
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert ("schedulea:2025:line:17", "form1040:2025:line:12e") in {
        (edge.source, edge.target) for edge in mappings
    }
    input_edges = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert ("form1040:2025:line:11b", "schedulea:2025:line:2") in {
        (edge.source, edge.target) for edge in input_edges
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + input_edges)


def test_schedule_c_candidate_fields_and_schedule1_output_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedulec:2025:")]
    assert len(schedule_fields) == 71
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert ("schedulec:2025:line:31", "schedule1:2025:line:3") in {
        (edge.source, edge.target) for edge in mappings
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule_d_candidate_fields_and_form1040_lineage_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("scheduled:2025:")]
    assert len(schedule_fields) == 49
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("scheduled:2025:line:16", "form1040:2025:line:7a"),
        ("scheduled:2025:line:21", "form1040:2025:line:7a"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    input_edges = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert ("form1040:2025:line:3a", "scheduled:2025:line:22") in {
        (edge.source, edge.target) for edge in input_edges
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + input_edges)


def test_schedule_e_candidate_fields_and_schedule1_mapping_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedulee:2025:")]
    assert len(schedule_fields) == 147
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert ("schedulee:2025:line:41", "schedule1:2025:line:5") in {
        (edge.source, edge.target) for edge in mappings
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule_b_candidate_fields_and_form1040_mappings_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("scheduleb:2025:")]
    assert len(schedule_fields) == 12
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("scheduleb:2025:line:4", "form1040:2025:line:2b"),
        ("scheduleb:2025:line:6", "form1040:2025:line:3b"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings)


def test_schedule8812_fields_and_form1040_mappings_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule8812:2025:")]
    assert len(schedule_fields) == 33
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("schedule8812:2025:line:14", "form1040:2025:line:19"),
        ("schedule8812:2025:line:27", "form1040:2025:line:28"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    input_edges = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert ("form1040:2025:line:11a", "schedule8812:2025:line:1") in {
        (edge.source, edge.target) for edge in input_edges
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + input_edges)


def test_schedule_se_fields_and_schedule_outputs_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedule-se:2025:")]
    assert len(schedule_fields) == 25
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("schedule-se:2025:line:12", "schedule2:2025:line:4"),
        ("schedule-se:2025:line:13", "schedule1:2025:line:15"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    inputs = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert {
        ("schedulec:2025:line:31", "schedule-se:2025:line:2"),
        ("schedulec:2025:line:7", "schedule-se:2025:line:17"),
    }.issubset({(edge.source, edge.target) for edge in inputs})
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + inputs)


def test_schedule_f_fields_and_downstream_edges_are_provenance_backed() -> None:
    graph = build_form1040_candidate_graph()
    schedule_fields = [node for node in graph.nodes if node.node_id.startswith("schedulef:2025:")]
    assert len(schedule_fields) == 84
    mappings = [edge for edge in graph.edges if edge.relationship == "POPULATES_FIELD"]
    assert {
        ("schedulef:2025:line:34", "schedule1:2025:line:6"),
        ("schedulef:2025:line:34", "schedule-se:2025:line:1a"),
    }.issubset({(edge.source, edge.target) for edge in mappings})
    inputs = [edge for edge in graph.edges if edge.relationship == "INPUTS_FROM"]
    assert ("schedulef:2025:line:9", "schedule-se:2025:line:15") in {
        (edge.source, edge.target) for edge in inputs
    }
    assert all(edge.verification_status is VerificationStatus.EXTRACTED for edge in mappings + inputs)
