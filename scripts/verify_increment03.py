"""Live MQTT -> Node-RED -> API -> PostgreSQL integration verification.

Requires Paho, broker, Node-RED subscription and healthy API. Use a fresh batch.
The smoke test writes only synthetic test data; it does not delete database rows.
"""
import argparse
import json
from queue import Empty, Queue
from threading import Event
from time import monotonic

from scripts.verify_increment02 import call, check
from simulator.generator import generate_events
from simulator.mqtt_client import MqttPublisher, OUTCOME_TOPIC, topic_for


class OutcomeSubscriber:
    def __init__(self, host, port):
        self.host, self.port = host, port
        self.ready = Event()
        self.error = None
        self.messages = Queue()

    def __enter__(self):
        import paho.mqtt.client as mqtt
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)

        def on_connect(client, userdata, flags, reason, properties):
            if reason.is_failure:
                self.error = str(reason)
                self.ready.set()
            else:
                rc, _ = client.subscribe(OUTCOME_TOPIC, qos=1)
                if rc != mqtt.MQTT_ERR_SUCCESS:
                    self.error = f"Subscribe error {rc}"
                    self.ready.set()

        def on_subscribe(client, userdata, mid, reason_codes, properties):
            if any(reason.is_failure for reason in reason_codes):
                self.error = "SUBACK rejected"
            self.ready.set()

        def on_message(client, userdata, message):
            try:
                self.messages.put(json.loads(message.payload.decode("utf-8")))
            except (ValueError, UnicodeError):
                pass

        self.client.on_connect = on_connect
        self.client.on_subscribe = on_subscribe
        self.client.on_message = on_message
        try:
            self.client.connect(self.host, self.port, keepalive=30)
            self.client.loop_start()
            if not self.ready.wait(10) or self.error:
                raise RuntimeError(f"Outcome subscription unavailable: {self.error or 'timeout'}")
        except Exception:
            self.__exit__(None, None, None)
            raise
        return self

    def wait(self, event_id, outcome, status, source_topic, reason=None, timeout=20):
        deadline = monotonic() + timeout
        while monotonic() < deadline:
            try:
                reply = self.messages.get(timeout=max(0.01, deadline - monotonic()))
            except Empty:
                break
            if reply.get("event_id") != event_id or reply.get("source_topic") != source_topic:
                continue
            # A duplicate late QoS1 status may remain from a previous publish. Ignore
            # only an exact already-observed prior outcome; wrong/failed responses still
            # lead to a failing verification if the intended response never arrives.
            if (reply.get("outcome"), reply.get("http_status")) == (outcome, status):
                check(reason is None or reply.get("reason") == reason, f"Unexpected routing reason: {reply}")
                return reply
            if reply.get("outcome") == "failed":
                raise RuntimeError(f"Node-RED reported transport failure: {reply}")
        raise RuntimeError(f"Missing expected outcome {outcome}/{status} for {event_id}")

    def __exit__(self, *exc):
        self.client.disconnect()
        self.client.loop_stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--mqtt-host", default="mosquitto")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    args = parser.parse_args()
    base = args.url
    events = list(generate_events(args.batch, 3))
    batch = events[0]["batch_id"]
    status, health = call(base, "/health")
    check(status == 200 and health["database"] == "ready", "API/database not healthy")
    status, rows = call(base, f"/events?batch_id={batch}&limit=1")
    check(status == 200 and not rows, "Choose an unused smoke-test batch")
    with OutcomeSubscriber(args.mqtt_host, args.mqtt_port) as outcomes, \
            MqttPublisher(args.mqtt_host, args.mqtt_port) as publisher:
        def send(event, outcome, http_status):
            publisher.publish_event(event)
            outcomes.wait(event["event_id"], outcome, http_status, topic_for(event))

        for event in events:
            send(event, "created", 201)
        print("PASS: nine MQTT events persisted")
        for event in events:
            send(event, "duplicate", 200)
        print("PASS: nine replays classified as duplicates")
        send(dict(events[0], cycle_time_seconds=events[0]["cycle_time_seconds"] + 1), "conflict", 409)
        # New ID avoids confusing a delayed earlier response with validation response.
        invalid = dict(events[0], event_id=f"EVT-{args.batch * 100000 + 99990:06d}", cycle_time_seconds=-1)
        send(invalid, "rejected", 422)
        wrong_topic = "smdp/production/ST-02/events"
        publisher.publish_raw(wrong_topic, json.dumps(events[0]))
        outcomes.wait(events[0]["event_id"], "rejected", None, wrong_topic, "topic_station_mismatch")
        topic = "smdp/production/ST-01/events"
        publisher.publish_raw(topic, "{not-json")
        outcomes.wait(None, "rejected", None, topic, "invalid_json")
        print("PASS: conflict, invalid schema, topic mismatch and malformed JSON rejected")
    status, rows = call(base, f"/events?batch_id={batch}")
    check(status == 200 and len(rows) == 9, "Expected exactly nine stored batch events")
    for event in events[::3]:
        status, trace = call(base, f"/devices/{event['device_id']}/trace")
        check(status == 200 and len(trace["events"]) == 3, "Incomplete trace")
        check([e["station_id"] for e in trace["events"]] == ["ST-01", "ST-02", "ST-03"],
              "Unexpected station order")
    print(f"PASS: {batch}; PostgreSQL contains nine events and three complete device traces.")
    print("Synthetic records remain available for inspection.")


if __name__ == "__main__":
    main()
