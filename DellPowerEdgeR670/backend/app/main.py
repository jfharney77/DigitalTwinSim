"""FastAPI app: serves the PowerEdge R670 anatomy, lane-budget trace,
order check, catalog, use cases and narrated tour. Static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LANE_INTRO, LANE_INTRO_TITLE
from .catalog import CATALOG
from .engine import PLACEMENTS, RISERS, order, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, LaneResponse, LaneState, ServerAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R670",
    frontend_port=5304,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/lanes", response_model=LaneResponse)
def get_lanes(level: int = Level) -> LaneResponse:
    return leveled(
        LaneResponse(trace=simulate(), viz=VIZ, intro_title=LANE_INTRO_TITLE, intro=LANE_INTRO),
        level,
    )


@app.get("/api/order", response_model=LaneState)
def get_order(
    front: int = Query(20, ge=0, le=20),
    rear: int = Query(2, ge=0, le=2),
    riser: str = "rc5",
    sockets: int = Query(2, ge=1, le=2),
    nics: int = Query(1, ge=0, le=2),
    placement: str = "striped",
) -> LaneState:
    """Any order's lane map and remote-read flow, on the same model."""
    if riser not in RISERS:
        raise HTTPException(status_code=404, detail=f"unknown riser {riser!r}")
    if placement not in PLACEMENTS:
        raise HTTPException(status_code=404, detail=f"unknown placement {placement!r}")
    try:
        return order(front, rear, riser, sockets, nics, placement)  # type: ignore[arg-type]
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
