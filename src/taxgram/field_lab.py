"""Read-only, synthetic 1040 exercise. No connection to the production approval ledger."""
from dataclasses import asdict, dataclass
from datetime import date
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from graphlib import TopologicalSorter
from types import MappingProxyType
from typing import Literal

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/v1/exercise")
from .single_tables import TABLES
ROWS = tuple(TABLES)


@dataclass(frozen=True)
class Rule:
    label: str
    operation: str
    inputs: tuple[str, ...]
    source: str
    locator: str
    parameter: int | None = None
    intervals: tuple[tuple[int, int, int], ...] = ()


def construct(year: int) -> dict[str, Rule]:
    """Construct a schema from IRS rules alone. No case data is accepted."""
    lo, hi = 0, 100000
    prior = "https://www.irs.gov/pub/irs-prior/"
    form = f"{prior}f1040--{year}.pdf"
    schedule = f"{prior}f1040s1a--{year}.pdf"
    table = (f"{prior}i1040gi--2025.pdf#page=68" if year == 2025
             else "https://www.irs.gov/pub/irs-prior/p1040--2026.pdf#page=2")
    rules: dict[str, Rule] = {}
    bands = tuple((a,b,c) for a,b,c,_ in TABLES[year])

    def add(key: str, label: str, op: str, *inputs: str, value: int | None = None) -> None:
        source = schedule if key.startswith("S") else form
        loc = ("Schedule 1-A " + key[1:] if key.startswith("S") else "1040 " + key)
        if op == "input":
            source, loc = "", "From-Account"
        if key == "16":
            source, loc = table, f"{year} Single · {lo:,} to under {hi:,}"
        if key in rules:
            raise ValueError(key)
        rules[key] = Rule(label, op, inputs, source, loc, value, bands if key == "16" else ())

    for key, label in {"wages": "W-2 wages", "interest": "Taxable bank interest",
                       "premium": "Qualified overtime included in wages",
                       "eligible": "Valid SSN and eligible filing status",
                       "standard": "Eligible for basic single standard deduction",
                       "none": "Other amounts excluded by case scope"}.items():
        add(key, label, "input")
    add("1a", "Wages", "copy", "wages")
    for letter, label in zip("bcdefgh", ["Household wages", "Unreported tips", "Medicaid waiver",
                                        "Dependent care benefits", "Adoption benefits",
                                        "Form 8919 wages", "Other earned income"]):
        add("1" + letter, label, "copy", "none")
    add("1z", "Total wages", "sum", *("1" + c for c in "abcdefgh"))
    add("2a", "Tax-exempt interest", "copy", "none")
    add("2b", "Taxable interest", "copy", "interest")
    for key, label in {"3a": "Qualified dividends", "3b": "Ordinary dividends",
                       "4a": "IRA distributions", "4b": "Taxable IRA distributions",
                       "5a": "Pensions", "5b": "Taxable pensions", "6a": "Social Security",
                       "6b": "Taxable benefits", "7a": "Capital gain or loss",
                       "8": "Additional income"}.items():
        add(key, label, "copy", "none")
    add("9", "Total income", "sum", "1z", "2b", "3b", "4b", "5b", "6b", "7a", "8")
    add("10", "Income adjustments", "copy", "none")
    add("11a", "Adjusted gross income", "subtract", "9", "10")
    add("11b", "AGI carried forward", "copy", "11a")
    add("12e", "Standard deduction", "single deduction", "standard",
        value=15750 if year == 2025 else 16100)
    add("S1", "Adjusted gross income", "copy", "11b")
    add("S3", "Modified AGI", "sum", "S1", "none")
    if year == 2025:
        add("S14a", "W-2 qualified overtime", "copy", "premium")
        add("S14b", "Other qualified overtime", "copy", "none")
        add("S14c", "Total qualified overtime", "sum", "S14a", "S14b")
        base, start, total, ot, qbi = "S14c", 15, "S38", "13b", "13a"
    else:
        add("12f", "Non-itemizer charitable deduction", "copy", "none")
        add("S16a", "W-2 box 12 code TT · assumed one employer", "copy", "premium")
        add("S17", "W-2 qualified overtime", "sum", "S16a", "none")
        add("S19", "Other qualified overtime", "copy", "none")
        add("S20", "Total qualified overtime", "sum", "S17", "S19")
        base, start, total, ot, qbi = "S20", 21, "S44", "13a", "13b"
    cap, magi, limit, gap, result = [f"S{start+i}" for i in (0, 1, 2, 3, 6)]
    add(cap, "Overtime after single cap", "minimum", base, value=12500)
    add(magi, "MAGI for phaseout", "copy", "S3")
    add(limit, "Single phaseout threshold", "constant", value=150000)
    add(gap, "MAGI less threshold", "subtract", magi, limit)
    add(result, "Qualified overtime deduction", "no phaseout", cap, gap, "eligible")
    add(total, "Total additional deductions", "sum", result, "none")
    add(ot, "Schedule 1-A deductions", "copy", total)
    add(qbi, "Qualified business income deduction", "copy", "none")
    add("14", "Total deductions", "sum", "12e", *(["12f"] if year == 2026 else []), "13a", "13b")
    add("15", "Taxable income", "subtract with zero floor", "11b", "14")
    add("16", "Income tax", "single table lookup", "15")
    add("17", "Schedule 2 line 3", "copy", "none")
    add("18", "Tax before credits", "sum", "16", "17")
    add("19", "Dependent credits", "copy", "none")
    add("20", "Schedule 3 credits", "copy", "none")
    add("21", "Total credits", "sum", "19", "20")
    add("22", "Tax after credits", "subtract with zero floor", "18", "21")
    add("23", "Other taxes", "copy", "none")
    add("24" if year == 2025 else "24a", "Total tax", "sum", "22", "23")
    if year == 2026:
        add("24b", "Form 1062 amount", "copy", "none")
        add("24c", "Tax including Form 1062", "sum", "24a", "24b")
    if any(k not in rules for rule in rules.values() for k in rule.inputs):
        raise ValueError("Unresolved dependency")
    TopologicalSorter({k: v.inputs for k, v in rules.items()}).prepare()
    return rules


GRAPHS = {year: MappingProxyType(construct(year)) for year in ROWS}
ALEX = MappingProxyType(dict(wages=60000, interest=500, premium=2000, eligible=1, standard=1, none=0))


def calculate(year: int, rule: Rule, args: list[int]) -> int:
    op, p = rule.operation, rule.parameter
    if op == "copy":
        return args[0]
    if op == "sum":
        return sum(args)
    if op == "subtract":
        return args[0] - args[1]
    if op == "subtract with zero floor":
        return max(0, args[0] - args[1])
    if op == "no phaseout" and args[1] <= 0 and args[2] == 1:
        return args[0]
    if op == "single table lookup":
        matches = [amount for low, high, amount in rule.intervals if low <= args[0] < high]
        if len(matches) == 1:
            return matches[0]
    if p is not None:
        if op == "constant" or (op == "single deduction" and args == [1]):
            return p
        if op == "minimum":
            return min(p, args[0])
    raise ValueError("Outside exercise coverage")


@router.get("/{year}")
def inspect_field(year: int, stage: Literal["schema", "bound", "run"] = "schema",
                  scenario: Literal["alex", "missing", "conflict", "correction"] = "alex",
                  target: str = "") -> dict[str, object]:
    if year not in GRAPHS:
        raise HTTPException(404, "Unsupported year")
    graph = GRAPHS[year]
    target = target or ("24" if year == 2025 else "24a")
    if target not in graph:
        raise HTTPException(404, "Unknown field for this year")
    facts = {} if stage == "schema" else dict(ALEX)
    if scenario == "correction" and facts:
        facts["interest"] = 450
    elif scenario != "alex":
        facts.pop("interest", None)
    conflicts = {"interest": [500, 550]} if stage != "schema" and scenario == "conflict" else {}
    return traverse(year, stage, target, facts, scenario, conflicts, date(year, 12, 31))


def traverse(year, stage, target, facts, scenario, conflicts, effective):
    graph = GRAPHS[year]
    if not date(year, 1, 1) <= effective < date(year + 1, 1, 1):
        raise HTTPException(422, "Date outside graph version")
    if target not in graph:
        raise HTTPException(404, "Unknown field")
    window = dict(valid_from=f"{year}-01-01", valid_until=f"{year+1}-01-01",
                  version=f"{year}.exercise.4")
    nodes, edges = {}, []
    evidence = {"wages": "W-2 box 1", "interest": "1099-INT box 1",
                "premium": "Qualified premium included in wages",
                "eligible": "Filing status and SSN declaration",
                "standard": "Basic deduction eligibility declaration",
                "none": "Explicit exclusion of other amounts"}
    for k, rule in graph.items():
        item = asdict(rule) if not rule.intervals else dict(vars(rule),intervals=())
        if k in evidence:
            item["locator"] = evidence[k]
        elif k != "16":
            if k.startswith("S"):
                page = (2 if k == "S38" else 1) if year == 2025 else (1 if k in ("S1", "S3") else 3 if k == "S44" else 2)
            else:
                page = 2 if k == "11b" or int("".join(c for c in k if c.isdigit())) >= 12 else 1
            item["source"] += f"#page={page}"
        nodes[k] = dict(**item, **window, id=f"{year}/{k}")
        for dep in rule.inputs:
            edges.append(dict(upstream=f"{year}/{dep}", downstream=f"{year}/{k}",
                              relation="feeds", **window))
    order: list[str] = []
    values = dict(facts)
    blocks: dict[str, str] = {}

    def visit(key: str) -> None:
        if key in order:
            return
        rule = graph[key]
        for dep in rule.inputs:
            visit(dep)
        order.append(key)
        if rule.operation == "input":
            if key not in values:
                blocks[key] = "Conflicting interest records" if key in conflicts else "Missing " + key
        elif any(d in blocks for d in rule.inputs):
            blocks[key] = "Blocked by " + ", ".join(d for d in rule.inputs if d in blocks)
        else:
            try:
                values[key] = calculate(year, rule, [values[d] for d in rule.inputs])
            except ValueError as exc:
                blocks[key] = str(exc)

    if stage == "run":
        visit(target)
    hit = None
    if "16" in values and "15" in values:
        a,b,tax,page = next(row for row in TABLES[year] if row[0]<=values["15"]<row[1])
        hit=dict(band=[a,b,tax],page=page,source=graph["16"].source.split("#")[0]+f"#page={page}")
    return dict(table_hit=hit, year=year, version=window["version"], effective=effective, edges=edges, stage=stage, target=target,
                case=None if stage == "schema" else scenario,
                conflicts=conflicts,
                order=order, blockers=blocks, values=values, nodes=nodes,
                status=("blocked" if blocks else "complete") if order else stage,
                scope="Synthetic single-filer exercise only. No filing or professional approval.")


@router.get("/review/comparison")
def comparison(scenario: Literal["alex", "missing", "conflict", "correction"] = "alex") -> dict:
    """Reconcile by meaning, including different printed line numbers."""
    snapshots = {}
    for year in ROWS:
        snapshot = inspect_field(year, "run", scenario)
        amounts = dict(snapshot["values"])
        for key, rule in GRAPHS[year].items():
            if key not in amounts and key not in snapshot["blockers"] and rule.operation != "input":
                amounts.update(inspect_field(year, "run", scenario, key)["values"])
        snapshot["values"] = amounts
        snapshots[year] = snapshot
    pairs = [(k, k) for k in GRAPHS[2025] if k[0].isdigit() and k not in ("13a", "13b", "24")]
    pairs += [("13a", "13b"), ("13b", "13a"), ("24", "24a"), (None, "12f")]
    pairs.sort(key=lambda pair: (int(''.join(c for c in pair[0] or pair[1] if c.isdigit())),
                                 pair[0] or pair[1]))
    lines = []
    for a, b in pairs:
        left = snapshots[2025]["values"].get(a)
        right = snapshots[2026]["values"].get(b)
        lines.append(dict(label=GRAPHS[2026][b].label, keys=[a, b], amounts=[left, right],
                          change=right-left if None not in (left, right) else None))
    return dict(lines=lines, scenario=scenario,
                status="blocked" if any(s["blockers"] for s in snapshots.values()) else "complete",
                sources=[(snapshots[y]["table_hit"] or {}).get("source",GRAPHS[y]["16"].source) for y in ROWS])


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    wages: StrictInt | None = Field(default=None, ge=0, le=150000)
    interest: StrictInt | None = Field(default=None, ge=0, le=1500)
    premium: StrictInt | None = Field(default=None, ge=0, le=150000)
    confirmed: bool = Field(default=False, strict=True)


class Timeline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    effective: date
    revisions: list[Snapshot] = Field(max_length=50)
    revision: StrictInt = Field(ge=0, le=50)


@router.post("/sandbox/{year}")
def sandbox(year: int, timeline: Timeline, target: str = "",
            stage: Literal["schema", "bound", "run"] = "run") -> dict:
    """Stateless replay of full replacement snapshots. Revision zero is always blank."""
    if year not in GRAPHS or timeline.revision > len(timeline.revisions):
        raise HTTPException(422, "Invalid year or revision")
    facts = {}
    history = []
    if stage != "schema":
        for snapshot in timeline.revisions[:timeline.revision]:
            facts = snapshot.model_dump(exclude_none=True)
            if facts.pop("confirmed"):
                facts.update(eligible=1, standard=1, none=0)
            if facts.get("premium", 0) > facts.get("wages", 150000):
                raise HTTPException(422, "Overtime cannot exceed wages")
            history.append(dict(facts))
    response = traverse(year, stage, target or ("24" if year == 2025 else "24a"),
                        facts, "sandbox", {}, timeline.effective)
    response.update(revision=len(history), history=history)
    from .atlas import exercise
    previous = (traverse(year, stage, response["target"], history[-2], "sandbox", {}, timeline.effective)
                if len(history) > 1 and stage == "run" else None)
    response["graph"] = exercise(response, previous)
    return response


@router.get("/atlas/{year}")
def atlas(year: int, stage: Literal["schema", "bound", "run"] = "schema",
          scenario: Literal["alex", "missing", "conflict", "correction"] = "alex"):
    from .atlas import exercise
    snapshot = inspect_field(year, stage, scenario)
    baseline = inspect_field(year, "run") if stage == "run" and scenario == "correction" else None
    return exercise(snapshot, baseline)
