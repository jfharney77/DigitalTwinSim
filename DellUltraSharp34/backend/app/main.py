"""FastAPI app for the Dell UltraSharp 34 Thunderbolt Hub Monitor twin: static data and
a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import guide_table, model_pick, power_ledger, simulate, stream_table
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ChainResponse, LinkAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell UltraSharp 34 Thunderbolt Hub Monitor", frontend_port=5341)


@app.get("/api/anatomy", response_model=LinkAnatomy)
def get_anatomy(level: int = Level) -> LinkAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/chain", response_model=ChainResponse)
def get_chain(level: int = Level) -> ChainResponse:
    return leveled(
        ChainResponse(
            trace=simulate(),
            viz=VIZ,
            guide=guide_table(),
            streams=stream_table(),
            model=model_pick(),
            power=power_ledger(),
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
