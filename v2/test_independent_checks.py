from copy import deepcopy
import random
import pytest
from independent_checks import check_operation, qualified_tax
from payroll_rules import operate
from tax_worksheet import worksheet
from engine import Engine, knowledge
from lineage import validate_execution
from api import SYNTHETIC
from review_packet import packet


@pytest.mark.parametrize("op,values", [
    ("sum", [100, -200]), ("difference", [100, 200]),
    ("subtract_floor", [100, 200]), ("minimum", [300, 100]),
    ("maximum", [300, 100]), ("positive", [-100]),
    ("nonnegative_minimum", [-100, 100]), ("twenty", [1234500]),
    ("half", [10100]), ("ss_cap", []), ("med_cap", []), ("niit_cap", []),
    ("standard_base", []), ("standard_add", [300]), ("medical_floor", [12345000]),
    ("salt_cap", [55000000]), ("qbi_threshold", [39460000]),
    ("se_net", [1234500]), ("ss_tax", [10000000, 5000000]),
    ("med_tax", [1234500]), ("extra_med", [1234500]), ("niit", [1234500]),
])
def test_independent_arithmetic(op, values):
    assert check_operation(op, values) == operate(op, values)


def test_tax_worksheet_boundaries_and_random():
    rng = random.Random(42)
    cases = [(n, q, g) for n in (0, 99999, 100000, 206700, 394600, 501050, 600050, 751600)
             for q, g in ((0, 0), (10000, 5000), (n, n))]
    for _ in range(500):
        n = rng.randrange(1000000)
        q = rng.randrange(n + 1)
        cases.append((n, q, rng.randrange(n - q + 1)))
    for n, q, g in cases:
        assert qualified_tax(n, q, g) == worksheet(n, q, g, eligible=True)["tax"] * 100


def test_complex_trace_tampering_is_rejected():
    d = knowledge()
    facts = {"1040 15": 20000000}
    from engine import node
    # Exercise a real supported path rather than providing derived overrides.
    from api import SYNTHETIC
    f = dict(SYNTHETIC, **{"1040 25a": 100000})
    run = Engine(d).run("1040 16", dict(f, **{
        "Reviewed adjustments": 0, "Reviewed deduction": 3150000,
        "Reviewed QBI deduction": 0, "Reviewed additional deduction": 0}))
    inputs = dict(f, **{"Reviewed adjustments": 0, "Reviewed deduction": 3150000,
                         "Reviewed QBI deduction": 0, "Reviewed additional deduction": 0})
    assert validate_execution(d, "1040 16", inputs, run)["trace_consistent"]
    bad = deepcopy(run)
    bad["trace"][-1]["cents"] += 100
    assert not validate_execution(d, "1040 16", inputs, bad)["trace_consistent"]


def test_packet_keeps_eob_separate_and_decisions_unapproved():
    docs = [{"role": "input", "digest": "a"*64, "revision": 1, "form": "Medical",
             "observations": [{"label": "Clinic payment", "cents": 10000},
                              {"label": "EOB responsibility only", "cents": 20000}]}]
    result = packet(docs)
    assert result["candidate_reconciliation"]["medical_receipt_total_cents"] == 10000
    assert result["candidate_reconciliation"]["eob_excluded_total_cents"] == 20000
    assert all(d["status"] == "review required" and d["reviewer"] is None for d in result["decisions"])
    with pytest.raises(ValueError):
        packet([dict(docs[0], role="reference")])
