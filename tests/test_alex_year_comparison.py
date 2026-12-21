"""Independently checked IRS table values and lineage contracts."""
import importlib.util
import sys
import unittest
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "alex_year_comparison", Path(__file__).parents[1] / "scripts/alex_year_comparison.py"
)
assert SPEC is not None and SPEC.loader is not None
module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class AlexComparisonTests(unittest.TestCase):
    def verify_year(self, year, deduction, taxable, tax, overtime_field, schedule_field, tax_field):
        result = module.run(year, module.CASE)
        nodes = {n["id"]: n for n in result["nodes"]}
        self.assertEqual(nodes["1040:9"]["value"], "60500")
        self.assertEqual(nodes["1040:11a"]["value"], "60500")
        self.assertEqual(nodes["1040:14"]["value"], deduction)
        self.assertEqual(nodes["1040:15"]["value"], taxable)
        self.assertEqual(result["total_tax"], tax)
        self.assertEqual(result["total_tax_node"], "1040:" + tax_field)
        self.assertEqual(nodes["1040:" + overtime_field]["dependencies"], ("1A:" + schedule_field,))
        self.assertEqual(nodes["1040:" + overtime_field]["value"], "2000")
        self.assertTrue(all(n["year"] == year and n["source"] and n["locator"] for n in nodes.values()))
        self.assertTrue(all(e["from"] in nodes and e["to"] in nodes for e in result["edges"]))
        trail = module.lineage(result, "1040:" + tax_field)
        self.assertTrue({"fact:wages", "fact:interest", "fact:overtime", "param:tax_table_row"} <= {
            n["id"] for n in trail["nodes"]
        })
        self.assertEqual(result, module.run(year, module.CASE))

    def test_2025(self):
        self.verify_year(2025, "17750", "42750", "4895", "13b", "38", "24")

    def test_2026(self):
        self.verify_year(2026, "18100", "42400", "4843", "13a", "44", "24a")

    def test_independent_midpoint_crosscheck(self):
        # Independent calculation for these two ordinary-income bands only.
        for year, threshold, midpoint, expected in [(2025, 11925, 42775, 4895),
                                                     (2026, 12400, 42425, 4843)]:
            with self.subTest(year=year):
                t = Decimal(threshold)
                calculated = (t * Decimal(".10") +
                              (Decimal(midpoint) - t) * Decimal(".12")).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
                self.assertEqual(calculated, expected)
                self.assertEqual(Decimal(module.run(year, module.CASE)["total_tax"]), calculated)

    def test_missing_is_not_zero(self):
        for key in ["interest", "qualified_overtime_in_wages", "ssn_valid"]:
            with self.subTest(key=key):
                facts = dict(module.CASE)
                del facts[key]
                with self.assertRaises(module.UnsupportedCase):
                    module.run(2025, facts)

    def test_unsupported_changes_block(self):
        with self.assertRaises(module.UnsupportedCase):
            module.run(2025, {**module.CASE, "wages": 65000})
        with self.assertRaises(module.UnsupportedCase):
            module.run(2027, module.CASE)
        with self.assertRaises(module.UnsupportedCase):
            module.lineage(module.run(2025, module.CASE), "1040:24a")

    def test_2026_carry_forward_and_qbi_collision(self):
        result = module.run(2026, module.CASE)
        nodes = {n["id"]: n for n in result["nodes"]}
        self.assertEqual(nodes["1040:24c"]["value"], "4843")
        self.assertEqual(nodes["1040:13b"]["value"], "0")
        self.assertEqual(nodes["1040:12f"]["value"], "0")

    def test_every_field_has_reachable_fact_or_parameter(self):
        for year in module.YEARS:
            result = module.run(year, module.CASE)
            for node in result["nodes"]:
                if node["kind"] != "field":
                    continue
                trail = module.lineage(result, node["id"])
                self.assertTrue(any(n["kind"] in {"fact", "parameter"} for n in trail["nodes"]))
                self.assertTrue(all(n["year"] == year for n in trail["nodes"]))


if __name__ == "__main__":
    unittest.main()
