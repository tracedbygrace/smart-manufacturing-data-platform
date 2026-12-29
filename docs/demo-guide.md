# Demonstration recording and screenshot guide

Goal: a concise 3–4 minute recorded walkthrough of the real working platform. English narration by default; German subtitle or alternate narration can be added later. Recording remains a local author task; this file is the script and shot list, not a recorded video.

## Preparation

1. Open the existing repository in PowerShell; run git pull --ff-only and docker compose up -d --build --wait. Confirm docker compose ps shows healthy services.
2. Open Node-RED (http://127.0.0.1:1880), Grafana (http://127.0.0.1:3000), Swagger (http://127.0.0.1:8000/docs) and [the verified CI run](https://github.com/tracedbygrace/smart-manufacturing-data-platform/actions/runs/52636591352).
3. Use a fresh batch for the demo. This example uses 601; check it is unused or choose another consistently. Stop unrelated simulators.

~~~powershell
$start = (Get-Date).ToUniversalTime().AddHours(-1).ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
docker compose exec api python -m simulator.run --transport mqtt --mqtt-host mosquitto --batch 601 --devices 20 --seed 42 --defect-rate 0.08 --start "$start" --spacing 5
docker compose run --rm --no-deps analytics-init python -m scripts.verify_increment04 --batch 601 --devices 20 --seed 42 --defect-rate 0.08 --start "$start" --spacing 5
~~~

Select BATCH-601 in Grafana and a range including the recorded start timestamp; Last 3 hours is suitable for the example start. If recording the replay, retain the exact timestamp and arguments. Check 60 stored events and 65% FPY first. Do not record the password prompt or .env.

## Storyboard

| Time | Show | Narration |
|---|---|---|
| 0:00–0:25 | Title + architecture diagram | "This is my Smart Manufacturing Data Platform, a synthetic electronics production data system. It follows devices from assembly through functional testing to quality control. The focus is reliable ingestion, data integrity and operational analytics." |
| 0:25–0:55 | Docker services and Node-RED connected flow | "The Python simulator publishes station events over MQTT. Node-RED validates routing and forwards each message to a FastAPI ingestion endpoint. The API validates the event contract and persists records transactionally in PostgreSQL." |
| 0:55–1:25 | Run the batch command, inspect API trace, show 60 records | "Twenty devices generate sixty station events. Unique IDs make ingestion idempotent: the same event can be replayed without duplication. Conflicting data is rejected. Each device remains traceable across its stations." |
| 1:25–2:10 | Grafana batch selection, KPIs, cycle times, defects, sensor traces | "The read-only Grafana datasource queries reporting views. In this fixed synthetic example, thirteen of twenty devices passed initially, giving a first-pass yield of 65 percent. The average station event duration is approximately 18 seconds. The dashboard distinguishes failed devices from failed station events." |
| 2:10–2:40 | Genuine firing/recovered alert captures or Run #3 alert log | "A rolling quality rule evaluates the initial QC failure rate over fifteen minutes. Automated tests verified that it fires after five failing devices and recovers after twenty-five passing devices. No threshold or data deletion is used to force recovery." |
| 2:40–3:20 | CI run summary, JSON acceptance report, artifact list | "The end-to-end stack is verified automatically in GitHub Actions. All twelve acceptance stages passed, including concurrency, permissions, real Grafana SQL queries, restart persistence and alert recovery. Successful runs package the tested API image and source code." |
| 3:20–3:40 | Repository and portfolio | "This is a reproducible independent project, not a deployed factory system. Further work would include secure industrial connectivity, resilient message delivery and performance testing." |

## Alert capture (optional)

Only on a quiet test stack (no recent completions), use the verified QA-12 exercise. It creates five failing devices followed by 25 passing devices; capture screens as the state changes. It may take several minutes; edit the wait out of the recorded video, without misrepresenting timing. Use the hosted CI alert state log instead if appropriate.

~~~powershell
py -3 -m scripts.run_qa --prompt-password --alert-only
~~~

## Recording and export

Use OBS, Windows screen capture or your existing recording workflow at 1920×1080, 30 fps. Edit short cuts, add captions and the synthetic-data label. Export MP4/H.264 (1080p); choose a public hosting location only after reviewing the video. A short portfolio project GIF or image is optional. Do not upload admin login/password screens, .env, private research data or unrelated notifications. Upload approved screenshots/video link later and update the portfolio; no fabricated UI captures.
