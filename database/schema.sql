-- DS-P01 Increment 01: initial schema; synthetic data only.
BEGIN;

CREATE TABLE devices (
    device_id   text PRIMARY KEY CHECK (device_id ~ '^DEV-[0-9]{6,}$'),
    batch_id    text NOT NULL CHECK (batch_id ~ '^BATCH-[0-9]{3,}$'),
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (device_id, batch_id)
);

CREATE TABLE stations (
    station_id  text PRIMARY KEY,
    name        text NOT NULL,
    event_type  text NOT NULL UNIQUE,
    sequence_no smallint NOT NULL UNIQUE CHECK (sequence_no BETWEEN 1 AND 3),
    UNIQUE (station_id, event_type)
);

INSERT INTO stations (station_id, name, event_type, sequence_no) VALUES
    ('ST-01', 'Assembly', 'assembly', 1),
    ('ST-02', 'Functional testing', 'functional_test', 2),
    ('ST-03', 'Quality control', 'quality_control', 3);

CREATE TABLE production_events (
    event_id text PRIMARY KEY CHECK (event_id ~ '^EVT-[0-9]{6,}$'),
    device_id text NOT NULL,
    batch_id text NOT NULL,
    station_id text NOT NULL,
    event_type text NOT NULL,
    event_timestamp timestamptz NOT NULL,
    cycle_time_seconds numeric NOT NULL CHECK (cycle_time_seconds > 0),
    result text NOT NULL CHECK (result IN ('PASS', 'FAIL')),
    measurements jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(measurements) = 'object'),
    defect_code text,
    FOREIGN KEY (device_id, batch_id) REFERENCES devices(device_id, batch_id),
    FOREIGN KEY (station_id, event_type) REFERENCES stations(station_id, event_type),
    CHECK ((result = 'PASS' AND defect_code IS NULL) OR
           (result = 'FAIL' AND defect_code IS NOT NULL AND btrim(defect_code) <> ''))
);

CREATE INDEX production_events_device_time_idx ON production_events (device_id, event_timestamp);
CREATE INDEX production_events_station_time_idx ON production_events (station_id, event_timestamp);

-- The QC outcome is derived, not duplicated in another mutable table.
CREATE VIEW quality_results AS
SELECT event_id, device_id, batch_id, event_timestamp, result, defect_code
FROM production_events
WHERE event_type = 'quality_control';

COMMIT;
