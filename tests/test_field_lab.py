from concurrent.futures import ThreadPoolExecutor
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from taxgram.field_lab import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)


class TestFieldLab(unittest.TestCase):
    def test_separation(self):
        for year, expected in [(2025, 4895), (2026, 4843)]:
            path = f"/v1/exercise/{year}"
            schema, bound, run = [client.get(path, params={"stage": s}).json()
                                  for s in ("schema", "bound", "run")]
            self.assertEqual(schema["values"], {})
            self.assertIsNone(schema["case"])
            self.assertEqual(bound["order"], [])
            self.assertEqual(bound["values"]["wages"], 60000)
            self.assertEqual(schema["nodes"], run["nodes"])
            self.assertEqual(run["values"][run["target"]], expected)
            for i, k in enumerate(run["order"]):
                self.assertTrue(set(run["nodes"][k]["inputs"]) <= set(run["order"][:i]))

    def test_target_scope(self):
        r = client.get("/v1/exercise/2025?stage=run&scenario=missing&target=1a").json()
        self.assertEqual(r["order"], ["wages", "1a"])
        self.assertEqual(r["status"], "complete")
        self.assertNotIn("9", r["values"])

    def test_isolated_instances(self):
        def check(s):
            return client.get("/v1/exercise/2026?stage=run&scenario=" + s).json()
        cases = ["alex", "missing", "conflict"] * 4
        with ThreadPoolExecutor(4) as pool:
            for case, r in zip(cases, pool.map(check, cases)):
                self.assertEqual("24a" in r["values"], case == "alex")
                self.assertEqual(bool(r["conflicts"]), case == "conflict")

    def test_invalid(self):
        for path in ("2027", "2026?target=24", "2025?stage=approve", "2025?scenario=private"):
            self.assertIn(client.get("/v1/exercise/" + path).status_code, [404, 422])

    def test_semantic_comparison(self):
        for scenario, totals in [("alex", [4895, 4843]), ("correction", [4889, 4837]),
                                 ("missing", [None, None]), ("conflict", [None, None])]:
            report = client.get("/v1/exercise/review/comparison?scenario=" + scenario).json()
            by_key = {row["keys"][0]: row for row in report["lines"]}
            self.assertEqual(by_key["24"]["amounts"], totals)
            self.assertEqual(by_key["13b"]["keys"], ["13b", "13a"])
            self.assertEqual(by_key["1a"]["amounts"], [60000, 60000])
            self.assertEqual(by_key["24"]["change"], -52 if totals[0] else None)
            self.assertEqual(by_key[None]["amounts"], [None, 0])

    def test_lookup_boundaries(self):
        from taxgram.field_lab import GRAPHS, calculate
        for year in [2025, 2026]:
            rule = GRAPHS[year]["16"]
            for lo, hi, expected in rule.intervals:
                for amount in (lo, hi-1):
                    self.assertEqual(calculate(year, rule, [amount]), expected)
            with self.assertRaises(ValueError):
                calculate(year, rule, [rule.intervals[-1][1]])

    def test_integrated_routes(self):
        from taxgram.api import app as application
        api = TestClient(application)
        self.assertEqual(api.get("/v1/exercise/2025?stage=run").json()["values"]["24"], 4895)
        self.assertEqual(api.get("/v1/exercise/review/comparison").json()["status"], "complete")

    def test_rule_windows(self):
        for y in (2025, 2026):
            graph = client.get(f"/v1/exercise/{y}").json()
            nodes = graph["nodes"]
            self.assertEqual(nodes["S1"]["inputs"], ["11b"])
            for k, node in nodes.items():
                self.assertEqual(node["valid_from"], f"{y}-01-01")
                self.assertEqual(node["valid_until"], f"{y+1}-01-01")
                self.assertTrue(node["locator"])
                if node["operation"] != "input":
                    self.assertIn("https://www.irs.gov/", node["source"])
                    self.assertIn("#page=", node["source"])
                edges = [e for e in graph["edges"] if e["downstream"] == node["id"]]
                self.assertEqual([e["upstream"] for e in edges], [nodes[x]["id"] for x in node["inputs"]])
                for edge in edges:
                    self.assertEqual(edge["valid_from"], node["valid_from"])
                    self.assertEqual(edge["valid_until"], node["valid_until"])

    def test_replay(self):
        path = "/v1/exercise/sandbox/2025"
        first = dict(wages=59900, premium=1900, confirmed=True)
        book = [first, dict(first, interest=500), dict(first, interest=450)]
        def run(n, rows=book, effective="2025-01-01", suffix=""):
            return client.post(path + suffix, json=dict(revisions=rows, revision=n, effective=effective))
        self.assertEqual(run(0).json()["values"].get("wages"), None)
        self.assertEqual(run(1).json()["status"], "blocked")
        self.assertEqual(run(2).json()["values"]["24"], 4895)
        self.assertEqual(run(3).json()["values"]["24"], 4889)
        self.assertEqual(run(2).json()["history"], [run(1).json()["history"][0],run(2).json()["history"][1]])
        self.assertEqual(run(0, [], suffix="?stage=schema").json()["values"], {})
        self.assertEqual(run(1, [dict(wages=72000)], suffix="?target=1a").json()["values"]["1a"], 72000)
        self.assertEqual(run(1, [dict(first, interest=0, wages=140000)]).json()["status"], "blocked")
        for response in [run(4), run(1, effective="2026-01-01"), run(1, [dict(wages=-1)]),
                         run(1, [dict(wages=10, premium=11)]), run(1, [dict(name="invalid")])]:
            self.assertEqual(response.status_code, 422)
