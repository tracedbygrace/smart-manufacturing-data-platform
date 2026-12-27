# Requirements and acceptance criteria

## MVP scope (DS-P01)

Use synthetic assembly, functional-test and QC events with a traceable device/batch identifier. Store immutable event records, validate incoming payloads, expose read APIs, compute manufacturing KPIs, demonstrate operational alerts and automate tests. No real factory data, PLC connectivity, industrial certification, predictive maintenance, or Power BI deployment is required for v0.1.

## Increment 01 (PDP-05)

| ID | Acceptance criterion |
| --- | --- |
| F01 | Three stations and system boundaries documented. |
| F02 | Versioned contract, sample event and relational schema supplied. |
| F03 | Repository scaffold has setup/run instructions; secrets excluded. |
| F04 | Foundation smoke tests pass. |
| F05 | Local PostgreSQL starts, initializes schema and returns all three stations. |

F05 requires execution on a Docker-enabled machine. Record the observed results in the verification log before closing the issue.

## Subsequent work packages (existing YouTrack migration references)

- PDP-06/PDP-08: reproducible station simulator, transactional API ingestion, queries and deployment.
- PDP-02/PDP-03/PDP-07: learn MQTT and Node-RED; implement ingestion routing, error handling and idempotent retries.
- PDP-04/PDP-09: Grafana panels and at least one testable alert.
- PDP-10/PDP-26: QA, API/integration tests and CI.
- PDP-11/PDP-15/PDP-27/PDP-12: documented portfolio release, demo and verification.

Do not close MVP release until actual end-to-end integration is demonstrated.
