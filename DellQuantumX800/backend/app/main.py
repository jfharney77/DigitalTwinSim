"""FastAPI app: serves the Quantum-X800 fabric anatomy, fabric trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .collective import collective
from .creditloop import credit_loop
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    CollectiveResponse,
    CreditLoopResponse,
    FabricAnatomy,
    FabricResponse,
    ScenarioInfo,
    ScenarioResponse,
    UseCase,
)
from .scenarios import SCENARIOS, SCENARIO_VIZ, scenario_infos, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Quantum-X800 InfiniBand Inside",
    frontend_port=5202,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse | ScenarioResponse)
def get_fabric(
    level: int = Level, scenario: str | None = None
) -> FabricResponse | ScenarioResponse:
    """The fabric trace. ``?scenario=<id>`` plays a failure instead (ids from
    ``/api/scenarios``)."""
    if scenario is None:
        return leveled(FabricResponse(viz=VIZ, trace=simulate()), level)
    if scenario not in SCENARIOS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        ScenarioResponse(viz=SCENARIO_VIZ, trace=simulate_scenario(scenario)), level
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """What happens when the subnet manager dies, with and without a standby."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/creditloop", response_model=CreditLoopResponse)
def get_credit_loop(level: int = Level) -> CreditLoopResponse:
    """Credits in flight and the throughput ceiling by cable length (DCI-250)."""
    return leveled(credit_loop(), level)


@app.get("/api/collective", response_model=CollectiveResponse)
def get_collective(level: int = Level) -> CollectiveResponse:
    """Ring, halving-doubling and SHARP costed by job and message size, and
    which jobs get the switches' aggregation trees (DCI-358). Estimates."""
    return leveled(collective(), level)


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
