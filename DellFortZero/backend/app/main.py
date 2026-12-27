"""FastAPI app: serves the Fort Zero zero-trust map, access trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    AccessResponse,
    CatalogCategory,
    OutageResponse,
    ScenarioInfo,
    UseCase,
    ZeroTrustMap,
)
from .scenarios import (
    ENGINE_DOWN,
    lifetime_note,
    replicas,
    scenario_infos,
    simulate_engine_down,
)
from .tour import TOUR_RESPONSE
from .ttl import TtlInputs, TtlResponse, plan
from .usecases import USE_CASES
from .viz import OUTAGE_VIZ, VIZ

app = make_app(
    title="Dell Project Fort Zero Inside",
    frontend_port=5195,
)


@app.get("/api/anatomy", response_model=ZeroTrustMap)
def get_anatomy(level: int = Level) -> ZeroTrustMap:
    return leveled(ANATOMY, level)


@app.get("/api/access", response_model=AccessResponse | OutageResponse)
def get_access(
    level: int = Level,
    scenario: str | None = None,
    bypass: bool = False,
) -> AccessResponse | OutageResponse:
    """The access trace. ``?scenario=engine-down`` takes the policy engine
    away instead, and ``&bypass=true`` picks the ending with the bypass rule."""
    if scenario is None:
        if bypass:
            raise HTTPException(
                status_code=422,
                detail=f"bypass applies only to scenario={ENGINE_DOWN}",
            )
        return leveled(AccessResponse(viz=VIZ, trace=simulate()), level)
    if scenario != ENGINE_DOWN:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        OutageResponse(
            scenario=scenario,
            bypass=bypass,
            trace=simulate_engine_down(bypass),
            viz=OUTAGE_VIZ,
            replicas=replicas(),
            lifetime_note=lifetime_note(),
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The failures ``/api/access`` can play."""
    return leveled_all(scenario_infos(), level)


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


@app.get("/api/ttl", response_model=TtlResponse)
def get_ttl() -> TtlResponse:
    """How long should a grant live? The planner at its default estimates."""
    return plan(TtlInputs())


@app.post("/api/ttl", response_model=TtlResponse)
def post_ttl(inputs: TtlInputs) -> TtlResponse:
    """The same planner with the reader's own figures."""
    return plan(inputs)
