"""FastAPI app: serves the PowerEdge R760xs anatomy, the six-build trace,
a room limit for any build, the options, the catalog, use cases and the tour.
Static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, ROOM_INTRO, ROOM_INTRO_TITLE
from .catalog import CATALOG
from .engine import evaluate, simulate
from .leveling import leveled, leveled_all
from .models import (
    BuildRequest,
    CatalogCategory,
    Option,
    Options,
    RoomResponse,
    RoomVerdict,
    ServerAnatomy,
    UseCase,
)
from .rules import CONFIGS, CPUS, DIMMS, MAX_GPUS, Build
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R760xs",
    frontend_port=5312,
)

OPTIONS = Options(
    cpus=[Option(id=r.id, label=f"{r.label}, {r.power}") for r in CPUS],
    dimms=[Option(id=r.id, label=f"{r.label} ({r.power})") for r in DIMMS],
    configs=[Option(id=c.id, label=c.label) for c in CONFIGS],
    gpus=list(range(MAX_GPUS + 1)),
    psus=[1, 2],
    default=BuildRequest(),
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/room", response_model=RoomResponse)
def get_room(level: int = Level) -> RoomResponse:
    """The story trace: six builds against Table 3, each with its best single change
    (never one that removes every drive bay)."""
    return leveled(
        RoomResponse(trace=simulate(), viz=VIZ, intro_title=ROOM_INTRO_TITLE, intro=ROOM_INTRO),
        level,
    )


@app.post("/api/verdict", response_model=RoomVerdict)
def post_verdict(req: BuildRequest) -> RoomVerdict:
    """Any build: its room limit, the parts that set it, its fans and the best
    single change. An id ``GET /api/options`` does not list is a 404."""
    try:
        return evaluate(Build(**req.model_dump()))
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
