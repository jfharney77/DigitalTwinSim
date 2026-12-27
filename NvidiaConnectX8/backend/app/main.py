"""FastAPI app: serves the ConnectX-8 SuperNIC path map, transfer trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from typing import get_args

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, TRANSFER_INTRO, TRANSFER_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    CacheInputs,
    CachePlan,
    CatalogCategory,
    PathAnatomy,
    PathInputs,
    PathPlan,
    PayloadBytes,
    ScenarioInfo,
    ScenarioTransferResponse,
    TransferResponse,
    UseCase,
)
from .pcie import path_plan
from .regcache import plan
from .scenarios import (
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_registration_fails,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FAILURE_VIZ, VIZ

app = make_app(
    title="NVIDIA ConnectX-8 SuperNIC Inside",
    frontend_port=5273,
)


@app.get("/api/anatomy", response_model=PathAnatomy)
def get_anatomy(level: int = Level) -> PathAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/transfer", response_model=TransferResponse | ScenarioTransferResponse)
def get_transfer(
    level: int = Level, scenario: str = DEFAULT_ID
) -> TransferResponse | ScenarioTransferResponse:
    """The trace. With no ``scenario`` (or ``transfer``) this is the transfer
    exactly as before; ``?scenario=registration-fails`` serves the failure
    trace, whose states carry the extra failure fields."""
    if scenario == DEFAULT_ID:
        return leveled(
            TransferResponse(
                trace=simulate(),
                viz=VIZ,
                arithmetic=ARITHMETIC,
                intro_title=TRANSFER_INTRO_TITLE,
                intro=TRANSFER_INTRO,
            ),
            level,
        )
    if scenario == SCENARIO_ID:
        return leveled(
            ScenarioTransferResponse(
                scenario=SCENARIO,
                trace=simulate_registration_fails(),
                viz=FAILURE_VIZ,
                arithmetic=ARITHMETIC,
                intro_title=TRANSFER_INTRO_TITLE,
                intro=TRANSFER_INTRO,
            ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the transfer and its failure."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/regcache", response_model=CachePlan)
def get_regcache(
    level: int = Level,
    buffers: int = Query(192, ge=1, le=1024),
    alpha: float = Query(0.8, ge=0, le=2),
    cache: int = Query(64, ge=0, le=1024),
    msg_gb: float = Query(1.0, ge=0.1, le=4),
    pipelined: bool = False,
) -> CachePlan:
    """Pin per message, a registration cache, pipelining or register once:
    what the link delivers. The buffer mix is illustrative."""
    inputs = CacheInputs(
        buffers=buffers, alpha=alpha, cache=cache, message_gb=msg_gb,
        pipelined=pipelined,
    )
    return leveled(plan(inputs), level)


@app.post("/api/regcache", response_model=CachePlan)
def post_regcache(inputs: CacheInputs, level: int = Level) -> CachePlan:
    """The same plan for a body; the panel's sliders use this, which the
    hosted site can answer by running the engine in the browser."""
    return leveled(plan(inputs), level)


@app.get("/api/path", response_model=PathPlan)
def get_path(
    level: int = Level,
    adapter_a: str = Query("gen6", alias="adapterA", pattern="^(gen4|gen5|gen6|gen5-aux)$"),
    gpu_a: str = Query("gen5", alias="gpuA", pattern="^(gen4|gen5|gen6)$"),
    adapter_b: str = Query("gen6", alias="adapterB", pattern="^(gen4|gen5|gen6|gen5-aux)$"),
    gpu_b: str = Query("gen5", alias="gpuB", pattern="^(gen4|gen5|gen6)$"),
    payload_bytes: int = Query(0, alias="payloadBytes"),
) -> PathPlan:
    """The slowest hop between the two GPUs' memories (TI-066): the port,
    each adapter's host link and each GPU's link. Ceilings."""
    if payload_bytes not in get_args(PayloadBytes):
        raise HTTPException(status_code=422, detail="payloadBytes is 0, 128, 256 or 512")
    inputs = PathInputs(
        adapter_a=adapter_a, gpu_a=gpu_a, adapter_b=adapter_b, gpu_b=gpu_b,
        payload_bytes=payload_bytes,
    )
    return leveled(path_plan(inputs), level)


@app.post("/api/path", response_model=PathPlan)
def post_path(inputs: PathInputs, level: int = Level) -> PathPlan:
    """The same for a body; the panel uses this, which the hosted site can
    answer by running the engine in the browser."""
    return leveled(path_plan(inputs), level)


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
