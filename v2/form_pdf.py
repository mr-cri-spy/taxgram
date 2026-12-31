"""Render a bounded synthetic return onto official 2025 IRS blank form pages.

These flattened research copies omit identity and unsupported fields. Never use
for filing. The engine receives only the fixed synthetic facts supplied by API.
"""
import io
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from extended_draft import generate_extended
from draft import REQUIRED

FORMS = Path(__file__).with_name("forms2025")

# Short annotation names and page indexes verified against the 2025 PDFs.
SLOTS_1040 = {
 '1a':(0,'f1_47'), '2b':(0,'f1_59'), '3a':(0,'f1_60'), '3b':(0,'f1_61'),
 '7a':(0,'f1_70'), '8':(0,'f1_72'), '9':(0,'f1_73'), '10':(0,'f1_74'),
 '11a':(0,'f1_75'), '11b':(1,'f2_01'), '12e':(1,'f2_02'), '13a':(1,'f2_03'),
 '13b':(1,'f2_04'), '14':(1,'f2_05'), '15':(1,'f2_06'), '16':(1,'f2_08'),
 '17':(1,'f2_09'), '18':(1,'f2_10'), '19':(1,'f2_11'), '20':(1,'f2_12'),
 '21':(1,'f2_13'), '22':(1,'f2_14'), '23':(1,'f2_15'), '24':(1,'f2_16'),
 '25a':(1,'f2_17'), '25b':(1,'f2_18'), '25c':(1,'f2_19'), '25d':(1,'f2_20'),
 '26':(1,'f2_21'), '27a':(1,'f2_23'), '28':(1,'f2_24'), '29':(1,'f2_25'),
 '30':(1,'f2_26'), '31':(1,'f2_27'), '32':(1,'f2_28'), '33':(1,'f2_29'),
 '34':(1,'f2_30'), '37':(1,'f2_35'),
}
OTHER_SLOTS = {
 'f1040sd': {'D 1b':(0,'f1_10'), 'D 7':(0,'f1_22'), 'D 8b':(0,'f1_30'), 'D 13':(0,'f1_41'), 'D 15':(0,'f1_43'),
             'D 16':(1,'f2_1')},
 'f1040se': {'E 30':(1,'f2_45'), 'E 32':(1,'f2_47'), 'E 41':(1,'f2_78')},
 'f1040s1': {'Sch 1 5':(0,'f1_09'), 'Sch 1 10':(0,'f1_38')},
 'f1040sse': {'SE 4a':(0,'f1_7'), 'SE 6':(0,'f1_12'), 'SE 8a':(0,'f1_17'),
              'SE 9':(0,'f1_18'), 'SE 10':(0,'f1_19'), 'SE 11':(0,'f1_20'),
              'SE 12':(0,'f1_21'), 'SE 13':(0,'f1_22')},
 'f8995': {'8995 2':(0,'f1_18'), '8995 4':(0,'f1_20'), '8995 5':(0,'f1_21'),
           '8995 10':(0,'f1_26'), '8995 11':(0,'f1_27'), '8995 12':(0,'f1_28'),
           '8995 13':(0,'f1_29'), '8995 14':(0,'f1_30'), '8995 15':(0,'f1_31')},
}


def synthetic_return(facts):
    payroll = {"Active spouse SS wages": 5000000, "Medicare wages": 10000000,
               "SE eligible earnings": 100000}
    keys = set(REQUIRED) | set("other_adjustments other_taxes_excluding_se_medniit net_investment_income basis_capacity at_risk_capacity passive_income qbi_other_allocable_deductions qbi_allocable_se_deduction medical_expenses salt_paid mortgage_deduction charity_deduction other_itemized withholding_1099 other_withholding estimated_payments eic actc education_credit adoption_credit schedule3_line15".split())
    review = {k: {"dollars": 0, "evidence": "Fixed synthetic scenario"} for k in keys}
    review["qbi_allocable_se_deduction"]["dollars"] = 71
    review.update(scope_confirmed=True, reviewer="Synthetic scenario",
                  qualified_dividend_worksheet_eligible=True, payroll_scope_confirmed=True,
                  niit_scope_confirmed=True, rental_scope_confirmed=True, qbi_scope_confirmed=True,
                  rental_is_qbi=False, deduction_scope_confirmed=True, standard_age_blind_count=0)
    return generate_extended(facts, payroll, review, {"Rental reported loss": 0})


def page_with_values(page, values, *, private_draft=False):
    """Flatten the official page, then draw amounts at its field rectangles."""
    annotations = {}
    for ref in page.get("/Annots", []):
        obj = ref.get_object()
        if obj.get("/T") and obj.get("/Rect"):
            annotations[str(obj["/T"])] = list(map(float, obj["/Rect"]))
            annotations.setdefault(str(obj["/T"]).split("[")[0], list(map(float, obj["/Rect"])))
    buffer = io.BytesIO()
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    c = canvas.Canvas(buffer, pagesize=(width, height))
    c.setFont("Helvetica-Bold", 8)
    c.setFillColorRGB(.65, .12, .12)
    c.drawCentredString(width / 2, height - 9, "INCOMPLETE - PREPARER REVIEW ONLY - DO NOT FILE" if private_draft else "SYNTHETIC RESEARCH DRAFT - NOT FOR FILING")
    c.setFillColorRGB(.05, .12, .19)
    c.setFont("Helvetica", 8)
    for field, value in values.items():
        if field not in annotations:
            raise ValueError("Unknown PDF field " + field)
        x0, y0, x1, y1 = annotations[field]
        if type(value) is int:
            text = f"{value / 100:,.0f}"
            c.drawRightString(x1 - 2, y0 + max(2, (y1-y0-8)/2), text)
        else:
            c.drawString(x0 + 2, y0 + max(1, (y1-y0-8)/2), str(value))
    c.showPage()
    c.save()
    buffer.seek(0)
    # Drop interactive fields, including XFA. The result is a static review copy.
    if "/Annots" in page:
        del page["/Annots"]
    page.merge_page(PdfReader(buffer).pages[0])
    return page


def covered_sales(facts, fields, *, synthetic=False):
    """One supported A and D transaction each. Never infer dates or identities."""
    sales = {}
    for page, code, line in ((0, "A", "1b"), (1, "D", "8b")):
        proceeds = facts.get(code + " proceeds")
        negative_basis = facts.get(code + " negative basis")
        gain = fields.get("8949 " + code)
        if any(type(v) is not int or v % 100 for v in (proceeds, negative_basis, gain)):
            raise ValueError("Whole-dollar proceeds, basis and gain required for " + code)
        if gain != proceeds + negative_basis or gain != fields.get("D " + line):
            raise ValueError("Form 8949 and Schedule D amounts disagree for " + code)
        prefix = f"f{page + 1}_"
        if synthetic:
            sales[page, prefix + "03"] = "Synthetic covered sale"
        sales[page, f"c{page + 1}_1[0]"] = "X"
        for row, total, value in (("06", "91", proceeds), ("07", "92", -negative_basis),
                                  ("10", "95", gain)):
            sales[page, prefix + row] = sales[page, prefix + total] = value
    return sales


def append_forms(writer, facts):
    result = synthetic_return(facts)
    fields = dict(result["calculated_fields_cents"])
    fields.update({"1040 " + k: v for k, v in result["fields_cents"].items()})
    fields["1040 11b"] = fields["1040 11a"]
    fields["SE 8a"] = 5000000
    by_form = {"f1040": {slot: fields["1040 " + line] for line, slot in SLOTS_1040.items()
                            if "1040 " + line in fields}}
    for form, mapping in OTHER_SLOTS.items():
        by_form[form] = {slot: fields[key] for key, slot in mapping.items() if key in fields}
    # Covered sales are separate pages, with only supplied amounts populated.
    sales = covered_sales(facts, fields, synthetic=True)
    for form in ("f1040", "f8949", "f1040sd", "f1040se", "f1040s1", "f1040sse", "f8995"):
        values = by_form.get(form, {})
        if form == "f1040sd":
            for line, code in (("1b", "A"), ("8b", "D")):
                start = 7 if line == "1b" else 27
                for offset, value in ((0, facts[code+" proceeds"]), (1, -facts[code+" negative basis"]),
                                      (3, facts[code+" proceeds"]+facts[code+" negative basis"])):
                    values[(0, "f1_" + str(start+offset))] = value
        if form == "f1040se":
            values[(1, "f2_3")] = "Synthetic partnership"
            values[(1, "f2_4")] = "P"
            values[(1, "f2_19")] = facts["K1 ordinary"] + facts["K1 guaranteed"]
            values[(1, "f2_39")] = facts["K1 ordinary"] + facts["K1 guaranteed"]
        if form == "f1040sse":
            values[(0, "f1_5")] = 100000  # synthetic line 2
        if form == "f8995":
            values[(0, "f1_03")] = "Synthetic business"
            values[(0, "f1_05")] = fields["QBI active net"]
        if form == "f8949":
            values = sales
        reader = PdfReader(FORMS / (form + ".pdf"))
        for index, page in enumerate(reader.pages):
            page_values = {slot: value for (p, slot), value in values.items() if p == index}
            writer.add_page(page_with_values(page, page_values))
