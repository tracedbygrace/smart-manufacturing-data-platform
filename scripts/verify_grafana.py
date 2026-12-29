"""Authenticated Grafana datasource acceptance checks over actual provisioned queries."""
import argparse
import base64
from datetime import datetime, timedelta
from getpass import getpass
import json
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from scripts.verify_increment02 import call, check
from scripts.verify_increment04 import expected_metrics

UID = "smdp-postgres"
DASH = "smdp-manufacturing"
RULE = "smdp-qc-high"
POSTGRES_TYPES = {"postgres", "grafana-postgresql-datasource"}
REPORTING_USER = "smdp_grafana"


def validate_datasource(ds):
    """Both the legacy PostgreSQL alias and canonical plugin ID are legitimate."""
    actual_type = ds.get("type")
    check(ds.get("uid") == UID and actual_type in POSTGRES_TYPES,
          f"Unexpected datasource identity: uid={ds.get('uid')!r}, type={actual_type!r}; expected {UID} PostgreSQL")
    # Some API/plugin representations omit the configured user or put it in
    # jsonData. Do not equate missing metadata with a wrong database login.
    # Actual session identity is independently verified with SQL below.
    declared = [u for u in (ds.get("user"), (ds.get("jsonData") or {}).get("user")) if u]
    check(all(u == REPORTING_USER for u in declared),
          "Unexpected configured datasource database user; expected smdp_grafana")
    return actual_type


def grafana_password(force_prompt=False):
    password = (None if force_prompt else os.getenv("GRAFANA_ADMIN_PASSWORD")) or getpass("Grafana admin login password: ")
    check(bool(password), "Grafana admin password is required")
    return password



class Grafana:
    def __init__(self, password, base="http://127.0.0.1:3000"):
        self.base = base.rstrip("/")
        self.auth = "Basic " + base64.b64encode(("admin:"+password).encode()).decode()
        self.datasource_type = None

    def call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = Request(self.base+path, data=data,
                          headers={"Authorization": self.auth, "Content-Type":"application/json"})
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            # Do not log request headers, credentials, or raw HTTP bodies.
            hint = (" — authenticate as admin using the actual Grafana login password (not GRAFANA_DB_PASSWORD). "
                    "Use --prompt-password to ignore a stale environment variable." if exc.code == 401 else
                    " — authenticated account lacks permission." if exc.code == 403 else "")
            raise RuntimeError(f"Grafana {path}: HTTP {exc.code}{hint}") from None

    def authenticate(self):
        check(self.call("/api/health").get("database") == "ok", "Grafana DB not healthy")
        ds = self.call("/api/datasources/uid/"+UID)
        self.datasource_type = validate_datasource(ds)
        print(f"PASS: authenticated Grafana PostgreSQL datasource {UID} (type={self.datasource_type})")
        return ds

    def query(self, target, start, end):
        model = dict(target, refId="A", intervalMs=60000, maxDataPoints=1000)
        # Query the same UID and use the accepted type returned by Grafana.
        # This is not a switch to an alternative datasource.
        if self.datasource_type:
            datasource = dict(model.get("datasource") or {})
            check(datasource.get("uid") == UID, "Unexpected query datasource UID")
            datasource["type"] = self.datasource_type
            model["datasource"] = datasource
        data = self.call("/api/ds/query", {"queries":[model],
                    "from":str(int(start.timestamp()*1000)), "to":str(int(end.timestamp()*1000))})
        res = data.get("results",{}).get("A",{})
        check(not res.get("error") and res.get("status",200) == 200 and "frames" in res,
              "Grafana datasource query failed or did not return frames")
        return res["frames"]


def panel_target(panel, batch):
    if not isinstance(batch, int) or not 1 <= batch <= 999999:
        raise ValueError("Invalid numeric batch")
    target = dict(panel["targets"][0])
    target["rawSql"] = target["rawSql"].replace("${batch:sqlstring}", f"'BATCH-{batch:03d}'").replace("$__interval","1m")
    check("${batch" not in target["rawSql"], "Unresolved batch variable")
    return target


def field_values(frames, name):
    values = []
    for frame in frames:
        fields = frame["schema"]["fields"]
        columns = frame["data"]["values"]
        for field, column in zip(fields, columns):
            if field["name"] == name:
                values.extend(column)
    return values


def scalar(frames, name):
    values = field_values(frames, name)
    check(len(values)==1, f"Expected exactly one {name} value, got {len(values)}")
    return values[0]


def verify(password, batch, start):
    g = Grafana(password)
    g.authenticate()
    end = start+timedelta(minutes=10)
    identity = g.query({"datasource":{"uid":UID,"type":g.datasource_type},
                        "editorMode":"code","rawQuery":True,"format":"table",
                        "rawSql":"SELECT current_user::text AS connected_user, "
                                 "has_table_privilege(current_user,'public.production_events','SELECT') AS raw_read, "
                                 "has_table_privilege(current_user,'public.production_events','INSERT') AS raw_insert, "
                                 "has_table_privilege(current_user,'public.production_events','UPDATE') AS raw_update, "
                                 "has_table_privilege(current_user,'public.production_events','DELETE') AS raw_delete"},
                       start,end)
    check(scalar(identity,"connected_user")==REPORTING_USER,
          "Grafana SQL session is not using the smdp_grafana reporting role")
    for privilege in ("raw_read","raw_insert","raw_update","raw_delete"):
        check(scalar(identity,privilege) is False, f"Grafana SQL session unexpectedly has {privilege}")
    print("PASS: actual Grafana SQL session uses the restricted reporting role")
    dashboard = g.call("/api/dashboards/uid/"+DASH)["dashboard"]
    panels = {p["id"]:p for p in dashboard["panels"]}
    check(set(panels)==set(range(1,15)), "Expected 14 provisioned panels")
    outputs = {}
    for pid, panel in sorted(panels.items()):
        try:
            outputs[pid] = g.query(panel_target(panel,batch),start,end)
            check(outputs[pid], "No data frames")
        except RuntimeError as exc:
            raise RuntimeError(f"Grafana panel {pid} ({panel['title']}): {exc}") from exc
        print(f"PASS: Grafana panel {pid}: {panel['title']}")
    expected = expected_metrics(batch,20,42,.08,start,5)
    for pid, name, key in [(1,"completed","completed"),(2,"fpy","fpy"),(3,"failed","failed"),
                           (4,"cycle_seconds","mean_cycle"),(11,"eligible","eligible")]:
        value = scalar(outputs[pid],name)
        check(value is not None and math.isclose(value, expected[key], rel_tol=1e-8), f"Grafana KPI {key} mismatch")
    check(sum(field_values(outputs[5],"devices"))==expected["completed"], "Throughput totals mismatch")
    outcomes = dict(zip(field_values(outputs[6],"outcome"),field_values(outputs[6],"devices")))
    check(outcomes=={"PASS":expected["passed"],"FAIL":expected["failed"]}, "QC split mismatch")
    check(len(field_values(outputs[9],"voltage"))==20, "Voltage count mismatch")
    check(len(field_values(outputs[10],"temperature"))==20, "Temperature count mismatch")
    check(len(field_values(outputs[14],"device_id"))==50, "Recent event limit mismatch")
    outside = g.query(panel_target(panels[1],batch),start-timedelta(hours=2),start-timedelta(hours=1))
    check(scalar(outside,"completed")==0, "Time filter did not exclude fixture")
    # Compare a known different, unused batch that is selected by the runner.
    other = g.query(panel_target(panels[1],batch-1),start,end)
    check(scalar(other,"completed")==0, "Batch filter did not isolate fixture")
    rule = g.call("/api/v1/provisioning/alert-rules/"+RULE)
    check(rule["condition"]=="C" and rule["uid"]==RULE and not rule.get("isPaused"),
          "Expected enabled QC alert rule")
    threshold = next(d for d in rule["data"] if d["refId"]=="C")
    check(threshold["model"]["conditions"][0]["evaluator"]=={"type":"gt","params":[20]},
          "Unexpected QC threshold")
    query=next(d for d in rule["data"] if d["refId"]=="A")["model"]
    val=scalar(g.query(query,start,end),"failure_percent")
    check(val is not None and 0<=val<=100,"Alert query value out of range")
    print("PASS: real datasource KPIs, query filters, panel execution, enabled alert definition and SQL alert input")
    # This is not a browser render test or alert-state transition test.


def fixture_start(batch):
    """Reuse the observed fixture timestamps rather than creating new test rows."""
    check(2 <= batch <= 999999, "Invalid QA fixture batch")
    status, rows = call("http://127.0.0.1:8000", f"/events?batch_id=BATCH-{batch:03d}&limit=100")
    check(status == 200 and len(rows) == 60, "Expected the existing 60-event QA-08 fixture")
    return min(datetime.fromisoformat(r["timestamp"].replace("Z","+00:00")) for r in rows) - timedelta(seconds=1)


def main():
    parser = argparse.ArgumentParser(description="Rerun QA-10 only using an existing QA-08 fixture; no data is written.")
    parser.add_argument("--batch", type=int, help="QA-08 fixture batch number (batch_base + 4)")
    parser.add_argument("--report", default="artifacts/qa/acceptance.json", help="Existing full QA report")
    parser.add_argument("--prompt-password", action="store_true", help="Ignore environment password; prompt securely")
    args = parser.parse_args()
    batch = args.batch
    if batch is None:
        report = json.loads(Path(args.report).read_text(encoding="utf-8"))
        check(any(r["name"].startswith("QA-08 ") and r["status"]=="passed" for r in report["steps"]),
              "No successful QA-08 fixture in this report; provide an existing --batch")
        batch = report["batch_base"] + 4
    start = fixture_start(batch)
    print(f"Rechecking QA-10 for BATCH-{batch:03d}; no manufacturing records will be inserted.")
    verify(grafana_password(args.prompt_password),batch,start)


if __name__ == "__main__":
    main()
