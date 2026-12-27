# Increment 04 — Grafana manufacturing analytics and monitoring

**DS-P01 | PDP-04 / PDP-09**. Synthetic data only.

## Upgrade (Windows PowerShell)

From C:\Projects\smart-manufacturing-data-platform:

~~~powershell
git status --short
git pull --ff-only
py -3 -c "import secrets; print(secrets.token_hex(24)); print(secrets.token_hex(24))"
notepad .env
~~~

Append GRAFANA_DB_PASSWORD and GRAFANA_ADMIN_PASSWORD, each set to a different generated value. Keep the existing POSTGRES_* values. Do not copy .env.example over your existing .env or commit secrets. The admin password is applied at Grafana's first initialization; changing the environment later does not reset a persisted admin account.

~~~powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps -a
docker compose logs analytics-init
Invoke-RestMethod http://127.0.0.1:3000/api/health
~~~

The analytics-init container is a one-shot provisioning job; Exited (0) is expected. It adds views and a separate SELECT-only login to the existing database. PostgreSQL data is preserved. If the job fails, inspect the logs; do not remove the database volume. Grafana listens only on localhost and uses its own named volume. Do not run docker compose down -v. This is a local demo, not a production deployment.

Open http://127.0.0.1:3000 and log in as admin with GRAFANA_ADMIN_PASSWORD. Under Dashboards > Manufacturing, open Smart Manufacturing Monitor. The PostgreSQL datasource is provisioned automatically. Select a production batch and adjust the time range to include its events.

## Verify the end-to-end analytics

Use a previously unused batch, and confirm the Node-RED MQTT input node is connected first. This command uses the existing MQTT -> Node-RED -> FastAPI -> PostgreSQL pipeline.

~~~powershell
docker compose exec api python -m simulator.run --transport mqtt --mqtt-host mosquitto --batch 303 --devices 20 --seed 42 --defect-rate 0.08
docker compose run --rm --no-deps analytics-init python -m scripts.verify_increment04 --batch 303 --devices 20 --seed 42 --defect-rate 0.08
docker compose exec api python -m unittest discover -s tests -v
~~~

The deterministic batch uses the simulator's fixed default timestamp (2026-12-27 08:00 UTC). Select BATCH-303 and a range including 08:00–08:20 UTC that day (09:00–09:20 CET); dashboard times are displayed in browser time. If running much later, use an absolute range. Expected: 60 events, 20 QC completions, 20 eligible traces, 13 first-pass devices, 7 failed at first QC, 65% FPY. The verification script checks the mean cycle time too. Broker acknowledgements are not database acknowledgement; wait for ingestion and retry verification if needed. If an earlier smoke batch already exists, choose another unused batch consistently.

## Metrics

- Completed devices: one per device, counted when the first QC event occurred.
- First-pass yield (FPY): initial assembly, functional test and QC all PASS, in chronological station order, divided by first-QC completed devices with a complete ordered initial trace. Incomplete or out-of-order traces are excluded from FPY, but not the completion count. Ties are permitted and event ID breaks ties per station. The eligible count is displayed. First QC is intentionally used rather than latest rework outcome; the simulator does not model rework yet.
- QC failures: first QC result FAIL; this is not the count of failed station events.
- Mean station cycle time: arithmetic mean of recorded station-event durations (seconds), not end-to-end lead time.
- Throughput: count of device completions per time bucket, not a rate per hour.
- Defects: failed station events grouped by station and defect code (including propagated QC failures).
- Voltage and temperature: individual synthetic measurements, not calibrated industrial thresholds.
- Recent QC rate and sample: global 15-minute window using database wall clock, independent of dashboard batch/time range. Low sample (less than five) yields N/A on the dashboard and zero alert input.

## Alert demonstration

This deliberately creates synthetic defective devices. Use a fresh batch for every new run and keep the original timestamp for identical replay.

~~~powershell
$start = (Get-Date).ToUniversalTime().AddMinutes(-5).ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
docker compose exec api python -m simulator.run --transport mqtt --mqtt-host mosquitto --batch 304 --devices 20 --seed 42 --defect-rate 1 --start "$start" --spacing 5
docker compose run --rm --no-deps analytics-init python -m scripts.verify_increment04 --batch 304 --devices 20 --seed 42 --defect-rate 1 --start "$start" --spacing 5
~~~

Expected batch FPY 0%, 20 QC failures, 60 events. The live QC rate combines *all* batches in the past 15 minutes. If other recent data dilutes it, wait for that data to age out and use a new batch. Check the sample and rate, then Alerting > Alert rules > Manufacturing > High recent QC failure rate. The condition is strictly >20%, evaluated each minute and must remain true for one minute. Allow two to three evaluation cycles after ingestion. With no recent completions after 15 minutes, the sample falls below five and the quality threshold clears; this is not a data availability alert. No external contact point or notification has been configured.

## Acceptance

| ID | Criterion | Evidence |
| --- | --- | --- |
| I04-01 | Additive, repeatable database reporting views and dedicated role | Provisioning log and live SQL verification |
| I04-02 | Provisioned datasource and dashboard load | Grafana UI |
| I04-03 | Batch metrics agree with known simulator data | Verification script and dashboard |
| I04-04 | Time and batch filters work; low-sample guard works | GUI and live SQL |
| I04-05 | Alert enters firing state above threshold then clears | Grafana Alert rules history |
| I04-06 | Regression and static configuration tests pass | Python and Node-RED tests |

Development: 20 Python tests and Node-RED function tests passed. These tests are not a live PostgreSQL or Grafana test. Complete I04-01–05 locally before closing PDP-04/PDP-09. Record screenshots of dashboard, alert state, and terminal verification; omit secrets.

## Learning sequence

1. Inspect PostgreSQL datasource; compare Grafana's direct SQL querying with Power BI's data model.
2. Open each panel editor (or inspect the provisioned JSON), study time macros, filters and display units.
3. Relate SQL aggregations to KPI definitions; compare simulator results.
4. Trigger and observe the alert, then inspect recovery.
5. Export screenshots for the portfolio. Keep JSON provisioning as the reproducible source of truth.
