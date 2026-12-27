"""FastAPI app for the Alienware 27 4K QD-OLED twin: static data and a pure
engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import CROSSOVER, FAST_BLUR_RATIO, PIXEL_RATIO, STILL_RATIO, link_rows, panel_rows, simulate
from .leveling import leveled, leveled_all
from .models import Anatomy, CatalogCategory, PanResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Alienware 27 4K QD-OLED", frontend_port=5329)


@app.get("/api/anatomy", response_model=Anatomy)
def get_anatomy(level: int = Level) -> Anatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pan", response_model=PanResponse)
def get_pan(level: int = Level) -> PanResponse:
    return leveled(
        PanResponse(
            trace=simulate(),
            viz=VIZ,
            panels=panel_rows(),
            links=link_rows(),
            crossover_mm_s=round(CROSSOVER, 3),
            fast_blur_ratio=round(FAST_BLUR_RATIO, 4),
            pixel_ratio=round(PIXEL_RATIO, 4),
            still_ratio=round(STILL_RATIO, 4),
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
