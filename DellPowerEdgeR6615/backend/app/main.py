"""FastAPI app: serves the PowerEdge R6615 anatomy, three traces, a verdict
for any board, Dell's thermal restriction matrix, the contrast with the
R6715, the catalog, use cases and the tour. Static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import SCENARIO_BY_ID, SCENARIOS, STORY_ID, contrast, judge, simulate
from .leveling import leveled, leveled_all
from .models import (
    BoardRequest,
    BoardVerdict,
    CatalogCategory,
    Contrast,
    Option,
    Options,
    PopulateResponse,
    ScenarioInfo,
    ServerAnatomy,
    ThermalMatrix,
    ThermalRequest,
    ThermalVerdict,
    UseCase,
)
from .product import CPUS, MODULES, SLOTS
from .thermal import table, verdict
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import GROW_VIZ, VIZ

app = make_app(
    title="Dell PowerEdge R6615",
    frontend_port=5346,
)

OPTIONS = Options(
    counts=list(range(1, SLOTS + 1)),
    dimm_gb=[m.gb for m in MODULES],
    cpus=[
        Option(id=c.id, label=f"EPYC {c.id}: {c.cores} cores, {c.watts} W{'' if c.listed else ' (no longer available)'}")
        for c in CPUS
    ],
    default=BoardRequest(),
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/populate", response_model=PopulateResponse)
def get_populate(level: int = Level, scenario: str = STORY_ID) -> PopulateResponse:
    """The board filled from one 16 GB module to 3 TB. ``?scenario=outgrow``
    and ``?scenario=room-to-grow`` double a 768 GB server two ways; an
    unknown id is a 404."""
    info = SCENARIO_BY_ID.get(scenario)
    if info is None:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    story = scenario == STORY_ID
    return leveled(
        PopulateResponse(
            scenario=info, trace=simulate(scenario), viz=VIZ if story else GROW_VIZ,
            intro_title=INTRO_TITLE if story else info.name, intro=INTRO if story else info.summary,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.post("/api/board", response_model=BoardVerdict)
def post_board(req: BoardRequest) -> BoardVerdict:
    """Any board and processor: its capacity, its ceiling, what doubling it
    takes, and the heat sinks the shop page allows. An id ``GET /api/options``
    does not list is a 404."""
    try:
        return judge(req)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown board field {e}; see /api/options") from None


@app.get("/api/thermal", response_model=ThermalMatrix)
def get_thermal(level: int = Level) -> ThermalMatrix:
    """Dell's thermal restriction matrix, cell by cell."""
    return leveled(table(), level)


@app.post("/api/thermal", response_model=ThermalVerdict)
def post_thermal(req: ThermalRequest) -> ThermalVerdict:
    """How warm the inlet may be for one processor, module size, drive cage
    and GPU choice. An id ``GET /api/thermal`` does not list is a 404."""
    try:
        return verdict(req)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown build field {e}; see /api/thermal") from None


@app.get("/api/options", response_model=Options)
def get_options() -> Options:
    return OPTIONS


@app.get("/api/contrast", response_model=Contrast)
def get_contrast() -> Contrast:
    return contrast()


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
