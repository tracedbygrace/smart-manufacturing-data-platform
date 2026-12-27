"""Run a synthetic batch against the HTTP API, or preview without network writes."""
import argparse
from datetime import datetime
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from simulator.generator import DEFAULT_START, generate_events


def post_event(base_url, event):
    request = Request(base_url.rstrip("/") + "/events",
                      data=json.dumps(event, allow_nan=False).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=10) as response:
        return response.status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True, help="Unique numeric batch; use same parameters to replay")
    parser.add_argument("--devices", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--defect-rate", type=float, default=0.05, help="Per-station new defect probability (0..1)")
    parser.add_argument("--start", default=DEFAULT_START.isoformat(), help="ISO timestamp including timezone; fixed by default for replay")
    parser.add_argument("--spacing", type=float, default=45, help="Simulated arrival spacing in seconds")
    parser.add_argument("--delay", type=float, default=0, help="Real delay between API requests (seconds)")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--dry-run", action="store_true", help="Print JSON lines; do not send")
    args = parser.parse_args()
    if not 0 <= args.delay <= 60:
        parser.error("--delay must be between 0 and 60 seconds")
    created = duplicates = 0
    try:
        events = generate_events(args.batch, args.devices, args.seed, args.defect_rate,
                                 datetime.fromisoformat(args.start.replace("Z", "+00:00")), args.spacing)
        for event in events:
            if args.dry_run:
                print(json.dumps(event, allow_nan=False))
                continue
            status = post_event(args.url, event)
            if status == 201:
                created += 1
            elif status == 200:
                duplicates += 1
            else:
                raise RuntimeError(f"Unexpected HTTP status {status}")
            if args.delay:
                time.sleep(args.delay)
    except HTTPError as exc:
        print(f"HTTP {exc.code}: {exc.read().decode(errors='replace')}; "
              f"created={created}, duplicates={duplicates}", file=sys.stderr)
        return 1
    except (URLError, ValueError, RuntimeError, OverflowError) as exc:
        print(f"Simulation stopped: {exc}; created={created}, duplicates={duplicates}", file=sys.stderr)
        return 1
    if not args.dry_run:
        print(f"Batch BATCH-{args.batch:03d}: created={created}, duplicates={duplicates}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
