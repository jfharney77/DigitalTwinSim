"""FastAPI app: serves the MDA20 side elevation, the fitting trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine, no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import arm
from .anatomy import ANATOMY, SESSION_INTRO, SESSION_INTRO_TITLE
from .catalog import CATALOG
from .engine import DESK_NOTE, MECHANISM_NOTE, bounds, figures, fit_table, simulate
from .leveling import leveled, leveled_all
from .models import ArmAnatomy, CatalogCategory, MountResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Dual Monitor Arm MDA20 Inside",
    frontend_port=5320,
)


@app.get("/api/anatomy", response_model=ArmAnatomy)
def get_anatomy(level: int = Level) -> ArmAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/mount", response_model=MountResponse)
def get_mount(level: int = Level) -> MountResponse:
    return leveled(
        MountResponse(
            trace=simulate(),
            viz=VIZ,
            load_min_kg=arm.LOAD_MIN_KG,
            load_max_kg=arm.LOAD_MAX_KG,
            swing_deg=round(arm.swing_deg(), 3),
            figures=figures(),
            bounds=bounds(),
            fits=fit_table(),
            mechanism_note=MECHANISM_NOTE,
            desk_note=DESK_NOTE,
            intro_title=SESSION_INTRO_TITLE,
            intro=SESSION_INTRO,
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
