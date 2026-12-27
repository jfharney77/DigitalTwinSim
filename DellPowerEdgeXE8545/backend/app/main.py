"""FastAPI app: serves the PowerEdge XE8545 anatomy, the warming-hall trace,
a verdict for any build and room, the options, the catalog, use cases and the
tour. Static data plus a pure engine: no state."""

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
    ServerAnatomy,
    UseCase,
    Verdict,
)
from .rules import A2_MIN_C, CPUS, GPUS, MAX_ALTITUDE_M, Build
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge XE8545",
    frontend_port=5349,
)

OPTIONS = Options(
    gpus=[Option(id=g.id, label=g.label) for g in GPUS],
    cpus=[Option(id=c.id, label=f"EPYC {c.id}, {c.cores} cores, {c.watts} W") for c in CPUS],
    inlet_min_c=A2_MIN_C,
    inlet_max_c=45,
    altitude_max_m=MAX_ALTITUDE_M,
    default=BuildRequest(),
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/room", response_model=RoomResponse)
def get_room(level: int = Level) -> RoomResponse:
    """The story trace: one warming hall with both GPU builds in it."""
    return leveled(
        RoomResponse(trace=simulate(), viz=VIZ, intro_title=ROOM_INTRO_TITLE, intro=ROOM_INTRO),
        level,
    )


@app.post("/api/verdict", response_model=Verdict)
def post_verdict(req: BuildRequest) -> Verdict:
    """Any build in any room: its ceiling, what sets it, and where the inlet
    stands. An id ``GET /api/options`` does not list is a 404; an inlet or
    altitude outside the options' range is a 422."""
    try:
        return evaluate(Build(**req.model_dump()))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown build field {e}; see /api/options") from None
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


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
