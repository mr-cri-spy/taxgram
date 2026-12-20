"""Offline, synthetic-only second review of a bounded set of 1040 lines."""
import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import dataclass
from html import escape
from typing import Literal

from taxgram.field_lab import GRAPHS, inspect_field

Scenario = Literal["alex", "missing", "conflict", "correction"]


@dataclass(frozen=True)
class Case:
    name: str
    year: int
    scenario: Scenario
    prepared: tuple[int, int, int, int, int]


CASES = (
    Case("2025 control", 2025, "alex", (60000, 500, 15750, 2000, 4895)),
    Case("2026 control", 2026, "alex", (60000, 500, 16100, 2000, 4843)),
    Case("Wages copied incorrectly", 2025, "alex", (62000, 500, 15750, 2000, 4895)),
    Case("Interest omitted from prepared return", 2026, "alex", (60000, 0, 16100, 2000, 4843)),
    Case("Prior-year deduction carried forward", 2026, "alex", (60000, 500, 15750, 2000, 4843)),
    Case("Overtime not carried to the correct line", 2026, "alex", (60000, 500, 16100, 0, 4843)),
    Case("Total tax copied incorrectly", 2025, "alex", (60000, 500, 15750, 2000, 4843)),
    Case("Interest evidence not supplied", 2025, "missing", (60000, 500, 15750, 2000, 4895)),
    Case("Interest evidence conflicts", 2026, "conflict", (60000, 500, 16100, 2000, 4843)),
    Case("Reconciled interest control", 2026, "correction", (60000, 450, 16100, 2000, 4837)),
)

CONCEPTS = ("Wages", "Taxable interest", "Standard deduction", "Qualified overtime deduction", "Total tax")
EVIDENCE = {
    "wages": "Synthetic W-2 box 1",
    "interest": "Synthetic taxable bank interest; assumed 1099-INT box 1",
    "eligible": "Fixture attests eligible filing status and valid SSN; no ID supplied",
    "standard": "Fixture attests eligibility for the basic Single standard deduction",
    "none": "Fixture explicitly excludes other in-scope amounts",
}
SCOPE = (
    "Synthetic cases only. Five federal Form 1040 concepts; Single filer; two tax-table intervals "
    "per year. This is not tax preparation, e-filing, CPA sign-off, or a finding about an "
    "entire return. Seeded prepared values are independent line edits, not coherent full returns."
)


def review_case(case: Case) -> dict:
    year = case.year
    keys = ("1a", "2b", "12e", "13b" if year == 2025 else "13a", "24" if year == 2025 else "24a")
    rows = []
    graph = GRAPHS[year]
    for concept, target, prepared in zip(CONCEPTS, keys, case.prepared, strict=True):
        trace = inspect_field(year, "run", case.scenario, target)
        if trace["status"] == "blocked":
            status, expected, delta = "blocked", None, None
        else:
            expected = trace["values"][target]
            delta = prepared - expected
            status = "match" if delta == 0 else "mismatch"
        nodes = []
        for key in trace["order"]:
            rule = graph[key]
            if key == "premium":
                evidence = "Synthetic W-2 box 1 qualified premium" if year == 2025 else "Synthetic W-2 box 12 code TT"
            else:
                evidence = EVIDENCE.get(key)
            locator = rule.locator
            if rule.intervals and trace["values"].get("15") is not None:
                taxable = trace["values"]["15"]
                for lower, upper, _ in rule.intervals:
                    if lower <= taxable < upper:
                        locator = f"{year} Single: {lower:,} to under {upper:,}"
            nodes.append(dict(
                field=key, label=rule.label, value=trace["values"].get(key),
                result_blocker=trace["blockers"].get(key), operation=rule.operation,
                upstream=list(rule.inputs), source=rule.source or None, locator=locator,
                evidence=evidence, conflicting_values=trace["conflicts"].get(key),
                rule_parameter=rule.parameter,
            ))
        rows.append(dict(concept=concept, line=target, prepared=prepared, expected=expected,
                         delta=delta, status=status, rule_version=trace["version"], trace=nodes))
    return dict(case=case.name, tax_year=year, scenario=case.scenario, rows=rows)


def report() -> dict:
    cases = [review_case(case) for case in CASES]
    counts = Counter(row["status"] for case in cases for row in case["rows"])
    return {"scope": SCOPE, "counts": dict(counts), "cases": cases}


def html_report(result: dict) -> str:
    def e(value: object) -> str:
        return escape(str(value), quote=True)

    def money(value: int | None) -> str:
        if value is None:
            return "Not calculated"
        return ("−" if value < 0 else "") + f"\u0024{abs(value):,}"

    chunks = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TaxGram | 1040 second review</title>
<style>
:root{font:16px system-ui;color:#142638;background:#edf2f6}body{max-width:1080px;margin:auto;padding:1.2rem}
header,section{background:white;border:1px solid #d2dce6;border-radius:16px;padding:1.1rem;margin-bottom:1rem}
h1,h2,p{margin:0 0 .55rem}small{font-weight:700;letter-spacing:.07em;color:#355b7b}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:610px}caption{text-align:left}
td,th{padding:.55rem;text-align:left;border-bottom:1px solid #d9e2eb;vertical-align:top}
summary{cursor:pointer;font-weight:650}li{margin:.35rem 0}a{color:#06538f}.mismatch{color:#9c3000}
.blocked{color:#772d83}.match{color:#176044}:focus-visible{outline:3px solid #06538f;outline-offset:2px}
@media print{body{padding:0;background:white}section{break-inside:avoid}}
</style><main><header><small>TAXGRAM / SYNTHETIC PILOT</small><h1>1040 second review</h1>''']
    counts = result["counts"]
    chunks.append(f'<p>{e(result["scope"])}</p><p><strong>{len(result["cases"])} cases · '
                  f'{counts["match"]} matched · {counts["mismatch"]} mismatches · '
                  f'{counts["blocked"]} blocked</strong></p><p>Open a trace to see the rule, IRS '
                  'source, and input evidence. Blocked lines require reviewer action.</p></header>')
    for index, case in enumerate(result["cases"], start=1):
        chunks.append(f'<section><h2>TG-{index:02} · {e(case["case"])} · {e(case["tax_year"])}</h2><div class="scroll">'
                      '<table><thead><tr><th scope="col">Line and evidence</th><th scope="col">Prepared</th>'
                      '<th scope="col">Recomputed</th><th scope="col">Difference</th>'
                      '<th scope="col">Finding</th></tr></thead><tbody>')
        for row in sorted(case["rows"], key=lambda row: row["status"] == "match"):
            chunks.append(f'<tr><th scope="row"><details><summary>{e(row["line"])} · {e(row["concept"])}</summary>'
                          f'<small>Rule set {e(row["rule_version"])}</small><ol>')
            for node in row["trace"]:
                source = (f'<a href="{e(node["source"])}">{e(node["locator"])}</a>'
                          if node["source"] else e(node["evidence"]))
                value = node["result_blocker"] or str(node["value"])
                upstream = ", ".join(node["upstream"]) or "none"
                detail = (f' · parameter: {e(node["rule_parameter"])}'
                          if node["rule_parameter"] is not None else '')
                if node["conflicting_values"]:
                    detail += f' · competing values: {e(node["conflicting_values"])}'
                chunks.append(f'<li>{e(node["label"])}: {e(value)} · {source} · '
                              f'{e(node["operation"])} · inputs: {e(upstream)}{detail}</li>')
            status = e(row["status"])
            delta = "—" if row["delta"] is None else money(row["delta"])
            chunks.append(f'</ol></details></th><td>{money(row["prepared"])}</td>'
                          f'<td>{money(row["expected"])}</td><td>{delta}</td>'
                          f'<td class="{status}">{status.title()}</td></tr>')
        chunks.append('</tbody></table></div></section>')
    return "\n".join(chunks) + "</main></html>\n"


def worksheet() -> None:
    """Baseline packet without case labels, expected values, or seeded-error answers."""
    writer = csv.writer(sys.stdout)
    writer.writerow(("case_id", "year", "W-2 wages and qualified overtime in wages",
                     "Bank interest evidence", "Other eligibility and scope facts", *CONCEPTS))
    for index, case in enumerate(CASES, start=1):
        interest = {"alex": "500", "missing": "Not supplied", "conflict": "500 and 550; unresolved",
                    "correction": "450; corrected evidence"}[case.scenario]
        box = "box 1 support" if case.year == 2025 else "box 12 code TT"
        writer.writerow((f"TG-{index:02}", case.year, f"60000 wages; 2000 qualified premium; {box}",
                         interest, "Single; age 35; valid SSN; basic standard deduction; "
                         "no dependents or other amounts in scope", *case.prepared))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--format", choices=("html", "json", "worksheet"), default="html")
    args = parser.parse_args()
    if args.format == "worksheet":
        worksheet()
        return
    result = report()
    if args.format == "html":
        sys.stdout.write(html_report(result))
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
