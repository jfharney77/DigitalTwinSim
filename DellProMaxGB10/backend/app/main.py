"""FastAPI app: serves the Pro Max with GB10 pair anatomy, pairing trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PAIR_INTRO, PAIR_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, PairAnatomy, PairResponse, SplitChoiceResponse, UseCase
from .split import split_choice
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Max with GB10 Inside",
    frontend_port=5241,
)


@app.get("/api/anatomy", response_model=PairAnatomy)
def get_anatomy(level: int = Level) -> PairAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pair", response_model=PairResponse)
def get_pair(level: int = Level) -> PairResponse:
    return leveled(
        PairResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=PAIR_INTRO_TITLE,
            intro=PAIR_INTRO,
        ),
        level,
    )


@app.get("/api/split", response_model=SplitChoiceResponse)
def get_split(level: int = Level) -> SplitChoiceResponse:
    """Split by tensor or by layer (DCI-145): the same model run three more
    ways beside the trace's one. Opt-in; ``/api/pair`` is unchanged."""
    return leveled(split_choice(), level)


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
