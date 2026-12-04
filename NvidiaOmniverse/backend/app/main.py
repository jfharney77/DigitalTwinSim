"""FastAPI app: serves the Omniverse / OpenUSD composition map, the compose
trace, catalog, and use cases. All content is static data + a pure engine — no state.

Every endpoint takes an optional ``level`` (1–5) that selects the reading
register of the prose: 1 opens up the jargon for a newcomer, 5 leaves it in
for a specialist. The default, 3, is the register the twin was written in,
so an unadorned request behaves exactly as it always did. Resolution
happens here rather than in the engine or the data modules, which keeps the
engine pure and the wire format unchanged — see ``leveling.py``.
"""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, StageAnatomy, ComposeResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Omniverse Inside",
    frontend_port=5286,
    version="0.1.0",
)


@app.get("/api/anatomy", response_model=StageAnatomy)
def get_anatomy(level: int = Level) -> StageAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/compose", response_model=ComposeResponse)
def get_compose(level: int = Level) -> ComposeResponse:
    return leveled(ComposeResponse(trace=simulate(), viz=VIZ), level)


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
    the clock and drives the compose trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)
