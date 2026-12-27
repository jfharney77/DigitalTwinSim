"""FastAPI app: serves the Pro Max Plus inference-path map, the inference
trace, catalog, and use cases. All content is static data + a pure engine —
no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .context import CONTEXT_RESPONSE
from .engine import simulate
from .fit import FIT_RESPONSE
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ContextResponse,
    DeviceAnatomy,
    FitResponse,
    InferenceResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Max Plus Inside",
    frontend_port=5186,
)


@app.get("/api/anatomy", response_model=DeviceAnatomy)
def get_anatomy(level: int = Level) -> DeviceAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/inference", response_model=InferenceResponse)
def get_inference(level: int = Level) -> InferenceResponse:
    return leveled(InferenceResponse(viz=VIZ, trace=simulate()), level)


@app.get("/api/context", response_model=ContextResponse)
def get_context(level: int = Level) -> ContextResponse:
    """How much context fits beside the weights (DCI-164). Not the trace."""
    return leveled(CONTEXT_RESPONSE, level)


@app.get("/api/fit", response_model=FitResponse)
def get_fit(level: int = Level) -> FitResponse:
    """Size per weight against the card's 64 GB (TI-015). Not the trace."""
    return leveled(FIT_RESPONSE, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: beats, camera boxes, layers and trace cursors."""
    return leveled(TOUR_RESPONSE, level)
