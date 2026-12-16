"""FastAPI app: serves the S5212F-ON tray map, the pair trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PAIR_INTRO, PAIR_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    BURST_MS,
    arithmetic,
    buffer_response,
    DEFAULT_VLT_LINK_PORTS,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    BufferResponse,
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerSwitch S5212F-ON VLT Pair",
    frontend_port=5302,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pair", response_model=FabricResponse)
def get_pair(
    level: int = Level,
    link_ports: int = Query(DEFAULT_VLT_LINK_PORTS, ge=1, le=2),
) -> FabricResponse:
    """The trace. ``link_ports`` is the pair-link width per switch (1 or 2
    QSFP28 ports), a design choice the twin exposes; 1 is the default."""
    return leveled(
        FabricResponse(
            trace=simulate(link_ports),
            viz=VIZ,
            arithmetic=arithmetic(link_ports),
            intro_title=PAIR_INTRO_TITLE,
            intro=PAIR_INTRO,
        ),
        level,
    )


@app.get("/api/buffer", response_model=BufferResponse)
def get_buffer(
    level: int = Level,
    burst_ms: float = Query(BURST_MS, ge=0, le=1000),
) -> BufferResponse:
    """One burst of ``burst_ms`` into one port of one switch, for every mix
    of senders the switch has ports for."""
    return leveled(buffer_response(burst_ms), level)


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
