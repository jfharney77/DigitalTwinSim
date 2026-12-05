"""FastAPI app: serves the Dynamo-Triton request-path map, the dynamic
batching trace, catalog, use cases, and narrated tour. All content is static
data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BATCH_INTRO, BATCH_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CONFIG_TEXT,
    SETTINGS,
    batch_records,
    comparison,
    dynamic_run,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    BatchResponse,
    CatalogCategory,
    OverflowResponse,
    PipelineAnatomy,
    ScenarioInfo,
    UseCase,
)
from .overflow import (
    CONFIG_TEXT as OVERFLOW_CONFIG_TEXT,
    DEFAULT,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    SETTINGS as OVERFLOW_SETTINGS,
    dynamic_run as overflow_run,
    simulate_overflow,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import OVERFLOW_VIZ, VIZ

app = make_app(
    title="NVIDIA Dynamo-Triton",
    frontend_port=5284,
)


def batch_response() -> BatchResponse:
    return BatchResponse(
        trace=simulate(),
        viz=VIZ,
        settings=SETTINGS,
        batches=batch_records(dynamic_run()),
        comparison=comparison(),
        config_text=CONFIG_TEXT,
        intro_title=BATCH_INTRO_TITLE,
        intro=BATCH_INTRO,
    )


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


def overflow_response() -> OverflowResponse:
    return OverflowResponse(
        scenario=SCENARIO,
        trace=simulate_overflow(),
        viz=OVERFLOW_VIZ,
        settings=OVERFLOW_SETTINGS,
        batches=batch_records(overflow_run()),
        comparison=[],
        config_text=OVERFLOW_CONFIG_TEXT,
        intro_title=BATCH_INTRO_TITLE,
        intro=BATCH_INTRO,
    )


@app.get("/api/batch", response_model=BatchResponse | OverflowResponse)
def get_batch(
    level: int = Level, scenario: str = DEFAULT.id
) -> BatchResponse | OverflowResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=queue-overflows`` serves the failure trace."""
    if scenario == DEFAULT.id:
        return leveled(batch_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(overflow_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
    return leveled_all(SCENARIOS, level)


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


# The other configuration's map, for the side-by-side view
# (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)
