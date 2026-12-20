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
