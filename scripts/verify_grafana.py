"""Authenticated Grafana datasource acceptance checks over actual provisioned queries."""
import base64
from datetime import datetime, timedelta
import json
import math
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from scripts.verify_increment02 import check
from scripts.verify_increment04 import expected_metrics

UID = "smdp-postgres"
DASH = "smdp-manufacturing"
RULE = "smdp-qc-high"


class Grafana:
    def __init__(self, password, base="http://127.0.0.1:3000"):
        self.base = base.rstrip("/")
        self.auth = "Basic " + base64.b64encode(("admin:"+password).encode()).decode()

    def call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = Request(self.base+path, data=data,
                          headers={"Authorization": self.auth, "Content-Type":"application/json"})
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            # Do not log request headers, credentials, or raw HTTP bodies.
            raise RuntimeError(f"Grafana {path}: HTTP {exc.code}") from None

    def query(self, target, start, end):
        model = dict(target, refId="A", intervalMs=60000, maxDataPoints=1000)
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
    check(g.call("/api/health").get("database")=="ok", "Grafana DB not healthy")
    ds = g.call("/api/datasources/uid/"+UID)
    check(ds["user"]=="smdp_grafana" and ds["type"]=="postgres", "Unexpected datasource")
    dashboard = g.call("/api/dashboards/uid/"+DASH)["dashboard"]
    panels = {p["id"]:p for p in dashboard["panels"]}
    check(set(panels)==set(range(1,15)), "Expected 14 provisioned panels")
    end = start+timedelta(minutes=10)
    outputs = {}
    for pid, panel in sorted(panels.items()):
        outputs[pid] = g.query(panel_target(panel,batch),start,end)
        check(outputs[pid], f"Panel {pid}: no frames")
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
