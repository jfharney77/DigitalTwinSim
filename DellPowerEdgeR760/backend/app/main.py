"""FastAPI app: serves the R760 chassis anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import COLD_BOOT, INTRO, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChassisAnatomy,
    PowerOnResponse,
    RebootComparison,
    ScenarioInfo,
    UseCase,
)
from .reboots import SCENARIO_IDS, SCENARIOS, comparison
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R760 Inside",
    frontend_port=5174,
)

# Ask the twin a question (future_enhancements/31): off unless
# ANTHROPIC_API_KEY is set. The engine is untouched; twinkit.ask does the work.
mount_ask(
    app,
    twin="DellPowerEdgeR760",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level, scenario: str = COLD_BOOT) -> PowerOnResponse:
    """The trace. With no ``scenario`` (or ``cold-boot``) this is the power-on
    from AC exactly as before; the other ids are the restart paths, whose
    ``intro`` is the scenario's own summary and basis."""
    if scenario == COLD_BOOT:
        return leveled(PowerOnResponse(viz=VIZ, intro=INTRO, trace=simulate()), level)
    if scenario not in SCENARIO_IDS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    info = leveled(SCENARIOS[SCENARIO_IDS.index(scenario)], level)
    return leveled(
        PowerOnResponse(viz=VIZ, intro=info.summary, trace=simulate(scenario)), level
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/reboots", response_model=RebootComparison)
def get_reboots(level: int = Level) -> RebootComparison:
    """The cold boot and both restarts, stage by stage, for the comparison bars."""
    return leveled(comparison(), level)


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
