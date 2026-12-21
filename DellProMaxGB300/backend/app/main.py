"""FastAPI app: serves the Pro Max with GB300 anatomy, inference trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INFERENCE_INTRO, INFERENCE_INTRO_TITLE
from .catalog import CATALOG
from .circuits import circuits_response
from .engine import simulate
from .leveling import leveled, leveled_all
from .load import load_response
from .models import (
    CatalogCategory,
    CircuitResponse,
    DeskAnatomy,
    InferenceResponse,
    LoadResponse,
    PlacementResponse,
    UseCase,
)
from .placement import placement_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Max with GB300 Inside",
    frontend_port=5222,
)


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level) -> DeskAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/inference", response_model=InferenceResponse)
def get_inference(level: int = Level) -> InferenceResponse:
    return leveled(
        InferenceResponse(
            viz=VIZ, trace=simulate(),
            intro_title=INFERENCE_INTRO_TITLE,
            intro=INFERENCE_INTRO,
        ),
        level,
    )


@app.get("/api/placement", response_model=PlacementResponse)
def get_placement(level: int = Level) -> PlacementResponse:
    """Fill the HBM by bytes read per token (DCI-154): the long-context
    placements beside the trace. Opt-in; ``/api/inference`` is unchanged."""
    return leveled(placement_response(), level)


@app.get("/api/circuits", response_model=CircuitResponse)
def get_circuits(level: int = Level) -> CircuitResponse:
    """The supply's output against what a wall circuit carries (TI-013)."""
    return leveled(circuits_response(simulate()), level)


@app.get("/api/load", response_model=LoadResponse)
def get_load(level: int = Level) -> LoadResponse:
    """Where the map stage's 240 s comes from (DCI-279): every loader on
    every drive layout. Opt-in; ``/api/inference`` is unchanged."""
    return leveled(load_response(simulate()), level)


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
