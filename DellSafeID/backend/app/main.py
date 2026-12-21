"""FastAPI app: serves the SafeID credential map, the sign-in trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SAFEID_INTRO, SAFEID_INTRO_TITLE
from .biometrics_panel import BIOMETRICS
from .catalog import CATALOG
from .engine import HOST_DRIVE_GB, HOST_MEMORY_GB, design_rows, simulate
from .leveling import leveled, leveled_all
from .models import BiometricsResponse, CatalogCategory, RetireResponse, SafeIdAnatomy, SignInResponse, UseCase
from .retire import UnknownAction, apply, parse_actions
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell SafeID with ControlVault Inside",
    frontend_port=5261,
)


@app.get("/api/anatomy", response_model=SafeIdAnatomy)
def get_anatomy(level: int = Level) -> SafeIdAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/signin", response_model=SignInResponse)
def get_signin(level: int = Level) -> SignInResponse:
    return leveled(
        SignInResponse(
            trace=simulate(),
            viz=VIZ,
            designs=design_rows(),
            host_memory_gb=HOST_MEMORY_GB,
            host_drive_gb=HOST_DRIVE_GB,
            intro_title=SAFEID_INTRO_TITLE,
            intro=SAFEID_INTRO,
        ),
        level,
    )


@app.get("/api/retire", response_model=RetireResponse)
def get_retire(actions: str = "", level: int = Level) -> RetireResponse:
    """What the laptop still holds after the chosen retirement actions, a
    comma-separated list. Pure data over the trace's last step
    (``app/retire.py``); an unknown action id is a 404."""
    try:
        chosen = parse_actions(actions)
    except UnknownAction as e:
        raise HTTPException(status_code=404, detail=f"unknown action: {e}") from e
    return leveled(apply(chosen), level)


@app.get("/api/biometrics", response_model=BiometricsResponse)
def get_biometrics(level: int = Level) -> BiometricsResponse:
    """Fingers, tries and the false-accept budget (DCI-290): Microsoft's reader
    limits, a stranger's odds, the PIN beside them, and a fleet's day."""
    return leveled(BIOMETRICS, level)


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
