"""FastAPI app: the Pro Max Slim anatomy, trace, turbo curve, catalog, use
cases and tour. Static data and a pure engine; no state."""

from __future__ import annotations

from typing import Literal

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse
from twinkit.turbo import TurboResponse

from .anatomy import ANATOMY, BUDGET_INTRO, BUDGET_INTRO_TITLE
from .catalog import CATALOG
from .engine import CPU_RAIL, FITTED_COOLER, build_summary, matrix, simulate
from .leveling import leveled, leveled_all
from .models import BudgetResponse, CatalogCategory, TowerAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .turbo import turbo_response
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro Max Slim Inside",
    frontend_port=5317,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/budget", response_model=BudgetResponse)
def get_budget(
    cooler: Literal["125", "65"] = FITTED_COOLER,
    rail: Literal["one-rail", "two-rail"] = CPU_RAIL,
    level: int = Level,
) -> BudgetResponse:
    """The power trace under one choice of cooler and processor rail feed."""
    return leveled(
        BudgetResponse(
            trace=simulate(cooler, rail),
            viz=VIZ,
            cooler=cooler,
            rail=rail,
            matrix=matrix(),
            summary=build_summary(),
            intro_title=BUDGET_INTRO_TITLE,
            intro=BUDGET_INTRO,
        ),
        level,
    )


@app.get("/api/turbo", response_model=TurboResponse)
def get_turbo(level: int = Level) -> TurboResponse:
    return leveled(turbo_response(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
