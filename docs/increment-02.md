# Increment 02 — Implementation and learning

## Scope and design

PDP-06 (simulator) and PDP-08 (API/Compose) extend the foundation without changing the existing database schema or volume. The API accepts JSON matching contract v1. Simulator identifiers use batch * 10000 + device index; event IDs append station index. Repeating the same inputs produces the same event records. A station's new defect probability is configurable; QC also propagates upstream failures. This is synthetic traceability, not manufacturing calibration. Timestamps model per-device events with configurable arrival spacing, not a resource-constrained production line.

## Acceptance checks

| ID | Criterion | Verification |
| --- | --- | --- |
| I02-01 | Three ordered events per device and distinct IDs | Simulator unit tests |
| I02-02 | Reproducible batch; valid contract; configurable defects | Simulator unit tests |
| I02-03 | Valid events persisted with device and batch | Real HTTP integration smoke |
| I02-04 | Duplicate event ID + identical payload returns 200 without another row | Real HTTP integration smoke |
| I02-05 | Changed payload for same ID returns 409 and invalid event returns 422 | Real HTTP integration smoke |
| I02-06 | Station/event reads and full device trace are available | API tests and real HTTP integration smoke |
| I02-07 | PostgreSQL + API services are healthy using existing volume | Docker Compose locally |
| I02-08 | Source, test suite and instructions are versioned | Repository inspection |

## Learning sequence

1. Read simulator/generator.py and run dry-run; explain seed, batch-based deterministic IDs and defect logic.
2. Open Swagger UI and read /contracts/production-event-v1; explain validation vs SQL constraints.
3. Run a batch, repeat with identical parameters and inspect HTTP return counts.
4. Inspect api/database.py and explain atomic persistence, ON CONFLICT, NULL-safe comparison and rollback.
5. Query station counts and QC results in PostgreSQL; distinguish device and event counts.
6. Run the tests and smoke script, document evidence in learning-log.md. The test double verifies HTTP semantics but does not exercise SQL; only the real smoke script verifies those effects.

## Reproducible demos

Launch with Docker Compose as described in README. Use batch 101 for a 20-device demo and a separate unused batch 901 for the smoke test. To start another scenario, increment the batch ID. Do not delete the database volume. For later Grafana demonstrations choose a current ISO timestamp with explicit timezone via --start and retain it if replaying that batch.

Publication or YouTrack closure requires actual local verification. No MQTT, Node-RED or Grafana implementation is claimed.
