# Smart Manufacturing Data Platform (SMDP)

**DS-P01 | PDP-WP2 | Increment 01 — Foundation (development scaffold)**

A portfolio project demonstrating industrial data integration, quality monitoring and analytics using a **synthetic** electronics manufacturing environment. It is not connected to a real factory and makes no certification or production-readiness claims.

## Current scope

- Three planned stations: assembly (ST-01), functional test (ST-02), and quality control (ST-03).
- Versioned event contract, example event, and initial relational schema.
- PostgreSQL local development service via Docker Compose.
- Deterministic Python sample event and standard-library smoke tests.

The full simulator, REST API, MQTT/Node-RED pipeline, Grafana dashboard and integration tests are subsequent increments; none are claimed as implemented yet.

## Start on Windows (PowerShell)

From the repository root, with Docker Desktop running in Linux-container mode:

```powershell
Copy-Item .env.example .env
notepad .env
```

Replace the example password with a strong development-only password (letters and numbers are easiest for the initial setup); save the file. Do not commit .env.

```powershell
docker compose config --quiet
docker compose up -d --wait
docker compose ps
docker compose exec db psql -U smdp -d smdp -c "SELECT station_id, name FROM stations ORDER BY station_id;"
docker compose exec db psql -U smdp -d smdp -c "SELECT table_name, table_type FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;"
```

Expect three station rows and the devices, production_events, stations tables plus the quality_results view. PostgreSQL is not exposed to the host network. If your Compose version does not support --wait, use docker compose up -d and check docker compose ps until healthy.

With Python 3.11+ installed:

```powershell
py -3 -m simulator.example_event
py -3 -m unittest discover -s tests -v
git status --short
```

The example emits one deterministic synthetic event. It does NOT send it to the database yet. Tests check the sample contract and consistency, not live database execution.

Stop services without deleting data:

```powershell
docker compose down
```

The named volume persists. PostgreSQL init scripts execute only on first initialization of an empty volume. Do not delete the volume to apply later schema changes; use migrations.

## Documentation

- [Requirements and acceptance criteria](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Data dictionary](docs/data-dictionary.md)
- [Learning and verification log](docs/learning-log.md)
- [Event contract](contracts/production-event-v1.json)

## Next increment

Implement the reproducible three-station simulator, transactional persistence and FastAPI ingestion/read endpoints. Then integrate MQTT, Node-RED and Grafana. See the existing PDP backlog; no new issue IDs are required.

No license has been assigned pending the repository owner's decision.
