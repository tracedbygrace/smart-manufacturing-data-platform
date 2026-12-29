# Architecture

## Implemented data pipeline (verified in hosted CI and owner-confirmed locally)

```mermaid
flowchart LR
    A[Python station simulator] --> B[MQTT / Mosquitto]
    B --> C[Node-RED validation and routing]
    C --> D[FastAPI ingestion]
    D --> E[(PostgreSQL)]
    D --> F[REST read endpoints]
    E --> G[Grafana read-only monitoring]
```

## Implemented pipeline

Increment 03: simulator can send JSON directly via HTTP or publish station-topic MQTT events (QoS 1, non-retained). Node-RED parses, checks routing and forwards through FastAPI; the API owns canonical validation and transactional persistence. Node-RED publishes structured status outcomes. Docker Compose runs db, api, mosquitto and node-red; Increment 04 adds a one-shot analytics provisioning service and Grafana with reporting-only access. Broker acknowledgements do not guarantee ingestion; replay after failure. No durable retry queue or production authentication/TLS is implemented.

## Boundaries and design decisions

- Synthetic station model: ST-01 assembly, ST-02 functional test, ST-03 quality control. The simulator emits in station order per device; the API accepts out-of-order events and permits multiple events per station for future rework. No rework is simulated yet.
- Contract v1 is the interface for messages and API requests. API validates station/event pairing, timestamps, PASS/FAIL defect-code rules and bounded finite numeric values. Station-specific threshold rules are simulator assumptions, not API requirements.
- Event IDs identify events, not devices. Replayed identical IDs must be idempotent; conflicting payloads for a known ID must be rejected and logged. Verified by real database acceptance checks in hosted CI run #3.
- Device registration and event insertion must be transactional; a device must have only one batch identity.
- PostgreSQL owns persistence. Grafana uses a separate login with SELECT on reporting views only.
- QC results are a view over quality-control events, avoiding duplicate mutable state.
- Keep service ports internal by default; expose only necessary development endpoints bound to localhost. Do not publish credentials or private data.
- PostgreSQL initialization is intentionally first-run only. Introduce migrations before modifying persistent deployments.
- Docker Compose defines database, API, broker and Node-RED. Run the MQTT simulator from the API container or the host with Paho installed. Grafana queries additive reporting views and evaluates a live quality rule.

## Ingestion and outcome sequence

```mermaid
sequenceDiagram
    participant P as Python simulator
    participant M as MQTT broker
    participant N as Node-RED
    participant A as FastAPI
    participant D as PostgreSQL
    P->>M: Station event (QoS 1)
    M-->>P: Broker acknowledgement only
    M->>N: Topic + event payload
    N->>A: POST /events
    A->>D: Validate identity and transact
    D-->>A: Insert, duplicate or conflict
    A-->>N: HTTP outcome
    N->>M: Correlated processing status
    M-->>P: Optional outcome subscriber
```

## Reporting and verification

```mermaid
flowchart LR
    E[(production_events)] --> V[Reporting views]
    V --> R[Dedicated smdp_grafana role]
    R --> G[Grafana dashboard]
    R --> A[Rolling QC alert]
    Q[QA runner] --> L[Live API + MQTT checks]
    Q --> S[SQL permission and metric checks]
    Q --> F[Grafana panel queries and alert lifecycle]
    C[GitHub Actions] --> Q
    Q --> T[Acceptance report + delivery gate]
```

Run #3 verified this architecture at the recorded software baseline, including concurrent replay, transactional conflict handling, reporting permission boundaries, all Grafana panel queries and alert firing/recovery. The database and container network remain local development infrastructure. See [evidence](evidence/README.md).
