"""FastAPI app: serves the PowerEdge R660xs anatomy, the climb trace for one
build, the options a build may name, the catalog, use cases and the narrated
tour. All content is static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import build_model, orderable_model, simulate, to_rules
from .leveling import leveled, leveled_all
from .models import (
    BuildRequest,
    CatalogCategory,
    Choice,
    ClimbResponse,
    Field_,
    Options,
    OrderableRequest,
    OrderableResponse,
    ServerAnatomy,
    UseCase,
)
from .rules import CONFIGS, TDPS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R660xs",
    frontend_port=5310,
)

#: Site altitudes the page offers; the API takes any whole metre from 0 to 3,048.
ALTITUDES = (0, 900, 1600, 2400, 3000, 3048)

OPTIONS = Options(
    fields=[
        Field_(id="config", label="Storage configuration", choices=[Choice(id=c.id, label=c.label) for c in CONFIGS]),
        Field_(id="tdp", label="Processor base TDP", choices=[Choice(id=str(t), label=f"{t} W") for t in TDPS]),
        Field_(id="altitudeM", label="Site altitude", choices=[Choice(id=str(a), label=f"{a:,} m") for a in ALTITUDES]),
    ],
    defaults={k: str(v) for k, v in BuildRequest().model_dump(by_alias=True).items()},
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


def _climb(req: BuildRequest, level: int) -> ClimbResponse:
    try:
        b = to_rules(req)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown build; see /api/options") from None
    model = build_model(b)
    return leveled(
        ClimbResponse(build=model, trace=simulate(b), viz=viz_for(model), intro_title=INTRO_TITLE, intro=INTRO),
        level,
    )


@app.get("/api/climb", response_model=ClimbResponse)
def get_climb(
    level: int = Level,
    config: str = "8x25-sas3",
    tdp: int = 150,
    altitudeM: int = 0,  # noqa: N803 (the wire name)
) -> ClimbResponse:
    """The climb for one build. With no parameters this is DCI-127's build
    (8 x 2.5-inch SAS3, 150 W, sea level). An id the tables do not name is a
    404, never a guess."""
    return _climb(BuildRequest(config=config, tdp=tdp, altitude_m=altitudeM), level)


@app.post("/api/climb", response_model=ClimbResponse)
def post_climb(req: BuildRequest, level: int = Level) -> ClimbResponse:
    """The same trace with the build in the body; the page uses this for any
    build but the default, so the static build can answer it under Pyodide."""
    return _climb(req, level)


@app.get("/api/orderable", response_model=OrderableResponse)
def get_orderable(
    level: int = Level,
    room: float = Query(35, ge=5, le=50),
    altitude: int = Query(1600, ge=0, le=3048),
) -> OrderableResponse:
    """All 88 builds against a room temperature and a site altitude."""
    return leveled(orderable_model(room, altitude), level)


@app.post("/api/orderable", response_model=OrderableResponse)
def post_orderable(req: OrderableRequest, level: int = Level) -> OrderableResponse:
    """The same grid with the two inputs in the body; the page uses this for
    any pair but the default, so the static build can answer it."""
    return leveled(orderable_model(req.room, req.altitude), level)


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
