"""FastAPI app: serves the PowerEdge R770AP anatomy, memory trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import (
    ANATOMY,
    POPULATE_INTRO,
    POPULATE_INTRO_TITLE,
    ROOFLINE_ESTIMATE_NOTE,
    ROOFLINE_TEXT,
    ROOFLINE_TITLE,
)
from .catalog import CATALOG
from .engine import simulate
from .memory import ESTIMATE_VALUES, ESTIMATES, ETA, TRIAD_FLOP_PER_BYTE, rooflines, table
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    EstimateRow,
    PopulateResponse,
    Roofline,
    RoofLine,
    ServerAnatomy,
    TableRow,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R770AP",
    frontend_port=5299,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/memory", response_model=PopulateResponse)
def get_memory(level: int = Level) -> PopulateResponse:
    return leveled(
        PopulateResponse(
            trace=simulate(),
            viz=VIZ,
            table=[TableRow(**r._asdict()) for r in table()],
            estimates=_estimates(),
            intro_title=POPULATE_INTRO_TITLE,
            intro=POPULATE_INTRO,
            roofline=_roofline(),
        ),
        level,
    )


def _roofline() -> Roofline:
    return Roofline(
        title=ROOFLINE_TITLE,
        text=ROOFLINE_TEXT,
        estimate_note=ROOFLINE_ESTIMATE_NOTE,
        triad_flop_per_byte=round(TRIAD_FLOP_PER_BYTE, 4),
        eta=ETA,
        roofs=[RoofLine(**r._asdict()) for r in rooflines()],
    )


def _estimates() -> list[EstimateRow]:
    return [
        EstimateRow(name=name, value=ESTIMATE_VALUES[name], why=why)
        for name, why in ESTIMATES.items()
    ]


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
