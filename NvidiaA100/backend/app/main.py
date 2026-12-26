"""FastAPI app: serves the A100 anatomy, the one-matmul trace, any matmul
run both ways, the options, the catalog, use cases and the tour. Static data
plus a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import KS, NS, SIGNS, run, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChipAnatomy,
    MatmulRequest,
    MatmulResponse,
    MatmulResult,
    Options,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA A100",
    frontend_port=5350,
)

OPTIONS = Options(ks=list(KS), signs=list(SIGNS), ns=list(NS), default=MatmulRequest())


@app.get("/api/anatomy", response_model=ChipAnatomy)
def get_anatomy(level: int = Level) -> ChipAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/matmul", response_model=MatmulResponse)
def get_matmul(level: int = Level) -> MatmulResponse:
    """The story trace: one FP32 matmul, the FP32 cores, then TF32, then who decides."""
    return leveled(MatmulResponse(trace=simulate(), viz=VIZ, intro_title=INTRO_TITLE, intro=INTRO), level)


@app.post("/api/run", response_model=MatmulResult)
def post_run(req: MatmulRequest) -> MatmulResult:
    """Any matmul from the options, both ways, with the error computed exactly.
    A value ``GET /api/options`` does not list is a 404."""
    try:
        return run(req)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"unknown value {e}; see /api/options") from None


@app.get("/api/options", response_model=Options)
def get_options() -> Options:
    return OPTIONS


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
