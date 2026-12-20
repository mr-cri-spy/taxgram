"""Acceptance checks independent of the report's generated labels."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from taxgram.review_pilot import html_report, report


class TestPilot(unittest.TestCase):
    def test_fixed_batch(self):
        result = report()
        self.assertEqual(len(result["cases"]), 10)
        self.assertEqual(result["counts"], {"match": 39, "mismatch": 5, "blocked": 6})
        for index, line in enumerate(("1a", "2b", "12e", "13a", "24"), start=2):
            mismatches = [row["line"] for row in result["cases"][index]["rows"]
                          if row["status"] == "mismatch"]
            self.assertEqual(mismatches, [line])

    def test_controls_and_verified_table_cells(self):
        cases = report()["cases"]
        for ix, line, total in ((0, "24", 4895), (1, "24a", 4843), (9, "24a", 4837)):
            row = cases[ix]["rows"][-1]
            self.assertEqual((row["line"], row["expected"], row["delta"]), (line, total, 0))
            tax_table = next(node for node in row["trace"] if node["field"] == "16")
            self.assertIn("irs.gov", tax_table["source"])
            self.assertIn(str(cases[ix]["tax_year"]), tax_table["locator"])
            self.assertIn("42,350" if ix == 9 else "42,750" if ix == 0 else "42,400",
                          tax_table["locator"])

    def test_blocked_is_not_zero(self):
        cases = report()["cases"]
        for ix in (7, 8):
            rows = cases[ix]["rows"]
            self.assertEqual({r["concept"] for r in rows if r["status"] == "blocked"},
                             {"Taxable interest", "Qualified overtime deduction", "Total tax"})
            self.assertEqual(rows[0]["expected"], 60000)
            self.assertIsNone(rows[-1]["expected"])
            self.assertIsNone(rows[-1]["delta"])
            evidence = next(n for n in rows[-1]["trace"] if n["field"] == "interest")
            self.assertIn("interest", evidence["result_blocker"].lower())
            self.assertEqual(evidence["conflicting_values"], [500, 550] if ix == 8 else None)

    def test_trace_uses_year_specific_overtime_path(self):
        for ix, target, carry, box in ((0, "13b", "S38", "box 1"),
                                       (1, "13a", "S44", "code TT")):
            row = report()["cases"][ix]["rows"][3]
            self.assertEqual(row["line"], target)
            by_field = {n["field"]: n for n in row["trace"]}
            self.assertEqual(by_field[target]["upstream"], [carry])
            self.assertEqual(by_field["S1"]["upstream"], ["11b"])
            self.assertIn(box, by_field["premium"]["evidence"])
            self.assertTrue(all(n["source"].startswith("https://www.irs.gov/")
                                for n in row["trace"] if n["source"]))

    def test_html_is_standalone_and_has_traces(self):
        page = html_report(report())
        self.assertIn("<summary>24a · Total tax</summary>", page)
        self.assertIn("competing values: [500, 550]", page)
        self.assertIn("Not calculated", page)
        self.assertNotIn("<script", page)
        self.assertNotIn("<form", page)

    def test_cli(self):
        src = Path(__file__).resolve().parents[1] / "src"
        env = dict(os.environ, PYTHONPATH=str(src))
        cmd = [sys.executable, "-m", "taxgram.review_pilot"]
        raw = subprocess.check_output([*cmd, "--format", "json"], env=env, text=True)
        self.assertEqual(json.loads(raw), report())
        self.assertEqual(subprocess.check_output(cmd, env=env, text=True), html_report(report()))
        worksheet = subprocess.check_output([*cmd, "--format", "worksheet"], env=env, text=True)
        self.assertEqual(len(worksheet.splitlines()), 11)
        self.assertIn("TG-10", worksheet)
        self.assertNotIn("Wages copied incorrectly", worksheet)
        refused = subprocess.run([*cmd, "taxpayer.csv"], env=env, capture_output=True, check=False)
        self.assertEqual(refused.returncode, 2)
