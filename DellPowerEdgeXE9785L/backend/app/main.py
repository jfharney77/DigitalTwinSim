"""FastAPI app: serves the XE9785L node anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .alltoall import ALLTOALL
from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import AllToAllResponse, CatalogCategory, PowerOnResponse, NodeAnatomy, UseCase
from .patterns import PATTERNS, SWITCHED_GBPS, TENANT_ASSUMPTION, TENANT_SPLITS
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerEdge XE9785L Inside",
    frontend_port=5223,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level) -> PowerOnResponse:
    return leveled(
        PowerOnResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
            patterns=PATTERNS,
            tenant_splits=TENANT_SPLITS,
            tenant_assumption=TENANT_ASSUMPTION,
            switched_gbps=SWITCHED_GBPS,
        ),
        level,
    )


@app.get("/api/alltoall", response_model=AllToAllResponse)
def get_alltoall(level: int = Level) -> AllToAllResponse:
    """Mixture-of-experts traffic on the mesh: every pattern and skew at once."""
    return leveled(ALLTOALL, level)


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
