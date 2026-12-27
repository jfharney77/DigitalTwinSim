"""FastAPI app: serves the T360 tower anatomy, the office's decision trace,
catalog, use cases, and narrated tour. Static data and a pure engine."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import CATEGORIES, CONFLICTS, MARGIN_CAPTION, build_rows, simulate, supply_rows
from .leveling import leveled, leveled_all
from .models import CatalogCategory, TowerAnatomy, TowerResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge T360",
    frontend_port=5314,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/office", response_model=TowerResponse)
def get_office(level: int = Level) -> TowerResponse:
    return leveled(
        TowerResponse(
            trace=simulate(),
            intro_title=DAY_INTRO_TITLE,
            intro=DAY_INTRO,
            categories=CATEGORIES,
            builds=build_rows(),
            supplies=supply_rows(),
            conflicts=CONFLICTS,
            margin_caption=MARGIN_CAPTION,
            viz=VIZ,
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
    """The narrated tour. Pure data built once at import."""
    return leveled(TOUR_RESPONSE, level)
