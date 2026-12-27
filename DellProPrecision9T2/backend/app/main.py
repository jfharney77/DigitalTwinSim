"""FastAPI app: serves the Pro Precision 9 T2 anatomy, power-budget trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BUDGET_INTRO, BUDGET_INTRO_TITLE
from .budget import REST_W, menu_check, second_card_by_processor, unlisted_check, why_rows
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import BudgetResponse, CatalogCategory, TowerAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro Precision 9 T2 Inside",
    frontend_port=5324,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/budget", response_model=BudgetResponse)
def get_budget(level: int = Level) -> BudgetResponse:
    return leveled(
        BudgetResponse(
            trace=simulate(),
            viz=VIZ,
            why=why_rows(),
            menu=[*menu_check(), unlisted_check()],
            second_card=second_card_by_processor(),
            rest_allowance_watts=REST_W,
            intro_title=BUDGET_INTRO_TITLE,
            intro=BUDGET_INTRO,
        ),
        level,
    )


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
