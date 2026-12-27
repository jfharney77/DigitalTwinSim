"""FastAPI app: serves the Alienware Aurora anatomy, power-budget trace,
supply read-out, catalog, use cases, and narrated tour. All content is
static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BUDGET_INTRO, BUDGET_INTRO_TITLE
from .catalog import CATALOG
from .engine import builds, curve, sensitivity, simulate
from .leveling import leveled, leveled_all
from .models import BudgetResponse, CatalogCategory, TowerAnatomy, UseCase
from .supply import SupplyResponse, supply_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Alienware Aurora Inside",
    frontend_port=5337,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/budget", response_model=BudgetResponse)
def get_budget(level: int = Level) -> BudgetResponse:
    """The power-budget trace, with the other listed builds at both limits,
    the efficiency curve the trace rides and the two estimates moved."""
    return leveled(
        BudgetResponse(
            trace=simulate(),
            viz=VIZ,
            builds=builds(),
            curve=curve(),
            sensitivity=sensitivity(),
            intro_title=BUDGET_INTRO_TITLE,
            intro=BUDGET_INTRO,
        ),
        level,
    )


@app.get("/api/supply", response_model=SupplyResponse)
def get_supply(level: int = Level) -> SupplyResponse:
    """Whether the supply trips on the card's millisecond spikes, how long it
    holds through a mains dropout, and its own heat (DCI-333). Opt-in: the
    trace does not read it."""
    return leveled(supply_response(), level)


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
