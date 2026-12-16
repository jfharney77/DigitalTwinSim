"""FastAPI app: serves the XE9680 server anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .collective import compare
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (AllReduceResponse, CatalogCategory, PowerOnResponse, PsuResponse,
                     ServerAnatomy, UseCase)
from .psu import psu_table
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XE9680 Inside",
    frontend_port=5201,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level) -> PowerOnResponse:
    return leveled(
        PowerOnResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
        ),
        level,
    )


@app.get("/api/psu", response_model=PsuResponse)
def get_psu(level: int = Level) -> PsuResponse:
    """The supplies against the draw (TI-122). The trace is untouched."""
    return leveled(psu_table(), level)


@app.get("/api/allreduce", response_model=AllReduceResponse)
def get_allreduce(
    bytes: int = Query(1_000_000_000, ge=1_000_000, le=100_000_000_000),
    servers: int = Query(16, ge=1, le=128),
    nicsPerServer: int = Query(8, ge=1, le=8),
    board: Literal["h100", "h200", "b200"] = "h100",
    stepLatencyUs: float = Query(0, ge=0, le=1000),
) -> AllReduceResponse:
    """What an all-reduce costs inside the chassis and across it (DCI-230).
    Numbers only; the power-on trace is untouched."""
    if board not in ("h100", "h200", "b200"):
        raise HTTPException(status_code=422, detail="unknown board")
    return AllReduceResponse.model_validate(
        compare(bytes, servers, nicsPerServer, board, stepLatencyUs))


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
