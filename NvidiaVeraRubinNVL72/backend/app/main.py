"""FastAPI app: serves the Vera Rubin NVL72 compute-tray anatomy, the
assembly-and-service trace, catalog, use cases, and narrated tour. All
content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, ASSEMBLE_INTRO, ASSEMBLE_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import (
    AssembleResponse,
    CatalogCategory,
    MidplaneFaultResponse,
    ScenarioInfo,
    SeatCheckResponse,
    TrayAnatomy,
    UseCase,
)
from .scenarios import (
    DEFAULT_ID,
    MIDPLANE_ID,
    MIDPLANE_SCENARIO,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    comparison,
    comparison_note,
    simulate_midplane_fault,
    simulate_module_not_seated,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .wear import wear_budget

app = make_app(
    title="NVIDIA Vera Rubin NVL72 Compute Tray Inside",
    frontend_port=5277,
)


@app.get("/api/anatomy", response_model=TrayAnatomy)
def get_anatomy(level: int = Level) -> TrayAnatomy:
    return leveled(ANATOMY, level)


@app.get(
    "/api/assemble",
    response_model=AssembleResponse | SeatCheckResponse | MidplaneFaultResponse,
)
def get_assemble(
    level: int = Level, scenario: str = DEFAULT_ID
) -> AssembleResponse | SeatCheckResponse | MidplaneFaultResponse:
    """The trace. With no ``scenario`` (or ``assemble``) this is the
    assembly and service exactly as before; ``?scenario=module-not-seated``
    serves the failure trace, whose states carry the check's findings, and
    ``?scenario=midplane-fault`` the assembly swap with its comparison."""
    if scenario == DEFAULT_ID:
        return leveled(
            AssembleResponse(
                trace=simulate(),
                viz=VIZ,
                arithmetic=arithmetic(),
                intro_title=ASSEMBLE_INTRO_TITLE,
                intro=ASSEMBLE_INTRO,
                wear=wear_budget(),
            ),
            level,
        )
    if scenario == SCENARIO_ID:
        return leveled(
            SeatCheckResponse(
                scenario=SCENARIO,
                trace=simulate_module_not_seated(),
                viz=VIZ,
                arithmetic=arithmetic(),
                intro_title=ASSEMBLE_INTRO_TITLE,
                intro=ASSEMBLE_INTRO,
            ),
            level,
        )
    if scenario == MIDPLANE_ID:
        return leveled(
            MidplaneFaultResponse(
                scenario=MIDPLANE_SCENARIO,
                trace=simulate_midplane_fault(),
                viz=VIZ,
                arithmetic=arithmetic(),
                intro_title=ASSEMBLE_INTRO_TITLE,
                intro=ASSEMBLE_INTRO,
                comparison=comparison(),
                comparison_note=comparison_note(),
            ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the assembly and its two failures."""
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
