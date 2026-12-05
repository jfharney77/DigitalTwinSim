"""FastAPI app: serves the ObjectScale object-path map, the object trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OBJECT_INTRO, OBJECT_INTRO_TITLE
from .catalog import CATALOG
from .engine import KEY, KEY_ROWS, QUESTION, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ObjectAnatomy, ObjectResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell ObjectScale",
    frontend_port=5191,
)


def object_response() -> ObjectResponse:
    return ObjectResponse(
        viz=VIZ, trace=simulate(),
        keys=KEY_ROWS,
        key=KEY,
        question=QUESTION,
        intro_title=OBJECT_INTRO_TITLE,
        intro=OBJECT_INTRO,
    )


@app.get("/api/anatomy", response_model=ObjectAnatomy)
def get_anatomy(level: int = Level) -> ObjectAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/object", response_model=ObjectResponse)
def get_object(level: int = Level) -> ObjectResponse:
    return leveled(object_response(), level)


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
