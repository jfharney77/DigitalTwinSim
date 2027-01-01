"""FastAPI app for the Data Domain low-bandwidth optimization twin: static data plus a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import respond, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, IdeaAnatomy, IdeaResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES

app = make_app(
    title="Data Domain low-bandwidth optimization",
    frontend_port=5566,
)

# Ask the twin a question: off unless ANTHROPIC_API_KEY is set.
mount_ask(
    app,
    twin="DellDataDomainLowBandwidth",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=IdeaAnatomy)
def get_anatomy(level: int = Level) -> IdeaAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/only-the-word", response_model=IdeaResponse)
def get_only_the_word(level: int = Level) -> IdeaResponse:
    """The trace, its ledger, and the reader's what-if table."""
    return leveled(respond(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
