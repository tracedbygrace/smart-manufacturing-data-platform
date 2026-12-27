# FastAPI service

Increment 02 (PDP-08). The API runs in Docker and listens on host loopback only.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Readiness check with PostgreSQL |
| GET | /contracts/production-event-v1 | Canonical JSON Schema |
| POST | /events | Transactional event ingestion (201 new, 200 replay, 409 conflict, 422 invalid) |
| GET | /stations | Station lookup |
| GET | /events | Filter by batch_id, station_id, device_id; limit 1–1000 |
| GET | /devices/{device_id}/trace | Device metadata and ordered events; truncated flag |

The API admits valid out-of-order events to support future asynchronous delivery. It does not enforce physical process sequence or implement rework. The simulator emits in station order for each device. Ingestion uses parameterized SQL with a unique event ID, a transactional device/batch check and database-native payload comparison. No external authentication is implemented; do not expose this service publicly.
