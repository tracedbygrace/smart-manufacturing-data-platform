"""Publish a deterministic fixture through MQTT and wait for every API outcome."""
import argparse
from datetime import datetime
from scripts.verify_increment02 import call, check
from scripts.verify_increment03 import OutcomeSubscriber
from simulator.generator import generate_events
from simulator.mqtt_client import MqttPublisher, topic_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--start", required=True, help="ISO timestamp with timezone")
    parser.add_argument("--devices", type=int, default=20)
    parser.add_argument("--defect-rate", type=float, default=.08)
    parser.add_argument("--spacing", type=float, default=5)
    args = parser.parse_args()
    check(1 <= args.devices <= 333, "Fixture must fit in the 1000-row API limit")
    base = "http://127.0.0.1:8000"
    batch = f"BATCH-{args.batch:03d}"
    status, rows = call(base, f"/events?batch_id={batch}&limit=1")
    check(status == 200 and not rows, "Choose an unused batch")
    events = list(generate_events(args.batch, args.devices, 42, args.defect_rate,
                                  datetime.fromisoformat(args.start), args.spacing))
    with OutcomeSubscriber("mosquitto", 1883) as outcomes, MqttPublisher("mosquitto", 1883) as publisher:
        for e in events:
            publisher.publish_event(e)
            outcomes.wait(e["event_id"], "created", 201, topic_for(e))
    status, rows = call(base, f"/events?batch_id={batch}&limit=1000")
    check(status == 200 and {r["event_id"] for r in rows} == {e["event_id"] for e in events}
          and len(rows) == len(events), "Persisted event IDs/count differ from fixture")
    print(f"PASS: {batch}; {len(events)} correlated MQTT/API acknowledgements and verified persisted IDs.")


if __name__ == "__main__":
    main()
