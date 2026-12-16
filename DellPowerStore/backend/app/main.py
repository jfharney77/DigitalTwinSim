"""FastAPI app: serves the PowerStore chassis anatomy, power-on trace,
catalog, use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .failover import POWER_ON, SCENARIO, SCENARIO_ID, SCENARIOS, simulate_node_loss
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChassisAnatomy,
    FailoverResponse,
    PowerOnResponse,
    ResiliencyResponse,
    ScenarioInfo,
    UseCase,
    WriteBurstResponse,
)
from .resiliency import (
    DEFAULT_DRIVES,
    DEFAULT_TOLERANCE,
    IllegalChoice,
    resiliency,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .writeburst import DEFAULT_LENGTH_S, DEFAULT_RATE_GB_S, simulate_burst

app = make_app(
    title="PowerStore Inside",
    frontend_port=5175,
)

# Ask the twin a question (future_enhancements/31): off unless
# ANTHROPIC_API_KEY is set. The engine is untouched; twinkit.ask does the work.
mount_ask(
    app,
    twin="DellPowerStore",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse | FailoverResponse)
def get_poweron(
    level: int = Level, scenario: str = POWER_ON.id
) -> PowerOnResponse | FailoverResponse:
    """The trace. With no ``scenario`` (or ``power-on``) this is the power-on
    sequence exactly as before; ``?scenario=node-loss-failover`` serves the
    failure trace, whose states carry the extra failure fields."""
    if scenario == POWER_ON.id:
        return leveled(PowerOnResponse(trace=simulate(), viz=VIZ), level)
    if scenario == SCENARIO_ID:
        return leveled(
            FailoverResponse(scenario=SCENARIO, trace=simulate_node_loss()), level
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the power-on sequence and its failures."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/writeburst", response_model=WriteBurstResponse)
def get_writeburst(
    level: int = Level,
    rate: int = Query(DEFAULT_RATE_GB_S, ge=1, le=20),
    length: int = Query(DEFAULT_LENGTH_S, ge=1, le=600),
) -> WriteBurstResponse:
    """The write-burst lab: one burst of ``rate`` GB/s for ``length`` seconds
    against every data type, with both nodes serving and with one. A pure
    closed-form model (``app/writeburst.py``); it reads no trace and changes
    none."""
    return leveled(simulate_burst(rate, length), level)


@app.get("/api/resiliency", response_model=ResiliencyResponse)
def get_resiliency(
    level: int = Level,
    drives: int = DEFAULT_DRIVES,
    tolerance: int = DEFAULT_TOLERANCE,
) -> ResiliencyResponse:
    """The drive failure tolerance planner (``app/resiliency.py``): the stripe
    for ``drives`` drives at ``tolerance`` failures, and the table for every
    drive count. A combination the appliance cannot take is a 422 whose detail
    names the rule."""
    try:
        answer = resiliency(drives, tolerance)
    except IllegalChoice as refusal:
        raise HTTPException(status_code=422, detail=str(refusal)) from None
    return leveled(answer, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock and drives the power-on trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)
