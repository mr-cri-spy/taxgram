"""Build an extracted, unreviewed graph snapshot from the 2025 Form 1040 catalog."""
from .forms import FORM1040_2025
from .graph import TaxKnowledgeGraph
from .models import TaxEdge, TaxNode, VerificationStatus


def build_form1040_candidate_graph() -> TaxKnowledgeGraph:
    catalog = FORM1040_2025
    errors = catalog.validate()
    if errors:
        raise ValueError(f"cannot build candidate graph from invalid form catalog: {errors}")

    graph = TaxKnowledgeGraph()
    source_node_id = f"source:{catalog.source_id}"
    graph.add_node(TaxNode(
        node_id=source_node_id,
        kind="IRS_Source",
        label="Form 1040 (2025)",
        tax_year=2025,
        source_ids=(catalog.source_id,),
        attributes={"url": catalog.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    for field in catalog.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:source-defines:{field.line_code}",
            source=source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in catalog.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:dependency:{dependency}-to-{field.line_code}",
                source=catalog.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(field.source_id,),
                verification_status=VerificationStatus.EXTRACTED,
            ))
    return graph
