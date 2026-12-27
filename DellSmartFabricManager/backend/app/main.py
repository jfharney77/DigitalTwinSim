"""FastAPI app: serves the SmartFabric Manager map, intent trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTENT_INTRO, INTENT_INTRO_TITLE
from .catalog import CATALOG
from .drift import HAND_FIX, HEALTHY, POLICIES, SCENARIOS, drift_response
from .engine import INTENT_INFO, simulate
from .leveling import leveled, leveled_all
from .mapnotes import MAP_NOTES
from .models import (
    CatalogCategory,
    DriftResponse,
    FabricAnatomy,
    IntentResponse,
    MapNotes,
    ScenarioInfo,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="SmartFabric Manager Intent",
    frontend_port=5256,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/intent", response_model=IntentResponse | DriftResponse)
def get_intent(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    policy: str = Query("", description="overwrite, adopt or flag (hand-fix only)"),
) -> IntentResponse | DriftResponse:
    """The trace. Without ``?scenario=`` this is the first build, exactly as
    before; ``hand-fix-at-night`` plays the line typed by hand under one
    policy (``overwrite`` if none is named)."""
    if scenario == HAND_FIX:
        chosen = policy or POLICIES[0]
        if chosen not in POLICIES:
            raise HTTPException(404, f"unknown policy {chosen!r}")
        return leveled(drift_response(chosen), level)
    if scenario != HEALTHY:
        raise HTTPException(404, f"unknown scenario {scenario!r}")
    if policy:
        raise HTTPException(422, "policy applies to scenario=hand-fix-at-night only")
    return leveled(
        IntentResponse(
            viz=VIZ, trace=simulate(),
            intent=INTENT_INFO,
            intro_title=INTENT_INTRO_TITLE,
            intro=INTENT_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, and the policies the hand-fix one offers."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/mapnotes", response_model=MapNotes)
def get_mapnotes(level: int = Level) -> MapNotes:
    """What the map's reading marks say (DCI-351): the stale tag, the ghost of
    a stale reading, the unverified cable, the blueprint ticks and the
    isolation ring. Words only; the map places the marks from the trace."""
    return leveled(MAP_NOTES, level)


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
