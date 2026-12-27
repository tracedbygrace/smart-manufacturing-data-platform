"""PostgreSQL storage. Each write is a single transaction."""
from contextlib import contextmanager
import os


class Conflict(Exception):
    """Existing immutable identifier conflicts with the submitted event."""


class StorageUnavailable(Exception):
    """Database operation failed."""


@contextmanager
def connection():
    import psycopg
    from psycopg.rows import dict_row
    try:
        with psycopg.connect(
            host=os.getenv("POSTGRES_HOST", "db"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "smdp"),
            user=os.getenv("POSTGRES_USER", "smdp"),
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=5,
            row_factory=dict_row,
        ) as conn:
            yield conn
    except psycopg.Error as error:
        raise StorageUnavailable("Database operation failed") from error


EVENT_COLUMNS = """event_id, device_id, batch_id, station_id, event_type,
event_timestamp AS timestamp, cycle_time_seconds, result, measurements, defect_code"""


class PostgresStore:
    def health(self):
        with connection() as conn:
            return conn.execute("SELECT COUNT(*) AS count FROM stations").fetchone()["count"] == 3

    def ingest(self, event):
        from psycopg.types.json import Jsonb
        with connection() as conn:
            conn.execute(
                "INSERT INTO devices (device_id, batch_id) VALUES (%s, %s) ON CONFLICT (device_id) DO NOTHING",
                (event["device_id"], event["batch_id"]),
            )
            row = conn.execute("SELECT batch_id FROM devices WHERE device_id = %s",
                               (event["device_id"],)).fetchone()
            if row["batch_id"] != event["batch_id"]:
                raise Conflict("Device already belongs to a different batch")
            values = (
                event["event_id"], event["device_id"], event["batch_id"], event["station_id"],
                event["event_type"], event["timestamp"], event["cycle_time_seconds"],
                event["result"], Jsonb(event["measurements"]), event["defect_code"],
            )
            inserted = conn.execute(
                """INSERT INTO production_events
                   (event_id, device_id, batch_id, station_id, event_type, event_timestamp,
                    cycle_time_seconds, result, measurements, defect_code)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (event_id) DO NOTHING RETURNING event_id""", values
            ).fetchone()
            if inserted:
                return True
            # A concurrent identical insert may have committed; compare the stored payload
            # using PostgreSQL timestamp/numeric/JSONB semantics, including NULL-safe equality.
            row = conn.execute(
                """SELECT (
                  device_id = %s AND batch_id = %s AND station_id = %s AND event_type = %s
                  AND event_timestamp = %s::timestamptz AND cycle_time_seconds = %s::numeric
                  AND result = %s AND measurements = %s::jsonb
                  AND defect_code IS NOT DISTINCT FROM %s
                ) AS identical FROM production_events WHERE event_id = %s""",
                (*values[1:], values[0])
            ).fetchone()
            if not row or not row["identical"]:
                raise Conflict("Event ID already exists with different contents")
            return False

    def stations(self):
        with connection() as conn:
            return conn.execute("SELECT * FROM stations ORDER BY sequence_no").fetchall()

    def events(self, batch_id=None, station_id=None, device_id=None, limit=100):
        filters, values = [], []
        for field, value in (("batch_id", batch_id), ("station_id", station_id), ("device_id", device_id)):
            if value is not None:
                filters.append(f"{field} = %s")  # field names are fixed above
                values.append(value)
        where = " WHERE " + " AND ".join(filters) if filters else ""
        with connection() as conn:
            return conn.execute(
                "SELECT " + EVENT_COLUMNS + " FROM production_events" + where
                + " ORDER BY event_timestamp, event_id LIMIT %s", (*values, limit)
            ).fetchall()

    def trace(self, device_id, limit=1000):
        with connection() as conn:
            device = conn.execute("SELECT * FROM devices WHERE device_id = %s", (device_id,)).fetchone()
            if device is None:
                return None
            events = conn.execute(
                "SELECT " + EVENT_COLUMNS + " FROM production_events WHERE device_id = %s"
                " ORDER BY event_timestamp, event_id LIMIT %s", (device_id, limit + 1)
            ).fetchall()
            return {"device": device, "events": events[:limit], "truncated": len(events) > limit}
