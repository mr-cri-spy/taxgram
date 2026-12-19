"""Minimal API surface for the first TaxGram vertical slice."""
from fastapi import FastAPI, HTTPException

from .forms import FORM1040_2025
from .graph import TaxKnowledgeGraph
from .source_catalog import candidate_irs_sources_2025

app = FastAPI(title="TaxGram", version="0.1.0", description="Source-backed US tax intelligence platform")
graph = TaxKnowledgeGraph()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "taxgram", "scope": "synthetic_or_empty_until_sources_are_verified"}


@app.get("/v1/graph")
def graph_snapshot() -> dict[str, list[dict[str, object]]]:
    return {
        "nodes": [{"id": n.node_id, "kind": n.kind, "label": n.label, "tax_year": n.tax_year,
                   "source_ids": list(n.source_ids)} for n in graph.nodes],
        "edges": [{"id": e.edge_id, "source": e.source, "target": e.target,
                   "relationship": e.relationship, "tax_year": e.tax_year,
                   "source_ids": list(e.source_ids)} for e in graph.edges],
    }


@app.get("/v1/graph/{node_id}/upstream")
def graph_upstream(node_id: str, tax_year: int | None = None) -> dict[str, object]:
    try:
        result = graph.upstream(node_id, tax_year=tax_year)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Graph node not found") from exc
    return {"target": result.target, "nodes": [n.node_id for n in result.nodes],
            "edges": [e.edge_id for e in result.edges], "missing_dependencies": list(result.missing_dependencies)}


@app.get("/v1/sources/candidates")
def source_candidates(tax_year: int = 2025) -> dict[str, object]:
    if tax_year != 2025:
        raise HTTPException(status_code=404, detail="No candidate source catalogue is registered for this tax year")
    sources = candidate_irs_sources_2025()
    return {
        "tax_year": tax_year,
        "sources": [
            {
                "source_id": source.source_id,
                "title": source.title,
                "uri": source.uri,
                "category": source.category,
                "tax_years": list(source.tax_years),
                "verification_status": source.verification_status.value,
                "content_sha256": source.content_sha256,
            }
            for source in sources
        ],
    }


@app.get("/v1/forms/1040/2025/fields")
def form_1040_2025_fields() -> dict[str, object]:
    errors = FORM1040_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": FORM1040_2025.form_id,
        "tax_year": FORM1040_2025.tax_year,
        "source_id": FORM1040_2025.source_id,
        "source_url": FORM1040_2025.source_url,
        "catalog_status": "extracted_not_reviewed",
        "fields": [
            {
                "field_id": field.field_id,
                "line_code": field.line_code,
                "label": field.label,
                "page": field.page,
                "data_type": field.data_type.value,
                "external_references": list(field.external_references),
                "dependencies": list(field.dependencies),
                "operation": field.operation,
                "status": field.status.value,
            }
            for field in FORM1040_2025.fields
        ],
    }
