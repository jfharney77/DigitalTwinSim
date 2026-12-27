"""FastAPI app: serves the PowerStore Elite cluster anatomy, join trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChassisAnatomy,
    JoinResponse,
    PacedJoinResponse,
    PaceResponse,
    ScenarioInfo,
    UseCase,
)
from .pace import CAP_PCT, PACE
from .paced import DEFAULT_ID, PACED, SCENARIO, SCENARIO_ID, SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerStore Elite Inside",
    frontend_port=5220,
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/join", response_model=JoinResponse | PacedJoinResponse)
def get_join(
    level: int = Level,
    scenario: str = DEFAULT_ID,
    share: int | None = Query(None, ge=1, le=CAP_PCT),
) -> JoinResponse | PacedJoinResponse:
    """The join trace. With no ``scenario`` (or ``live-join``) this is the
    default trace exactly as before; ``?scenario=paced-copy`` serves the join
    with the copy paced from the service floor (DCI-314). ``share`` is the
    copy's percent of the prior array there, the floor's cap if left out; the
    default trace has no such setting and refuses one."""
    if scenario == DEFAULT_ID:
        if share is not None:
            raise HTTPException(
                status_code=422, detail=f"share applies to scenario={SCENARIO_ID} only"
            )
        return leveled(JoinResponse(viz=VIZ, trace=simulate()), level)
    if scenario == SCENARIO_ID:
        trace, plan = PACED[CAP_PCT if share is None else share]
        return leveled(
            PacedJoinResponse(scenario=SCENARIO, pace=plan, viz=VIZ, trace=trace),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces ``/api/join`` can play: the default and the paced copy."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/pace", response_model=PaceResponse)
def get_pace(level: int = Level) -> PaceResponse:
    """How fast the copy may run under the service floor (DCI-314). An
    estimate served beside the trace; ``/api/join`` does not read it."""
    return leveled(PACE, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
