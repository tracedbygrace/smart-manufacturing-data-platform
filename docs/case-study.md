# DS-P01 — Smart Manufacturing Data Platform

**Deogratias Mashinagwi Shidende | Software engineering and manufacturing data systems portfolio**

## Problem and objective

Manufacturing event streams need to be ingested reliably, transformed into trustworthy quality indicators, and made accessible for operational monitoring. This independent portfolio project demonstrates the engineering of these capabilities using a synthetic electronics production line, not data from any real manufacturer.

The objective was to design a reproducible data platform that follows devices through assembly, functional testing and quality control, rejects malformed or conflicting events, and makes trustworthy analytical views available to Grafana.

## Implementation

- **Ingestion:** Python synthesizes station measurements and publishes versioned JSON events over MQTT (QoS 1). Eclipse Mosquitto routes messages; Node-RED parses and forwards them through FastAPI, emitting correlated processing outcomes.
- **Persistence:** PostgreSQL stores immutable event identities, device/batch relationships and station events. Identical replay returns a duplicate outcome; a conflicting payload returns HTTP 409. Transactions protect device registration and event integrity.
- **Analytics:** SQL reporting views distinguish station-event metrics, completed devices and first-pass yield. Incomplete and out-of-order traces are excluded from the FPY denominator. Grafana's dedicated reporting role cannot read/write raw event tables.
- **Monitoring:** 14 version-controlled Grafana panels and a quality rule for first-QC failure rate above 20% within a 15-minute window, with at least five completions and one-minute pending time. The threshold is illustrative, not an industrial standard.
- **Verification:** Docker Compose enables reproducible local and hosted test environments. GitHub Actions executes 12 acceptance stages and publishes a tested source/API image delivery candidate after a successful main-branch run.

## Measured demonstration

The deterministic 20-device fixture (seed 42, per-station defect probability 0.08) in hosted CI batch 905004 generated 60 events. The live SQL and Grafana tests verified 20 completions, 13 first-pass devices, 7 failed at initial QC, 65% FPY, and mean station-event duration 17.9662 seconds. These are results from a synthetic validation fixture, not improvements in a factory or calibrated process measurements.

During the alert exercise, five initial failures generated a 100% recent QC failure rate; after 25 passing devices, the rate decreased to 16.67% and the alert returned to healthy inactive. The final hosted run verified both transitions.

## Engineering lessons

- A broker acknowledgement does not guarantee persistence; correlate processing outcomes and test replay.
- Data quality requires explicit metric definitions, including cohort and eligible denominator.
- A mocked unit test and a runtime integration test cover different failure modes.
- Grafana's datasource alias and alert reducer configuration exposed version-specific runtime differences. The checks were corrected based on actual CI logs, without disabling security checks or relaxing the threshold.
- Keep secrets out of public repositories; keep delivery and production deployment separate.

## Evidence and limitations

[Verified CI run](https://github.com/tracedbygrace/smart-manufacturing-data-platform/actions/runs/52636591352) | [Acceptance report](evidence/ci-run-52636591352-acceptance.json) | [Architecture](architecture.md) | [Demo guide](demo-guide.md)

This is a local synthetic demonstrator. Production authentication/TLS, durable delivery/retry storage, PLC/OPC-UA integration, operational capacity validation, backup/recovery, multi-user access, and notification delivery are outside the verified scope. No predictive ML model is implemented. No full-browser accessibility test, real plant validation or production deployment is claimed.
