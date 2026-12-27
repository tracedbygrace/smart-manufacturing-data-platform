# Architecture

## Target data pipeline (planned)

```mermaid
flowchart LR
    A[Python station simulator] --> B[MQTT / Mosquitto]
    B --> C[Node-RED validation and routing]
    C --> D[FastAPI ingestion]
    D --> E[(PostgreSQL)]
    D --> F[REST read endpoints]
    E --> G[Grafana read-only monitoring]
```

## Current increment

Increment 02: Python simulator sends JSON directly to FastAPI via HTTP. FastAPI validates and writes transactionally to the existing PostgreSQL schema. The original sample event still has no network side effects. Docker Compose runs db and api; MQTT, Node-RED and Grafana remain planned.

## Boundaries and design decisions

- Synthetic station model: ST-01 assembly, ST-02 functional test, ST-03 quality control. The simulator emits in station order per device; the API accepts out-of-order events and permits multiple events per station for future rework. No rework is simulated yet.
- Contract v1 is the interface for messages and API requests. API validates station/event pairing, timestamps, PASS/FAIL defect-code rules and bounded finite numeric values. Station-specific threshold rules are simulator assumptions, not API requirements.
- Event IDs identify events, not devices. Replayed identical IDs must be idempotent; conflicting payloads for a known ID must be rejected and logged. This is implemented; real database verification remains pending.
- Device registration and event insertion must be transactional; a device must have only one batch identity.
- PostgreSQL owns persistence. Grafana should use a least-privilege read-only database role when integrated.
- QC results are a view over quality-control events, avoiding duplicate mutable state.
- Keep service ports internal by default; expose only necessary development endpoints bound to localhost. Do not publish credentials or private data.
- PostgreSQL initialization is intentionally first-run only. Introduce migrations before modifying persistent deployments.
- Docker Compose defines database and API. Run the simulator on the host. Broker, Node-RED and Grafana are added incrementally.
