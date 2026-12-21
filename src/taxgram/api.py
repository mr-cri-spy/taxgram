"""Minimal API surface for the first TaxGram vertical slice."""
import os
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from pypdf.errors import PdfReadError

from .auth_dependencies import require_authenticated_principal
from .authorization import AuthorizationError, TaxGramRole, require_taxpayer_scope
from .evidence_api import EvidenceUploadUnavailable, get_evidence_ingestion
from .authorization import AuthenticatedPrincipal
from .field_lab import router as exercise_router
from .case_review import router as review_router
from .forms import FORM1040_2025
from .execution import GraphExecutionPlanner
from .graph_seed import build_form1040_candidate_graph
from .ontology import build_2025_form1040_ontology
from .source_catalog import candidate_irs_sources_2025
from .schedule1 import SCHEDULE1_2025
from .schedule1a import SCHEDULE1A_2025
from .schedule2 import SCHEDULE2_2025
from .schedule3 import SCHEDULE3_2025
from .schedule_a import SCHEDULEA_2025
from .schedule_c import SCHEDULEC_2025
from .schedule_d import SCHEDULED_2025
from .schedule_e import SCHEDULEE_2025
from .schedule_b import SCHEDULEB_2025
from .schedule_8812 import SCHEDULE8812_2025
from .schedule_se import SCHEDULESE_2025
from .schedule_f import SCHEDULEF_2025

app = FastAPI(title="TaxGram", version="0.1.0", description="Source-backed US tax intelligence platform")
app.include_router(exercise_router)
from .exercise_server import sample_schedules
app.get("/sample/schedules")(sample_schedules)
app.include_router(review_router)
graph = build_form1040_candidate_graph()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "taxgram", "scope": "candidate_graph_is_extracted_but_unreviewed"}


@app.get("/v1/graph")
def graph_snapshot() -> dict[str, list[dict[str, object]]]:
    return {
        "nodes": [{"id": node.node_id, "kind": node.kind, "label": node.label, "tax_year": node.tax_year,
                   "source_ids": list(node.source_ids), "attributes": node.attributes} for node in graph.nodes],
        "edges": [{"id": edge.edge_id, "source": edge.source, "target": edge.target,
                   "relationship": edge.relationship, "tax_year": edge.tax_year,
                   "source_ids": list(edge.source_ids),
                   "verification_status": edge.verification_status.value} for edge in graph.edges],
    }


@app.get("/v1/graph/{node_id}/upstream")
def graph_upstream(
    node_id: str, tax_year: int | None = None, include_unreviewed: bool = False
) -> dict[str, object]:
    try:
        result = graph.upstream(node_id, tax_year=tax_year, include_unreviewed=include_unreviewed)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Graph node not found") from exc
    return {"target": result.target, "nodes": [node.node_id for node in result.nodes],
            "edges": [edge.edge_id for edge in result.edges],
            "missing_dependencies": list(result.missing_dependencies)}


@app.get("/v1/execution/plan/{node_id}")
def graph_execution_plan(node_id: str, tax_year: int = 2025) -> dict[str, object]:
    """Return readiness blockers without performing any tax calculation."""
    try:
        plan = GraphExecutionPlanner().plan(graph, node_id, tax_year, {})
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Graph node not found") from exc
    return {
        "target": plan.target,
        "tax_year": plan.tax_year,
        "status": plan.status.value,
        "evaluation_order": list(plan.evaluation_order),
        "required_fact_ids": list(plan.required_fact_ids),
        "dependency_edges": list(plan.dependency_edges),
        "blockers": [
            {"code": item.code, "node_id": item.node_id, "message": item.message, "edge_id": item.edge_id}
            for item in plan.blockers
        ],
        "execution_performed": False,
    }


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


@app.get("/v1/ontology/2025")
def ontology_2025() -> dict[str, object]:
    ontology = build_2025_form1040_ontology()
    return {
        "version": ontology.version,
        "tax_year": 2025,
        "status": "extracted_not_reviewed",
        "concepts": [
            {
                "concept_id": concept.concept_id,
                "canonical_name": concept.canonical_name,
                "definition": concept.definition,
                "aliases": list(concept.aliases),
                "category": concept.category.value,
                "tax_years": list(concept.tax_years),
                "source_field_id": concept.source_field_id,
                "source_ids": list(concept.source_ids),
                "status": concept.status.value,
            }
            for concept in ontology.concepts
        ],
        "relationships": [
            {
                "relationship_id": relationship.relationship_id,
                "concept_id": relationship.concept_id,
                "field_id": relationship.field_id,
                "predicate": relationship.predicate,
                "tax_year": relationship.tax_year,
                "source_ids": list(relationship.source_ids),
                "status": relationship.status.value,
            }
            for relationship in ontology.relationships
        ],
    }


@app.get("/v1/forms/schedule-1/2025/fields")
def schedule_1_2025_fields() -> dict[str, object]:
    errors = SCHEDULE1_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULE1_2025.form_id,
        "tax_year": SCHEDULE1_2025.tax_year,
        "source_id": SCHEDULE1_2025.source_id,
        "source_url": SCHEDULE1_2025.source_url,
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
            for field in SCHEDULE1_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-1a/2025/fields")
def schedule_1a_2025_fields() -> dict[str, object]:
    errors = SCHEDULE1A_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULE1A_2025.form_id,
        "tax_year": SCHEDULE1A_2025.tax_year,
        "source_id": SCHEDULE1A_2025.source_id,
        "source_url": SCHEDULE1A_2025.source_url,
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
            for field in SCHEDULE1A_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-2/2025/fields")
def schedule_2_2025_fields() -> dict[str, object]:
    errors = SCHEDULE2_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULE2_2025.form_id,
        "tax_year": SCHEDULE2_2025.tax_year,
        "source_id": SCHEDULE2_2025.source_id,
        "source_url": SCHEDULE2_2025.source_url,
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
            for field in SCHEDULE2_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-3/2025/fields")
def schedule_3_2025_fields() -> dict[str, object]:
    errors = SCHEDULE3_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULE3_2025.form_id,
        "tax_year": SCHEDULE3_2025.tax_year,
        "source_id": SCHEDULE3_2025.source_id,
        "source_url": SCHEDULE3_2025.source_url,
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
            for field in SCHEDULE3_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-a/2025/fields")
def schedule_a_2025_fields() -> dict[str, object]:
    errors = SCHEDULEA_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULEA_2025.form_id,
        "tax_year": SCHEDULEA_2025.tax_year,
        "source_id": SCHEDULEA_2025.source_id,
        "source_url": SCHEDULEA_2025.source_url,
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
            for field in SCHEDULEA_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-c/2025/fields")
def schedule_c_2025_fields() -> dict[str, object]:
    errors = SCHEDULEC_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULEC_2025.form_id,
        "tax_year": SCHEDULEC_2025.tax_year,
        "source_id": SCHEDULEC_2025.source_id,
        "source_url": SCHEDULEC_2025.source_url,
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
            for field in SCHEDULEC_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-d/2025/fields")
def schedule_d_2025_fields() -> dict[str, object]:
    errors = SCHEDULED_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULED_2025.form_id,
        "tax_year": SCHEDULED_2025.tax_year,
        "source_id": SCHEDULED_2025.source_id,
        "source_url": SCHEDULED_2025.source_url,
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
            for field in SCHEDULED_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-e/2025/fields")
def schedule_e_2025_fields() -> dict[str, object]:
    errors = SCHEDULEE_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULEE_2025.form_id,
        "tax_year": SCHEDULEE_2025.tax_year,
        "source_id": SCHEDULEE_2025.source_id,
        "source_url": SCHEDULEE_2025.source_url,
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
            for field in SCHEDULEE_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-b/2025/fields")
def schedule_b_2025_fields() -> dict[str, object]:
    errors = SCHEDULEB_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULEB_2025.form_id,
        "tax_year": SCHEDULEB_2025.tax_year,
        "source_id": SCHEDULEB_2025.source_id,
        "source_url": SCHEDULEB_2025.source_url,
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
            for field in SCHEDULEB_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-8812/2025/fields")
def schedule_8812_2025_fields() -> dict[str, object]:
    errors = SCHEDULE8812_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULE8812_2025.form_id,
        "tax_year": SCHEDULE8812_2025.tax_year,
        "source_id": SCHEDULE8812_2025.source_id,
        "source_url": SCHEDULE8812_2025.source_url,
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
            for field in SCHEDULE8812_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-se/2025/fields")
def schedule_se_2025_fields() -> dict[str, object]:
    errors = SCHEDULESE_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULESE_2025.form_id,
        "tax_year": SCHEDULESE_2025.tax_year,
        "source_id": SCHEDULESE_2025.source_id,
        "source_url": SCHEDULESE_2025.source_url,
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
            for field in SCHEDULESE_2025.fields
        ],
    }


@app.get("/v1/forms/schedule-f/2025/fields")
def schedule_f_2025_fields() -> dict[str, object]:
    errors = SCHEDULEF_2025.validate()
    if errors:
        raise HTTPException(status_code=500, detail={"catalog_validation_errors": errors})
    return {
        "form_id": SCHEDULEF_2025.form_id,
        "tax_year": SCHEDULEF_2025.tax_year,
        "source_id": SCHEDULEF_2025.source_id,
        "source_url": SCHEDULEF_2025.source_url,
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
            for field in SCHEDULEF_2025.fields
        ],
    }


@app.get("/v1/security/me")
def current_identity(
    principal: AuthenticatedPrincipal = Depends(require_authenticated_principal),
) -> dict[str, object]:
    """Return a minimal view of the authenticated caller's own access grants."""
    return {
        "authenticated": True,
        "subject_id": principal.subject_id,
        "tenant_id": principal.tenant_id,
        "roles": sorted(role.value for role in principal.roles),
        "taxpayer_access_count": len(principal.taxpayer_ids),
    }


_MAX_EVIDENCE_UPLOAD_BYTES = 20 * 1024 * 1024


@app.post("/v1/taxpayers/{taxpayer_id}/evidence")
async def upload_taxpayer_evidence(
    taxpayer_id: str,
    tax_year: int = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    principal: AuthenticatedPrincipal = Depends(require_authenticated_principal),
) -> dict[str, object]:
    """Accept a PDF only for a taxpayer explicitly granted by the verified principal.

    The route is disabled unless an operator explicitly enables it and configures
    durable database and private evidence storage. Tenant scope comes from the
    verified token, never from a request field.
    """
    if os.environ.get("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "false").strip().lower() != "true":
        raise HTTPException(status_code=503, detail="Taxpayer evidence uploads are disabled")
    if not principal.roles.intersection({TaxGramRole.TAXPAYER, TaxGramRole.PREPARER}):
        raise HTTPException(status_code=403, detail="A taxpayer or preparer role is required")
    try:
        require_taxpayer_scope(principal, principal.tenant_id, taxpayer_id)
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail="Taxpayer access is not granted") from exc

    try:
        ingestion = get_evidence_ingestion()
    except EvidenceUploadUnavailable as exc:
        raise HTTPException(status_code=503, detail="Durable evidence storage is not configured") from exc

    if document_type == "PREPARED_RETURN" and TaxGramRole.PREPARER not in principal.roles:
        raise HTTPException(status_code=403, detail="Only preparers may attach reference returns")
    content = await file.read(_MAX_EVIDENCE_UPLOAD_BYTES + 1)
    if len(content) > _MAX_EVIDENCE_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Evidence PDF exceeds the 20 MiB upload limit")
    try:
        result = ingestion.ingest_pdf(
            tenant_id=principal.tenant_id,
            taxpayer_id=taxpayer_id,
            tax_year=tax_year,
            document_type=document_type,
            filename=file.filename or "taxpayer-upload.pdf",
            content=content,
        )
    except (ValueError, PdfReadError) as exc:
        raise HTTPException(status_code=400, detail="Uploaded PDF is invalid or has unsupported content") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Evidence scope validation failed") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Evidence database is unavailable") from exc

    return {
        "evidence_id": result.document.evidence_id,
        "tax_year": result.document.tax_year,
        "document_type": result.document.document_type,
        "sha256": result.document.sha256,
        "status": result.document.status.value,
        "page_count": result.page_count,
        "extracted_text_pages": result.extracted_text_pages,
        "review_required": True,
        "fact_extraction_performed": False,
    }

# Serve the built React workspace from the same origin when packaged in the container.
# Local development continues to use the Vite dev server and its API proxy.
_frontend_dist = Path(
    os.environ.get("TAXGRAM_FRONTEND_DIST", str(Path(__file__).resolve().parents[2] / "frontend-dist"))
).resolve()
if (_frontend_dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
