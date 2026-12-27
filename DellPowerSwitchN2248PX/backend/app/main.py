"""FastAPI app: serves the N2248PX-ON closet map, the outlet trace and its
other runs, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OUTLET_INTRO, OUTLET_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    SwitchAnatomy,
    OutletResponse,
    ScenarioInfo,
    UseCase,
)
from .scenarios import INTROS, SCENARIOS, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell PowerSwitch N2248PX-ON",
    frontend_port=5323,
)


@app.get("/api/anatomy", response_model=SwitchAnatomy)
def get_anatomy(level: int = Level) -> SwitchAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/outlet", response_model=OutletResponse)
def get_outlet(level: int = Level, scenario: str | None = None) -> OutletResponse:
    """The trace: one switch in a closet, from one supply on 120 V to two
    on 240 V and a supply pulled under load. ``?scenario=<id>`` plays
    another run (ids from ``/api/scenarios``); the default trace is the same
    whether or not one is ever asked for."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            OutletResponse(
                trace=simulate_scenario(scenario),
                viz=VIZ,
                arithmetic=arithmetic(scenario),
                scenario=scenario,
                intro_title=title,
                intro=intro,
            ),
            level,
        )
    return leveled(
        OutletResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=arithmetic(),
            intro_title=OUTLET_INTRO_TITLE,
            intro=OUTLET_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The other runs of the closet."""
    return leveled_all(scenario_infos(), level)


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
