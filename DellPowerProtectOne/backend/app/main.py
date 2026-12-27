"""FastAPI app: serves the PowerProtect One platform map, policy trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POLICY_INTRO, POLICY_INTRO_TITLE
from .catalog import CATALOG
from .engine import SEAMS, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, PlatformAnatomy, PolicyResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerProtect One Control Plane",
    frontend_port=5230,
)


@app.get("/api/anatomy", response_model=PlatformAnatomy)
def get_anatomy(level: int = Level) -> PlatformAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/policy", response_model=PolicyResponse)
def get_policy(level: int = Level) -> PolicyResponse:
    return leveled(
        PolicyResponse(
            trace=simulate(),
            viz=VIZ,
            seams=list(SEAMS),
            intro_title=POLICY_INTRO_TITLE,
            intro=POLICY_INTRO,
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


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)
