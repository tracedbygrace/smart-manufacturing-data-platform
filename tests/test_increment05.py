"""Offline regression for QA helpers, report behavior and Grafana query fixtures."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from scripts.run_qa import choose_base, empty_range, main
from scripts.verify_grafana import Grafana, panel_target, field_values, scalar, validate_datasource, fixture_start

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


    def test_postgres_datasource_aliases(self):
        for plugin in ("postgres", "grafana-postgresql-datasource"):
            with self.subTest(plugin=plugin):
                self.assertEqual(validate_datasource({"uid":"smdp-postgres","type":plugin,
                     "user":"smdp_grafana"}),plugin)
                self.assertEqual(validate_datasource({"uid":"smdp-postgres","type":plugin,
                     "jsonData":{"user":"smdp_grafana"}}),plugin)
                self.assertEqual(validate_datasource({"uid":"smdp-postgres","type":plugin}),plugin)

    def test_datasource_rejects_wrong_uid_type_and_user(self):
        good={"uid":"smdp-postgres","type":"postgres","user":"smdp_grafana"}
        for change in ({"uid":"other"},{"type":"mysql"},{"user":"smdp"},
                       {"jsonData":{"user":"smdp"}}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                validate_datasource(dict(good,**change))

    def test_query_uses_returned_plugin_id_without_mutating_target(self):
        g=Grafana("test")
        g.datasource_type="grafana-postgresql-datasource"
        target={"datasource":{"uid":"smdp-postgres","type":"postgres"},"rawSql":"SELECT 1"}
        now=datetime.now(timezone.utc)
        with patch.object(g,"call",return_value={"results":{"A":{"frames":[]}}}) as api:
            g.query(target,now,now)
            query=api.call_args.args[1]["queries"][0]
            self.assertEqual(query["datasource"]["type"],"grafana-postgresql-datasource")
            self.assertEqual(query["datasource"]["uid"],"smdp-postgres")
            self.assertEqual(target["datasource"]["type"],"postgres")
        with self.assertRaises(RuntimeError):
            g.query({"datasource":{"uid":"other","type":"postgres"}},now,now)

    @patch("scripts.verify_grafana.call")
    def test_existing_fixture_start(self, api):
        api.return_value=(200,[{"timestamp":"2026-12-30T12:00:10Z"}]*60)
        self.assertEqual(fixture_start(905004).isoformat(),"2026-12-30T12:00:09+00:00")
        self.assertIn("BATCH-905004",api.call_args.args[1])
        api.return_value=(200,[])
        with self.assertRaises(RuntimeError):
            fixture_start(905004)


    def test_alert_only_separate_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            full=root/"artifacts/qa/acceptance.json"
            full.parent.mkdir(parents=True)
            full.write_text("previous full report")
            with patch("scripts.run_qa.ROOT",root), \
                 patch.object(sys,"argv",["run_qa","--alert-only","--prompt-password"]), \
                 patch("scripts.run_qa.grafana_password",return_value="test"), \
                 patch("scripts.run_qa.wait_api"), \
                 patch("scripts.run_qa.Grafana"), \
                 patch("scripts.run_qa.choose_base",return_value=905000), \
                 patch("scripts.run_qa.exercise_alert") as exercise, \
                 patch("scripts.run_qa.run") as command:
                self.assertEqual(main(),0)
                exercise.assert_called_once_with("test",905000)
                command.assert_not_called()
            self.assertEqual(full.read_text(),"previous full report")
            report=json.loads((root/"artifacts/qa-alert/acceptance.json").read_text())
            self.assertEqual(report["scope"],"alert-only")
            self.assertEqual(report["status"],"passed")
            self.assertEqual(len(report["steps"]),1)
            self.assertTrue(report["steps"][0]["name"].startswith("QA-12"))


if __name__=="__main__":
    unittest.main()
