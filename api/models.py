"""Contract validation shared by HTTP ingestion and tests."""
from datetime import datetime
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

CONTRACT = json.loads((Path(__file__).resolve().parents[1] /
                       "contracts/production-event-v1.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(CONTRACT, format_checker=FormatChecker())


def validate_event(payload: dict) -> list[str]:
    errors = [f"{'.'.join(map(str, e.absolute_path)) or 'event'}: {e.message}"
              for e in VALIDATOR.iter_errors(payload)]
    if errors:
        return errors
    # Guard database and JSON encoders against unreasonable or non-finite numeric values.
    for field in ("event_id", "device_id", "batch_id"):
        if len(payload[field]) > 64:
            errors.append(f"{field}: maximum length is 64")
    if payload["defect_code"] is not None and len(payload["defect_code"]) > 128:
        errors.append("defect_code: maximum length is 128")
    for value in [payload["cycle_time_seconds"], *payload["measurements"].values()]:
        try:
            valid = math.isfinite(value) and abs(value) <= 10**12
        except OverflowError:
            valid = False
        if not valid:
            errors.append("numeric values must be finite and within ±1e12")
            break
    if len(payload["measurements"]) > 100:
        errors.append("measurements: maximum 100 keys")
    try:
        if datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")).utcoffset() is None:
            errors.append("timestamp: timezone required")
    except ValueError:
        errors.append("timestamp: invalid or unsupported date-time")
    return errors
