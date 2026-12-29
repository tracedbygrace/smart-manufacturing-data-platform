# Increment 05 — Quality assurance, automated integration testing and CI/CD

**DS-P01 | PDP-10 / PDP-26**

Scope: automated acceptance evidence for the existing synthetic manufacturing platform. This increment does not change the business event contract or PostgreSQL tables. The database readiness probe now uses TCP to avoid accepting PostgreSQL's temporary initialization server.

## Local acceptance (Windows PowerShell)

Run these commands from the existing repository. Keep the existing .env and data volumes. Confirm Increment 04's two Grafana passwords are set.

~~~powershell
cd C:\Projects\smart-manufacturing-data-platform
git status --short
git pull --ff-only
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps -a
py -3 -m scripts.run_qa
~~~

Enter the Grafana admin password at the hidden prompt (the actual login password, which may differ from the initial .env value if it was changed). The runner needs Python 3.11+ on the host; all third-party dependencies and Node.js are in containers. It uses HTTP on loopback and Docker Compose. It allocates seven consecutive unused synthetic batch IDs; the normal run inserts data into four of them. Do not run two acceptance suites simultaneously against the same stack. All fixtures are retained; nothing is deleted. Tests stop at the first failing stage. Check the report and rerun with a fresh batch range after fixing the failure. Use --batch-base 905000 only if all seven IDs are unused.

The optional restart exercise briefly interrupts API availability:

~~~powershell
py -3 -m scripts.run_qa --restart-api
~~~

The optional alert exercise deliberately generates recent failing and passing devices. It requires a quiet isolated deployment with zero prior QC completions in the rolling 15-minute window. Do not run it during a demo or with another ingestion process. It waits for the real provisioned rule to reach healthy inactive, then firing after five FAILED completions, then inactive again after 25 PASS completions. No rules or data are deleted. Allow several minutes. This exercise runs automatically in disposable CI, so it is not required on the normal local stack.

~~~powershell
py -3 -m scripts.run_qa --restart-api --exercise-alert
~~~

## Test catalogue

| ID | Test | Expected evidence |
| --- | --- | --- |
| QA-01 | Compose configuration | Successful config --quiet |
| QA-02 | Python regression suite | 31 tests pass (contracts, API, simulator, MQTT, analytics config, QA helpers) |
| QA-03 | Node-RED function regression | Routing, rejection and status classification; exported flow references |
| QA-04 | Readiness and batch allocation | Healthy API; no previous data for fixture range |
| QA-05 | HTTP integration | 9 new/9 duplicates, conflict rollback, invalid event, complete traces |
| QA-06 | MQTT integration | 9 new/9 duplicates, conflict, invalid payload, mismatch and malformed JSON rejected |
| QA-07 | PostgreSQL integration edge cases | 8 concurrent identical requests: 1 insert/7 duplicates; correct first-pass eligibility for QC-only, out-of-order, rework and QC failure; raw-table read/delete denied |
| QA-08 | Full manufacturing pipeline | 60 unique persisted events with correlated MQTT outcomes |
| QA-09 | Analytics calculation | 20 completions, 13 pass, 7 fail, 65% FPY, 17.9662 seconds mean cycle |
| QA-10 | Grafana backend | 14 real panel queries, KPI values, time and batch isolation, rule config and SQL input |
| QA-11 | API restart (optional locally) | 60 events remain available after API restart |
| QA-12 | Alert state (optional locally) | Healthy inactive → firing → inactive; 5/5 then 5/30 QC failures |

QA-10 checks panel *query execution*, not browser layout, variable-dropdown interaction, or visual accessibility. QA-12 verifies state via Grafana's version-specific HTTP API, not external email delivery. No stress benchmark or production security certification is implied. API restart is not a PostgreSQL disaster recovery test.

## Test evidence

The runner writes artifacts/qa/acceptance.json and artifacts/qa/acceptance.xml (JUnit format). Individual stages are marked passed, failed or skipped; later stages are not recorded if a prior test fails. A default local pass includes two explicitly skipped optional exercises. The artifacts directory is excluded from Git. Record the test run date, commit, screenshots of the dashboard, and any issues in the portfolio evidence. Never include .env, passwords or screenshots of credential settings.

## Continuous integration and delivery

The GitHub Actions workflow .github/workflows/qa.yml triggers on pull requests targeting main, pushes to main, and manual dispatch. The Linux runner builds a clean Compose stack with ephemeral credentials; every acceptance test including restart and alert transitions is required. It uploads JUnit and JSON reports, console output and redacted Compose logs, including on failures. The cleanup command removes CI volumes only on the hosted runner. Never copy that cleanup command to your local production/demo stack.

On successful main-branch runs, the workflow creates a delivery candidate containing:
- smdp-source.zip — the committed source, including Compose, database schema and Grafana provisioning;
- smdp-api.tar.gz — the tested API container image with its commit-specific tag;
- manifest.txt — source commit and image tag;
- SHA256SUMS — integrity checks for these files.

Artifacts are retained for 14 days. The source bundle plus tested API image is a **continuous delivery candidate**, not an automatic installation or deployment. The other service images are pulled by Compose; there is no complete offline installer. There is no registry publication, cloud deployment, or production target. A failed gate does not produce a delivery artifact. GitHub branch protection must be configured separately by the owner if a green check is to be mandatory for merging.

## Remaining manual checks

- Confirm Grafana/dashboard render at 100% and verify batch selector/time zone.
- Confirm health endpoints and traceability in Swagger.
- Review alert history and portfolio screenshots without credentials.
- Review actual GitHub Actions run (including downloaded reports) before marking PDP-10/PDP-26 Done.

Development verification: 31 Python tests, Node-RED JS function tests, Python compilation and workflow YAML parsing pass. Live Docker services are unavailable in the authoring environment; the first hosted/local acceptance run must verify the live stack.


## QA-10 troubleshooting and targeted retest

A 401 response from the datasource API means authentication failed. Use the actual Grafana admin login password (not the PostgreSQL reporting password). If the environment variable GRAFANA_ADMIN_PASSWORD is stale, use the --prompt-password option. Authentication and datasource identity are now checked during QA-04 before new fixture records are inserted.

Grafana can report PostgreSQL as either postgres or grafana-postgresql-datasource. QA-10 accepts both identifiers for the exact expected UID, checks configured user metadata when present, and independently queries the actual PostgreSQL session identity and raw-table permissions.

If the preceding QA-08 successfully created its 60-event fixture, retest only QA-10 without writing new records:

~~~powershell
git pull --ff-only
py -3 -m scripts.verify_grafana --prompt-password
~~~

By default this reads artifacts/qa/acceptance.json and derives the fixture batch (batch_base + 4). To use an older report, pass --report PATH; or pass --batch NUMBER for the known fixture. The targeted test does not overwrite the original full acceptance report. A successful targeted retest is not a full acceptance pass: run `py -3 -m scripts.run_qa --prompt-password` (optionally --restart-api) for fresh end-to-end evidence. No database or Grafana volume reset is required.


## QA-12 troubleshooting and independent retest

The second hosted CI run passed QA-01 through QA-11 but failed QA-12. Its Grafana scheduler logs identified an unsupported explicit reducer setting (`mode: strict`). The provisioned reducer now omits that setting and retains the Last reduction, SQL input, 20% threshold, one-minute pending period, and minimum-five-device rule.

To load the corrected file on an existing Grafana instance without resetting its volume:

~~~powershell
git pull --ff-only
docker compose restart grafana
docker compose ps
~~~

Wait for Grafana to become healthy. Stop other simulator runs and ensure the rolling 15-minute window contains zero completed devices. Then run:

~~~powershell
py -3 -m scripts.run_qa --prompt-password --alert-only
~~~

This runs QA-12 independently and records artifacts/qa-alert/acceptance.json and acceptance.xml; your full QA-01–QA-11 report remains intact. No database rows are deleted. The test deliberately inserts five failing devices and then 25 passing devices and waits for Grafana's healthy firing and inactive states. If prior completions remain in the monitoring window, wait for them to age out before attempting the exercise. Allow up to several minutes for evaluation. SMTP notifications are outside this test and are not configured.
