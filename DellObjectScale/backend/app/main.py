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
from .rebalance import plan as rebalance_plan
from .readtail import readtail
from .reclaim import reclaim_table
from .models import (
    CatalogCategory,
    ObjectAnatomy,
    ObjectResponse,
    ReadTailResponse,
    ReclaimResponse,
    UseCase,
)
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
        rebalance=rebalance_plan(),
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


# The read-tail panel's grid (DCI-138): built once, on first request, because
# it is the same for every caller and takes a fraction of a second.
_READTAIL: list[ReadTailResponse] = []


@app.get("/api/readtail", response_model=ReadTailResponse)
def get_readtail() -> ReadTailResponse:
    """p99 of a 12-wide read for every panel load and slowness setting, every
    option's load, and the 4 MB frame's plan. A design option the erasure
    code allows, not documented ObjectScale behaviour."""
    if not _READTAIL:
        _READTAIL.append(readtail())
    return _READTAIL[0]


@app.get("/api/reclaim", response_model=ReclaimResponse)
def get_reclaim() -> ReclaimResponse:
    """What deleting objects gives back (TI-130): every fraction, pattern and
    threshold the use-case card offers. Carries no leveled prose."""
    return reclaim_table()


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
