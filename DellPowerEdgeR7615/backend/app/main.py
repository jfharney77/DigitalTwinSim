"""FastAPI app: serves the PowerEdge R7615 anatomy, the story trace, a
verdict for any build, the options, the catalog, use cases and the tour.
Static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, ASSEMBLE_INTRO, ASSEMBLE_INTRO_TITLE
from .catalog import CATALOG
from .engine import judge, simulate
from .failure import SCENARIOS, STORY, simulate_dimm_fails
from .leveling import leveled, leveled_all
from .models import (
    AssembleResponse,
    BuildRequest,
    BuildVerdict,
    CatalogCategory,
    Option,
    Options,
    PopulationResponse,
    ScenarioInfo,
    ServerAnatomy,
    UseCase,
)
from .rules import CHASSIS, CPUS, DIMM_LABELS_MTS, DIMM_SIZES_GB, FANS, GPUS, HEATSINKS, RISERS, Build
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import POPULATION_VIZ, VIZ

app = make_app(
    title="Dell PowerEdge R7615",
    frontend_port=5311,
)

OPTIONS = Options(
    cpus=[Option(id=c.id, label=c.label) for c in CPUS],
    dimm_mts=list(DIMM_LABELS_MTS),
    dimm_gb=list(DIMM_SIZES_GB),
    chassis=[Option(id=k, label=v) for k, v in CHASSIS.items()],
    risers=[Option(id=k, label=v) for k, v in RISERS.items()],
    gpus=[Option(id=g.id, label=g.label) for g in GPUS],
    fans=[Option(id=k, label=v) for k, v in FANS.items()],
    heatsinks=[Option(id=k, label=v) for k, v in HEATSINKS.items()],
    default=BuildRequest(),
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/assemble", response_model=AssembleResponse | PopulationResponse)
def get_assemble(level: int = Level, scenario: str = STORY.id) -> AssembleResponse | PopulationResponse:
    """The story trace: the page default, the memory speed, the 6400 MT/s
    upgrade, per-core bandwidth, then two double-width GPUs against the kit.
    ``?scenario=dimm-fails`` serves the failed-DIMM trace instead; an unknown
    id is a 404."""
    failure = next((s for s in SCENARIOS[1:] if s.id == scenario), None)
    if failure is not None:
        return leveled(
            PopulationResponse(scenario=failure, trace=simulate_dimm_fails(), viz=POPULATION_VIZ), level
        )
    if scenario != STORY.id:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(
        AssembleResponse(trace=simulate(), viz=VIZ, intro_title=ASSEMBLE_INTRO_TITLE, intro=ASSEMBLE_INTRO),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.post("/api/verdict", response_model=BuildVerdict)
def post_verdict(req: BuildRequest) -> BuildVerdict:
    """Any build: the speed its DIMMs run at, its peak bandwidth and the GPU
    kit's answer. An id ``GET /api/options`` does not list is a 404."""
    try:
        return judge(Build(**req.model_dump()))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown build field {e}; see /api/options") from None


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
