"""FastAPI app: serves the Pro Max Tower T2 anatomy, power-budget trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse
from twinkit.turbo import TurboResponse

from .anatomy import ANATOMY, BUDGET_INTRO, BUDGET_INTRO_TITLE
from .catalog import CATALOG
from .energy import DEFAULT_CPU, DEFAULT_GPU, energy_response
from .engine import efficiency_curve, fit_matrix, simulate
from .leveling import leveled, leveled_all
from .models import (
    BudgetResponse,
    CatalogCategory,
    EnergyResponse,
    Scenario,
    SpikesResponse,
    T1Response,
    TowerAnatomy,
    UseCase,
)
from .spikes import SPIKES_RESPONSE
from .surge import FITTED, SCENARIO_IDS, SCENARIOS, SURGE, simulate_surge
from .t1 import t1_response
from .tour import TOUR_RESPONSE
from .turbo import turbo_response
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro Max Tower T2 Inside",
    frontend_port=5234,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/budget", response_model=BudgetResponse)
def get_budget(
    level: int = Level,
    scenario: str = Query(FITTED, description="A scenario id from /api/scenarios"),
) -> BudgetResponse:
    """The fitted build's trace, or ``?scenario=surge`` (DCI-273): the same
    trace with a 20 ms card surge added. The default answer is unchanged."""
    if scenario not in SCENARIO_IDS:
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(
        BudgetResponse(
            trace=simulate_surge() if scenario == SURGE else simulate(),
            viz=VIZ,
            matrix=fit_matrix(),
            efficiency_curve=efficiency_curve(),
            intro_title=BUDGET_INTRO_TITLE,
            intro=BUDGET_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the fitted build's first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/t1", response_model=T1Response)
def get_t1(level: int = Level, enforce: bool = False) -> T1Response:
    """The Pro Precision 7 T1's supply ledger (DCI-297). ``enforce=true`` is
    the opt-in that holds the turbo to what the supply leaves (this twin's
    rule). Additive: nothing else in this twin uses it."""
    return leveled(t1_response(enforce), level)


@app.get("/api/energy", response_model=EnergyResponse)
def get_energy(
    cpu: Literal["ultra5-245", "ultra9-285", "ultra9-285k"] = DEFAULT_CPU,
    gpu: Literal[
        "rtx-a1000", "rtx-pro-2000", "rtx-pro-4000",
        "rtx-pro-4500", "rtx-pro-5000", "rtx-pro-6000",
    ] = DEFAULT_GPU,
    idle_hours: float = Query(6, ge=0, le=24, alias="idleHours"),
    load_hours: float = Query(2, ge=0, le=24, alias="loadHours"),
    days: int = Query(250, ge=0, le=366),
    level: int = Level,
) -> EnergyResponse:
    """What spare supply headroom costs (TI-017). Additive; the trace does not
    use it."""
    if idle_hours + load_hours > 24:
        raise HTTPException(status_code=422, detail="idle and load hours add to more than 24")
    return leveled(energy_response(cpu, gpu, idle_hours, load_hours, days), level)


@app.get("/api/turbo", response_model=TurboResponse)
def get_turbo(mode: Literal["fixed", "budget"] = "fixed", level: int = Level) -> TurboResponse:
    """The processor's first two minutes (DCI-173). Additive: ``fixed`` is the
    flat 250 W the power trace uses."""
    return leveled(turbo_response(mode), level)


@app.get("/api/spikes", response_model=SpikesResponse)
def get_spikes(level: int = Level) -> SpikesResponse:
    """How high and how long a card may spike before a modelled over-power
    protection trips (DCI-273). Additive: the power trace does not use it."""
    return leveled(SPIKES_RESPONSE, level)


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
