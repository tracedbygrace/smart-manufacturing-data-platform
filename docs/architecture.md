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

Only the PostgreSQL service, database schema, sample event and smoke tests are implemented. The sample event has no database or network side effects.

## Boundaries and design decisions

- Synthetic station model: ST-01 assembly, ST-02 functional test, ST-03 quality control. The simulator will emit events in sequence; rework/retries and out-of-order arrival must be addressed in the ingestion policy.
- Contract v1 is the interface for messages and API requests. API validation will enforce station-specific semantics and timestamp formats.
- Event IDs identify events, not devices. Replayed identical IDs must be idempotent; conflicting payloads for a known ID must be rejected and logged. This is a future API requirement, not implemented.
- Device registration and event insertion must be transactional; a device must have only one batch identity.
- PostgreSQL owns persistence. Grafana should use a least-privilege read-only database role when integrated.
- QC results are a view over quality-control events, avoiding duplicate mutable state.
- Keep service ports internal by default; expose only necessary development endpoints bound to localhost. Do not publish credentials or private data.
- PostgreSQL initialization is intentionally first-run only. Introduce migrations before modifying persistent deployments.
- Docker Compose currently defines only the database. Planned API, simulator, broker, Node-RED and Grafana services are added incrementally.
