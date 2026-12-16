"""FastAPI app: serves the PowerEdge HS5610 anatomy, service-story trace,
configuration checks, catalog, use cases and narrated tour. All content is
static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SERVICE_INTRO, SERVICE_INTRO_TITLE
from .catalog import CATALOG
from .engine import PSU_FAILS, SCENARIO_IDS, balance, check, checks, policy_costs, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ConfigCheck,
    PsuResponse,
    ScenarioInfo,
    ServerAnatomy,
    ServiceResponse,
    UseCase,
)
from .scenarios import PSU_ASSUMPTIONS, PSU_INTRO, PSU_INTRO_TITLE, SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import PSU_VIZ, VIZ

app = make_app(
    title="Dell PowerEdge HS5610",
    frontend_port=5297,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/service", response_model=ServiceResponse | PsuResponse)
def get_service(
    level: int = Level, scenario: str | None = Query(None)
) -> ServiceResponse | PsuResponse:
    # Without ?scenario= (or with "baseline") this is the DIMM story, unchanged.
    if scenario is not None and scenario not in SCENARIO_IDS:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}")
    if scenario == PSU_FAILS:
        return leveled(
            PsuResponse(
                scenario=PSU_FAILS,
                trace=simulate(PSU_FAILS),
                viz=PSU_VIZ,
                policies=policy_costs(),
                assumptions=PSU_ASSUMPTIONS,
                intro_title=PSU_INTRO_TITLE,
                intro=PSU_INTRO,
            ),
            level,
        )
    return leveled(
        ServiceResponse(
            trace=simulate(),
            viz=VIZ,
            checks=checks(),
            balance=balance(),
            intro_title=SERVICE_INTRO_TITLE,
            intro=SERVICE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/check", response_model=ConfigCheck)
def get_check(
    build: str = Query("cold-aisle"),
    cma: bool = False,
    rear_cable: bool = Query(False, alias="rearCable"),
) -> ConfigCheck:
    """Whether Dell's rail article allows a configuration, with its reason."""
    if build not in ("rear-io", "cold-aisle"):
        raise HTTPException(status_code=404, detail=f"unknown build {build!r}")
    return check(build, cma=cma, rear_cable_without_blind_mate=rear_cable)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: pure data built at import (``app/tour.py``)."""
    return leveled(TOUR_RESPONSE, level)
