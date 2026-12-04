"""FastAPI app: serves the NVIDIA Reflex click-to-photon map, the click trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CLICK_INTRO, CLICK_INTRO_TITLE
from .catalog import CATALOG
from .engine import mode_rows, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ClickResponse, PipelineAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Reflex Inside",
    frontend_port=5280,
)


def click_response() -> ClickResponse:
    trace = simulate()
    last = trace[-1]
    return ClickResponse(
        trace=trace,
        viz=VIZ,
        end_to_end_ms=last.click_age_ms,
        cf_end_to_end_ms=last.cf_click_age_ms,
        saved_ms=last.cf_click_age_ms - last.click_age_ms,
        modes=mode_rows(),
        intro_title=CLICK_INTRO_TITLE,
        intro=CLICK_INTRO,
    )


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/click", response_model=ClickResponse)
def get_click(level: int = Level) -> ClickResponse:
    return leveled(click_response(), level)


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
