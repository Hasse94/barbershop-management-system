"""The FastAPI application: the entry point for every HTTP request.

Run locally with:  python -m uvicorn barbershop.api.main:app --reload
Interactive docs:  http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from barbershop.api.routers import (
    appointments,
    auth,
    barbers,
    customers,
    reports,
    schedules,
    services,
)
from barbershop.db_models import NO_OVERLAP

app = FastAPI(title="Barbershop Management System", version="0.1.0")
app.include_router(auth.router)
app.include_router(barbers.router)
app.include_router(schedules.router)
app.include_router(customers.router)
app.include_router(reports.router)
app.include_router(services.router)
app.include_router(appointments.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """A simple check that the API is running."""
    return {"status": "ok"}


# ---------- Turn Python errors into clear HTTP answers ----------

@app.exception_handler(ValueError)
def handle_rule_violation(request: Request, exc: ValueError) -> JSONResponse:
    """A business rule was broken, e.g. an invalid phone number → 422."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(exc)}
    )


@app.exception_handler(LookupError)
def handle_not_found(request: Request, exc: LookupError) -> JSONResponse:
    """Something that should exist doesn't → 404."""
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(IntegrityError)
def handle_conflict(request: Request, exc: IntegrityError) -> JSONResponse:
    """A database rule blocked the change, e.g. a duplicate email → 409.

    The real database error is NOT sent to the client: it can reveal
    table names and data. The client gets a short, safe message instead.
    """
    detail = "This conflicts with existing data."
    if NO_OVERLAP in str(exc.orig):  # Someone else booked this time a moment earlier
        detail = "The barber is already booked at that time."
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": detail})
