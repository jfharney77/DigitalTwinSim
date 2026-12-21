"""FastAPI app: serves the PERC H975i block map, the write trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, WRITE_INTRO, WRITE_INTRO_TITLE
from .catalog import CATALOG
from .engine import WRITE_KIB, energy_budget, policy_outcomes, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ControllerAnatomy,
    PackLifeResponse,
    ScenarioInfo,
    UseCase,
    WriteResponse,
)
from .pack import PACK_LIFE
from .scenarios import INTROS, SCENARIOS, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell PERC H975i Inside",
    frontend_port=5246,
)


@app.get("/api/anatomy", response_model=ControllerAnatomy)
def get_anatomy(level: int = Level) -> ControllerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/write", response_model=WriteResponse)
def get_write(level: int = Level, scenario: str | None = None) -> WriteResponse:
    """The write trace. ``?scenario=<id>`` plays a failure instead (ids from
    ``/api/scenarios``); the three-policy table belongs to the default trace,
    so a scenario answers it empty."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            WriteResponse(
                trace=simulate_scenario(scenario),
                viz=VIZ,
                write_kib=WRITE_KIB,
                energy=energy_budget(),
                policies=[],
                intro_title=title,
                intro=intro,
            ),
            level,
        )
    return leveled(
        WriteResponse(
            trace=simulate(),
            viz=VIZ,
            write_kib=WRITE_KIB,
            energy=energy_budget(),
            policies=policy_outcomes(),
            intro_title=WRITE_INTRO_TITLE,
            intro=WRITE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """What can go wrong after the save, and what each ending costs."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/pack-life", response_model=PackLifeResponse)
def get_pack_life(level: int = Level) -> PackLifeResponse:
    """How long the energy pack keeps write-back on, by pack temperature and
    charge policy (``app/pack.py``). Estimates throughout; the write trace
    does not read it."""
    return leveled(PACK_LIFE, level)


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
