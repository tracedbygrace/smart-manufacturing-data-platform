# Learning and verification log

Use this file as personal evidence of practical competence; record actual results, not planned activity.

| Date | Activity | Evidence / result | Status |
| --- | --- | --- | --- |
| — | Inspect schema and event contract | — | Pending user review |
| — | Start PostgreSQL locally and query stations | Paste non-sensitive output or screenshot link | User confirmed successful (Increment 01) |
| — | Run foundation smoke tests locally | Test output | User confirmed successful (Increment 01) |
| — | Explain schema, volume and health check | Own notes | Pending |
| — | Local PostgreSQL + FastAPI integration smoke (Increment 02) | Record 9 inserts / 9 retries / invalid / conflict / traces | Pending local verification |
| — | Simulator and API contract tests (Increment 02) | 12 tests passed in development environment, rerun in container | Pending local verification |
| — | MQTT topic and payload tests | 16 total Python tests passed in development environment | Pending local rerun |
| — | Node-RED routing and outcome test | JS function tests passed in development environment | Pending live runtime verification |
| — | MQTT to database integration | 9 created, 9 duplicates, invalid/conflict outcomes, persisted trace evidence | Pending local verification |
| — | Grafana learning | Increment 04 | Planned |

Do not include credentials, personal information or private institutional data.

## Increment 04 — Grafana

Implemented dashboard and alert provisioning, read-only reporting views, and KPI verification script. Development: 20 Python tests and Node-RED function tests pass; live Compose, PostgreSQL and Grafana verification pending. Record local verification, filter exercise and alert firing/recovery evidence.

## Increment 05 — Quality assurance and CI/CD

26 Python regression tests, Node-RED function tests, compilation and workflow YAML validation passed during development. Full Compose acceptance, Grafana query/alert validation, and hosted CI status must be captured before closing PDP-10/PDP-26. Evidence: artifacts/qa/acceptance.json and acceptance.xml. No deployment target configured.

## Increment 05 closure and Increment 06

Hosted CI run #3 passed all 12 stages; owner confirmed QA-01–11 and independent QA-12 (160.24 seconds). Baseline commit and original report archived in [evidence register](evidence/README.md). Case study, demo storyboard, portfolio preview and release checklist prepared; GitHub Pages deployed and interactive filters verified at the live URL; actual screenshots and recording require local capture.
