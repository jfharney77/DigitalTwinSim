"""FastAPI app: serves the Pro Precision 5 anatomy, memory-upgrade trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, MODULE_SIZES_GB, UPGRADE_INTRO, UPGRADE_INTRO_TITLE
from .catalog import CATALOG
from .engine import LEDGER, SOLDERED_LEDGER, simulate
from .fit import CARD_SIZES_GB, DEFAULT_CARD_GB, fit_table
from .leveling import leveled, leveled_all
from .memspeed import SSD_FAULT_GB_S, memspeed
from .models import (
    CatalogCategory,
    FitResponse,
    LaptopAnatomy,
    MemSpeedResponse,
    UpgradeResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Precision 5 Inside",
    frontend_port=5266,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/upgrade", response_model=UpgradeResponse)
def get_upgrade(level: int = Level) -> UpgradeResponse:
    return leveled(
        UpgradeResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=UPGRADE_INTRO_TITLE,
            intro=UPGRADE_INTRO,
            ledger=LEDGER,
            soldered_ledger=SOLDERED_LEDGER,
        ),
        level,
    )


@app.get("/api/fit", response_model=FitResponse)
def get_fit(
    # Optional[...], not "int | None": the static-hosting dispatcher only
    # unwraps the former.
    memory_gb: Optional[int] = Query(None, description="Module size: 16, 32 or 64."),
    model_gb: Optional[float] = Query(None, gt=0, le=1000, description="Weight size in GB."),
    gpu_gb: int = Query(DEFAULT_CARD_GB, description="Card memory: 0, 6 or 8."),
    level: int = Level,
) -> FitResponse:
    """Where a model of a given size runs, and its token ceiling. With no
    size given, the whole table."""
    if memory_gb is not None and memory_gb not in MODULE_SIZES_GB:
        raise HTTPException(422, f"memory_gb must be one of {list(MODULE_SIZES_GB)}")
    if gpu_gb not in CARD_SIZES_GB:
        raise HTTPException(422, f"gpu_gb must be one of {list(CARD_SIZES_GB)}")
    return leveled(fit_table(memory_gb, model_gb, gpu_gb), level)


@app.get("/api/memspeed", response_model=MemSpeedResponse)
def get_memspeed(
    ssd_gb_s: float = Query(
        SSD_FAULT_GB_S, gt=0, le=20, description="Page-fault read rate, GB/s (an estimate)."
    ),
    level: int = Level,
) -> MemSpeedResponse:
    """What 8533 MT/s costs against soldered memory, and what paging costs
    (DCI-330). The upgrade trace is unchanged."""
    return leveled(memspeed(ssd_gb_s), level)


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
