"""FastAPI app: serves the PowerEdge R360 anatomy, the closet trace for one
build, the options a build may name, the catalog, use cases and the narrated
tour. All content is static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CLOSET_INTRO, CLOSET_INTRO_TITLE
from .catalog import CATALOG
from .engine import build_model, simulate, to_rules
from .leveling import leveled, leveled_all
from .models import (
    BuildRequest,
    CatalogCategory,
    Choice,
    ClosetResponse,
    Field_,
    LeversRequest,
    LeversResponse,
    Options,
    ServerAnatomy,
    UseCase,
)
from .room import levers
from .rules import CARD_LABEL, CARDS, CPUS, OUTLETS, PSU_COUNTS, PSU_LABEL, PSU_TYPES, SLOT_LABEL, SLOTS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R360",
    frontend_port=5300,
)

#: Altitudes the page offers; the API takes any whole metre from 0 to 3,048.
ALTITUDES = (0, 900, 1609, 2000, 3048)

OPTIONS = Options(
    fields=[
        Field_(id="cpu", label="Processor", choices=[
            Choice(id=c.model, label=f"{c.family} {c.model} · {c.cores} cores · {c.tdp_watts} W") for c in CPUS]),
        Field_(id="slot", label="Riser or boot module", choices=[Choice(id=s, label=SLOT_LABEL[s]) for s in SLOTS]),
        Field_(id="gpu", label="NVIDIA A2 GPU", choices=[Choice(id="no", label="No GPU"), Choice(id="yes", label="NVIDIA A2, 60 W")]),
        Field_(id="card", label="Peripheral card", choices=[Choice(id=c, label=CARD_LABEL[c]) for c in CARDS]),
        Field_(id="psus", label="Power supplies", choices=[Choice(id=str(n), label=f"{n}") for n in PSU_COUNTS]),
        Field_(id="psuType", label="Supply type", choices=[Choice(id=p, label=PSU_LABEL[p]) for p in PSU_TYPES]),
        Field_(id="outletV", label="Closet outlet", choices=[Choice(id=str(v), label=f"{v} V") for v in OUTLETS]),
        Field_(id="altitudeM", label="Site altitude", choices=[Choice(id=str(a), label=f"{a:,} m") for a in ALTITUDES]),
        Field_(id="slopes", label="Altitude slopes", choices=[
            Choice(id="manual", label="Manual: 1 °C per 300 m, every class"),
            Choice(id="guide", label="Technical guide as quoted: 300 / 175 / 125 m (not re-read)"),
        ]),
    ],
    defaults={k: str(v) for k, v in BuildRequest().model_dump(by_alias=True).items()},
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


def _closet(req: BuildRequest, level: int) -> ClosetResponse:
    try:
        b = to_rules(req)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown build; see /api/options") from None
    model = build_model(b)
    return leveled(
        ClosetResponse(build=model, trace=simulate(b), viz=viz_for(model),
                       intro_title=CLOSET_INTRO_TITLE, intro=CLOSET_INTRO),
        level,
    )


@app.get("/api/closet", response_model=ClosetResponse)
def get_closet(
    level: int = Level,
    cpu: str = "6377P",
    slot: str = "boss",
    gpu: str = "no",
    card: str = "none",
    psus: int = 2,
    psuType: str = "600-platinum",  # noqa: N803 (the wire name)
    outletV: int = 120,  # noqa: N803
    altitudeM: int = 0,  # noqa: N803
    slopes: str = "manual",
) -> ClosetResponse:
    """The trace for one build. With no parameters this is the default build
    (a 95 W Xeon 6377P with a BOSS-N1, two 600 W supplies, a 120 V outlet, sea
    level). An id the tables do not name is a 404, never a guess."""
    req = BuildRequest(cpu=cpu, slot=slot, gpu=gpu, card=card, psus=psus, psu_type=psuType,
                       outlet_v=outletV, altitude_m=altitudeM, slopes=slopes)
    return _closet(req, level)


@app.post("/api/closet", response_model=ClosetResponse)
def post_closet(req: BuildRequest, level: int = Level) -> ClosetResponse:
    """The same trace with the build in the body; the page uses this for any
    build but the default, so the static build can answer it under Pyodide."""
    return _closet(req, level)


def _levers(req: LeversRequest, level: int) -> LeversResponse:
    try:
        b = to_rules(req)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown build; see /api/options") from None
    return leveled(levers(b, req.it_watts, req.ua), level)


@app.get("/api/levers", response_model=LeversResponse)
def get_levers(
    level: int = Level,
    cpu: str = "6377P",
    slot: str = "boss",
    gpu: str = "no",
    card: str = "none",
    psus: int = 2,
    psuType: str = "600-platinum",  # noqa: N803 (the wire name)
    outletV: int = 120,  # noqa: N803
    altitudeM: int = 0,  # noqa: N803
    slopes: str = "manual",
    itWatts: float = Query(500, ge=100, le=500),  # noqa: N803
    ua: float = Query(15, ge=15, le=120),
) -> LeversResponse:
    """What buys the build time once the closet's cooling stops: the parts
    swapped, load shed to ``itWatts``, or the room losing ``ua`` W/K."""
    req = LeversRequest(cpu=cpu, slot=slot, gpu=gpu, card=card, psus=psus, psu_type=psuType,
                        outlet_v=outletV, altitude_m=altitudeM, slopes=slopes, it_watts=itWatts, ua=ua)
    return _levers(req, level)


@app.post("/api/levers", response_model=LeversResponse)
def post_levers(req: LeversRequest, level: int = Level) -> LeversResponse:
    """The same answer with the build in the body, which the static build can
    compute under Pyodide."""
    return _levers(req, level)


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
