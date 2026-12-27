-- Increment 04: additive, repeatable reporting views; no changes to source tables.
CREATE SCHEMA IF NOT EXISTS smdp_analytics;

CREATE OR REPLACE VIEW smdp_analytics.events AS
SELECT e.event_id, e.device_id, e.batch_id, e.station_id, s.name AS station_name,
       e.event_type, e.event_timestamp, e.cycle_time_seconds, e.result, e.defect_code,
       CASE WHEN jsonb_typeof(e.measurements->'voltage_v')='number'
            THEN (e.measurements->>'voltage_v')::double precision END AS voltage_v,
       CASE WHEN jsonb_typeof(e.measurements->'current_a')='number'
            THEN (e.measurements->>'current_a')::double precision END AS current_a,
       CASE WHEN jsonb_typeof(e.measurements->'temperature_c')='number'
            THEN (e.measurements->>'temperature_c')::double precision END AS temperature_c,
       CASE WHEN jsonb_typeof(e.measurements->'assembly_torque_nm')='number'
            THEN (e.measurements->>'assembly_torque_nm')::double precision END AS assembly_torque_nm,
       CASE WHEN jsonb_typeof(e.measurements->'inspection_score')='number'
            THEN (e.measurements->>'inspection_score')::double precision END AS inspection_score
FROM public.production_events e
JOIN public.stations s USING (station_id);

-- First event at each station is determined by event time, then event ID.
-- One row per device reaching QC. Incomplete/out-of-order traces are ineligible
-- for FPY, rather than automatically passing or failing.
CREATE OR REPLACE VIEW smdp_analytics.device_completions AS
WITH ranked AS (
    SELECT device_id, batch_id, station_id, event_timestamp, result,
           row_number() OVER (PARTITION BY device_id, station_id
                              ORDER BY event_timestamp, event_id) AS rn
    FROM public.production_events
), firsts AS (
    SELECT device_id, batch_id,
           max(event_timestamp) FILTER (WHERE station_id='ST-01') AS assembly_at,
           max(event_timestamp) FILTER (WHERE station_id='ST-02') AS test_at,
           max(event_timestamp) FILTER (WHERE station_id='ST-03') AS completed_at,
           max(result) FILTER (WHERE station_id='ST-01') AS assembly_result,
           max(result) FILTER (WHERE station_id='ST-02') AS test_result,
           max(result) FILTER (WHERE station_id='ST-03') AS first_qc_result
    FROM ranked WHERE rn=1 GROUP BY device_id, batch_id
)
SELECT device_id, batch_id, completed_at, first_qc_result,
       CASE WHEN assembly_at IS NOT NULL AND test_at IS NOT NULL
                  AND assembly_at <= test_at AND test_at <= completed_at
            THEN assembly_result='PASS' AND test_result='PASS' AND first_qc_result='PASS'
            ELSE NULL END AS first_pass
FROM firsts WHERE completed_at IS NOT NULL;

-- Monitoring independent of dashboard batch/time filters. First QC completions
-- in the previous 15 wall-clock minutes; do not alert with fewer than five devices.
CREATE OR REPLACE VIEW smdp_analytics.recent_qc_monitor AS
SELECT count(*) AS sampled_devices,
       count(*) FILTER (WHERE first_qc_result='FAIL') AS failed_devices,
       CASE WHEN count(*) >= 5
            THEN 100.0 * count(*) FILTER (WHERE first_qc_result='FAIL') / count(*)
            ELSE NULL END AS failure_percent,
       CASE WHEN count(*) >= 5
            THEN 100.0 * count(*) FILTER (WHERE first_qc_result='FAIL') / count(*)
            ELSE 0.0 END AS alert_value
FROM smdp_analytics.device_completions
WHERE completed_at >= now() - interval '15 minutes' AND completed_at <= now();
