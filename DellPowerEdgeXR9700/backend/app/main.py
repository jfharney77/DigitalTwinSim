"""FastAPI app: serves the XR9700 anatomy, thermal trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE, WEATHER_NOTE
from .catalog import CATALOG
from .coldstart import HEATER_W, coldstart
from .engine import simulate, weather_replay
from .leveling import leveled, leveled_all
from .models import (BoxAnatomy, CatalogCategory, ColdStartResponse,
                     PowerOnResponse, PumpStopResponse, UseCase, WeatherResponse)
from .pumpstop import pump_stop
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XR9700 Inside",
    frontend_port=5237,
)


@app.get("/api/anatomy", response_model=BoxAnatomy)
def get_anatomy(level: int = Level) -> BoxAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level) -> PowerOnResponse:
    return leveled(
        PowerOnResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
            weather_note=WEATHER_NOTE,
        ),
        level,
    )


@app.get("/api/weather", response_model=WeatherResponse)
def get_weather(
    paint: Literal["white", "gray", "dark"] = "gray",
    orientation: Literal["ew", "ns"] = "ew",
    wind: Literal["calm", "breeze", "windy"] = "breeze",
) -> WeatherResponse:
    """The ``weather`` scenario: the hot step replayed with the installer's
    levers moved. Numbers only, so it takes no reading level."""
    return weather_replay(paint, orientation, wind)


@app.get("/api/coldstart", response_model=ColdStartResponse)
def get_coldstart(
    leak: float = Query(0.0, ge=0, le=20),
    ambient: float = Query(-40.0, ge=-40, le=0),
    heater: int = Query(HEATER_W, ge=0, le=300),
    level: int = Level,
) -> ColdStartResponse:
    """The ``coldstart`` scenario: the preheat with a leak from the warmed
    mass to the shell, in W/K."""
    return leveled(coldstart(leak, ambient, heater), level)


@app.get("/api/pumpstop", response_model=PumpStopResponse)
def get_pumpstop(
    phase: Literal["load", "hotday", "evening"] = "hotday",
    level: int = Level,
) -> PumpStopResponse:
    """The ``pump-stop`` scenario: a step replayed with the loop stopped."""
    return leveled(pump_stop(phase), level)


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
