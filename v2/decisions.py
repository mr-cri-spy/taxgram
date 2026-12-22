"""Preparer decision prompts for the bounded 2025 MFJ research model.

Prompts are review aids, not automatic tax positions or approved rule changes.
"""
from engine import node

CATALOG = [
    {
        "id": "rental-basis", "title": "Verify partnership loss limitations",
        "anchors": ["Allowed rental", "Rental allowed", "Reviewed basis capacity",
                    "Reviewed at risk capacity", "Reviewed passive income"],
        "required_inputs": ["Reviewed basis capacity", "Reviewed at risk capacity", "Reviewed passive income"],
        "question": "What loss is supported after basis, at-risk and passive activity limits?",
        "evidence": "Partner basis rollforward, at-risk records, participation and prior suspended losses.",
        "options": [
            {"label": "Request supporting records", "implication": "Hold the loss calculation until the limits are established."},
            {"label": "Document allowable current loss", "implication": "Only the supported allowable portion may flow to Schedule E."},
            {"label": "Document a limited or suspended loss", "implication": "The disallowed portion may require carryforward tracking."},
            {"label": "Escalate a special case", "implication": "Special allowances or multiple activities may require a different method."}],
        "source": "https://www.irs.gov/instructions/i8582",
    },
    {
        "id": "deductions", "title": "Review deduction choice",
        "anchors": ["Reviewed deduction", "Deduction choice", "Standard deduction",
                    "Reviewed medical expenses", "Reviewed SALT paid", "Reviewed mortgage deduction",
                    "Reviewed charity deduction", "Reviewed other itemized"],
        "required_inputs": ["Reviewed medical expenses", "Reviewed SALT paid", "Reviewed mortgage deduction",
                            "Reviewed charity deduction", "Reviewed other itemized"],
        "question": "Which eligible deduction method is supported by the evidence?",
        "evidence": "Itemized expense records, reimbursements, eligibility and applicable limits.",
        "options": [
            {"label": "Verify standard deduction eligibility", "implication": "The applicable standard deduction can reduce taxable income."},
            {"label": "Verify itemized deductions", "implication": "Eligible amounts and limits determine Schedule A before comparison."},
            {"label": "Request missing evidence", "implication": "Hold the comparison until the amounts are supported."}],
        "source": "https://www.irs.gov/instructions/i1040sca",
    },
    {
        "id": "qbi", "title": "Review qualified business income",
        "anchors": ["Reviewed QBI SE deduction", "QBI eligible rental loss", "8995 15",
                    "Reviewed QBI other deductions", "Reviewed QBI deduction"],
        "required_inputs": ["Reviewed QBI SE deduction", "Reviewed QBI other deductions"],
        "question": "Which business items and deductions qualify for the QBI calculation?",
        "evidence": "K-1 QBI statements, business classification, allocable deductions and carryovers.",
        "options": [
            {"label": "Verify supported Form 8995 path", "implication": "Use the restricted calculation only when eligibility is established."},
            {"label": "Exclude a nonqualifying item", "implication": "The QBI amount may change after classification."},
            {"label": "Escalate complex eligibility", "implication": "A different form or additional limitations may be required."}],
        "source": "https://www.irs.gov/instructions/i8995",
    },
    {
        "id": "tax-method", "title": "Confirm the income tax method",
        "anchors": ["1040 16", "1040 3a", "QBI net gain"],
        "required_inputs": [],
        "question": "Does the qualified dividends and capital gain worksheet apply?",
        "evidence": "Qualified dividend and capital gain details, including any special-rate items.",
        "options": [
            {"label": "Confirm worksheet eligibility", "implication": "Eligible preferential income is handled by the applicable worksheet."},
            {"label": "Check a special tax method", "implication": "Special-rate gains or other conditions may require another worksheet."},
            {"label": "Request clarification", "implication": "Hold the tax result until the method is established."}],
        "source": "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
    },
]


def review_prompts(facts):
    return [dict(item, status="review required",
                 missing_inputs=[k for k in item["required_inputs"] if k not in facts])
            for item in CATALOG]


def relevant_decisions(node_ids, facts=None):
    ids = set(node_ids)
    return [dict(item, anchor_ids=[str(node(a)) for a in item["anchors"] if str(node(a)) in ids])
            for item in review_prompts(facts or {}) if any(str(node(a)) in ids for a in item["anchors"])]
