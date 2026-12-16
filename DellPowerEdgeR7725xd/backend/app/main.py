"""FastAPI app: the PowerEdge R7725xd anatomy, bandwidth trace, catalog, use
cases and tour. All content is static data plus a pure engine; no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .ingest import COPIES, NETWORKS
from .leveling import leveled, leveled_all
from .models import (
    BandwidthResponse,
    CatalogCategory,
    IngestResponse,
    ScenarioInfo,
    ServerAnatomy,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .views import (
    DEFAULT_SCENARIO,
    INGEST_SCENARIO,
    INTRO,
    INTRO_TITLE,
    SCENARIO_MODES,
    SCENARIOS,
    THRESHOLD_NOTE,
    ingest_response,
    lane_question,
    layouts,
    rebuilds,
    threshold_gbps,
)
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R7725xd Inside",
    frontend_port=5319,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


# response_model=None: the ``ingest`` scenario answers with its own shape, and
# each answer is serialized as the model it is.
@app.get("/api/bandwidth", response_model=None)
def get_bandwidth(level: int = Level, scenario: str = DEFAULT_SCENARIO,
                  copies: int = 2, network: str = "shared"
                  ) -> BandwidthResponse | IngestResponse:
    """The bandwidth trace. ``?scenario=network-rebuild`` copies the lost data
    back over the network instead of rebuilding it inside the node.
    ``?scenario=ingest`` is the write path; ``copies`` (2 or 3) and ``network``
    (``shared`` or ``separate`` replica network) apply to it alone."""
    if scenario == INGEST_SCENARIO:
        if copies not in COPIES or network not in NETWORKS:
            raise HTTPException(
                status_code=422,
                detail=f"copies is one of {list(COPIES)}, network one of {list(NETWORKS)}",
            )
        return leveled(ingest_response(copies, network), level)
    mode = SCENARIO_MODES.get(scenario)
    if mode is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        BandwidthResponse(
            trace=simulate(mode),
            viz=VIZ,
            intro_title=INTRO_TITLE,
            intro=INTRO,
            lanes=lane_question(),
            layouts=layouts(),
            rebuilds=rebuilds(),
            threshold_gbps=threshold_gbps(),
            threshold_note=THRESHOLD_NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
