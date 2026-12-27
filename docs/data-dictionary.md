# Production data dictionary

## Event contract v1

| Field | Type | Meaning |
| --- | --- | --- |
| event_id | string | Unique ID of one processing event; EVT- prefix |
| device_id | string | Unique device serial number; DEV- prefix |
| batch_id | string | Manufacturing batch; BATCH- prefix |
| station_id | enum | ST-01 assembly, ST-02 functional test, ST-03 quality control |
| event_type | enum | assembly, functional_test, quality_control; must match station |
| timestamp | ISO 8601 date-time | Event occurrence with UTC or explicit offset |
| measurements | object | Numeric measurements keyed by name with units in the key |
| cycle_time_seconds | positive number | Duration of this station event, seconds |
| result | enum | PASS or FAIL |
| defect_code | string or null | Nonblank for FAIL, null for PASS |

The example uses voltage_v (V), current_a (A) and temperature_c (°C); the simulator additionally emits assembly_torque_nm and inspection_score; thresholds are illustrative, not real factory specifications. Store timestamps as timestamptz; API maps timestamp to event_timestamp in SQL.

## Relational entities

- devices: one row per device, with batch assignment.
- stations: lookup table seeded with three station mappings.
- production_events: one row per event, many per device; result and measurements recorded at event granularity.
- quality_results: derived view of ST-03/quality_control events (not an independent table).

## Proposed KPI definitions

- Completed devices: distinct devices reaching quality control during selected period, not total event rows.
- First-pass yield: percentage of completed devices whose first event at every required station passes; denominator excludes unfinished devices; define time-window handling explicitly.
- Failed devices: distinct completed devices whose latest QC outcome is FAIL within the reporting window.
- Mean cycle time: average station-event cycle time in seconds, grouped by station; do not confuse this with end-to-end lead time.
- Production throughput: distinct devices first reaching QC per time bucket.
- Defect counts: failed events by station and defect code (event-level, not unique devices).

The definitions are proposed; queries and verification against seeded examples are planned for Increment 04.

## Reporting views (Increment 04)

- smdp_analytics.events: one row per station event, with typed measurement columns. Missing/non-numeric measurements are NULL.
- smdp_analytics.device_completions: one row per device reaching initial QC; completed_at, first_qc_result and nullable first_pass. NULL indicates an incomplete/out-of-order initial trace.
- smdp_analytics.recent_qc_monitor: one row, with sampled_devices, failed_devices, failure_percent (NULL below five completions), and alert_value (0 below five); past 15 minutes across batches.
