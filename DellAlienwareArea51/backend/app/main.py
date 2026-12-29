"""FastAPI app: serves the Alienware Area-51 anatomy, airflow trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from typing import Union

from fastapi import HTTPException, Query

from twinkit import air
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, AIRFLOW_INTRO, AIRFLOW_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CLOG_INTRO,
    CLOG_INTRO_TITLE,
    CLOGGED,
    SCENARIOS,
    SESSION,
    air_check,
    clog_symptoms,
    layouts,
    simulate,
    simulate_clog,
)
from .fancurves import FanCurveResponse, fan_curve_response
from .leveling import leveled, leveled_all
from .models import (
    AirCheckResponse,
    AirflowResponse,
    CatalogCategory,
    ClogResponse,
    Scenario,
    TowerAnatomy,
    UseCase,
)
from .supply import SupplyResponse, supply_response
from .tour import TOUR_RESPONSE
from .viz import CLOG_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="Alienware Area-51 Inside",
    frontend_port=5263,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/airflow", response_model=Union[ClogResponse, AirflowResponse])
def get_airflow(
    level: int = Level,
    scenario: str = Query(SESSION, description="A scenario id from /api/scenarios"),
) -> AirflowResponse:
    """The session trace, or ``?scenario=clogged-bottom-filter``: the peak
    load with the floor filter filling up, the fans catching up, and the
    filter cleaned."""
    if scenario not in (SESSION, CLOGGED):
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    if scenario == CLOGGED:
        return leveled(
            ClogResponse(
                trace=simulate_clog(),
                viz=CLOG_VIZ,
                layouts=layouts(),
                intro_title=CLOG_INTRO_TITLE,
                intro=CLOG_INTRO,
                symptoms=clog_symptoms(),
            ),
            level,
        )
    return leveled(
        AirflowResponse(
            trace=simulate(),
            viz=VIZ,
            layouts=layouts(),
            intro_title=AIRFLOW_INTRO_TITLE,
            intro=AIRFLOW_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the normal session first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/fancurves", response_model=FanCurveResponse)
def get_fancurves(level: int = Level) -> FanCurveResponse:
    """The same case solved with a fan curve per bank and a filter that
    fills (DCI-309). A second answer beside the trace: ``/api/airflow`` does
    not change. Every fan and filter figure is an estimate."""
    return leveled(fan_curve_response(), level)


@app.get("/api/aircheck", response_model=AirCheckResponse)
def get_aircheck(
    room_c: float = Query(30.0, ge=10, le=45, alias="roomC"),
    altitude_m: float = Query(0.0, ge=0, le=3000, alias="altitudeM"),
) -> AirCheckResponse:
    """The session's exhaust rises with the air's density taken from the room
    (DCI-320) beside the trace's constant 1.2 kg/m3. ``/api/airflow`` does not
    change."""
    return AirCheckResponse(
        room_c=room_c, altitude_m=altitude_m,
        constant_kg_m3=air.CONSTANT_DENSITY,
        ideal_kg_m3=round(air.density(altitude_m, room_c), 4),
        rows=air_check(room_c, altitude_m),
        note=(
            "Warmer or higher air is thinner, so the same fans carry less heat "
            "and the exhaust runs warmer. The trace uses 1.2 kg/m³ in every "
            "room, dry air near 20 °C at sea level. Fan flows, watts and the "
            "case's openings are the same illustrative figures in both columns."
        ),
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
