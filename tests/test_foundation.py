"""Dependency-free scaffold smoke tests; not a full JSON Schema validator."""
from datetime import datetime
import json
from pathlib import Path
import re
import unittest

from simulator.example_event import sample_event

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "contracts/production-event-v1.json").read_text(encoding="utf-8"))


class FoundationTests(unittest.TestCase):
    def test_sample_required_keys_and_ids(self):
        event = sample_event()
        self.assertEqual(set(event), set(CONTRACT["required"]))
        for key in ("event_id", "device_id", "batch_id"):
            self.assertRegex(event[key], CONTRACT["properties"][key]["pattern"])

    def test_station_event_pair(self):
        event = sample_event()
        rule = next(rule for rule in CONTRACT["allOf"]
                    if rule["if"]["properties"].get("station_id", {}).get("const") == event["station_id"])
        self.assertEqual(event["event_type"], rule["then"]["properties"]["event_type"]["const"])

    def test_timestamp_and_measurements(self):
        event = sample_event()
        self.assertIsNotNone(datetime.fromisoformat(event["timestamp"]).utcoffset())
        self.assertGreater(event["cycle_time_seconds"], 0)
        self.assertTrue(all(isinstance(v, (int, float)) and not isinstance(v, bool)
                            for v in event["measurements"].values()))
        self.assertEqual(event["result"], "PASS")
        self.assertIsNone(event["defect_code"])
        self.assertEqual(json.loads(json.dumps(event, allow_nan=False)), event)

    def test_seed_station_ids_match_contract(self):
        sql = (ROOT / "database/schema.sql").read_text(encoding="utf-8")
        seed_ids = re.findall(r"\('(ST-\d\d)',", sql)
        self.assertEqual(seed_ids, CONTRACT["properties"]["station_id"]["enum"])


if __name__ == "__main__":
    unittest.main()
