"""FastAPI app: serves the IR7000 loop anatomy, thermal trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, RackAnatomy, Scenario, ThermalResponse, UseCase
from .pagecopy import PAGE_COPY
from .scenarios import (
    HEALTHY,
    LEAK,
    LEAK_PAGE_COPY,
    LEAK_VIZ,
    ORDERS,
    POWER_FIRST,
    SCENARIOS,
    branch_leak,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="IR7000 + PowerCool Inside",
    frontend_port=5182,
)

# Ask the twin a question (future_enhancements/31): off unless
# ANTHROPIC_API_KEY is set. The engine is untouched; twinkit.ask does the work.
mount_ask(
    app,
    twin="DellIR7000",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/thermal", response_model=ThermalResponse)
def get_thermal(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    order: str = Query(POWER_FIRST, description="branch-leak only: power-first or valve-first"),
) -> ThermalResponse:
    """The bring-up trace. ``?scenario=branch-leak`` is a leak under bay 3 at
    full load, answered in one of two orders."""
    if scenario not in (HEALTHY, LEAK):
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    if order not in ORDERS:
        raise HTTPException(404, f"unknown order {order!r}; one of {', '.join(ORDERS)}")
    if scenario == HEALTHY:
        return leveled(ThermalResponse(trace=simulate(), viz=VIZ, page_copy=PAGE_COPY), level)
    return leveled(
        ThermalResponse(trace=branch_leak(order), viz=LEAK_VIZ, page_copy=LEAK_PAGE_COPY),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, healthy first."""
    return leveled_all(SCENARIOS, level)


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
    the clock and drives the thermal trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)
