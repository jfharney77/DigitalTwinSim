"""FastAPI app: serves the SN6600-LD rack map, bring-up trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .branches import response as branches_response
from .catalog import CATALOG
from .engine import ARITHMETIC
from .flowloss import response as flow_loss_response
from .leveling import leveled, leveled_all
from .models import (
    BranchesResponse,
    BringUpResponse,
    CatalogCategory,
    FlowLossResponse,
    RackAnatomy,
    Scenario,
    UseCase,
)
from .scenarios import HEALTHY, SCENARIOS, TRACES
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerSwitch SN6600-LD Rack",
    frontend_port=5254,
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/bringup", response_model=BringUpResponse)
def get_bringup(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
) -> BringUpResponse:
    """The bring-up trace. Without ``?scenario=`` it is the healthy one;
    ``?scenario=starved-branch`` adds one step with a restricted branch;
    ``?scenario=flow-lost`` stops the pumps and restarts."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        BringUpResponse(
            trace=produce(),
            viz=VIZ,
            arithmetic=ARITHMETIC,
            intro_title=INTRO_TITLE,
            intro=INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, healthy first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/branches", response_model=BranchesResponse)
def get_branches(level: int = Level) -> BranchesResponse:
    """One restricted branch on the shared manifold, for each pump behaviour."""
    return leveled(branches_response(), level)


@app.get("/api/flow-loss", response_model=FlowLossResponse)
def get_flow_loss(level: int = Level) -> FlowLossResponse:
    """How long one switch lasts with its pumps stopped, over a grid of the
    two assumptions that matter most."""
    return leveled(flow_loss_response(), level)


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
