"""FastAPI app: serves the PowerEdge R760xd2 anatomy, the airflow trace for
one build in one room, the options a build may name, the catalog, use cases
and the narrated tour. Static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import AIRFLOW_INTRO, AIRFLOW_INTRO_TITLE, ANATOMY
from .catalog import CATALOG
from .engine import FANS, judge, simulate
from .leveling import leveled, leveled_all
from .models import (
    AirflowResponse,
    BuildRequest,
    CatalogCategory,
    ConfigOption,
    Options,
    ServerAnatomy,
    UseCase,
)
from .rules import BOSS, CONFIGS, DIMMS_GB, GPUS, PSUS, ROOMS_C, TDPS, Build
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R760xd2",
    frontend_port=5298,
)

OPTIONS = Options(
    tdps=list(TDPS),
    configs=[ConfigOption(id=c.id, label=c.label, configuration=c.configuration, rear=c.rear, figure=c.figure)
             for c in CONFIGS],
    gpus=list(GPUS),
    dimms_gb=list(DIMMS_GB),
    boss=list(BOSS),
    psus=list(PSUS),
    rooms_c=list(ROOMS_C),
    default=BuildRequest(),
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


def _fans_alive(fail: str | None) -> int:
    """``?fail=1`` stops one of the six fans; any other value is a 404."""
    if fail is None:
        return FANS
    if fail == "1":
        return FANS - 1
    raise HTTPException(status_code=404, detail="unknown fail value; only fail=1 (one fan) is offered")


def _airflow(req: BuildRequest, level: int, fail: str | None = None) -> AirflowResponse:
    build = Build(**req.model_dump())
    fans_alive = _fans_alive(fail)
    try:
        summary = judge(build, fans_alive)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown build field {e}; see /api/options") from None
    return leveled(
        AirflowResponse(
            build=summary,
            trace=simulate(build, fans_alive),
            viz=viz_for(summary),
            intro_title=AIRFLOW_INTRO_TITLE,
            intro=AIRFLOW_INTRO,
        ),
        level,
    )


@app.get("/api/airflow", response_model=AirflowResponse)
def get_airflow(
    level: int = Level,
    tdp: int = 125,
    config: str = "cfg1-4x35",
    rear: bool = True,
    gpu: str = "none",
    dimm_gb: int = 64,
    boss: str = "none",
    psus: int = 2,
    room_c: int = 35,
    fail: str | None = None,
) -> AirflowResponse:
    """The trace for one build in one room. With no parameters this is the
    default build (two 125 W processors, configuration 1 with four rear
    3.5-inch disks, 35 °C). An id ``GET /api/options`` does not list is a 404.
    ``fail=1`` adds a failed fan to the trace and the summary."""
    req = BuildRequest(tdp=tdp, config=config, rear=rear, gpu=gpu, dimm_gb=dimm_gb,
                       boss=boss, psus=psus, room_c=room_c)
    return _airflow(req, level, fail)


@app.post("/api/airflow", response_model=AirflowResponse)
def post_airflow(req: BuildRequest, level: int = Level, fail: str | None = None) -> AirflowResponse:
    """The same trace with the build in the body; the page uses this for any
    build but the default, so the static build can answer it under Pyodide."""
    return _airflow(req, level, fail)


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
