"""FastAPI app: serves the BlueField-3 DPU map, the bare-metal tenant trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, TENANT_INTRO, TENANT_INTRO_TITLE
from .catalog import CATALOG
from .engine import DPU_ARM_CORES, HOST_CORES, mode_rows, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DpuAnatomy, TenantResponse, UseCase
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
def get_tenant(level: int = Level) -> TenantResponse:
    return leveled(
        TenantResponse(
            trace=simulate(),
            viz=VIZ,
            modes=mode_rows(),
            host_cores=HOST_CORES,
            dpu_arm_cores=DPU_ARM_CORES,
            intro_title=TENANT_INTRO_TITLE,
            intro=TENANT_INTRO,
        ),
        level,
    )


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
