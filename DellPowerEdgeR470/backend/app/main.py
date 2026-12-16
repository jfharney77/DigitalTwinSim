"""FastAPI app: serves the PowerEdge R470 anatomy, rule-check trace, a
configuration check, catalog, use cases and narrated tour. Static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, RULE_INTRO, RULE_INTRO_TITLE
from .catalog import CATALOG
from .engine import Config, airflow_curves, cpu_rows, simulate, validate
from .leveling import leveled, leveled_all
from .matrix import CAGES, CPUS
from .models import (BuildRequest, CatalogCategory, Option, Options, RuleResponse,
                     ServerAnatomy, UseCase, Verdict)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R470",
    frontend_port=5308,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/rules", response_model=RuleResponse)
def get_rules(level: int = Level) -> RuleResponse:
    return leveled(
        RuleResponse(trace=simulate(), viz=VIZ, airflow=airflow_curves(), cpus=cpu_rows(),
                     intro_title=RULE_INTRO_TITLE, intro=RULE_INTRO),
        level,
    )


def _check(cfg: Config) -> Verdict:
    if cfg.ambient not in ("A2", "A3", "A4"):
        raise HTTPException(status_code=422, detail=f"unknown ambient {cfg.ambient!r}")
    try:
        return validate(cfg)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@app.get("/api/validate", response_model=Verdict)
def get_validate(cpu: str = "6505P", cage: str = "e3s-8", fan: str = "std",
                 heatsink: str = "extended", ambient: str = "A2",
                 dimm_gb: int = 64, gpu: bool = False, psus: int = 2) -> Verdict:
    """Dell's answer for any configuration, with the rule that decided."""
    return _check(Config(cpu, cage, fan, heatsink, ambient, dimm_gb, gpu, psus))


@app.post("/api/validate", response_model=Verdict)
def post_validate(req: BuildRequest) -> Verdict:
    """The same answer for the page's own build form (runs on the hosted site)."""
    return _check(Config(**req.model_dump()))


@app.get("/api/options", response_model=Options)
def get_options() -> Options:
    """What the build form offers. The RDIMM sizes are ones to try, either side
    of the warm-room line, not a list of what Dell sells."""
    return Options(
        cpus=[Option(id=c.model, label=f"{c.model}, {c.tdp_w} W") for c in CPUS],
        cages=[Option(id=c.id, label=c.label) for c in CAGES],
        dimm_gb=[32, 64, 96, 128, 256],
    )


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
