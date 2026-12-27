# Increment 03 — MQTT and Node-RED integration

**YouTrack:** PDP-02, PDP-03, PDP-07. The existing PostgreSQL schema, data volume, API and HTTP simulator mode are unchanged.

## Flow

Python simulator -> Eclipse Mosquitto (QoS 1) -> Node-RED -> FastAPI -> PostgreSQL. Node-RED publishes a correlated outcome on smdp/ingestion/status once downstream processing returns or routing rejects the message.

A broker PUBACK is not a database acknowledgement. The MQTT broker has no persistence or offline queue in this demo, subscriber sessions are clean, status messages are not retained, and Node-RED has no durable retry queue. Start all services and verify the subscriber shows connected before publishing. If a batch is interrupted, replay identical parameters; FastAPI protects against duplicate event IDs. Automatic retry/backoff, access controls/TLS, persistent delivery and dead-letter storage are future production-hardening work.

## Acceptance checks

| ID | Criterion | Verification |
| --- | --- | --- |
| I03-01 | MQTT topics align with station IDs, payload preserves event contract | Python tests |
| I03-02 | Flow parses JSON, checks topic and routes valid record to API | JS function tests, editor, live smoke |
| I03-03 | Valid events persisted through the full pipeline | Live smoke test and SQL |
| I03-04 | Duplicate and conflict outcomes returned after API processing | Live smoke test |
| I03-05 | Invalid JSON, mismatch and invalid schema rejected | JS and live smoke tests |
| I03-06 | Errors produce failed status; no false success on HTTP failure | JS tests; live outage exercise optional |
| I03-07 | All services run reproducibly, existing DB volume retained | Compose on local machine |

## Practical learning

1. Start Docker services; inspect MQTT In node's topic and broker configuration in Node-RED. The broker address inside Docker is mosquitto, not localhost.
2. Subscribe to smdp/ingestion/status (in a second terminal) using docker compose exec mosquitto mosquitto_sub -h localhost -t "smdp/ingestion/status" -q 1 -v. Statuses are transient; start before publishing.
3. Publish a batch using docker compose exec api python -m simulator.run --transport mqtt --mqtt-host mosquitto --batch 202 --devices 20 --seed 42 --defect-rate 0.08. Examine both PUBACK summary and actual API result/status. Use a fresh batch for new inputs.
4. Query PostgreSQL by batch. Repeat the exact command and observe duplicate statuses and unchanged event count.
5. Run the tests and real integration smoke script. Record outcomes, not planned activity.

## Verification

Run the 16 Python tests via docker compose exec api python -m unittest discover -s tests -v. Run Node-RED Function code tests with Node.js on the host: node tests/test_node_red.js (optional if Node.js unavailable; these tests were run in development). These tests do not run the MQTT or Node-RED runtime.

Run docker compose exec api python -m scripts.verify_increment03 --batch 902 (use an unused batch). It subscribes to the status topic before publishing, verifies nine new and nine duplicate results, conflict, schema rejection, station mismatch, malformed JSON rejection and PostgreSQL count/device traces. It retains synthetic records.
