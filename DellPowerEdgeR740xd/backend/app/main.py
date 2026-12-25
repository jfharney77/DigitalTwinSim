"""FastAPI app for the R740xd twin: static data plus a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import ACT_PHASE, ACT_TITLE, INTRO, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ChassisAnatomy, PowerOnResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R740xd Inside",
    frontend_port=5315,
)

# Ask the twin a question: off unless ANTHROPIC_API_KEY is set.
mount_ask(
    app,
    twin="DellPowerEdgeR740xd",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level) -> PowerOnResponse:
    """The power-on and then this machine's own act, as one trace."""
    return leveled(PowerOnResponse(viz=VIZ, intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate()), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
