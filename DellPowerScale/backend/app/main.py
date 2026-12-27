"""FastAPI app: serves the PowerScale cluster map, namespace trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    NamespaceResponse,
    ProtectionQuery,
    ProtectionResponse,
    UseCase,
)
from .protection import explore
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerScale Inside",
    frontend_port=5196,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/namespace", response_model=NamespaceResponse)
def get_namespace(level: int = Level) -> NamespaceResponse:
    return leveled(NamespaceResponse(viz=VIZ, trace=simulate()), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)


# The protection explorer (DCI-008). GET answers the default pool (the
# trace's final state) and carries it as ``scenario``, so the static build
# prebakes it; POST prices any pool, and on the hosted site runs this same
# pure module under Pyodide.
@app.get("/api/protection", response_model=ProtectionResponse)
def get_protection(level: int = Level) -> ProtectionResponse:
    return leveled(explore(ProtectionQuery()), level)


@app.post("/api/protection", response_model=ProtectionResponse)
def post_protection(query: ProtectionQuery, level: int = Level) -> ProtectionResponse:
    return leveled(explore(query), level)
