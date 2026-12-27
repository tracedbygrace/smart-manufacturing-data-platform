"""Dependency-free MQTT topic and payload tests."""
import json
import unittest
from simulator.generator import generate_events
from simulator.mqtt_client import encode_event, topic_for


class MqttTests(unittest.TestCase):
    def test_station_topics(self):
        for i, event in enumerate(generate_events(202, 1), 1):
            self.assertEqual(topic_for(event), f"smdp/production/ST-0{i}/events")

    def test_payload_preserves_contract(self):
        event = next(generate_events(202, 1))
        self.assertEqual(json.loads(encode_event(event)), event)

    def test_invalid_topic_station(self):
        with self.assertRaises(ValueError):
            topic_for({"station_id": "ST-01/#"})

    def test_nonfinite_payload(self):
        with self.assertRaises(ValueError):
            encode_event({"value": float("nan")})
