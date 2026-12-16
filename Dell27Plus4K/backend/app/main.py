"""FastAPI app for the Dell 27 Plus 4K Monitor twin: static data and a pure
engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .chroma import CHROMA
from .engine import frl_table, max_clock_8bit_mhz, mode_table, simulate, timing_table
from .leveling import leveled, leveled_all
from .linkfit import DP14_HBR3_GBPS
from .models import CatalogCategory, ChromaResponse, LinkAnatomy, LinkResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell 27 Plus 4K Monitor", frontend_port=5318)


@app.get("/api/anatomy", response_model=LinkAnatomy)
def get_anatomy(level: int = Level) -> LinkAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/link", response_model=LinkResponse)
def get_link(level: int = Level) -> LinkResponse:
    return leveled(
        LinkResponse(
            trace=simulate(),
            viz=VIZ,
            dp14_gbps=DP14_HBR3_GBPS,
            modes=mode_table(),
            timings=timing_table(),
            frl_rates=frl_table(),
            max_clock_8bit_mhz=max_clock_8bit_mhz(),
            intro_title=INTRO_TITLE,
            intro=INTRO,
        ),
        level,
    )


@app.get("/api/chroma", response_model=ChromaResponse)
def get_chroma(level: int = Level) -> ChromaResponse:
    return leveled(CHROMA, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
