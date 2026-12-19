"""Source-scoped 2025 individual-tax concept layer extracted from Form 1040 labels.

This starter ontology is deliberately narrow: it records concepts surfaced by Form 1040
line labels. It does not attempt to encode statutory definitions or tax eligibility rules.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .forms import FORM1040_2025
from .models import VerificationStatus


class ConceptCategory(StrEnum):
    INCOME = "income"
    ADJUSTMENT = "adjustment"
    DEDUCTION = "deduction"
    TAX = "tax"
    CREDIT = "credit"
    PAYMENT = "payment"
    REFUND = "refund"


@dataclass(frozen=True, slots=True)
class TaxConcept:
    concept_id: str
    canonical_name: str
    definition: str
    aliases: tuple[str, ...]
    category: ConceptCategory
    tax_years: tuple[int, ...]
    source_field_id: str
    source_ids: tuple[str, ...]
    status: VerificationStatus = VerificationStatus.EXTRACTED


@dataclass(frozen=True, slots=True)
class ConceptFieldRelationship:
    relationship_id: str
    concept_id: str
    field_id: str
    predicate: str
    tax_year: int
    source_ids: tuple[str, ...]
    status: VerificationStatus = VerificationStatus.EXTRACTED


@dataclass(frozen=True, slots=True)
class TaxOntology:
    version: str
    concepts: tuple[TaxConcept, ...]
    relationships: tuple[ConceptFieldRelationship, ...]

    def validate(self) -> list[str]:
        errors: list[str] = []
        concept_ids = {concept.concept_id for concept in self.concepts}
        field_ids = {field.field_id for field in FORM1040_2025.fields}
        if len(concept_ids) != len(self.concepts):
            errors.append("duplicate tax concept identifier")
        for concept in self.concepts:
            if concept.source_field_id not in field_ids:
                errors.append(f"unknown source form field for concept: {concept.concept_id}")
            if not concept.source_ids:
                errors.append(f"concept missing provenance: {concept.concept_id}")
            if not concept.definition.strip():
                errors.append(f"concept missing definition: {concept.concept_id}")
            if self.version.endswith("2025-v1") and concept.tax_years != (2025,):
                errors.append(f"tax-year scope mismatch: {concept.concept_id}")
        for relationship in self.relationships:
            if relationship.concept_id not in concept_ids:
                errors.append(f"unknown concept in relationship: {relationship.relationship_id}")
            if relationship.field_id not in field_ids:
                errors.append(f"unknown field in relationship: {relationship.relationship_id}")
            if not relationship.source_ids:
                errors.append(f"relationship missing provenance: {relationship.relationship_id}")
        return errors


def build_2025_form1040_ontology() -> TaxOntology:
    """Create a starter ontology using exact field labels, not inferred legal definitions."""
    specifications = (
        ("income:wages", "Wages", "1a", ("W-2 wages",), ConceptCategory.INCOME),
        ("income:taxable-interest", "Taxable interest", "2b", (), ConceptCategory.INCOME),
        ("income:ordinary-dividends", "Ordinary dividends", "3b", (), ConceptCategory.INCOME),
        ("income:ira-taxable", "Taxable IRA distributions", "4b", (), ConceptCategory.INCOME),
        ("income:pension-taxable", "Taxable pensions and annuities", "5b", (), ConceptCategory.INCOME),
        ("income:social-security-taxable", "Taxable social security benefits", "6b", (), ConceptCategory.INCOME),
        ("income:capital-gain-loss", "Capital gain or loss", "7a", (), ConceptCategory.INCOME),
        ("income:additional", "Additional income", "8", (), ConceptCategory.INCOME),
        ("income:total", "Total income", "9", (), ConceptCategory.INCOME),
        ("adjustment:income", "Adjustments to income", "10", (), ConceptCategory.ADJUSTMENT),
        ("income:adjusted-gross", "Adjusted gross income", "11a", ("AGI",), ConceptCategory.INCOME),
        ("deduction:total", "Total deductions", "14", (), ConceptCategory.DEDUCTION),
        ("income:taxable", "Taxable income", "15", (), ConceptCategory.INCOME),
        ("tax:income", "Tax", "16", (), ConceptCategory.TAX),
        ("tax:total", "Total tax", "24", (), ConceptCategory.TAX),
        ("payment:withholding", "Federal income tax withholding", "25d", (), ConceptCategory.PAYMENT),
        ("payment:estimated", "Estimated tax payments", "26", (), ConceptCategory.PAYMENT),
        ("credit:refundable-other", "Other payments and refundable credits", "32", (), ConceptCategory.CREDIT),
        ("payment:total", "Total payments", "33", (), ConceptCategory.PAYMENT),
        ("refund:overpayment", "Amount overpaid", "34", (), ConceptCategory.REFUND),
        ("liability:amount-owed", "Amount owed", "37", (), ConceptCategory.TAX),
    )
    concepts: list[TaxConcept] = []
    relationships: list[ConceptFieldRelationship] = []
    for concept_key, name, line_code, aliases, category in specifications:
        field = FORM1040_2025.field(line_code)
        concept_id = f"tax:2025:{concept_key}"
        concepts.append(TaxConcept(
            concept_id=concept_id,
            canonical_name=name,
            definition=f"Form 1040 (2025) line {line_code}: {field.label}",
            aliases=aliases,
            category=category,
            tax_years=(2025,),
            source_field_id=field.field_id,
            source_ids=(field.source_id,),
        ))
        relationships.append(ConceptFieldRelationship(
            relationship_id=f"ontology:reports:{concept_key}:line:{line_code}",
            concept_id=concept_id,
            field_id=field.field_id,
            predicate="REPORTED_ON",
            tax_year=2025,
            source_ids=(field.source_id,),
        ))
    ontology = TaxOntology("taxgram-us-individual-tax-2025-v1", tuple(concepts), tuple(relationships))
    errors = ontology.validate()
    if errors:
        raise ValueError(f"invalid extracted ontology: {errors}")
    return ontology
