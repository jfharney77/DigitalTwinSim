"""FastAPI app for the Dell UltraSharp 49 Curved USB-C Hub Monitor twin: static data and a pure
engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import ETHERNET_PORT_GBPS, clock_table, settings_table, simulate
from .leveling import leveled, leveled_all
from .link import USB2_PRACTICAL_GBPS, USB2_SIGNALLING_GBPS
from .models import CatalogCategory, LinkAnatomy, LinkResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell UltraSharp 49 Curved USB-C Hub Monitor", frontend_port=5327)


@app.get("/api/anatomy", response_model=LinkAnatomy)
def get_anatomy(level: int = Level) -> LinkAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/link", response_model=LinkResponse)
def get_link(level: int = Level) -> LinkResponse:
    return leveled(
        LinkResponse(
            trace=simulate(),
            viz=VIZ,
            settings=settings_table(),
            clocks=clock_table(),
            usb2_estimate_gbps=USB2_PRACTICAL_GBPS,
            usb2_signalling_gbps=USB2_SIGNALLING_GBPS,
            ethernet_port_gbps=ETHERNET_PORT_GBPS,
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
