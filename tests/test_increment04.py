"""Static provisioning checks and independent synthetic KPI expectations."""
import json
from pathlib import Path
import unittest
from scripts.verify_increment04 import expected_metrics

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text())


class Increment04Tests(unittest.TestCase):
    def test_reference_batch(self):
        m = expected_metrics(303, 20, 42, .08)
        self.assertEqual((m["events"], m["completed"], m["eligible"], m["passed"], m["failed"]), (60,20,20,13,7))
        self.assertEqual(m["fpy"], 65)
        self.assertGreater(m["mean_cycle"], 12)
        self.assertLess(m["mean_cycle"], 24)

    def test_zero_and_full_defects(self):
        for rate, expected in [(0, 100), (1, 0)]:
            self.assertEqual(expected_metrics(304, 10, 42, rate)["fpy"], expected)

    def test_dashboard_source_and_filters(self):
        dash = load("grafana/dashboards/manufacturing.json")
        source = load("grafana/provisioning/datasources/postgres.yaml")["datasources"][0]
        self.assertEqual(source["user"], "smdp_grafana")
        self.assertEqual(source["secureJsonData"]["password"], "$GRAFANA_DB_PASSWORD")
        self.assertEqual(dash["uid"], "smdp-manufacturing")
        self.assertEqual(len(dash["panels"]), 14)
        self.assertEqual(len({p["id"] for p in dash["panels"]}), 14)
        for panel in dash["panels"]:
            for target in panel["targets"]:
                self.assertEqual(target["datasource"]["uid"], source["uid"])
                query = target["rawSql"]
                self.assertIn("smdp_analytics.", query)
                if "recent_qc_monitor" not in query:
                    self.assertIn("${batch:sqlstring}", query)
                    self.assertIn("$__timeFilter", query)

    def test_alert(self):
        rule = load("grafana/provisioning/alerting/qc.yaml")["groups"][0]["rules"][0]
        self.assertEqual(rule["condition"], "C")
        self.assertEqual(rule["data"][0]["datasourceUid"], "smdp-postgres")
        self.assertIn("recent_qc_monitor", rule["data"][0]["model"]["rawSql"])
        self.assertEqual(rule["data"][2]["model"]["conditions"][0]["evaluator"],
                         {"type":"gt", "params":[20]})
        self.assertEqual(rule["for"], "1m")
        # Grafana 12 rejects an explicitly configured "strict" reducer mode.
        # With settings omitted, the normal reduction behavior is used.
        reduce = next(q["model"] for q in rule["data"] if q["refId"]=="B")
        self.assertEqual(reduce["type"], "reduce")
        self.assertEqual(reduce["reducer"], "last")
        self.assertEqual(reduce["expression"], "A")
        self.assertNotIn("settings", reduce)


if __name__ == "__main__":
    unittest.main()
