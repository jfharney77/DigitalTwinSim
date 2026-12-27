"""FastAPI app: serves the MX7000 chassis anatomy, sled-replacement trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import addresses
from .anatomy import ANATOMY, REPLACE_INTRO, REPLACE_INTRO_TITLE
from .catalog import CATALOG
from .engine import TEST_BY_SWAPPING, simulate
from .leveling import leveled, leveled_all
from .models import (
    AddressesResponse,
    CatalogCategory,
    ChassisAnatomy,
    ReplaceResponse,
    ScenarioInfo,
    SwapResponse,
    UseCase,
)
from .swap import BASELINE, SCENARIOS, SWAP_INTRO, SWAP_INTRO_TITLE
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import SWAP_VIZ, VIZ

app = make_app(
    title="PowerEdge MX7000 Inside",
    frontend_port=5252,
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/replace", response_model=ReplaceResponse | SwapResponse)
def get_replace(
    level: int = Level,
    scenario: str | None = Query(None, description="A scenario id from /api/scenarios"),
) -> ReplaceResponse | SwapResponse:
    """The sled replacement; without ``?scenario=`` it is exactly that trace."""
    if scenario == TEST_BY_SWAPPING:
        return leveled(
            SwapResponse(
                viz=SWAP_VIZ, trace=simulate(scenario), scenario=scenario,
                intro_title=SWAP_INTRO_TITLE, intro=SWAP_INTRO,
            ),
            level,
        )
    if scenario not in (None, BASELINE):
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        ReplaceResponse(
            viz=VIZ, trace=simulate(),
            intro_title=REPLACE_INTRO_TITLE,
            intro=REPLACE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, the replacement first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/addresses", response_model=AddressesResponse)
def get_addresses() -> AddressesResponse:
    """What each slot holds and what each sled's own cards carry (DCI-306)."""
    traces = {
        sc.id: simulate(None if sc.id == BASELINE else sc.id) for sc in SCENARIOS
    }
    return AddressesResponse(
        reserved=addresses.reserved(),
        roles=addresses.roles(),
        factory=addresses.factory(list(traces.values())),
        profile_on_sled={
            sid: [addresses.profile_on_sled(s) for s in trace]
            for sid, trace in traces.items()
        },
    )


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
