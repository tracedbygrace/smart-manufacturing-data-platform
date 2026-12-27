"""Deterministic three-station synthetic manufacturing simulation."""
from datetime import datetime, timedelta, timezone
import random

DEFAULT_START = datetime(2026, 12, 27, 8, tzinfo=timezone.utc)
STATIONS = ("assembly", "functional_test", "quality_control")


def generate_events(batch: int, devices: int, seed: int = 42, defect_rate: float = 0.05,
                    start: datetime = DEFAULT_START, spacing: float = 45.0):
    """Yield three events per device in station order.

    All devices are inspected, even after an upstream failure. QC fails if any
    earlier station fails or a new QC defect is simulated. No rework in v0.2.
    Event and device IDs are deterministic within a batch; use a new batch for changed inputs.
    """
    if not 1 <= batch <= 999999 or not 1 <= devices <= 9999:
        raise ValueError("batch must be 1..999999; devices must be 1..9999")
    if not 0 <= defect_rate <= 1 or not 0 < spacing <= 3600 or start.utcoffset() is None:
        raise ValueError("invalid defect rate, spacing, or timezone")
    rng = random.Random(seed)
    batch_id = f"BATCH-{batch:03d}"
    for i in range(1, devices + 1):
        serial = batch * 10000 + i
        t = start.astimezone(timezone.utc) + timedelta(seconds=(i - 1) * spacing)
        upstream_failed = False
        for station_index, event_type in enumerate(STATIONS, 1):
            cycle = round(rng.uniform(12, 24), 2)
            t += timedelta(seconds=cycle)
            new_defect = rng.random() < defect_rate
            if station_index == 1:
                measurements = {"assembly_torque_nm": round(rng.uniform(1.0, 1.3) if not new_defect else 0.5, 2)}
                defect = "ASSEMBLY_TORQUE" if new_defect else None
            elif station_index == 2:
                measurements = {"voltage_v": round(rng.uniform(4.9, 5.1) if not new_defect else 4.2, 2),
                                "current_a": round(rng.uniform(0.45, 0.55), 2),
                                "temperature_c": round(rng.uniform(28, 38), 2)}
                defect = "VOLTAGE_DEVIATION" if new_defect else None
            else:
                measurements = {"inspection_score": round(rng.uniform(0.95, 1.0) if not new_defect else 0.7, 2)}
                defect = "VISUAL_DEFECT" if new_defect else ("UPSTREAM_FAILURE" if upstream_failed else None)
            upstream_failed |= defect is not None
            yield {
                "event_id": f"EVT-{serial * 10 + station_index:06d}",
                "device_id": f"DEV-{serial:06d}", "batch_id": batch_id,
                "station_id": f"ST-0{station_index}", "event_type": event_type,
                "timestamp": t.isoformat().replace("+00:00", "Z"),
                "measurements": measurements, "cycle_time_seconds": cycle,
                "result": "FAIL" if defect else "PASS", "defect_code": defect,
            }
