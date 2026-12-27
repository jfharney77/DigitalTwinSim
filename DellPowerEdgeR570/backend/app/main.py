"""FastAPI app: serves the R570 server anatomy, packing trace, scenarios,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PACK_INTRO, PACK_INTRO_TITLE
from .bounds import BOUND_ROWS, D_BOUND_NOTE
from .catalog import CATALOG
from .engine import D_LOSS_NOTE, comparison, losses, outcome, simulate
from .leveling import leveled, leveled_all
from .models import (
    BoundsResponse,
    CatalogCategory,
    NodeAnatomy,
    PackResponse,
    ScenarioInfo,
    UseCase,
)
from .presets import DEFAULT_SCENARIO_ID, SCENARIO_INFOS, SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R570",
    frontend_port=5292,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pack", response_model=PackResponse)
def get_pack(level: int = Level, scenario: str = DEFAULT_SCENARIO_ID) -> PackResponse:
    """The packing trace. With no ``scenario`` this is the default: the
    memory-heavy fleet on the 144-core E-core processor with one 800 W
    supply. ``?scenario=<id>`` plays any id ``/api/scenarios`` lists."""
    chosen = SCENARIOS.get(scenario)
    if chosen is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    trace = simulate(chosen)
    return leveled(
        PackResponse(
            trace=trace,
            viz=viz_for(chosen),
            intro_title=PACK_INTRO_TITLE,
            intro=PACK_INTRO,
            scenario=chosen,
            outcome=outcome(chosen, trace),
            comparison=comparison(chosen),
            losses=losses(chosen),
            loss_note=D_LOSS_NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """Every trace this twin can play: a fleet, a processor, a power
    arrangement, and whether a spare is kept."""
    return leveled_all(SCENARIO_INFOS, level)


@app.get("/api/bounds", response_model=BoundsResponse)
def get_bounds(level: int = Level) -> BoundsResponse:
    """A lower bound on the server count of every scenario, and how far
    first fit sits above it (``app/bounds.py``). One answer for all of them,
    keyed by scenario id; it takes no ``scenario`` so that it is one snapshot
    per reading level, not one per scenario."""
    return leveled(BoundsResponse(rows=BOUND_ROWS, note=D_BOUND_NOTE), level)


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
