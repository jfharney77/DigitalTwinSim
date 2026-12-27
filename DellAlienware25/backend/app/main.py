"""FastAPI app for the Alienware 25 320Hz Gaming Monitor twin: static data and
a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import limits, mode_table, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, LinkAnatomy, LinkResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Alienware 25 320Hz Gaming Monitor", frontend_port=5331)


@app.get("/api/anatomy", response_model=LinkAnatomy)
def get_anatomy(level: int = Level) -> LinkAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/link", response_model=LinkResponse)
def get_link(level: int = Level) -> LinkResponse:
    return leveled(
        LinkResponse(
            trace=simulate(),
            viz=VIZ,
            modes=mode_table(),
            limits=limits(),
            intro_title=INTRO_TITLE,
            intro=INTRO,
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
    return leveled(TOUR_RESPONSE, level)
