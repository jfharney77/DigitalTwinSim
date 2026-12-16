"""FastAPI app: serves the XE9685L server anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import rack_arithmetic, simulate
from .feed import (
    FEED_INTRO,
    FEED_INTRO_TITLE,
    MODES,
    POWER_ON,
    SCENARIOS,
    feed_rack,
    simulate_feed_lost,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FeedResponse,
    PowerOnResponse,
    ScenarioInfo,
    ServerAnatomy,
    SweepResponse,
    UseCase,
)
from .sweep import sweep
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FEED_VIZ, VIZ

app = make_app(
    title="PowerEdge XE9685L Inside",
    frontend_port=5249,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse | FeedResponse)
def get_poweron(
    level: int = Level,
    scenario: str | None = Query(None, description="A scenario id from /api/scenarios"),
) -> PowerOnResponse | FeedResponse:
    """The power-on trace; without ``?scenario=`` it is exactly that."""
    if scenario in MODES:
        mode = MODES[scenario]
        return leveled(
            FeedResponse(
                trace=simulate_feed_lost(mode),
                viz=FEED_VIZ,
                rack=rack_arithmetic(simulate()[-1]),
                feed_rack=feed_rack(),
                scenario=scenario,
                mode=mode,
                intro_title=FEED_INTRO_TITLE,
                intro=FEED_INTRO,
            ),
            level,
        )
    if scenario not in (None, POWER_ON):
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    trace = simulate()
    return leveled(
        PowerOnResponse(
            trace=trace,
            viz=VIZ,
            rack=rack_arithmetic(trace[-1]),
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, the power-on first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/sweep", response_model=SweepResponse)
def get_sweep(level: int = Level) -> SweepResponse:
    """The liquid and air watts at every GPU load (``sweep.py``)."""
    return leveled(sweep(), level)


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
