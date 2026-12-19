"""Build an extracted, unreviewed graph snapshot from the 2025 Form 1040 catalog."""
from .forms import FORM1040_2025
from .graph import TaxKnowledgeGraph
from .models import TaxEdge, TaxNode, VerificationStatus
from .ontology import build_2025_form1040_ontology
from .schedule1 import SCHEDULE1_2025, SCHEDULE1_SOURCE_ID
from .schedule1a import SCHEDULE1A_2025, SCHEDULE1A_SOURCE_ID
from .schedule2 import SCHEDULE2_2025, SCHEDULE2_SOURCE_ID
from .schedule3 import SCHEDULE3_2025, SCHEDULE3_SOURCE_ID
from .schedule_a import SCHEDULEA_2025, SCHEDULEA_SOURCE_ID
from .schedule_c import SCHEDULEC_2025, SCHEDULEC_SOURCE_ID
from .schedule_d import SCHEDULED_2025, SCHEDULED_SOURCE_ID
from .schedule_e import SCHEDULEE_2025, SCHEDULEE_SOURCE_ID
from .schedule_b import SCHEDULEB_2025, SCHEDULEB_SOURCE_ID
from .schedule_8812 import SCHEDULE8812_2025, SCHEDULE8812_SOURCE_ID
from .schedule_se import SCHEDULESE_2025, SCHEDULESE_SOURCE_ID
from .schedule_f import SCHEDULEF_2025, SCHEDULEF_SOURCE_ID


def build_form1040_candidate_graph() -> TaxKnowledgeGraph:
    catalog = FORM1040_2025
    errors = catalog.validate()
    if errors:
        raise ValueError(f"cannot build candidate graph from invalid form catalog: {errors}")
    ontology = build_2025_form1040_ontology()
    schedule1 = SCHEDULE1_2025
    schedule_errors = schedule1.validate()
    if schedule_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule 1 catalog: {schedule_errors}")
    schedule1a = SCHEDULE1A_2025
    schedule1a_errors = schedule1a.validate()
    if schedule1a_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule 1-A catalog: {schedule1a_errors}")
    schedule2 = SCHEDULE2_2025
    schedule2_errors = schedule2.validate()
    if schedule2_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule 2 catalog: {schedule2_errors}")
    schedule3 = SCHEDULE3_2025
    schedule3_errors = schedule3.validate()
    if schedule3_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule 3 catalog: {schedule3_errors}")
    schedule_a = SCHEDULEA_2025
    schedule_a_errors = schedule_a.validate()
    if schedule_a_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule A catalog: {schedule_a_errors}")
    schedule_c = SCHEDULEC_2025
    schedule_c_errors = schedule_c.validate()
    if schedule_c_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule C catalog: {schedule_c_errors}")
    schedule_d = SCHEDULED_2025
    schedule_d_errors = schedule_d.validate()
    if schedule_d_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule D catalog: {schedule_d_errors}")
    schedule_e = SCHEDULEE_2025
    schedule_e_errors = schedule_e.validate()
    if schedule_e_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule E catalog: {schedule_e_errors}")
    schedule_b = SCHEDULEB_2025
    schedule_b_errors = schedule_b.validate()
    if schedule_b_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule B catalog: {schedule_b_errors}")
    schedule_8812 = SCHEDULE8812_2025
    schedule_8812_errors = schedule_8812.validate()
    if schedule_8812_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule 8812 catalog: {schedule_8812_errors}")
    schedule_se = SCHEDULESE_2025
    schedule_se_errors = schedule_se.validate()
    if schedule_se_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule SE catalog: {schedule_se_errors}")
    schedule_f = SCHEDULEF_2025
    schedule_f_errors = schedule_f.validate()
    if schedule_f_errors:
        raise ValueError(f"cannot build candidate graph from invalid Schedule F catalog: {schedule_f_errors}")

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

    schedule1_source_node_id = f"source:{SCHEDULE1_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule1_source_node_id,
        kind="IRS_Source",
        label="Schedule 1 (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULE1_SOURCE_ID,),
        attributes={"url": schedule1.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule1a_source_node_id = f"source:{SCHEDULE1A_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule1a_source_node_id,
        kind="IRS_Source",
        label="Schedule 1-A (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULE1A_SOURCE_ID,),
        attributes={"url": schedule1a.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule2_source_node_id = f"source:{SCHEDULE2_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule2_source_node_id,
        kind="IRS_Source",
        label="Schedule 2 (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULE2_SOURCE_ID,),
        attributes={"url": schedule2.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule3_source_node_id = f"source:{SCHEDULE3_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule3_source_node_id,
        kind="IRS_Source",
        label="Schedule 3 (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULE3_SOURCE_ID,),
        attributes={"url": schedule3.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_a_source_node_id = f"source:{SCHEDULEA_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_a_source_node_id,
        kind="IRS_Source",
        label="Schedule A (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULEA_SOURCE_ID,),
        attributes={"url": schedule_a.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_c_source_node_id = f"source:{SCHEDULEC_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_c_source_node_id,
        kind="IRS_Source",
        label="Schedule C (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULEC_SOURCE_ID,),
        attributes={"url": schedule_c.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_d_source_node_id = f"source:{SCHEDULED_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_d_source_node_id,
        kind="IRS_Source",
        label="Schedule D (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULED_SOURCE_ID,),
        attributes={"url": schedule_d.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_e_source_node_id = f"source:{SCHEDULEE_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_e_source_node_id,
        kind="IRS_Source",
        label="Schedule E (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULEE_SOURCE_ID,),
        attributes={"url": schedule_e.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_b_source_node_id = f"source:{SCHEDULEB_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_b_source_node_id,
        kind="IRS_Source",
        label="Schedule B (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULEB_SOURCE_ID,),
        attributes={"url": schedule_b.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_8812_source_node_id = f"source:{SCHEDULE8812_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_8812_source_node_id,
        kind="IRS_Source",
        label="Schedule 8812 (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULE8812_SOURCE_ID,),
        attributes={"url": schedule_8812.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_se_source_node_id = f"source:{SCHEDULESE_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_se_source_node_id,
        kind="IRS_Source",
        label="Schedule SE (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULESE_SOURCE_ID,),
        attributes={"url": schedule_se.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    schedule_f_source_node_id = f"source:{SCHEDULEF_SOURCE_ID}"
    graph.add_node(TaxNode(
        node_id=schedule_f_source_node_id,
        kind="IRS_Source",
        label="Schedule F (Form 1040), 2025",
        tax_year=2025,
        source_ids=(SCHEDULEF_SOURCE_ID,),
        attributes={"url": schedule_f.source_url, "catalog_status": "extracted_not_reviewed"},
    ))

    for field in catalog.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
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

    for field in schedule1.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule 1 line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule1:source-defines:{field.line_code}",
            source=schedule1_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULE1_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule1.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedule1:dependency:{dependency}-to-{field.line_code}",
                source=schedule1.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULE1_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_line, target_line in (("10", "8"), ("26", "10")):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule1:populates:line:{source_line}-to-1040:{target_line}",
            source=schedule1.field(source_line).field_id,
            target=catalog.field(target_line).field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULE1_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule1a.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule 1-A line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule1a:source-defines:{field.line_code}",
            source=schedule1a_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULE1A_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule1a.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedule1a:dependency:{dependency}-to-{field.line_code}",
                source=schedule1a.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULE1A_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:schedule1a:input:form1040-11b-to-line-1",
        source=catalog.field("11b").field_id,
        target=schedule1a.field("1").field_id,
        relationship="INPUTS_FROM",
        tax_year=2025,
        source_ids=(catalog.source_id, SCHEDULE1A_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))
    graph.add_edge(TaxEdge(
        edge_id="edge:schedule1a:output:line-38-to-form1040-13b",
        source=schedule1a.field("38").field_id,
        target=catalog.field("13b").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULE1A_SOURCE_ID, catalog.source_id),
        verification_status=VerificationStatus.EXTRACTED,
    ))

    for field in schedule2.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule 2 line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule2:source-defines:{field.line_code}",
            source=schedule2_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULE2_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule2.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedule2:dependency:{dependency}-to-{field.line_code}",
                source=schedule2.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULE2_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_line, target_line in (("3", "17"), ("21", "23")):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule2:output:line-{source_line}-to-1040-{target_line}",
            source=schedule2.field(source_line).field_id,
            target=catalog.field(target_line).field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULE2_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule3.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule 3 line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule3:source-defines:{field.line_code}",
            source=schedule3_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULE3_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule3.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedule3:dependency:{dependency}-to-{field.line_code}",
                source=schedule3.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULE3_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_line, target_line in (("8", "20"), ("15", "31")):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule3:output:line-{source_line}-to-1040-{target_line}",
            source=schedule3.field(source_line).field_id,
            target=catalog.field(target_line).field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULE3_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_a.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule A line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulea:source-defines:{field.line_code}",
            source=schedule_a_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULEA_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_a.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedulea:dependency:{dependency}-to-{field.line_code}",
                source=schedule_a.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULEA_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:schedulea:input:form1040-11b-to-line-2",
        source=catalog.field("11b").field_id,
        target=schedule_a.field("2").field_id,
        relationship="INPUTS_FROM",
        tax_year=2025,
        source_ids=(catalog.source_id, SCHEDULEA_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))
    graph.add_edge(TaxEdge(
        edge_id="edge:schedulea:output:line-17-to-form1040-12e",
        source=schedule_a.field("17").field_id,
        target=catalog.field("12e").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULEA_SOURCE_ID, catalog.source_id),
        verification_status=VerificationStatus.EXTRACTED,
    ))

    for field in schedule_c.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule C line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulec:source-defines:{field.line_code}",
            source=schedule_c_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULEC_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_c.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedulec:dependency:{dependency}-to-{field.line_code}",
                source=schedule_c.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULEC_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:schedulec:output:line-31-to-schedule1-line-3",
        source=schedule_c.field("31").field_id,
        target=schedule1.field("3").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULEC_SOURCE_ID, SCHEDULE1_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))

    for field in schedule_d.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule D line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:scheduled:source-defines:{field.line_code}",
            source=schedule_d_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULED_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_d.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:scheduled:dependency:{dependency}-to-{field.line_code}",
                source=schedule_d.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULED_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:scheduled:input:form1040-3a-to-line-22",
        source=catalog.field("3a").field_id,
        target=schedule_d.field("22").field_id,
        relationship="INPUTS_FROM",
        tax_year=2025,
        source_ids=(catalog.source_id, SCHEDULED_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))
    for source_line in ("16", "21"):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:scheduled:output:line-{source_line}-to-1040-7a",
            source=schedule_d.field(source_line).field_id,
            target=catalog.field("7a").field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULED_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_e.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule E line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulee:source-defines:{field.line_code}",
            source=schedule_e_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULEE_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_e.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedulee:dependency:{dependency}-to-{field.line_code}",
                source=schedule_e.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULEE_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:schedulee:output:line-41-to-schedule1-line-5",
        source=schedule_e.field("41").field_id,
        target=schedule1.field("5").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULEE_SOURCE_ID, SCHEDULE1_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))

    for field in schedule_b.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule B line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:scheduleb:source-defines:{field.line_code}",
            source=schedule_b_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULEB_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_b.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:scheduleb:dependency:{dependency}-to-{field.line_code}",
                source=schedule_b.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULEB_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_line, target_line in (("4", "2b"), ("6", "3b")):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:scheduleb:output:line-{source_line}-to-1040-{target_line}",
            source=schedule_b.field(source_line).field_id,
            target=catalog.field(target_line).field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULEB_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_8812.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule 8812 line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule8812:source-defines:{field.line_code}",
            source=schedule_8812_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULE8812_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_8812.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedule8812:dependency:{dependency}-to-{field.line_code}",
                source=schedule_8812.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULE8812_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_node, target_line in (
        (catalog.field("11a").field_id, "1"),
        (schedule1.field("15").field_id, "22"),
        (schedule2.field("5").field_id, "22"),
        (schedule2.field("6").field_id, "22"),
        (schedule2.field("13").field_id, "22"),
        (catalog.field("27a").field_id, "24"),
        (schedule3.field("11").field_id, "24"),
    ):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule8812:input:{source_node}-to-{target_line}",
            source=source_node,
            target=schedule_8812.field(target_line).field_id,
            relationship="INPUTS_FROM",
            tax_year=2025,
            source_ids=(catalog.source_id, SCHEDULE8812_SOURCE_ID),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for source_line, target_line in (("14", "19"), ("27", "28")):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedule8812:output:line-{source_line}-to-1040-{target_line}",
            source=schedule_8812.field(source_line).field_id,
            target=catalog.field(target_line).field_id,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULE8812_SOURCE_ID, catalog.source_id),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_se.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule SE line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulese:source-defines:{field.line_code}",
            source=schedule_se_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULESE_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_se.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedulese:dependency:{dependency}-to-{field.line_code}",
                source=schedule_se.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULESE_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    for source_node, target_line in (
        (schedule_c.field("31").field_id, "2"),
        (schedule_c.field("7").field_id, "17"),
    ):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulese:input:{source_node}-to-{target_line}",
            source=source_node,
            target=schedule_se.field(target_line).field_id,
            relationship="INPUTS_FROM",
            tax_year=2025,
            source_ids=(SCHEDULEC_SOURCE_ID, SCHEDULESE_SOURCE_ID),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for source_line, target_field, target_source in (
        ("12", schedule2.field("4").field_id, SCHEDULE2_SOURCE_ID),
        ("13", schedule1.field("15").field_id, SCHEDULE1_SOURCE_ID),
    ):
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulese:output:line-{source_line}-to-{target_field}",
            source=schedule_se.field(source_line).field_id,
            target=target_field,
            relationship="POPULATES_FIELD",
            tax_year=2025,
            source_ids=(SCHEDULESE_SOURCE_ID, target_source),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_f.fields:
        graph.add_node(TaxNode(
            node_id=field.field_id,
            kind="FormField",
            label=f"Schedule F line {field.line_code}: {field.label}",
            tax_year=field.tax_year,
            source_ids=(field.source_id,),
            attributes={
                "form_id": field.form_id,
                "line_code": field.line_code,
                "page": field.page,
                "data_type": field.data_type.value,
                "catalog_status": field.status.value,
                "external_references": list(field.external_references),
                "operation": field.operation,
            },
        ))
        graph.add_edge(TaxEdge(
            edge_id=f"edge:schedulef:source-defines:{field.line_code}",
            source=schedule_f_source_node_id,
            target=field.field_id,
            relationship="DEFINES_FIELD",
            tax_year=field.tax_year,
            source_ids=(SCHEDULEF_SOURCE_ID,),
            verification_status=VerificationStatus.EXTRACTED,
        ))

    for field in schedule_f.fields:
        for dependency in field.dependencies:
            graph.add_edge(TaxEdge(
                edge_id=f"edge:schedulef:dependency:{dependency}-to-{field.line_code}",
                source=schedule_f.field(dependency).field_id,
                target=field.field_id,
                relationship="CALCULATED_FROM",
                tax_year=field.tax_year,
                source_ids=(SCHEDULEF_SOURCE_ID,),
                verification_status=VerificationStatus.EXTRACTED,
            ))

    graph.add_edge(TaxEdge(
        edge_id="edge:schedulef:output:line-34-to-schedule1-line-6",
        source=schedule_f.field("34").field_id,
        target=schedule1.field("6").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULEF_SOURCE_ID, SCHEDULE1_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))
    graph.add_edge(TaxEdge(
        edge_id="edge:schedulef:output:line-34-to-schedulese-line-1a",
        source=schedule_f.field("34").field_id,
        target=schedule_se.field("1a").field_id,
        relationship="POPULATES_FIELD",
        tax_year=2025,
        source_ids=(SCHEDULEF_SOURCE_ID, SCHEDULESE_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))
    graph.add_edge(TaxEdge(
        edge_id="edge:schedulef:input:line-9-to-schedulese-line-15",
        source=schedule_f.field("9").field_id,
        target=schedule_se.field("15").field_id,
        relationship="INPUTS_FROM",
        tax_year=2025,
        source_ids=(SCHEDULEF_SOURCE_ID, SCHEDULESE_SOURCE_ID),
        verification_status=VerificationStatus.EXTRACTED,
    ))

    for concept in ontology.concepts:
        graph.add_node(TaxNode(
            node_id=concept.concept_id,
            kind="TaxConcept",
            label=concept.canonical_name,
            tax_year=2025,
            source_ids=concept.source_ids,
            attributes={
                "definition": concept.definition,
                "aliases": list(concept.aliases),
                "category": concept.category.value,
                "status": concept.status.value,
            },
        ))

    for relationship in ontology.relationships:
        graph.add_edge(TaxEdge(
            edge_id=relationship.relationship_id,
            source=relationship.concept_id,
            target=relationship.field_id,
            relationship=relationship.predicate,
            tax_year=relationship.tax_year,
            source_ids=relationship.source_ids,
            verification_status=relationship.status,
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
