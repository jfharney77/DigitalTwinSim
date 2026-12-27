"""FastAPI app: serves the PowerScale cluster map, namespace trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    DurabilityQuery,
    DurabilityResponse,
    NamespaceResponse,
    OverheadResponse,
    ProtectionQuery,
    ProtectionResponse,
    Scenario,
    UseCase,
)
from .durability_views import durability
from .protection import explore
from .scenarios import HAPPY, SCENARIOS, overhead_response, trace_for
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


# ``expand`` is the default: it answers exactly what /api/namespace answered
# before scenarios existed. (The decorator stays on one line:
# scripts/gen_components.py finds the trace route by scanning for it.)
@app.get("/api/namespace", response_model=NamespaceResponse)
def get_namespace(
    level: int = Level,
    scenario: str = Query(HAPPY, description="expand (default) or reprotect"),
) -> NamespaceResponse:
    if scenario not in {s.id for s in SCENARIOS}:
        raise HTTPException(
            status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(NamespaceResponse(viz=VIZ, trace=trace_for(scenario)), level)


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
def get_protection(
    level: int = Level,
    # Optional[int], not int | None: twinkit.static_dispatch only coerces the
    # former, and the static build snapshots a value (frontend/static.json).
    file_kib: Optional[int] = Query(None, ge=1, le=1_048_576),  # noqa: UP045
) -> ProtectionResponse:
    return leveled(explore(ProtectionQuery(file_kib=file_kib)), level)


@app.post("/api/protection", response_model=ProtectionResponse)
def post_protection(query: ProtectionQuery, level: int = Level) -> ProtectionResponse:
    return leveled(explore(query), level)


# Mirroring, neighborhoods and node outages that end (DCI-008, 2026-12-26):
# a route of its own, so /api/protection answers exactly as before. GET is
# the default pool (prebaked on the hosted site); POST prices any pool.
@app.get("/api/durability", response_model=DurabilityResponse)
def get_durability(level: int = Level) -> DurabilityResponse:
    return leveled(durability(DurabilityQuery()), level)


@app.post("/api/durability", response_model=DurabilityResponse)
def post_durability(query: DurabilityQuery, level: int = Level) -> DurabilityResponse:
    return leveled(durability(query), level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    return leveled_all(SCENARIOS, level)


# What protection costs by node count (DCI-394): Dell's +2d:1n table, the
# trace's eight steps priced under both outcomes of the expansion, and the
# expansion's two background jobs. Declared after the trace route on purpose.
@app.get("/api/overhead", response_model=OverheadResponse)
def get_overhead(level: int = Level) -> OverheadResponse:
    return leveled(overhead_response(), level)
