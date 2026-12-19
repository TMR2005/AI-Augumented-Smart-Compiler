import shutil
import unittest

from dashboard.server import app, BENCH


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def compile(self, source, **options):
        body = {"source": source, "budget": 4, "mode": "schedule", **options}
        return self.client.post("/api/compile", json=body)

    def test_study_has_sources_and_paired_baselines(self):
        payload = self.client.get("/api/data").get_json()
        for rows in payload["studies"].values():
            self.assertTrue(rows)
            keys = {(r["program"], r["repeat"], r["registers"], r["arm"]) for r in rows}
            for program, trial, budget, arm in keys:
                self.assertIn(program, payload["sources"])
                self.assertIn((program, trial, budget, "traditional"), keys)

    def test_validation(self):
        for options in ({"budget": 0}, {"budget": True}, {"budget": 17},
                        {"mode": "server"}, {"mode": "hybrid"}, {"mode": "ai"}):
            self.assertEqual(self.compile("print(1);", **options).status_code, 400)
        response = self.client.post("/api/compile", json={}, headers={"Origin": "https://example.com"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/.env.local").status_code, 404)

    def test_diagnostics(self):
        for source in ("print(@1);", "int a = ;", "print(missing);"):
            response = self.compile(source)
            self.assertEqual(response.status_code, 422)
            self.assertTrue(response.json["error"])

    def test_real_allocation(self):
        source = (BENCH / "cases/hot_loop.mc").read_text()
        result = self.compile(source, mode="traditional").json
        self.assertEqual(len(result["flow"]), len(result["tac"].splitlines()))
        self.assertTrue(any(0 <= row[0] < i for i, row in enumerate(result["flow"])))
        self.assertIn("STATEMENTS", result["ast"])
        self.assertGreater(int(result["costs"][0]["slots"]), 0)
        for i, (_, location, *edges) in enumerate(result["variables"]):
            for j in edges:
                self.assertIn(i, result["variables"][j][2:])
                self.assertNotEqual(location, result["variables"][j][1])
        if shutil.which("java"):
            self.assertEqual(result["output"], "855")
            self.assertGreater(result["executed"], 0)
