"""FastAPI app: serves the R760xa anatomy, trace, thermal limits, catalog,
use cases and narrated tour. All content is static data plus pure functions."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import anatomy_for
from .builds import BUILDS, DEFAULT_BUILD, Build
from .catalog import CATALOG
from .engine import response, simulate
from .exchange import DEFAULT_GB, exchange
from .leveling import leveled, leveled_all
from .limits import ALTITUDES_M, CPU_TDPS_W, DIMMS, limits
from .models import (
    BuildInfo,
    CatalogCategory,
    ChassisAnatomy,
    ExchangeResponse,
    LimitsResponse,
    PowerOnResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R760xa Inside",
    frontend_port=5313,
)

# Ask the twin a question (future_enhancements/31): off unless
# ANTHROPIC_API_KEY is set. The engine is untouched; twinkit.ask does the work.
mount_ask(
    app,
    twin="DellPowerEdgeR760xa",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(anatomy_for(), level),
        "catalog": leveled_all(CATALOG, level),
    },
)


def _build(build_id: str) -> Build:
    if build_id not in BUILDS:
        raise HTTPException(status_code=404, detail=f"unknown build {build_id!r}")
    return BUILDS[build_id]


BuildId = Query(DEFAULT_BUILD)


@app.get("/api/builds", response_model=list[BuildInfo])
def get_builds() -> list[BuildInfo]:
    return [response(build_id).build for build_id in BUILDS]


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level, build: str = BuildId) -> ChassisAnatomy:
    return leveled(anatomy_for(_build(build).id), level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level, build: str = BuildId) -> PowerOnResponse:
    out = response(_build(build).id)
    out.viz = VIZ
    return leveled(out, level)


@app.get("/api/exchange", response_model=ExchangeResponse)
def get_exchange(
    level: int = Level,
    build: str = BuildId,
    gb: float = Query(DEFAULT_GB, gt=0, le=1000),
) -> ExchangeResponse:
    """One gradient exchange of ``gb`` per card, timed at the link ceilings."""
    return leveled(exchange(_build(build).id, gb), level)


@app.get("/api/limits", response_model=LimitsResponse)
def get_limits(
    altitudeM: int = Query(0),
    cpuTdpW: int = Query(225),
    dimm: str = Query("std"),
) -> LimitsResponse:
    if altitudeM not in ALTITUDES_M or cpuTdpW not in CPU_TDPS_W or dimm not in DIMMS:
        raise HTTPException(
            status_code=422,
            detail=f"altitudeM is one of {ALTITUDES_M}, cpuTdpW of {CPU_TDPS_W}, dimm of {DIMMS}",
        )
    return limits(altitudeM, cpuTdpW, dimm)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour. Pure data built once at import (``app/tour.py``)."""
    return leveled(TOUR_RESPONSE, level)
