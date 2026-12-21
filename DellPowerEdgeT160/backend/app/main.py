"""FastAPI app: serves the T160 tower anatomy, branch-office-year trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OFFICE_INTRO, OFFICE_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CONSTANTS,
    TRACED_BUILD,
    ambient_rows,
    build_rows,
    psu_rows,
    simulate,
)
from .leveling import leveled, leveled_all
from .losscurve import loss_response
from .models import (
    CatalogCategory,
    CutResponse,
    LossCurveResponse,
    OddsResponse,
    OfficeResponse,
    ScenarioInfo,
    TowerAnatomy,
    UseCase,
)
from .odds import odds_response
from .powercut import (
    CUT_CONSTANTS,
    DEFAULT_CUT_MINUTES,
    DEFAULT_RESTART,
    DEFAULT_UPS_WH,
    SCENARIO_ID,
    cut_rows,
    intro,
    intro_title,
    scenario_infos,
    simulate_cut,
    summary,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import CUT_VIZ, VIZ

app = make_app(
    title="Dell PowerEdge T160",
    frontend_port=5288,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/office", response_model=None)
def get_office(
    level: int = Level,
    scenario: str | None = None,
    cut: int = Query(DEFAULT_CUT_MINUTES, ge=1, le=1440),
    ups: int = Query(DEFAULT_UPS_WH, ge=0, le=5000),
    restart: Literal["last", "on"] = DEFAULT_RESTART,
) -> OfficeResponse:
    """The year's trace for the traced build, with the tables that run the
    same year on other builds. ``?scenario=power-cut`` plays a mains failure
    instead: ``cut`` is its length in minutes, ``ups`` the usable energy of a
    UPS in Wh (0 is none), ``restart`` the BIOS AC Power Recovery setting."""
    if scenario is None:
        return leveled(
            OfficeResponse(
                trace=simulate(),
                intro_title=OFFICE_INTRO_TITLE,
                intro=OFFICE_INTRO,
                build=TRACED_BUILD,
                builds=build_rows(),
                supplies=psu_rows(),
                ambient=ambient_rows(),
                constants=CONSTANTS,
                viz=VIZ,
            ),
            level,
        )
    if scenario != SCENARIO_ID:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        CutResponse(
            scenario=scenario,
            trace=simulate_cut(cut, ups, restart),
            intro_title=intro_title(),
            intro=intro(),
            build=TRACED_BUILD,
            constants=CUT_CONSTANTS,
            viz=CUT_VIZ,
            cut=summary(cut, ups, restart),
            cut_rows=cut_rows(restart),
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """What can go wrong outside the chassis."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/losscurve", response_model=LossCurveResponse)
def get_losscurve(level: int = Level) -> LossCurveResponse:
    """What the two supplies lose below 20% load, where Dell's table is
    blank: a fixed + proportional + I²R curve fitted to the three targets
    Dell publishes, beside the held figure the trace uses (DCI-369). The
    curve is this twin's fit, not a Dell figure."""
    return leveled(loss_response(), level)


@app.get("/api/odds", response_model=OddsResponse)
def get_odds(level: int = Level) -> OddsResponse:
    """The odds behind the scripted year: faults at any moment of the week,
    estimated failure rates, expected hours and the chance of a day-long
    outage for each build, and what the mirror is exposed to (DCI-368).
    Every rate and calendar figure is an estimate."""
    return leveled(odds_response(), level)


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
