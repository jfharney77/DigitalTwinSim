"""FastAPI app for the Dell UltraSharp 32 6K Monitor twin: static data and
a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import distances, link_table, panel_table, scaling, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ChairResponse, LinkAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell UltraSharp 32 6K Monitor", frontend_port=5338)


@app.get("/api/anatomy", response_model=LinkAnatomy)
def get_anatomy(level: int = Level) -> LinkAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/chair", response_model=ChairResponse)
def get_chair(level: int = Level) -> ChairResponse:
    return leveled(
        ChairResponse(
            trace=simulate(),
            viz=VIZ,
            panels=panel_table(),
            links=link_table(),
            scaling=scaling(),
            distances=distances(),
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
