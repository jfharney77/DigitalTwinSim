"""FastAPI app: serves the H710 and A310 cluster map, the file trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import CONSTANTS, POLICY, ceiling_sweep, pools, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ClusterAnatomy, NamespaceResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerScale H710 and A310",
    frontend_port=5296,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/namespace", response_model=NamespaceResponse)
def get_namespace(level: int = Level) -> NamespaceResponse:
    return leveled(
        NamespaceResponse(
            viz=VIZ,
            trace=simulate(),
            pools=pools(),
            policy=POLICY,
            constants=list(CONSTANTS.values()),
            ceiling_sweep=ceiling_sweep(),
        ),
        level,
    )


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
