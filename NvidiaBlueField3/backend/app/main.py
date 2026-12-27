"""FastAPI app: serves the BlueField-3 DPU map, the bare-metal tenant trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, TENANT_INTRO, TENANT_INTRO_TITLE
from .catalog import CATALOG
from .datapath import response as datapath_response
from .engine import DPU_ARM_CORES, HOST_CORES, mode_rows
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DataPathResponse,
    DpuAnatomy,
    Scenario,
    SlowPathResponse,
    TenantResponse,
    UseCase,
)
from .scenarios import HEALTHY, SCENARIOS, TRACES, mode_rows_for
from .slowpath import response as slowpath_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA BlueField-3 DPU Inside",
    frontend_port=5272,
)


@app.get("/api/anatomy", response_model=DpuAnatomy)
def get_anatomy(level: int = Level) -> DpuAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/tenant", response_model=TenantResponse)
def get_tenant(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
) -> TenantResponse:
    """The tenant trace. Without ``?scenario=`` this is the happy path,
    exactly as before; ``?scenario=left-in-dpu-mode`` is the failure trace."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        TenantResponse(
            trace=produce(),
            scenario=scenario,
            viz=VIZ,
            modes=mode_rows_for(scenario, mode_rows()),
            host_cores=HOST_CORES,
            dpu_arm_cores=DPU_ARM_CORES,
            intro_title=TENANT_INTRO_TITLE,
            intro=TENANT_INTRO,
        ),
        level,
    )


@app.get("/api/slowpath", response_model=SlowPathResponse)
def get_slowpath(level: int = Level) -> SlowPathResponse:
    """How long a connection must be for the free Arm cores to keep the link
    full: every slider position, computed by ``app/slowpath.py``."""
    return leveled(slowpath_response(), level)


@app.get("/api/datapath", response_model=DataPathResponse)
def get_datapath(level: int = Level) -> DataPathResponse:
    """What the card's pipeline is worth in host cores: the three data-path
    tasks priced as host software at every load, packet mix and assumed
    switching rate, computed by ``app/datapath.py``. A what-if beside the
    mode table; the trace does not read it."""
    return leveled(datapath_response(), level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the happy path first, the failure with its
    sources and its documented-versus-reading note."""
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
