"""FastAPI app: serves the Z9964F-ON fabric map, fabric trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FABRIC_INTRO, FABRIC_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    ReliabilityResponse,
    ThermalResponse,
    UseCase,
)
from .reliability import RELIABILITY
from .thermal import thermal
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerSwitch Z9964F-ON Fabric",
    frontend_port=5225,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse)
def get_fabric(level: int = Level) -> FabricResponse:
    return leveled(
        FabricResponse(
            viz=VIZ, trace=simulate(),
            arithmetic=ARITHMETIC,
            intro_title=FABRIC_INTRO_TITLE,
            intro=FABRIC_INTRO,
        ),
        level,
    )


_THERMAL = thermal()


@app.get("/api/thermal", response_model=ThermalResponse)
def get_thermal() -> ThermalResponse:
    """How hot the 64 optics run and what the fan wall pays, by inlet
    temperature and airflow direction (DCI-158). Served apart from
    /api/fabric so the trace response keeps its size."""
    return _THERMAL


@app.get("/api/reliability", response_model=ReliabilityResponse)
def get_reliability(level: int = Level) -> ReliabilityResponse:
    """The fabric's part counts read as failures and blast radii (TI-063).
    Served apart from /api/fabric so the trace stays as it was."""
    return leveled(RELIABILITY, level)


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
