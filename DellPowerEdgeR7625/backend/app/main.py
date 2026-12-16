"""FastAPI app: serves the PowerEdge R7625 anatomy, the build trace for one
starting order, the options a build may name, the catalog, use cases and the
narrated tour. All content is static data plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import build_model, simulate, to_rules
from .leveling import leveled, leveled_all
from .models import (
    BuildRequest,
    BuildResponse,
    CatalogCategory,
    Choice,
    Field_,
    Options,
    ServerAnatomy,
    UpgradeResponse,
    UpgradeRow,
    UseCase,
)
from .rules import (
    CHASSIS,
    CLASS_IDS,
    CPUS,
    DEFAULT_BUILD,
    DIMM_SIZES_GB,
    GPU_LABEL,
    GPUS,
    PSU_COUNTS,
    RISER_BY_NUMBER,
    RISER_CONFIGS,
    RULES,
    SOCKETS,
)
from .tour import TOUR_RESPONSE
from .upgrade import caveats, dimm_sockets_added, intro, upgrade_from
from .usecases import USE_CASES
from .viz import viz_for

app = make_app(
    title="Dell PowerEdge R7625",
    frontend_port=5309,
)

OPTIONS = Options(
    fields=[
        Field_(id="sockets", label="Processors", choices=[Choice(id=str(n), label=f"{n}") for n in SOCKETS]),
        Field_(id="cpu", label="Processor", choices=[
            Choice(id=c.model, label=f"EPYC {c.model} · {c.cores} cores · {c.tdp_watts} W") for c in CPUS]),
        Field_(id="chassis", label="Chassis", choices=[Choice(id=c.id, label=c.label) for c in CHASSIS]),
        Field_(id="riser", label="Riser configuration", choices=[
            Choice(id=str(r.number), label=f"Config {r.number}: {r.risers} ({r.cpus} CPU)") for r in RISER_CONFIGS]),
        Field_(id="rear", label="Rear drive module", choices=[Choice(id="no", label="No"), Choice(id="yes", label="Yes")]),
        Field_(id="gpu", label="GPU", choices=[Choice(id=g, label=GPU_LABEL[g]) for g in GPUS]),
        Field_(id="gpuCount", label="GPU count", choices=[Choice(id=str(n), label=str(n)) for n in range(7)]),
        Field_(id="dimmGb", label="RDIMM size", choices=[Choice(id=str(g), label=f"{g} GB") for g in DIMM_SIZES_GB]),
        Field_(id="psus", label="Power supplies", choices=[Choice(id=str(n), label=str(n)) for n in PSU_COUNTS]),
        Field_(id="ashrae", label="Room (ASHRAE class)", choices=[Choice(id=c, label=c) for c in CLASS_IDS]),
    ],
    defaults={k: str(v) for k, v in BuildRequest().model_dump(by_alias=True).items()},
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


def _build(req: BuildRequest, level: int) -> BuildResponse:
    try:
        b = to_rules(req)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown build; see /api/options") from None
    model = build_model(b)
    return leveled(
        BuildResponse(build=model, trace=simulate(b), viz=viz_for(model), intro_title=INTRO_TITLE, intro=INTRO),
        level,
    )


@app.get("/api/build", response_model=BuildResponse)
def get_build(
    level: int = Level,
    sockets: int = 1,
    cpu: str = "9124",
    chassis: str = "12x35",
    riser: int = 9,
    rear: str = "no",
    gpu: str = "none",
    gpuCount: int = 0,  # noqa: N803 (the wire name)
    dimmGb: int = 64,  # noqa: N803
    psus: int = 1,
    ashrae: str = "A2",
) -> BuildResponse:
    """The trace from one starting build. With no parameters this is Dell's
    starting build (one EPYC 9124, 12 x 3.5-inch, Riser Config 9, 64 GB, one
    800 W supply, A2). An id the tables do not name is a 404, never a guess."""
    req = BuildRequest(sockets=sockets, cpu=cpu, chassis=chassis, riser=riser, rear=rear, gpu=gpu,
                       gpu_count=gpuCount, dimm_gb=dimmGb, psus=psus, ashrae=ashrae)
    return _build(req, level)


@app.post("/api/build", response_model=BuildResponse)
def post_build(req: BuildRequest, level: int = Level) -> BuildResponse:
    """The same trace with the build in the body; the page uses this for any
    build but the default, so the static build can answer it under Pyodide."""
    return _build(req, level)


@app.get("/api/upgrade", response_model=UpgradeResponse)
def get_upgrade(level: int = Level, from_: int = Query(DEFAULT_BUILD.riser, alias="from")) -> UpgradeResponse:
    """What each two-processor riser set keeps, adds and leaves out of one
    configuration (by default Config 9, Dell's starting order). Parts are
    matched by their Table 2 names; an unknown config is a 404."""
    if from_ not in RISER_BY_NUMBER:
        raise HTTPException(status_code=404, detail="unknown riser configuration; see /api/options")
    b = DEFAULT_BUILD._replace(riser=from_)
    table2 = RULES["riser-cpus"]
    return leveled(
        UpgradeResponse(
            from_config=from_,
            from_risers=RISER_BY_NUMBER[from_].risers,
            dimm_sockets_added=dimm_sockets_added(b),
            intro=intro(b),
            caveats=caveats(),
            rows=[UpgradeRow(**{k: list(v) if isinstance(v, tuple) else v for k, v in r._asdict().items()})
                  for r in upgrade_from(b)],
            source=table2.source,
            url=table2.url,
        ),
        level,
    )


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
