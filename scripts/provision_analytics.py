"""Create read-only analytics views and a dedicated Grafana role (idempotent)."""
import os
from pathlib import Path
import psycopg
from psycopg import sql

ROLE = "smdp_grafana"
VIEWS = ("events", "device_completions", "recent_qc_monitor")


def main():
    password = os.environ["GRAFANA_DB_PASSWORD"]
    if len(password) < 16 or password == os.environ["POSTGRES_PASSWORD"] or password.startswith("replace_"):
        raise SystemExit("Set GRAFANA_DB_PASSWORD to a separate strong password (at least 16 characters).")
    params = dict(host=os.getenv("POSTGRES_HOST", "db"), dbname=os.getenv("POSTGRES_DB", "smdp"),
                  user=os.getenv("POSTGRES_USER", "smdp"), password=os.environ["POSTGRES_PASSWORD"],
                  connect_timeout=10)
    dbname = params["dbname"]
    role = sql.Identifier(ROLE)
    with psycopg.connect(**params) as conn:
        conn.execute((Path(__file__).resolve().parents[1] / "database/analytics.sql").read_text())
        exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (ROLE,)).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE ROLE {} LOGIN").format(role))
        elif conn.execute("SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=%s)",
                          (ROLE,)).fetchone():
            raise RuntimeError("Grafana role already has role memberships; inspect before provisioning.")
        conn.execute(sql.SQL("ALTER ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT PASSWORD {}")
                     .format(role, sql.Literal(password)))
        conn.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only TO on").format(role))
        conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(dbname), role))
        conn.execute(sql.SQL("GRANT USAGE ON SCHEMA smdp_analytics TO {}").format(role))
        for view in VIEWS:
            conn.execute(sql.SQL("GRANT SELECT ON {} TO {}").format(sql.Identifier("smdp_analytics", view), role))
        # Fail closed if a pre-existing role or public grant gives mutation or base-table read access.
        for table in ("public.devices", "public.stations", "public.production_events"):
            for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE"):
                if conn.execute("SELECT has_table_privilege(%s,%s,%s)", (ROLE, table, privilege)).fetchone()[0]:
                    raise RuntimeError(f"Unexpected {privilege} permission on {table}; inspect role grants")
        for schema in ("public", "smdp_analytics"):
            if conn.execute("SELECT has_schema_privilege(%s,%s,'CREATE')", (ROLE, schema)).fetchone()[0]:
                raise RuntimeError(f"Unexpected CREATE permission on schema {schema}")
    print("Analytics views provisioned; dedicated non-owner role has SELECT on reporting views only.")


if __name__ == "__main__":
    main()
