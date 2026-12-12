"""FastAPI app: serves the M9825 rack anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .margins import NOTES, limit_rows, shelf_loss_rows, socket_sweep
from .models import (
    CatalogCategory,
    MarginRequest,
    MarginResponse,
    MarginsPage,
    PowerOnResponse,
    RackAnatomy,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge M9825 Inside",
    frontend_port=5228,
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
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


@app.get("/api/margins", response_model=MarginsPage)
def get_margins(level: int = Level) -> MarginsPage:
    """Every limit at the twin's own settings, the socket sweep and the shelf
    loss rows (``margins.py``)."""
    return leveled(
        MarginsPage(
            current=limit_rows(),
            socket_sweep=socket_sweep(),
            shelf_loss=shelf_loss_rows(),
            notes=NOTES,
        ),
        level,
    )


@app.post("/api/margins", response_model=MarginResponse)
def post_margins(request: MarginRequest) -> MarginResponse:
    """The same rows at the reader's slider settings. Numbers only."""
    return limit_rows(request.socket_watts, request.flow_lpm, request.shelves_on)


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
