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

F05 was confirmed successful by the repository owner. Record local verification evidence in the learning log.

## Increment 02 (PDP-06 / PDP-08)

See [Increment 02 practical guide](increment-02.md) for traceable acceptance checks, test approach and implementation guidance.

## Increment 03 (PDP-02 / PDP-03 / PDP-07)

See [Increment 03 practical guide](increment-03.md) for topic contract, routing checks, status classification, limitations and acceptance verification.

## Increment 04 (PDP-04 / PDP-09)

See [Increment 04 guide](increment-04.md) for KPI definitions, read-only provisioning and acceptance checks.

## Increment 05 (PDP-10 / PDP-26)

See [Increment 05 guide](increment-05.md) for automated acceptance criteria QA-01–QA-12, evidence and delivery gates.

## Work packages (existing YouTrack migration references)

- PDP-06/PDP-08: reproducible station simulator, transactional API ingestion, queries and deployment.
- PDP-02/PDP-03/PDP-07: learn MQTT and Node-RED; implement ingestion routing, error handling and idempotent retries.
- PDP-04/PDP-09: Grafana panels and at least one testable alert.
- PDP-10/PDP-26: QA, API/integration tests and CI.
- PDP-11/PDP-15/PDP-27/PDP-12: documented portfolio release, demo and verification.

Do not close MVP release until actual end-to-end integration is demonstrated.

## Increment 06

See [release checklist](increment-06.md) for documentation, evidence, demonstration and portfolio acceptance.
