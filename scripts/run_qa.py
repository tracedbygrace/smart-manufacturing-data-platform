"""Run Increment 05 acceptance tests against an already-running local Compose stack.

Never deletes data or volumes. Creates fresh synthetic batches; --exercise-alert
requires an isolated, quiet test stack. --alert-only tests QA-12 separately.
--restart-api briefly interrupts the API.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from scripts.verify_increment02 import call, check
from scripts.verify_grafana import Grafana, grafana_password, scalar, verify

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8000"
COMPOSE = ["docker", "compose"]


def run(cmd, stdin=None, timeout=300):
    subprocess.run(cmd, input=stdin, text=True, cwd=ROOT, timeout=timeout, check=True)


def api_script(module, *args):
    run(COMPOSE+["exec","-T","api","python","-m",module,*map(str,args)])


def analytics_script(module,*args):
    run(COMPOSE+["run","--rm","--no-deps","-T","analytics-init","python","-m",module,*map(str,args)])


def empty_range(base, size=7):
    for n in range(base,base+size):
        status, rows = call(API,f"/events?batch_id=BATCH-{n:03d}&limit=1")
        check(status==200, "Cannot check batch availability")
        if rows:
            return False
    return True


def choose_base(requested):
    if requested is not None:
        check(1<=requested<=999993, "Batch base outside valid range")
        check(empty_range(requested), "Requested batch range is already in use; choose another")
        return requested
    for _ in range(10):
        n = 100000+secrets.randbelow(899990)
        if empty_range(n):
            return n
    raise RuntimeError("Could not allocate unused QA batches")


def wait_api():
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        try:
            status, health=call(API,"/health")
            if status==200 and health.get("database")=="ready":
                return
        except (OSError,ValueError):
            pass
        time.sleep(2)
    raise RuntimeError("API did not recover within 120s")


def monitor(g):
    now=datetime.now(timezone.utc)
    target={"datasource":{"uid":"smdp-postgres","type":"postgres"},"editorMode":"code",
            "rawQuery":True,"format":"table","rawSql":"SELECT sampled_devices, failed_devices, alert_value::double precision AS alert_value FROM smdp_analytics.recent_qc_monitor"}
    f=g.query(target,now-timedelta(minutes=15),now)
    return tuple(scalar(f,k) for k in ("sampled_devices","failed_devices","alert_value"))


def wait_alert(g, expected, seconds=240):
    deadline=time.monotonic()+seconds
    last=None
    while time.monotonic()<deadline:
        data=g.call("/api/prometheus/grafana/api/v1/rules")
        rules=[r for group in data.get("data",{}).get("groups",[]) for r in group.get("rules",[])
               if r.get("name")=="High recent QC failure rate"]
        if len(rules)==1:
            state=rules[0].get("state")
            health=rules[0].get("health")
            if (state,health)!=last:
                print(f"QC rule state={state}, health={health}",flush=True)
                last=(state,health)
            if state==expected and health=="ok":
                return
        time.sleep(5)
    raise RuntimeError(f"QC alert did not reach healthy {expected}; last state={last}")


def exercise_alert(password, base):
    g=Grafana(password)
    g.authenticate()
    check(monitor(g)==(0,0,0), "Alert exercise requires no recent completions; use only isolated quiet QA stack")
    wait_alert(g,"inactive")
    # Five failures meet the minimum sample. Then 25 passing devices dilute the
    # 15-min rate to 16.67% without deleting any records or changing the rule.
    for offset, devices, rate, target in [(5,5,1,"firing"),(6,25,0,"inactive")]:
        start=(datetime.now(timezone.utc)-timedelta(minutes=3)).isoformat()
        api_script("scripts.verify_pipeline","--batch",base+offset,"--devices",devices,
                   "--defect-rate",rate,"--start",start,"--spacing",1)
        n,f,value=monitor(g)
        check((n,f)==((5,5) if rate else (30,5)),f"Unexpected rolling sample {n}/{f}")
        check((value>20)==bool(rate), "QC threshold input mismatch")
        print(f"QC rolling sample={n}, failures={f}, alert input={value:.2f}%",flush=True)
        wait_alert(g,target)
    print("PASS: live Grafana rule firing and recovery (no alert configuration changes)")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-base",type=int)
    parser.add_argument("--report-dir",help="Defaults to artifacts/qa (full suite) or artifacts/qa-alert (QA-12 only)")
    parser.add_argument("--restart-api",action="store_true")
    parser.add_argument("--exercise-alert",action="store_true",
                        help="ONLY a quiet isolated QA deployment; creates recent defective data")
    parser.add_argument("--alert-only",action="store_true",help="Run QA-12 only on a quiet test stack, preserving the full acceptance report")
    parser.add_argument("--prompt-password",action="store_true",help="Ignore environment password and prompt securely")
    args=parser.parse_args()
    if args.alert_only and args.restart_api:
        parser.error("--restart-api cannot be combined with --alert-only")
    password=grafana_password(args.prompt_password)
    report=ROOT/(args.report_dir or ("artifacts/qa-alert" if args.alert_only else "artifacts/qa"))
    report.mkdir(parents=True,exist_ok=True)
    records=[]
    base=None

    def step(name, fn):
        print(f"\n=== {name} ===",flush=True)
        started=time.monotonic()
        result={"name":name}
        try:
            fn()
            result["status"]="passed"
        except Exception as exc:
            result.update(status="failed",error=str(exc))
            print(f"FAIL: {exc}",file=sys.stderr,flush=True)
            raise
        finally:
            result["seconds"]=round(time.monotonic()-started,3)
            records.append(result)

    def fresh_range():
        nonlocal base
        wait_api()
        Grafana(password).authenticate()
        base=choose_base(args.batch_base)
        print(f"QA batch range: {base}–{base+6} (synthetic records retained)")

    failed=False
    try:
        if args.alert_only:
            def alert_only():
                fresh_range()
                exercise_alert(password,base)
            step("QA-12 Live alert firing and recovery",alert_only)
        else:
            step("QA-01 Compose configuration",lambda:run(COMPOSE+["config","--quiet"]))
            step("QA-02 Python regression",lambda:run(COMPOSE+["exec","-T","api","python","-m","unittest","discover","-s","tests","-v"]))
            step("QA-03 Node-RED function regression",lambda:run(
                COMPOSE+["exec","-T","-e","SMDP_FLOW_PATH=/data/flows.json","node-red","node","-"],
                stdin=(ROOT/"tests/test_node_red.js").read_text()))
            step("QA-04 Health and fresh batch allocation",fresh_range)
            step("QA-05 HTTP transaction and validation",lambda:api_script("scripts.verify_increment02","--batch",base))
            step("QA-06 MQTT and Node-RED routing",lambda:api_script("scripts.verify_increment03","--batch",base+1))
            step("QA-07 Database concurrency, FPY edges and permissions",lambda:analytics_script("scripts.verify_db_edges","--batch",base+2))
            start=datetime.now(timezone.utc)-timedelta(hours=1)
            params=["--batch",base+4,"--start",start.isoformat(),"--spacing",5]
            step("QA-08 End-to-end manufacturing fixture",lambda:api_script("scripts.verify_pipeline",*params))
            step("QA-09 PostgreSQL analytical accuracy",lambda:analytics_script("scripts.verify_increment04",*params))
            step("QA-10 Grafana real panel queries and alert definition",lambda:verify(password,base+4,start))
            if args.restart_api:
                def restart():
                    run(COMPOSE+["restart","api"])
                    wait_api()
                    status,rows=call(API,f"/events?batch_id=BATCH-{base+4:03d}&limit=100")
                    check(status==200 and len(rows)==60,"Persisted fixture missing after API restart")
                step("QA-11 API restart and persistence",restart)
            else:
                records.append(dict(name="QA-11 API restart and persistence",status="skipped",seconds=0))
            if args.exercise_alert:
                step("QA-12 Live alert firing and recovery",lambda:exercise_alert(password,base))
            else:
                records.append(dict(name="QA-12 Live alert firing and recovery",status="skipped",seconds=0))
    except Exception:
        failed=True
    finally:
        outcome={"status":"failed" if failed else "passed","batch_base":base,
                 "timestamp_utc":datetime.now(timezone.utc).isoformat(),
                 "scope":"alert-only" if args.alert_only else "full", "steps":records}
        (report/"acceptance.json").write_text(json.dumps(outcome,indent=2)+"\n",encoding="utf-8")
        suite=ET.Element("testsuite",name="SMDP acceptance",tests=str(len(records)),
                         failures=str(sum(r["status"]=="failed" for r in records)),
                         skipped=str(sum(r["status"]=="skipped" for r in records)))
        for r in records:
            case=ET.SubElement(suite,"testcase",name=r["name"],time=str(r["seconds"]))
            if r["status"]=="failed":
                ET.SubElement(case,"failure",message=r["error"])
            elif r["status"]=="skipped":
                ET.SubElement(case,"skipped")
        ET.ElementTree(suite).write(report/"acceptance.xml",encoding="utf-8",xml_declaration=True)
        print(f"QA {outcome['status'].upper()}: {report}/acceptance.json and acceptance.xml")
    return int(failed)


if __name__=="__main__":
    sys.exit(main())
