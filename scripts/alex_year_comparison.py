"""Bounded, non-filing 1040 demonstration with source-linked calculation graph.

No production approvals, taxpayer records, network calls, or AI arithmetic.
Only the documented single-filer exercise and two verified table intervals are supported.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any

D = Decimal

CASE = {
    "age": 35,
    "filing_status": "single",
    "ssn_valid": True,
    "dependent": False,
    "dependents": 0,
    "takes_standard_deduction": True,
    "no_other_income_deductions_credits_or_taxes": True,
    "wages": 60000,
    "interest": 500,
    "qualified_overtime_in_wages": 2000,
}

# Year-pinned sources, rather than mutable current-year form URLs.
YEARS = {
    2025: {
        "standard": 15750, "lower": 42750, "upper": 42800, "tax": 4895,
        "overtime_input": "14a", "overtime_cap": "15", "overtime_magi": "16",
        "overtime_threshold": "17", "overtime_excess": "18",
        "overtime_result": "21", "schedule_total": "38",
        "overtime_1040": "13b", "qbi_1040": "13a", "total_tax": "24",
        "table_url": "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf#page=73",
    },
    2026: {
        "standard": 16100, "lower": 42400, "upper": 42450, "tax": 4843,
        "overtime_input": "17", "overtime_cap": "21", "overtime_magi": "22",
        "overtime_threshold": "23", "overtime_excess": "24",
        "overtime_result": "27", "schedule_total": "44",
        "overtime_1040": "13a", "qbi_1040": "13b", "total_tax": "24a",
        "table_url": "https://www.irs.gov/pub/irs-prior/p1040--2026.pdf#page=7",
    },
}
INFLATION = "https://www.irs.gov/newsroom/working-families-tax-cuts-individuals-and-workers"
IRM = "https://www.irs.gov/irm/part21/irm_21-006-004r"
EXERCISE = "synthetic:single-filer-exercise"


@dataclass(frozen=True)
class Node:
    id: str
    year: int
    label: str
    value: str
    kind: str
    rule_version: str
    operation: str
    dependencies: tuple[str, ...]
    source: str
    locator: str


class UnsupportedCase(ValueError):
    """Missing or unsupported evidence must stop execution."""


def run(year: int, facts: dict[str, Any]) -> dict[str, Any]:
    if year not in YEARS:
        raise UnsupportedCase("Unsupported tax year")
    if facts != CASE or any(type(facts[k]) is not type(v) for k, v in CASE.items()):
        raise UnsupportedCase("Only the complete documented exercise is supported")
    y = YEARS[year]
    form = f"https://www.irs.gov/pub/irs-prior/f1040--{year}.pdf"
    schedule = f"https://www.irs.gov/pub/irs-prior/f1040s1a--{year}.pdf"
    nodes: dict[str, Node] = {}
    values: dict[str, Decimal] = {}

    def add(key: str, label: str, amount: Decimal, operation: str,
            deps: tuple[str, ...], source: str, locator: str,
            kind: str = "calculation") -> str:
        if key in nodes or any(dep not in nodes for dep in deps):
            raise UnsupportedCase(f"Duplicate node or missing dependency: {key}")
        nodes[key] = Node(key, year, label, str(amount), kind, f"{year}.exercise.1",
                          operation, deps, source, locator)
        values[key] = amount
        return key

    def fact(key: str, label: str, amount: int) -> str:
        return add(key, label, D(amount), "declared exercise fact", (),
                   EXERCISE, key, "fact")

    def param(key: str, label: str, amount: int, source: str, loc: str) -> str:
        return add(key, label, D(amount), "year-specific IRS parameter", (),
                   source, loc, "parameter")

    def f(line: str, label: str, deps: tuple[str, ...], op: str = "sum") -> str:
        operands = [values[x] for x in deps]
        if op == "sum":
            amount = sum(operands, D(0))
        elif op == "subtract_floor_zero" and len(operands) == 2:
            amount = max(D(0), operands[0] - operands[1])
        else:
            raise UnsupportedCase("Invalid operation")
        return add("1040:" + line, label, amount, op, deps, form, "Line " + line, "field")

    def s(line: str, label: str, amount: Decimal, op: str, deps: tuple[str, ...]) -> str:
        return add("1A:" + line, label, amount, op, deps, schedule, "Line " + line, "field")

    wages = fact("fact:wages", "Wages including overtime", facts["wages"])
    interest = fact("fact:interest", "Taxable bank interest", facts["interest"])
    overtime = fact("fact:overtime", "Qualified overtime premium included in wages",
                    facts["qualified_overtime_in_wages"])
    zero = fact("fact:explicit_absence", "Other income, deductions, credits and taxes absent", 0)
    eligibility = add("fact:eligibility", "Single, age 35, valid SSN, not dependent, standard deduction",
                      D(1), "declared eligibility facts", (), EXERCISE, "taxpayer profile", "fact")
    f("1a", "W-2 wages", (wages,))
    for line in ("1b", "1c", "1d", "1e", "1f", "1g", "1h"):
        f(line, "Other wage components — not applicable", (zero,))
    f("1z", "Total wages", tuple("1040:" + line for line in
                                 ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h")))
    f("2a", "Tax-exempt interest — not applicable", (zero,))
    f("2b", "Taxable interest", (interest,))
    for line, label in (("3a", "Qualified dividends"), ("3b", "Ordinary dividends"),
                        ("4a", "IRA distributions"), ("4b", "Taxable IRA distributions"),
                        ("5a", "Pensions and annuities"), ("5b", "Taxable pensions"),
                        ("6a", "Social security benefits"), ("6b", "Taxable social security"),
                        ("7a", "Capital gain or loss"), ("8", "Additional income"),
                        ("10", "Adjustments to income")):
        f(line, label + " — not applicable", (zero,))
    f("9", "Total income", tuple("1040:" + line for line in
                                 ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8")))
    agi = f("11a", "Adjusted gross income", ("1040:9", "1040:10"), "subtract_floor_zero")
    f("11b", "Adjusted gross income carried forward", (agi,))
    standard = param("param:standard", "Single standard deduction", int(y["standard"]),
                     INFLATION, f"Standard deduction for {year}")
    add("1040:12e", "Standard deduction", values[standard], "eligible single standard deduction",
        (standard, eligibility), form, "Line 12e", "field")
    if year == 2026:
        f("12f", "Non-itemizer charitable deduction — not applicable", (zero,))
    s("1", "Adjusted gross income", values[agi], "copy", ("1040:11b",))
    add("concept:magi_addbacks", "MAGI additions — not applicable", values[zero],
        "explicit absence", (zero,), schedule, "Part I", "concept")
    magi = s("3", "Modified adjusted gross income", values[agi], "AGI + absent addbacks",
             ("1A:1", "concept:magi_addbacks"))
    overtime_line = s(str(y["overtime_input"]), "Qualified overtime compensation",
                      values[overtime], "copy qualified premium, not all wages", (overtime,))
    other_ot_line = "14b" if year == 2025 else "19"
    s(other_ot_line, "Non-W-2 qualified overtime — not applicable", values[zero],
      "explicit absence", (zero,))
    ot_total_line = "14c" if year == 2025 else "20"
    ot_total = s(ot_total_line, "Total qualified overtime compensation",
                 values[overtime_line] + values["1A:" + other_ot_line],
                 "sum", (overtime_line, "1A:" + other_ot_line))
    cap = param("param:overtime_cap", "Single overtime cap", 12500, IRM, "21.6.4.4.3.2")
    capped = s(str(y["overtime_cap"]), "Capped qualified overtime",
               min(values[ot_total], values[cap]), "min", (ot_total, cap))
    magi_line = s(str(y["overtime_magi"]), "MAGI for phaseout", values[magi], "copy", (magi,))
    threshold = param("param:phaseout_threshold", "Single phaseout threshold", 150000,
                      IRM, "21.6.4.4.3.2")
    threshold_line = s(str(y["overtime_threshold"]), "Phaseout threshold", values[threshold],
                       "copy", (threshold,))
    excess = s(str(y["overtime_excess"]), "MAGI exceeding threshold",
               max(D(0), values[magi_line] - values[threshold_line]),
               "subtract_floor_zero", (magi_line, threshold_line))
    if values[excess] != 0:
        raise UnsupportedCase("Phaseout calculation outside supported exercise")
    deduction = s(str(y["overtime_result"]), "Qualified overtime deduction", values[capped],
                  "no phaseout; eligible taxpayer", (capped, excess, eligibility))
    total = s(str(y["schedule_total"]), "Total additional deductions", values[deduction],
              "overtime + explicitly absent other deductions", (deduction, zero))
    f(str(y["overtime_1040"]), "Schedule 1-A additional deductions", (total,))
    f(str(y["qbi_1040"]), "Qualified business income deduction — not applicable", (zero,))
    deduction_lines = ["1040:12e", "1040:13a", "1040:13b"]
    if year == 2026:
        deduction_lines.append("1040:12f")
    f("14", "Total deductions", tuple(deduction_lines))
    taxable = f("15", "Taxable income", ("1040:11b", "1040:14"), "subtract_floor_zero")
    lo, hi, tax = D(str(y["lower"])), D(str(y["upper"])), D(str(y["tax"]))
    if not lo <= values[taxable] < hi:
        raise UnsupportedCase("No sourced IRS tax-table row for taxable income")
    row = add("param:tax_table_row", f"Single tax table interval [{lo}, {hi})", tax,
              "IRS published table cell", (), str(y["table_url"]),
              f"{year} tax table, single, {lo}–{hi}", "parameter")
    add("1040:16", "Income tax", values[row], "tax_table_lookup", (taxable, row),
        str(y["table_url"]), f"Line 16; Single interval [{lo}, {hi})", "field")
    f("17", "Additional tax from Schedule 2 — not applicable", (zero,))
    f("18", "Tax before credits", ("1040:16", "1040:17"))
    f("19", "Child/dependent credit — not applicable", (zero,))
    f("20", "Other nonrefundable credits — not applicable", (zero,))
    f("21", "Total nonrefundable credits", ("1040:19", "1040:20"))
    f("22", "Tax after credits", ("1040:18", "1040:21"), "subtract_floor_zero")
    f("23", "Other taxes — not applicable", (zero,))
    final = f(str(y["total_tax"]), "Total tax", ("1040:22", "1040:23"))
    if year == 2026:
        f("24b", "Form 1062 amount — not applicable", (zero,))
        f("24c", "Total tax plus Form 1062 amount", (final, "1040:24b"))
    return {
        "year": year, "scope": "synthetic exercise; not filing-ready; no professional approval",
        "total_tax_node": final, "total_tax": str(values[final]),
        "nodes": [asdict(node) for node in nodes.values()],
        "edges": [{"from": dep, "to": node.id, "kind": "INPUT_TO"}
                  for node in nodes.values() for dep in node.dependencies],
    }


def lineage(result: dict[str, Any], target: str) -> dict[str, Any]:
    nodes = {node["id"]: node for node in result["nodes"]}
    seen: set[str] = set()

    def walk(key: str) -> None:
        if key in seen:
            return
        if key not in nodes:
            raise UnsupportedCase("Unknown field: " + key)
        seen.add(key)
        for dep in nodes[key]["dependencies"]:
            walk(dep)

    walk(target)
    return {"year": result["year"], "target": target, "scope": result["scope"],
            "nodes": [node for node in result["nodes"] if node["id"] in seen],
            "edges": [edge for edge in result["edges"] if edge["to"] in seen]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, choices=sorted(YEARS))
    parser.add_argument("--line", help="Inspect a field, e.g. 1040:13a or 1A:27")
    args = parser.parse_args()
    years = [args.year] if args.year else sorted(YEARS)
    results = [run(year, CASE) for year in years]
    if args.line:
        results = [lineage(result, args.line) for result in results]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
