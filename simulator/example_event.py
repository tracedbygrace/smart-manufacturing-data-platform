"""Emit one illustrative event. No network or database side effects."""
import json


def sample_event() -> dict:
    return {
        "event_id": "EVT-000001",
        "device_id": "DEV-000124",
        "batch_id": "BATCH-001",
        "station_id": "ST-02",
        "event_type": "functional_test",
        "timestamp": "2026-12-27T10:15:32Z",
        "measurements": {
            "voltage_v": 5.02,
            "current_a": 0.48,
            "temperature_c": 32.4,
        },
        "cycle_time_seconds": 18.5,
        "result": "PASS",
        "defect_code": None,
    }


if __name__ == "__main__":
    print(json.dumps(sample_event(), indent=2, allow_nan=False))
