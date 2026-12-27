"""FastAPI app: serves the Pro Precision 7 R1 map, the session trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse
from twinkit.turbo import TurboResponse

from .anatomy import ANATOMY, SESSION_INTRO, SESSION_INTRO_TITLE
from .catalog import CATALOG
from .engine import PSU_WATTS, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    RackFitResponse,
    SeatsResponse,
    SessionResponse,
    StackAnatomy,
    UseCase,
)
from .rackfit import DEFAULT_BUDGET_KW, RACK_U, fit, rackfit_response
from .seats import seats_response
from .tour import TOUR_RESPONSE
from .turbo import turbo_response
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Precision 7 R1 Inside",
    frontend_port=5251,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/session", response_model=SessionResponse)
def get_session(level: int = Level) -> SessionResponse:
    return leveled(
        SessionResponse(
            trace=simulate(),
            viz=VIZ,
            psu_watts=PSU_WATTS,
            intro_title=SESSION_INTRO_TITLE,
            intro=SESSION_INTRO,
        ),
        level,
    )


@app.get("/api/seats", response_model=SeatsResponse)
def get_seats(
    cap: int | None = Query(None, ge=50, le=10000),
    eps: float | None = Query(None, ge=0.00001, le=0.5),
    level: int = Level,
) -> SeatsResponse:
    """How many seats a link carries (DCI-225). ``cap`` is the link in Mbit/s
    and ``eps`` the accepted chance of running short; either adds ``chosen``."""
    return leveled(seats_response(cap, eps), level)


@app.get("/api/rackfit", response_model=RackFitResponse)
def get_rackfit(
    rack: int | None = Query(None, ge=1, le=60),
    budget: float | None = Query(None, ge=0.5, le=100),
    share: float | None = Query(None, ge=0, le=1),
    redundancy: Literal["single", "ab"] | None = Query(None),
    watts: float | None = Query(None, ge=50, le=800),
    level: int = Level,
) -> RackFitResponse:
    """How many machines one rack carries (TI-021). Any of the choices adds
    ``chosen``; ``watts`` replaces the twin's illustrative draw per machine."""
    chosen = None
    if any(v is not None for v in (rack, budget, share, redundancy, watts)):
        chosen = fit(
            RACK_U if rack is None else rack,
            DEFAULT_BUDGET_KW if budget is None else budget,
            1.0 if share is None else share,
            redundancy or "single",
            watts,
        )
    return leveled(rackfit_response(chosen), level)


@app.get("/api/turbo", response_model=TurboResponse)
def get_turbo(inlet: Literal["22", "27", "35"] = "35", level: int = Level) -> TurboResponse:
    """The processor's first minutes in the 1U box (DCI-173)."""
    return leveled(turbo_response(float(inlet)), level)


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
