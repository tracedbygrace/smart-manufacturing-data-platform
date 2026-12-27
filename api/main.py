"""FastAPI interface for Increment 02. Local development only."""
from typing import Annotated
import logging
from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from api.database import Conflict, PostgresStore, StorageUnavailable
from api.models import CONTRACT, validate_event

log = logging.getLogger(__name__)


def create_app(store=None):
    app = FastAPI(title="Smart Manufacturing Data Platform", version="0.2.0",
                  description="Synthetic manufacturing events. Local development API; no authentication.")
    store = PostgresStore() if store is None else store

    @app.exception_handler(StorageUnavailable)
    async def unavailable(_request: Request, _exc: StorageUnavailable):
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.get("/health")
    def health():
        if not store.health():
            raise HTTPException(503, "Station seed data unavailable")
        return {"status": "ok", "database": "ready"}

    @app.get("/contracts/production-event-v1")
    def contract():
        return CONTRACT

    @app.post("/events", status_code=201,
              responses={200: {"description": "Identical event already persisted"},
                         409: {"description": "Immutable ID conflict"},
                         422: {"description": "Invalid event"}},
              openapi_extra={"requestBody": {"content": {"application/json": {"schema": CONTRACT}}}})
    def ingest(payload: Annotated[dict, Body(description="Production event v1")]):
        errors = validate_event(payload)
        if errors:
            raise HTTPException(422, errors)
        try:
            created = store.ingest(payload)
        except Conflict as exc:
            log.warning("Immutable manufacturing event conflict")
            raise HTTPException(409, str(exc)) from exc
        return JSONResponse(status_code=201 if created else 200,
                            content={"event_id": payload["event_id"],
                                     "status": "created" if created else "duplicate"})

    @app.get("/stations")
    def stations():
        return store.stations()

    @app.get("/events")
    def events(batch_id: str | None = None, station_id: str | None = None,
               device_id: str | None = None,
               limit: Annotated[int, Query(ge=1, le=1000)] = 100):
        return store.events(batch_id, station_id, device_id, limit)

    @app.get("/devices/{device_id}/trace")
    def trace(device_id: str, limit: Annotated[int, Query(ge=1, le=1000)] = 1000):
        data = store.trace(device_id, limit)
        if data is None:
            raise HTTPException(404, "Device not found")
        return data

    return app


app = create_app()
