"""FastAPI app: serves the deskside-agent map, the agent-task trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine —
no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import AGENT_INTRO, AGENT_INTRO_TITLE, ANATOMY
from .capacity import capacity_response
from .catalog import CATALOG
from .engine import economics, simulate, traversal_attempt
from .leveling import leveled, leveled_all
from .models import (
    AgentResponse,
    CapacityResponse,
    CatalogCategory,
    StackAnatomy,
    TraversalAttempt,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Deskside Agentic AI Inside",
    frontend_port=5242,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/agent", response_model=AgentResponse)
def get_agent(level: int = Level) -> AgentResponse:
    trace = simulate()
    return leveled(
        AgentResponse(
            trace=trace,
            viz=VIZ,
            economics=economics(trace),
            intro_title=AGENT_INTRO_TITLE,
            intro=AGENT_INTRO,
        ),
        level,
    )


@app.get("/api/traversal", response_model=TraversalAttempt)
def get_traversal(level: int = Level) -> TraversalAttempt:
    """A planted instruction asks for a path that climbs out of an allowed
    folder (TI-070). Not the trace, which is unchanged."""
    return leveled(traversal_attempt(), level)


@app.get("/api/capacity", response_model=CapacityResponse)
def get_capacity(level: int = Level) -> CapacityResponse:
    """The queue as a function of the workgroup's load (DCI-165). Not the
    trace, which stays one task behind two."""
    return leveled(capacity_response(), level)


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


# DCI-301: what two other configurations would have sent across the edge.
from .crossings import CROSSINGS, CrossingsResponse  # noqa: E402


@app.get("/api/crossings", response_model=CrossingsResponse)
def get_crossings(level: int = Level) -> CrossingsResponse:
    """The desk's zero beside the same task under two other policies. Not the
    trace, which is unchanged."""
    return leveled(CROSSINGS, level)
