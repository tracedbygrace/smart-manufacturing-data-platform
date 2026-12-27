"""Verify the provisioned read-only reporting views against a known synthetic batch."""
import argparse
from datetime import datetime
import math
import os
from statistics import mean

from simulator.generator import DEFAULT_START, generate_events


def expected_metrics(batch, devices, seed, defect_rate, start=DEFAULT_START, spacing=45):
    events = list(generate_events(batch, devices, seed, defect_rate, start, spacing))
    qc = [e for e in events if e["station_id"] == "ST-03"]
    passed = sum(e["result"] == "PASS" for e in qc)
    return dict(events=len(events), completed=len(qc), eligible=len(qc), passed=passed,
                failed=len(qc)-passed, fpy=100*passed/len(qc),
                mean_cycle=mean(e["cycle_time_seconds"] for e in events))


def main():
    import psycopg
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, type=int)
    parser.add_argument("--devices", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--defect-rate", type=float, default=0.08)
    parser.add_argument("--start", default=DEFAULT_START.isoformat())
    parser.add_argument("--spacing", type=float, default=45)
    args = parser.parse_args()
    expected = expected_metrics(args.batch, args.devices, args.seed, args.defect_rate,
                                datetime.fromisoformat(args.start.replace("Z", "+00:00")), args.spacing)
    batch = f"BATCH-{args.batch:03d}"
    with psycopg.connect(host=os.getenv("POSTGRES_HOST", "db"),
                         dbname=os.getenv("POSTGRES_DB", "smdp"),
                         user="smdp_grafana", password=os.environ["GRAFANA_DB_PASSWORD"],
                         connect_timeout=10) as conn:
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        assert not conn.execute("SELECT has_table_privilege(current_user,'public.production_events','SELECT')").fetchone()[0]
        for table in ("public.production_events", "smdp_analytics.events", "smdp_analytics.device_completions"):
            for privilege in ("INSERT", "UPDATE", "DELETE"):
                assert not conn.execute("SELECT has_table_privilege(current_user,%s,%s)", (table,privilege)).fetchone()[0]
        print("PASS: dedicated reporting role is read-only and cannot read raw event table")
        count, avg = conn.execute("""SELECT count(*), avg(cycle_time_seconds)
            FROM smdp_analytics.events WHERE batch_id=%s""", (batch,)).fetchone()
        completed, eligible, passed, failed, fpy = conn.execute("""SELECT count(*),
            count(first_pass), count(*) FILTER (WHERE first_pass IS TRUE),
            count(*) FILTER (WHERE first_qc_result='FAIL'),
            100.0 * count(*) FILTER (WHERE first_pass IS TRUE) / NULLIF(count(first_pass),0)
            FROM smdp_analytics.device_completions WHERE batch_id=%s""", (batch,)).fetchone()
        observed = dict(events=count, completed=completed, eligible=eligible, passed=passed,
                        failed=failed, fpy=fpy, mean_cycle=avg)
        for key, value in expected.items():
            actual = observed[key]
            if actual is None or not math.isclose(float(actual), float(value), rel_tol=1e-8, abs_tol=1e-8):
                raise RuntimeError(f"{batch}: {key} expected {value}, got {actual}; check batch parameters and ingestion")
            print(f"PASS: {key}: {float(actual):.4f}")
        sample, failures, rate, alert = conn.execute("""SELECT sampled_devices, failed_devices,
            failure_percent, alert_value FROM smdp_analytics.recent_qc_monitor""").fetchone()
        if sample < 5:
            assert rate is None and alert == 0
        else:
            assert math.isclose(float(rate), 100*failures/sample)
            assert rate == alert
        print(f"PASS: monitoring sample={sample}, failures={failures}, rate={rate}, alert input={alert}")
        print(f"Expected alert threshold currently {'breached' if alert > 20 else 'not breached'} (rule state checked in Grafana).")


if __name__ == "__main__":
    main()
