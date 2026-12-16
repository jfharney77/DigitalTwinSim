"""FastAPI app: serves the PowerMax node-pair anatomy, power-on trace,
catalog, use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import Battery, simulate
from .leveling import leveled, leveled_all
from .metro import ARBITERS, FAILURES, study as metro_study
from .models import (
    CatalogCategory,
    ChassisAnatomy,
    MetroStudy,
    PowerOnResponse,
    ScenarioInfo,
    SpsStudy,
    UseCase,
)
from .study import BATTERY_AGING_ID, POWER_ON_ID, SCENARIOS, study
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerMax Inside",
    frontend_port=5178,
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(
    level: int = Level,
    scenario: str = POWER_ON_ID,
    # Named as they appear in the URL: the static-hosting dispatcher matches
    # query keys to parameter names, not to FastAPI aliases.
    ageYears: int = Query(0, ge=0, le=10),
    cabinetC: int = Query(25, ge=20, le=40),
) -> PowerOnResponse:
    """The trace. ``?scenario=battery-aging`` adds the SPS vault-energy budget
    to the self-test step, for a pack of ``ageYears`` in ``cabinetC`` air; the
    battery parameters are ignored otherwise."""
    if scenario == POWER_ON_ID:
        battery = None
    elif scenario == BATTERY_AGING_ID:
        battery = Battery(ageYears, cabinetC)
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(PowerOnResponse(viz=VIZ, trace=simulate(battery)), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/sps", response_model=SpsStudy)
def get_sps(level: int = Level) -> SpsStudy:
    """The battery sweep, replace-by ages and mirrored-pair figures."""
    return leveled(study(), level)


@app.get("/api/metro", response_model=MetroStudy)
def get_metro(
    level: int = Level, failure: str = "link", arbiter: str = "bias"
) -> MetroStudy:
    """SRDF/Metro: which array keeps serving after one failure."""
    if failure not in FAILURES or arbiter not in ARBITERS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown failure {failure!r} or arbiter {arbiter!r}",
        )
    return leveled(metro_study(failure, arbiter), level)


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
