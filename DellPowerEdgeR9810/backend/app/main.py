"""FastAPI app: serves the R9810 server anatomy, placement trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PLACEMENT_INTRO, PLACEMENT_INTRO_TITLE
from .bandwidth import bandwidth_response
from .catalog import CATALOG
from .engine import simulate, snc, yardstick_response
from .leveling import leveled, leveled_all
from .models import (
    BandwidthResponse,
    CatalogCategory,
    NodeAnatomy,
    PlacementResponse,
    SncResponse,
    UseCase,
    YardstickResponse,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R9810 Inside",
    frontend_port=5248,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/placement", response_model=PlacementResponse)
def get_placement(level: int = Level) -> PlacementResponse:
    return leveled(
        PlacementResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=PLACEMENT_INTRO_TITLE,
            intro=PLACEMENT_INTRO,
        ),
        level,
    )


@app.get("/api/snc", response_model=SncResponse)
def get_snc(level: int = Level) -> SncResponse:
    """Sub-NUMA clustering (DCI-219): the same trace with the socket split
    into 1, 2 or 4 memory domains, and the latency at every slider position."""
    return leveled(snc(), level)


@app.get("/api/yardstick", response_model=YardstickResponse)
def get_yardstick(level: int = Level) -> YardstickResponse:
    """What the one-socket zero is worth (TI-115): the two-socket cross share
    against how much data is shared and how many threads have moved."""
    return leveled(yardstick_response(), level)


@app.get("/api/bandwidth", response_model=BandwidthResponse)
def get_bandwidth(level: int = Level) -> BandwidthResponse:
    """Memory bandwidth per core and loaded latency (DCI-385): the trace's
    workload against this machine's bus and the R770's. Estimates labelled."""
    return leveled(bandwidth_response(), level)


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
