"""Non-destructive HTTP/PostgreSQL integration smoke test.

Creates a fresh three-device synthetic batch. Choose an unused numeric batch.
Sends identical retries and conflicting/invalid payloads, then checks trace and counts.
"""
import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from simulator.generator import generate_events


def call(base, path, payload=None):
    data = None if payload is None else json.dumps(payload, allow_nan=False).encode()
    request = Request(base.rstrip("/") + path, data=data,
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    base = args.url
    events = list(generate_events(args.batch, 3))
    batch = events[0]["batch_id"]
    status, health = call(base, "/health")
    check(status == 200 and health["database"] == "ready", "API/database not healthy")
    status, previous = call(base, f"/events?batch_id={batch}&limit=1")
    check(status == 200 and not previous, "Choose an unused smoke-test batch (existing data not modified)")
    for event in events:
        check(call(base, "/events", event)[0] == 201, "New insert failed")
    for event in events:
        check(call(base, "/events", event)[0] == 200, "Replay not idempotent")
    changed = dict(events[0], cycle_time_seconds=events[0]["cycle_time_seconds"] + 1)
    check(call(base, "/events", changed)[0] == 409, "Conflicting replay not rejected")
    # A conflict with an otherwise new device must roll back device registration.
    ghost = "DEV-" + str(args.batch * 10000 + 9999).zfill(6)
    check(call(base, f"/devices/{ghost}/trace")[0] == 404, "Choose fresh smoke-test batch")
    check(call(base, "/events", dict(events[0], device_id=ghost))[0] == 409,
          "Event conflict with another device not rejected")
    check(call(base, f"/devices/{ghost}/trace")[0] == 404, "Conflicting event left an orphan device")
    invalid = dict(events[0], station_id="ST-99")
    check(call(base, "/events", invalid)[0] == 422, "Invalid event not rejected")
    status, rows = call(base, f"/events?batch_id={batch}")
    check(status == 200 and len(rows) == 9, "Expected exactly nine stored batch events")
    for event in events[::3]:
        status, trace = call(base, f"/devices/{event['device_id']}/trace")
        check(status == 200 and len(trace["events"]) == 3, "Incomplete trace")
        check([e["station_id"] for e in trace["events"]] == ["ST-01", "ST-02", "ST-03"],
              "Unexpected station order")
    print(f"PASS: {batch}; 9 inserts, 9 duplicates, 409 conflicts and rollback, 422 invalid payload, 3 complete traces.")
    print("Synthetic records remain available in PostgreSQL for further inspection.")


if __name__ == "__main__":
    main()
