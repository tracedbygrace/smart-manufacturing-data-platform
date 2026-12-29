"""Live PostgreSQL edge cases: concurrent replay, trace eligibility and read permissions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os

from scripts.verify_increment02 import call, check
from simulator.generator import generate_events


def main():
    import psycopg
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True)
    args = parser.parse_args()
    base = "http://api:8000"
    batch = f"BATCH-{args.batch:03d}"
    status, rows = call(base, f"/events?batch_id={batch}&limit=1")
    check(status == 200 and not rows, "Choose an unused edge-case batch")
    start = datetime.now(timezone.utc) - timedelta(hours=2)
    events = list(generate_events(args.batch, 4, 42, 0, start))
    a, b, c, d = [events[i:i+3] for i in range(0,12,3)]
    # Concurrent identical requests: exactly one transaction inserts.
    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(lambda _: call(base, "/events", a[0])[0], range(8)))
    check(sorted(statuses) == [200]*7+[201], f"Concurrent replay statuses: {statuses}")
    print("PASS: eight simultaneous identical requests produce one insert and seven duplicates")
    # Initial complete PASS, followed by QC rework failure; first pass remains PASS.
    rework = dict(a[2], event_id=f"EVT-{args.batch*100000+99990:06d}",
                  result="FAIL", defect_code="VISUAL_DEFECT",
                  timestamp=(datetime.fromisoformat(a[2]["timestamp"])+timedelta(seconds=30)).isoformat())
    # QC-only trace, out-of-order initial trace, and a complete failed trace.
    c[0]["timestamp"], c[1]["timestamp"] = c[1]["timestamp"], c[0]["timestamp"]
    d[2].update(result="FAIL", defect_code="VISUAL_DEFECT")
    for e in [*a[1:], rework, b[2], *c, *d]:
        check(call(base, "/events", e)[0] == 201, f"Could not insert edge fixture {e['event_id']}")
    status, rows = call(base, f"/events?batch_id={batch}")
    check(status == 200 and len(rows) == 11, "Unexpected edge fixture count")
    params = dict(host=os.getenv("POSTGRES_HOST","db"), dbname=os.getenv("POSTGRES_DB","smdp"),
                  user="smdp_grafana", password=os.environ["GRAFANA_DB_PASSWORD"], connect_timeout=10)
    with psycopg.connect(**params) as conn:
        actual = conn.execute("""SELECT device_id, first_qc_result, first_pass
            FROM smdp_analytics.device_completions WHERE batch_id=%s ORDER BY device_id""",(batch,)).fetchall()
        expected = [(a[0]["device_id"], "PASS", True), (b[0]["device_id"], "PASS", None),
                    (c[0]["device_id"], "PASS", None), (d[0]["device_id"], "FAIL", False)]
        check(actual == expected, f"First-pass edge-case mismatch: {actual}")
    print("PASS: rework, missing station, out-of-order trace and initial QC failure classified correctly")
    # Attempt access in explicit read-write transactions: permissions must deny it
    # independently of the role's default read-only transaction setting.
    for query in ("SELECT * FROM public.production_events LIMIT 1",
                  "DELETE FROM public.production_events WHERE false"):
        with psycopg.connect(**params) as conn:
            conn.execute("SET TRANSACTION READ WRITE")
            try:
                conn.execute(query)
            except psycopg.errors.InsufficientPrivilege:
                conn.rollback()
            else:
                raise RuntimeError("Reporting role unexpectedly accessed raw table")
    print("PASS: reporting role denied raw-table SELECT and DELETE even in read-write transaction")


if __name__ == "__main__":
    main()
