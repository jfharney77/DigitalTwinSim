"""FastAPI app: serves the PowerEdge R6725 anatomy, the cooling trace for one
order, the options an order may name, the catalog, use cases, and the
narrated tour. All content is static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, COOLING_INTRO, COOLING_INTRO_TITLE
from .catalog import CATALOG
from .engine import build_order, simulate
from .leveling import leveled, leveled_all
from .matrix import (
    ASHRAE,
    CHASSIS,
    CPUS,
    DEFAULT_ASHRAE,
    DEFAULT_CHASSIS,
    DEFAULT_CPU,
    MATRIX,
    STORE_HEATSINK_LINE_SOURCE,
    STORE_HEATSINK_LINE_WATTS,
)
from .models import (
    AirModel,
    CatalogCategory,
    ChassisOption,
    ClassOption,
    CoolingResponse,
    CpuOption,
    NearestRequest,
    NearestResponse,
    Options,
    OrderRequest,
    ServerAnatomy,
    UseCase,
)
from .nearest import CHANGE_KINDS, build_nearest
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R6725",
    frontend_port=5295,
)

OPTIONS = Options(
    cpus=[
        CpuOption(model=c.model, cores=c.cores, tdp_watts=c.tdp_watts, in_matrix=c.model in MATRIX)
        for c in CPUS
    ],
    chassis=[ChassisOption(id=c.id, label=c.label, drive_bays=c.drives) for c in CHASSIS],
    classes=[ClassOption(id=a.id, min_c=a.min_c, max_c=a.max_c) for a in ASHRAE],
    default_cpu=DEFAULT_CPU,
    default_chassis=DEFAULT_CHASSIS,
    default_ashrae=DEFAULT_ASHRAE,
    store_heatsink_line_watts=STORE_HEATSINK_LINE_WATTS,
    store_heatsink_line_source=STORE_HEATSINK_LINE_SOURCE,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


def _cooling(
    cpu: str, chassis: str, ashrae: str, level: int, air_model: AirModel = "constant"
) -> CoolingResponse:
    try:
        order = build_order(cpu, chassis, ashrae)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"unknown order {cpu!r} / {chassis!r} / {ashrae!r}; see /api/options",
        ) from None
    return leveled(
        CoolingResponse(
            order=order,
            trace=simulate(cpu, chassis, ashrae, air_model),
            viz=viz_for(order),
            intro_title=COOLING_INTRO_TITLE,
            intro=COOLING_INTRO,
        ),
        level,
    )


@app.get("/api/cooling", response_model=CoolingResponse)
def get_cooling(
    level: int = Level,
    cpu: str = DEFAULT_CPU,
    chassis: str = DEFAULT_CHASSIS,
    ashrae: str = DEFAULT_ASHRAE,
) -> CoolingResponse:
    """The trace for one order. With no parameters this is the default order
    (two EPYC 9755 in the 10 x 2.5-inch chassis at A2). ``cpu`` takes any
    processor Dell's store lists, ``chassis`` and ``ashrae`` any column and
    class of the manual's tables; ``GET /api/options`` lists them. An id the
    tables do not name is a 404, never a guess."""
    return _cooling(cpu, chassis, ashrae, level)


@app.post("/api/cooling", response_model=CoolingResponse)
def post_cooling(order: OrderRequest, level: int = Level) -> CoolingResponse:
    """The same trace with the order in the body. The page uses this for any
    order but the default, so the hosted static build can answer it with the
    engine itself (docs/STATIC_HOSTING.md): a GET query it did not enumerate
    would be a 404 there, a POST body falls through to Pyodide.
    ``airModel: "ideal-gas"`` (DCI-320) takes the air's density at the class
    limit in place of 1.2 kg/m^3."""
    return _cooling(order.cpu, order.chassis, order.ashrae, level, order.air_model)


def _nearest(cpu: str, chassis: str, ashrae: str, keep: list[str], level: int) -> NearestResponse:
    kept = frozenset(k for k in keep if k)
    if not kept <= set(CHANGE_KINDS):
        raise HTTPException(
            status_code=422, detail=f"keep takes any of {', '.join(CHANGE_KINDS)}"
        )
    try:
        answer = build_nearest(cpu, chassis, ashrae, keep=kept)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"unknown order {cpu!r} / {chassis!r} / {ashrae!r}; see /api/options",
        ) from None
    return leveled(answer, level)


@app.get("/api/nearest", response_model=NearestResponse)
def get_nearest(
    level: int = Level,
    cpu: str = DEFAULT_CPU,
    chassis: str = DEFAULT_CHASSIS,
    ashrae: str = DEFAULT_ASHRAE,
    keep: str = "class",
) -> NearestResponse:
    """The nearest orders Dell's tables allow on air (DCI-299): a search of
    the same tables ``/api/cooling`` reads, ranked by what the buyer gives
    up. ``keep`` is a comma-separated list of what must not change (``cpu``,
    ``chassis``, ``class``); the room class is kept by default. An order
    already on air gets an empty list."""
    return _nearest(cpu, chassis, ashrae, keep.split(","), level)


@app.post("/api/nearest", response_model=NearestResponse)
def post_nearest(order: NearestRequest, level: int = Level) -> NearestResponse:
    """The same answer with the order in the body, for the hosted static
    build (see ``post_cooling``)."""
    return _nearest(order.cpu, order.chassis, order.ashrae, order.keep, level)


@app.get("/api/options", response_model=Options)
def get_options() -> Options:
    """Every processor, chassis and class ``/api/cooling`` accepts."""
    return OPTIONS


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
