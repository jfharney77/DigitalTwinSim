"""FastAPI app: serves the MetadataIQ metadata-path map, the index trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INDEX_INTRO, INDEX_INTRO_TITLE
from .cadence import SCENARIO as CADENCE_SCENARIO
from .cadence import SCENARIO_ID as CADENCE_ID
from .cadence import plan as cadence_plan
from .cadence import simulate_bulk_acl
from .catalog import CATALOG
from .engine import LEDGER, QUESTION, SCHEDULE, simulate
from .indexhost import (
    DEFAULT_ID,
    SCENARIO_MODE,
    SCENARIOS,
    host_risk,
    simulate_index_lost,
)
from .leveling import leveled, leveled_all
from .models import (
    CadenceInputs,
    CadencePlan,
    CadenceResponse,
    CatalogCategory,
    IndexAnatomy,
    IndexResponse,
    RecoveryResponse,
    ScenarioInfo,
    SizingInputs,
    SizingPlan,
    UseCase,
)
from .sizing import (
    DEFAULT_BYTES_PER_DOCUMENT,
    DEFAULT_DOCUMENTS,
    DEFAULT_HEADROOM_PERCENT,
    DEFAULT_REPLICAS,
    DEFAULT_TARGET_SHARD_GB,
    plan,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerScale MetadataIQ",
    frontend_port=5257,
)


def index_response() -> IndexResponse:
    return IndexResponse(
        trace=simulate(),
        viz=VIZ,
        clusters=LEDGER,
        question=QUESTION,
        schedule=SCHEDULE,
        intro_title=INDEX_INTRO_TITLE,
        intro=INDEX_INTRO,
    )


@app.get("/api/anatomy", response_model=IndexAnatomy)
def get_anatomy(level: int = Level) -> IndexAnatomy:
    return leveled(ANATOMY, level)


def recovery_response(scenario: str) -> RecoveryResponse:
    """An index-lost trace (``app/indexhost.py``, DCI-245)."""
    return RecoveryResponse(
        trace=simulate_index_lost(SCENARIO_MODE[scenario]),
        clusters=LEDGER,
        question=QUESTION,
        schedule=SCHEDULE,
        intro_title=INDEX_INTRO_TITLE,
        intro=INDEX_INTRO,
        scenario=next(s for s in SCENARIOS if s.id == scenario),
        index_host=host_risk(),
    )


def cadence_response() -> CadenceResponse:
    """The bulk permission change (``app/cadence.py``, DCI-328)."""
    return CadenceResponse(
        trace=simulate_bulk_acl(),
        clusters=LEDGER,
        question=QUESTION,
        schedule=SCHEDULE,
        intro_title=INDEX_INTRO_TITLE,
        intro=INDEX_INTRO,
        scenario=CADENCE_SCENARIO,
        cadence=cadence_plan(),
    )


@app.get(
    "/api/index", response_model=IndexResponse | RecoveryResponse | CadenceResponse
)
def get_index(
    level: int = Level, scenario: str = DEFAULT_ID
) -> IndexResponse | RecoveryResponse | CadenceResponse:
    if scenario == DEFAULT_ID:
        return leveled(index_response(), level)
    if scenario in SCENARIO_MODE:
        return leveled(recovery_response(scenario), level)
    if scenario == CADENCE_ID:
        return leveled(cadence_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all([*SCENARIOS, CADENCE_SCENARIO], level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/sizing", response_model=SizingPlan)
def get_sizing(
    documents: int = Query(DEFAULT_DOCUMENTS, ge=1_000_000, le=100_000_000_000),
    bytes_per_document: int = Query(DEFAULT_BYTES_PER_DOCUMENT, ge=200, le=1_500),
    replicas: int = Query(DEFAULT_REPLICAS, ge=0, le=1),
    target_shard_gb: int = Query(DEFAULT_TARGET_SHARD_GB, ge=10, le=50),
    headroom_percent: int = Query(DEFAULT_HEADROOM_PERCENT, ge=0, le=90),
    level: int = Level,
) -> SizingPlan:
    """The index sizing planner (``app/sizing.py``). Estimates, not a Dell
    recommendation."""
    inputs = SizingInputs(
        documents=documents,
        bytes_per_document=bytes_per_document,
        replicas=replicas,
        target_shard_gb=target_shard_gb,
        headroom_percent=headroom_percent,
    )
    return leveled(plan(inputs), level)


# The same plan by body. The hosted site has no backend: a POST route is what
# makes the builder ship the engine to the browser, so any slider position
# can be answered there (docs/STATIC_HOSTING.md).
@app.post("/api/sizing", response_model=SizingPlan)
def post_sizing(inputs: SizingInputs, level: int = Level) -> SizingPlan:
    return leveled(plan(inputs), level)


@app.get("/api/cadence", response_model=CadencePlan)
def get_cadence(
    period: float = Query(30, ge=5, le=1_440),
    beta: float = Query(0.10, ge=0.01, le=0.60),
    w: float = Query(150, ge=1, le=2_000),
    level: int = Level,
) -> CadencePlan:
    """The export-cadence planner (``app/cadence.py``). Estimates."""
    return leveled(cadence_plan(CadenceInputs(period=period, beta=beta, w=w)), level)


# By body too, so the hosted site can answer any slider position in the
# browser (see the note on POST /api/sizing).
@app.post("/api/cadence", response_model=CadencePlan)
def post_cadence(inputs: CadenceInputs, level: int = Level) -> CadencePlan:
    return leveled(cadence_plan(inputs), level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)
