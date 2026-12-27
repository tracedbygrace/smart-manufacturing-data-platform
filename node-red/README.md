# Node-RED ingestion flow (Increment 03)

Open http://127.0.0.1:1880 after starting Compose. The flow is preconfigured; no manual import is required.

- MQTT input subscribes to smdp/production/+/events (QoS 1).
- Parse JSON & route checks validates the topic/station pairing, event ID, object format, and 16 KiB routing payload limit.
- HTTP Request posts to http://api:8000/events inside Docker; it delegates canonical schema validation and persistence to FastAPI.
- A response classifier publishes created (201), duplicate (200), conflict (409), rejected (422 or local routing validation) or failed (other or transport error) to smdp/ingestion/status. A Catch node reports HTTP exceptions.
- A Debug node exposes structured outcomes in the editor and container logs. Raw invalid payloads are not logged.
- HTTP failure is surfaced, not silently marked successful. There is no automatic persistent retry queue: rerun the identical synthetic batch after recovery.

The mapped /data directory contains flows.json and settings.js. Deploying in the editor modifies flows.json locally; review changes using Git before committing. Other runtime files are ignored. The editor and MQTT port bind to loopback; no authentication/TLS is provided in this development-only deployment. Start the subscriber before publishing. Do not expose the services publicly.
