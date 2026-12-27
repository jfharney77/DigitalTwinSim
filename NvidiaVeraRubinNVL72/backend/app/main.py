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


# --- Spare trays in the NVLink domain (DCI-263) ------------------------------
# A separate route and model. app/spares.py is pure; the trace is not touched.
from fastapi import Query  # noqa: E402

from . import spares as _spares  # noqa: E402
from .models import SparesResponse  # noqa: E402


@app.get("/api/spares", response_model=SparesResponse)
def get_spares(
    level: int = Level,
    failPerDay: float | None = Query(None, gt=0, le=1.0),
    repairHours: float | None = Query(None, ge=0.1, le=2000.0),
    crews: int | None = Query(None, ge=1, le=18),
    checkpointMin: float | None = Query(None, gt=0, le=120.0),
    restartMin: float | None = Query(None, ge=0, le=600.0),
) -> SparesResponse:
    """A job on 18, 17, 16 or 15 of the rack's trays: the share of time it
    can run, its checkpoint waste and its goodput, for two failure rates,
    five repair times and one or two crews. Send any of the five inputs and
    ``custom`` carries the same table for them. Every rate is an estimate."""
    sent = (failPerDay, repairHours, crews, checkpointMin, restartMin)
    custom = None
    if any(v is not None for v in sent):
        base = _spares.SpareInputs()
        custom = _spares.SpareInputs(
            tray_fail_per_day=base.tray_fail_per_day if failPerDay is None else failPerDay,
            repair_hours=base.repair_hours if repairHours is None else repairHours,
            crews=base.crews if crews is None else crews,
            checkpoint_min=base.checkpoint_min if checkpointMin is None else checkpointMin,
            restart_min=base.restart_min if restartMin is None else restartMin,
        )
    return leveled(_spares.spares_response(custom), level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
