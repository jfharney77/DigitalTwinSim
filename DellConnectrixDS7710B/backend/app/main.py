"""FastAPI app: serves the DS-7710B two-fabric map, the fabric trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FABRIC_INTRO, FABRIC_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    ScenarioInfo,
    ScenarioResponse,
    UseCase,
)
from .scenarios import INTROS, SCENARIOS, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Connectrix DS-7710B Two Fabrics",
    frontend_port=5303,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse | ScenarioResponse)
def get_fabric(
    level: int = Level, scenario: str | None = None,
) -> FabricResponse | ScenarioResponse:
    """The trace. ``?scenario=<id>`` plays a failure instead (ids from
    ``/api/scenarios``)."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        return leveled(
            ScenarioResponse(
                scenario=scenario,
                trace=simulate_scenario(scenario),
                viz=VIZ,
                arithmetic=ARITHMETIC,
                intro_title=title,
                intro=intro,
            ),
            level,
        )
    return leveled(
        FabricResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=ARITHMETIC,
            intro_title=FABRIC_INTRO_TITLE,
            intro=FABRIC_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """What can go wrong with a two-fabric build."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds."""
    return leveled(TOUR_RESPONSE, level)
