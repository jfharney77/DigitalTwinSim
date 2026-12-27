"""FastAPI app: serves the AW3926QW monitor map, the session trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SESSION_INTRO, SESSION_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    ELECTRONICS_ON_W,
    FULL_FIELD_NITS,
    LIMITER_WINDOWS,
    PEAK_NITS,
    PHYSICAL_PIXELS,
    WATTS_PER_AVERAGE_NIT,
    WEAR_BUDGET_NIT_HOURS,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    AgingResponse,
    CatalogCategory,
    LimiterPoint,
    MonitorAnatomy,
    OfficeResponse,
    SessionResponse,
    UseCase,
)
from .office import PAGE_NITS, PAGE_PERCENT, office_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .years import aging_response
from .viz import VIZ

app = make_app(
    title="Alienware 39 5K OLED Inside",
    frontend_port=5244,
)


def session_response() -> SessionResponse:
    return SessionResponse(
        trace=simulate(),
        viz=VIZ,
        physical_pixels=PHYSICAL_PIXELS,
        peak_nits=PEAK_NITS,
        full_field_nits=FULL_FIELD_NITS,
        watts_per_average_nit=WATTS_PER_AVERAGE_NIT,
        electronics_floor_watts=ELECTRONICS_ON_W,
        wear_budget_nit_hours=WEAR_BUDGET_NIT_HOURS,
        limiter=[
            LimiterPoint(window_percent=w, ceiling_nits=c, basis=b)
            for w, c, b in LIMITER_WINDOWS
        ],
        intro_title=SESSION_INTRO_TITLE,
        intro=SESSION_INTRO,
    )


@app.get("/api/anatomy", response_model=MonitorAnatomy)
def get_anatomy(level: int = Level) -> MonitorAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/session", response_model=SessionResponse)
def get_session(level: int = Level) -> SessionResponse:
    return leveled(session_response(), level)


@app.get("/api/aging", response_model=AgingResponse)
def get_aging(level: int = Level) -> AgingResponse:
    """The ``years-of-hud`` scenario and the aging model's tables (DCI-143).
    Opt-in beside the session; every constant is an estimate."""
    return leveled(aging_response(), level)


@app.get("/api/office", response_model=OfficeResponse)
def get_office(
    nits: float = Query(PAGE_NITS, ge=50, le=1300),
    page: int = Query(PAGE_PERCENT, ge=50, le=95),
) -> OfficeResponse:
    """An office day in a light and a dark theme (DCI-259). ``nits`` is the
    page (or text) luminance asked for, ``page`` the percent of the screen
    that is page or background. Illustrative, and opt-in beside the session."""
    return office_response(nits, page)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
