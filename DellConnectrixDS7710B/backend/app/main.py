"""FastAPI app: serves the DS-7710B two-fabric map, the fabric trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FABRIC_INTRO, FABRIC_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, FabricAnatomy, FabricResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Connectrix DS-7710B Two Fabrics",
    frontend_port=5303,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse)
def get_fabric(level: int = Level) -> FabricResponse:
    return leveled(
        FabricResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=ARITHMETIC,
            intro_title=FABRIC_INTRO_TITLE,
            intro=FABRIC_INTRO,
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
    """The narrated tour: steps, the region-to-layer map, and the map bounds."""
    return leveled(TOUR_RESPONSE, level)
