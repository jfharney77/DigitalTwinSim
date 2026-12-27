"""FastAPI app: serves the PERC H975i block map, the write trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, WRITE_INTRO, WRITE_INTRO_TITLE
from .catalog import CATALOG
from .engine import WRITE_KIB, energy_budget, policy_outcomes, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ControllerAnatomy, UseCase, WriteResponse
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell PERC H975i Inside",
    frontend_port=5246,
)


@app.get("/api/anatomy", response_model=ControllerAnatomy)
def get_anatomy(level: int = Level) -> ControllerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/write", response_model=WriteResponse)
def get_write(level: int = Level) -> WriteResponse:
    return leveled(
        WriteResponse(
            trace=simulate(),
            viz=VIZ,
            write_kib=WRITE_KIB,
            energy=energy_budget(),
            policies=policy_outcomes(),
            intro_title=WRITE_INTRO_TITLE,
            intro=WRITE_INTRO,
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
