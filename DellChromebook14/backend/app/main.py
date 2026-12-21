"""FastAPI app for the Dell Chromebook 14 twin. Static data and a pure engine."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .cart import cart
from .catalog import CATALOG
from .engine import SCENARIO_IDS, SCENARIOS, SCHOOL_DAY_ID, scenario as scenario_for, simulate, summary
from .leveling import leveled, leveled_all
from .models import (
    CartResponse, CatalogCategory, DayResponse, LaptopAnatomy, Scenario, UseCase,
)
from .narration import DAY_INTRO, DAY_INTRO_TITLE, ESTIMATE_NOTE
from .profiles import BATTERY_WH
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell Chromebook 14", frontend_port=5335)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(
    level: int = Level,
    scenario: str = Query(SCHOOL_DAY_ID, description="A scenario id from /api/scenarios"),
) -> DayResponse:
    """One school day in 15-minute steps, then the cart."""
    if scenario not in SCENARIO_IDS:
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    sc = scenario_for(scenario)
    return leveled(
        DayResponse(
            viz=VIZ, trace=simulate(scenario), scenario=scenario, battery_wh=BATTERY_WH,
            health_pct=sc.health_pct, cart=sc.cart, summary=summary(scenario),
            intro_title=DAY_INTRO_TITLE, intro=DAY_INTRO, estimate_note=ESTIMATE_NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the ordinary school day first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/cart", response_model=CartResponse)
def get_cart(level: int = Level) -> CartResponse:
    """The day table, the charge-mode table and the calculator's inputs."""
    return leveled(cart(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
