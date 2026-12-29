# Smart Manufacturing Data Platform (SMDP)

**DS-P01 | PDP-WP2 | Increment 06 — Technical documentation and portfolio release**

A portfolio project demonstrating industrial data integration, quality monitoring and analytics using a **synthetic** electronics manufacturing environment. It is not connected to a real factory and makes no certification or production-readiness claims.

## Current implementation

- Versioned event contract and relational schema (Increment 01).
- Reproducible three-station simulator: assembly, functional testing and quality control.
- FastAPI ingestion, station/event reads and device-level traceability.
- PostgreSQL transactional storage and immutable event IDs; identical replay is accepted without inserting another row.
- Docker Compose runs PostgreSQL and the API; automated simulator and API contract tests.

Increment 03 adds Eclipse Mosquitto, MQTT publishing and Node-RED ingestion. Increment 04 adds reporting views, a dedicated read-only Grafana role, 14 manufacturing panels, and a live quality alert.

## Upgrade from an earlier increment (Windows PowerShell)

Run in the existing repository. Keep your existing .env and PostgreSQL volume.

```powershell
git status --short
git pull --ff-only
# Before starting, add the two Grafana secrets to .env (see Increment 04 guide).
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

If cloning for the first time, copy .env.example to .env and replace all three example passwords with distinct strong development-only passwords before starting Compose. Never commit .env. If --wait is unavailable, omit it and wait until services are healthy and analytics-init exits successfully. If you have local changes, review before pulling; do not overwrite them.

Open http://127.0.0.1:8000/docs for Swagger and http://127.0.0.1:1880 for the preconfigured Node-RED editor. Check the MQTT input node shows connected before publishing. All published ports bind to localhost; PostgreSQL is internal. MQTT, Node-RED and the API are development-only services without authentication/TLS. Grafana uses a local admin login. Do not expose them on the Internet.

## Simulate a production batch

Python 3.11+ is sufficient for the simulator and HTTP smoke script (standard library only).

```powershell
py -3 -m simulator.run --batch 101 --devices 2 --dry-run
py -3 -m simulator.run --batch 101 --devices 20 --seed 42 --defect-rate 0.08
Invoke-RestMethod "http://127.0.0.1:8000/events?batch_id=BATCH-101&limit=100"
Invoke-RestMethod "http://127.0.0.1:8000/devices/DEV-1010001/trace" | ConvertTo-Json -Depth 10
```

On an unused batch, 20 devices produce 60 events. Repeat the identical command to see 0 created and 60 duplicates. Use a new batch number for a different configuration; IDs are deterministic. The default timestamp is a fixed synthetic anchor for reproducibility. Use --start with an explicit ISO 8601 timestamp (including timezone), --spacing for simulated arrival spacing, or --delay for real delay between HTTP requests. All three stations inspect every device; a failed upstream test triggers final QC failure. This is a data simulator, not a physical factory or capacity model.

## Send events through MQTT (Increment 03)

Use an unused batch. The API image includes Paho; no extra Windows Python packages are needed.

```powershell
docker compose exec api python -m simulator.run --transport mqtt --mqtt-host mosquitto --batch 202 --devices 20 --seed 42 --defect-rate 0.08
Invoke-RestMethod "http://127.0.0.1:8000/events?batch_id=BATCH-202&limit=100"
docker compose exec db psql -U smdp -d smdp -c "SELECT station_id, COUNT(*) FROM production_events WHERE batch_id='BATCH-202' GROUP BY station_id ORDER BY station_id;"
```

The simulator reports 60 broker acknowledgements; wait for Node-RED outcomes before checking database counts (20 per station). Observe the Debug sidebar or subscribe to smdp/ingestion/status before sending. Repeat the identical command to observe duplicate outcomes; the database count must remain 60. No durable retry or broker persistence is provided. If delivery fails, replay the same batch.

## Verify the implementation

```powershell
docker compose exec api python -m unittest discover -s tests -v
docker compose exec api python -m scripts.verify_increment03 --batch 902
py -3 -m scripts.verify_increment02 --batch 901
docker compose exec db psql -U smdp -d smdp -c "SELECT station_id, COUNT(*) FROM production_events WHERE batch_id='BATCH-101' GROUP BY station_id ORDER BY station_id;"
docker compose exec db psql -U smdp -d smdp -c "SELECT result, COUNT(*) FROM quality_results WHERE batch_id='BATCH-101' GROUP BY result ORDER BY result;"
```

The MQTT smoke script uses an unused batch and verifies status outcomes plus stored records; see [Increment 03 practical guide](docs/increment-03.md). The HTTP smoke script requires an unused batch number, inserts nine events, retries them, verifies rejection of conflicting and invalid events, and inspects three complete traces. It retains synthetic test records. Unit/API tests use a test double; the smoke script is the separate real-database verification.

Stop services without deleting data:

```powershell
docker compose down
```

Do not use docker compose down -v; that removes the named database volume. The existing schema is unchanged in this increment. Initialization scripts execute only on first initialization of an empty volume.

## Documentation

- [Requirements and acceptance criteria](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Data dictionary](docs/data-dictionary.md)
- [Increment 03 practical guide](docs/increment-03.md)
- [Increment 02 practical guide](docs/increment-02.md)
- [Learning and verification log](docs/learning-log.md)
- [Event contract](contracts/production-event-v1.json)

## Verified portfolio baseline

[GitHub Actions Run #3](https://github.com/tracedbygrace/smart-manufacturing-data-platform/actions/runs/52636591352) passed all 12 acceptance stages at commit 5019a350c1ca43c7dd0563d720b6e2a7fd831d86 (31 Python tests, Node-RED regression, real PostgreSQL and Grafana queries, restart and alert recovery). [Preserved JSON report](docs/evidence/ci-run-52636591352-acceptance.json) and [evidence register](docs/evidence/README.md). Local QA-01–QA-11 and independent QA-12 were confirmed by the owner.

No license has been assigned pending the repository owner's decision.

## Manufacturing analytics (Increment 04)

Open http://127.0.0.1:3000 after configuring both Grafana secrets and starting Compose. Follow the [Increment 04 guide](docs/increment-04.md) for a deterministic dashboard exercise, SQL verification, alert test, and KPI definitions.

## Automated QA and continuous delivery (Increment 05)

After starting Compose, run `py -3 -m scripts.run_qa` from PowerShell. See the [Increment 05 guide](docs/increment-05.md) for the test catalogue, reports, optional restart/alert exercises and GitHub Actions delivery gate. CI runs all checks in a disposable stack and delivers a tested source/API image bundle after a successful main-branch run. Local data is retained.

## Portfolio release (Increment 06)

- [Project case study](docs/case-study.md)
- [Demo storyboard and capture guide](docs/demo-guide.md)
- [Release checklist](docs/increment-06.md)
- [Live professional portfolio](https://tracedbygrace.github.io/shidende-portfolio/)
- [Professional portfolio repository](https://github.com/tracedbygrace/shidende-portfolio)

The interactive portfolio fixture is an offline illustration backed by simulator data, not a public deployment of the manufacturing services. Real screenshots and recorded demo are pending local capture.
