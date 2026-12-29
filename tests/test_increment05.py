"""Offline regression for QA helpers, report behavior and Grafana query fixtures."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.run_qa import choose_base, empty_range
from scripts.verify_grafana import panel_target, field_values, scalar

ROOT=Path(__file__).resolve().parents[1]


class QATests(unittest.TestCase):
    def test_batch_substitution_retains_time_macro(self):
        dashboard=json.loads((ROOT/"grafana/dashboards/manufacturing.json").read_text())
        panel=dashboard["panels"][4]
        query=panel_target(panel,905004)["rawSql"]
        self.assertIn("'BATCH-905004'",query)
        self.assertIn("$__timeFilter",query)
        self.assertIn("$__timeGroupAlias(completed_at,1m)",query)
        self.assertNotIn("${batch",query)
        self.assertIn("${batch:sqlstring}",panel["targets"][0]["rawSql"])

    def test_batch_rejects_non_numeric(self):
        with self.assertRaises(ValueError):
            panel_target({}, "1';DROP TABLE")
        with self.assertRaises(ValueError):
            panel_target({}, 1000000)

    def test_grafana_data_frame_extraction(self):
        f={"schema":{"fields":[{"name":"outcome"},{"name":"devices"}]},
           "data":{"values":[["PASS","FAIL"],[13,7]]}}
        self.assertEqual(field_values([f],"devices"),[13,7])
        with self.assertRaises(RuntimeError):
            scalar([f],"devices")
        one={"schema":{"fields":[{"name":"fpy"}]},"data":{"values":[[65]]}}
        self.assertEqual(scalar([one],"fpy"),65)

    @patch("scripts.run_qa.call",return_value=(200,[]))
    def test_unused_range(self,call):
        self.assertTrue(empty_range(905000))
        self.assertEqual(call.call_count,7)
        self.assertEqual(choose_base(905000),905000)

    @patch("scripts.run_qa.call",return_value=(200,[{"event_id":"existing"}]))
    def test_reject_existing_range(self,call):
        with self.assertRaises(RuntimeError):
            choose_base(905000)
        self.assertEqual(call.call_count,1)

    @patch("scripts.run_qa.call",return_value=(503,{}))
    def test_api_unavailable_is_not_empty(self,call):
        with self.assertRaises(RuntimeError):
            empty_range(905000)


if __name__=="__main__":
    unittest.main()
