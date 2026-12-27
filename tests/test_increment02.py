"""Simulator and HTTP contract tests with an injected in-memory store."""
from copy import deepcopy
import unittest
from fastapi.testclient import TestClient

from api.database import Conflict, StorageUnavailable
from api.main import create_app
from api.models import validate_event
from simulator.generator import generate_events


class FakeStore:
    """Test double for HTTP semantics; not evidence of PostgreSQL integration."""
    def __init__(self):
        self.data = {}
        self.devices = {}
        self.ready = True

    def health(self):
        if not self.ready:
            raise StorageUnavailable()
        return True

    def ingest(self, event):
        old = self.data.get(event["event_id"])
        if old is not None:
            if old != event:
                raise Conflict("Event conflict")
            return False
        if self.devices.get(event["device_id"], event["batch_id"]) != event["batch_id"]:
            raise Conflict("Batch conflict")
        self.devices[event["device_id"]] = event["batch_id"]
        self.data[event["event_id"]] = deepcopy(event)
        return True

    def stations(self):
        return [{"station_id": "ST-01"}, {"station_id": "ST-02"}, {"station_id": "ST-03"}]

    def events(self, batch_id, station_id, device_id, limit):
        return [e for e in self.data.values()
                if all(value is None or e[key] == value for key, value in
                       (("batch_id", batch_id), ("station_id", station_id), ("device_id", device_id)))][:limit]

    def trace(self, device_id, limit):
        if device_id not in self.devices:
            return None
        events = [e for e in self.data.values() if e["device_id"] == device_id]
        return {"device": {"device_id": device_id, "batch_id": self.devices[device_id]},
                "events": events[:limit], "truncated": len(events) > limit}


class SimulatorTests(unittest.TestCase):
    def test_reproducibility_and_contract(self):
        events = list(generate_events(100, 25))
        self.assertEqual(events, list(generate_events(100, 25)))
        self.assertEqual(len(events), 75)
        self.assertEqual(len({e["event_id"] for e in events}), 75)
        self.assertEqual(len({e["device_id"] for e in events}), 25)
        self.assertTrue(all(not validate_event(e) for e in events))

    def test_three_stations_and_time_order(self):
        events = list(generate_events(100, 3))
        for i in range(0, len(events), 3):
            group = events[i:i + 3]
            self.assertEqual([e["station_id"] for e in group], ["ST-01", "ST-02", "ST-03"])
            self.assertEqual(len({e["device_id"] for e in group}), 1)
            self.assertEqual([e["timestamp"] for e in group], sorted(e["timestamp"] for e in group))

    def test_defect_extremes(self):
        self.assertTrue(all(e["result"] == "PASS" for e in generate_events(1, 10, defect_rate=0)))
        self.assertTrue(all(e["result"] == "FAIL" for e in generate_events(1, 10, defect_rate=1)))

    def test_invalid_configuration(self):
        for args in [(0, 3), (2, 0), (2, 10000)]:
            with self.assertRaises(ValueError):
                list(generate_events(*args))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.store = FakeStore()
        self.client = TestClient(create_app(self.store))
        self.events = list(generate_events(100, 1))

    def test_health_contract_stations(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(len(self.client.get("/stations").json()), 3)
        self.assertEqual(self.client.get("/contracts/production-event-v1").json()["title"],
                         "Synthetic production event v1")
        self.store.ready = False
        self.assertEqual(self.client.get("/health").status_code, 503)

    def test_insert_replay_conflict(self):
        event = self.events[0]
        self.assertEqual(self.client.post("/events", json=event).status_code, 201)
        self.assertEqual(self.client.post("/events", json=event).status_code, 200)
        changed = dict(event, cycle_time_seconds=event["cycle_time_seconds"] + 1)
        self.assertEqual(self.client.post("/events", json=changed).status_code, 409)
        other_batch = dict(event, event_id="EVT-9999999", batch_id="BATCH-101")
        self.assertEqual(self.client.post("/events", json=other_batch).status_code, 409)
        self.assertEqual(len(self.store.data), 1)

    def test_validation(self):
        event = self.events[0]
        for invalid in [dict(event, station_id="ST-02"), dict(event, timestamp="yesterday"),
                        dict(event, result="FAIL", defect_code=None), dict(event, cycle_time_seconds=-1),
                        dict(event, unexpected="x")]:
            self.assertEqual(self.client.post("/events", json=invalid).status_code, 422)
        self.assertEqual(len(self.store.data), 0)

    def test_trace_and_filters(self):
        for event in self.events:
            self.assertEqual(self.client.post("/events", json=event).status_code, 201)
        device_id = self.events[0]["device_id"]
        trace = self.client.get(f"/devices/{device_id}/trace").json()
        self.assertEqual(len(trace["events"]), 3)
        self.assertFalse(trace["truncated"])
        self.assertTrue(self.client.get(f"/devices/{device_id}/trace?limit=1").json()["truncated"])
        self.assertEqual(len(self.client.get("/events?batch_id=BATCH-100&station_id=ST-02").json()), 1)
        self.assertEqual(self.client.get("/events?limit=0").status_code, 422)
        self.assertEqual(self.client.get("/devices/DEV-000000/trace").status_code, 404)


if __name__ == "__main__":
    unittest.main()
