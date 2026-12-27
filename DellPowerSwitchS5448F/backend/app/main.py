"""FastAPI app: serves the S5448F-ON rack map, the pair trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PAIR_INTRO, PAIR_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    PairScenarioResponse,
    ScenarioInfo,
    UseCase,
)
from .plan import KAPPA, READINESS_LOG_SD, READINESS_MEDIAN_S, PlanResponse
from .plan import answer as plan_answer
from .scenarios import SCENARIOS, SIMULATE, UPGRADE_ID, build_choices
from .tour import TOUR_RESPONSE
from .viz import SCENARIO_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerSwitch S5448F-ON Leaf Pair",
    frontend_port=5255,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pair", response_model=FabricResponse | PairScenarioResponse)
def get_pair(
    level: int = Level, scenario: str = UPGRADE_ID
) -> FabricResponse | PairScenarioResponse:
    """The trace. With no ``scenario`` (or ``upgrade``) this is the upgrade
    trace exactly as before; the failure traces carry the extra link fields."""
    if scenario == UPGRADE_ID:
        return leveled(
            FabricResponse(
                trace=simulate(),
                viz=VIZ,
                arithmetic=ARITHMETIC,
                intro_title=PAIR_INTRO_TITLE,
                intro=PAIR_INTRO,
            ),
            level,
        )
    if scenario in SIMULATE:
        info = next(s for s in SCENARIOS if s.id == scenario)
        return leveled(
            PairScenarioResponse(
                scenario=info,
                trace=SIMULATE[scenario](),
                viz=SCENARIO_VIZ,
                arithmetic=ARITHMETIC,
                intro_title=info.name,
                intro=info.summary,
                builds=build_choices(),
            ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the upgrade and the two failures."""
    return leveled_all(SCENARIOS, level)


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


@app.get("/api/plan", response_model=PlanResponse)
def get_plan(
    level: int = Level,
    kappa: float = Query(KAPPA, ge=1, le=1000),
    median: float = Query(READINESS_MEDIAN_S, ge=1, le=600),
    logsd: float = Query(READINESS_LOG_SD, ge=0.05, le=2),
) -> PlanResponse:
    """DCI-378, opt-in: the delay-restore and the hour for the leaf upgrade.

    Every hour's best timer and cost beside Dell's 90 s. The trace does not
    read this; ``kappa``, ``median`` and ``logsd`` are the estimates the
    answer turns on."""
    return leveled(plan_answer(kappa, median, logsd), level)
