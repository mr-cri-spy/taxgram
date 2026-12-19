from taxgram.graph_seed import build_form1040_candidate_graph
from taxgram.models import VerificationStatus


def test_form1040_candidate_graph_is_provenance_complete_and_unreviewed() -> None:
    graph = build_form1040_candidate_graph()
    assert len(graph.nodes) == 210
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
