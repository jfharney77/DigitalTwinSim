"""FastAPI app: serves the DDR5 RDIMM anatomy, three traces, a verdict for
any request stream, the catalog, use cases and the tour. Static data plus a
pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import SCENARIO_BY_ID, SCENARIOS, STORY_ID, evaluate, simulate
from .leveling import leveled, leveled_all
from .models import (
    BurstResponse,
    CatalogCategory,
    ModuleAnatomy,
    ModuleRequest,
    ModuleVerdict,
    Options,
    ScenarioInfo,
    UseCase,
)
from .product import SPEEDS_MTS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import STREAM_VIZ, VIZ

app = make_app(
    title="DDR5 RDIMM",
    frontend_port=5348,
)

OPTIONS = Options(speeds=list(SPEEDS_MTS), default=ModuleRequest())


@app.get("/api/anatomy", response_model=ModuleAnatomy)
def get_anatomy(level: int = Level) -> ModuleAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/burst", response_model=BurstResponse)
def get_burst(level: int = Level, scenario: str = STORY_ID) -> BurstResponse:
    """The module from slot power to two cache lines in flight.
    ``?scenario=ddr4`` puts the same line on a DDR4 RDIMM and
    ``?scenario=one-sided`` sends a whole stream to one subchannel; an
    unknown id is a 404."""
    info = SCENARIO_BY_ID.get(scenario)
    if info is None:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    story = scenario == STORY_ID
    return leveled(
        BurstResponse(
            scenario=info, trace=simulate(scenario), viz=VIZ if story else STREAM_VIZ,
            intro_title=INTRO_TITLE if story else info.name, intro=INTRO if story else info.summary,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.post("/api/module", response_model=ModuleVerdict)
def post_module(req: ModuleRequest) -> ModuleVerdict:
    """Any speed bin and request stream: burst time, each subchannel's load,
    and the bandwidth the stream gets. A value ``GET /api/options`` does not
    offer is a 404."""
    try:
        return evaluate(req)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown module field {e}; see /api/options") from None


@app.get("/api/options", response_model=Options)
def get_options() -> Options:
    return OPTIONS


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
