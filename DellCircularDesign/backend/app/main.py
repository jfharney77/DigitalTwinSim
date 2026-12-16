"""FastAPI app: serves the circular-design lifecycle map, material trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import engine, levers, materials
from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    LeverRequest,
    Levers,
    LifecycleMap,
    MaterialLedger,
    MaterialResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Circular Design Inside",
    frontend_port=5197,
)


@app.get("/api/anatomy", response_model=LifecycleMap)
def get_anatomy(level: int = Level) -> LifecycleMap:
    return leveled(ANATOMY, level)


@app.get("/api/lifecycle", response_model=MaterialResponse)
def get_lifecycle(level: int = Level) -> MaterialResponse:
    return leveled(MaterialResponse(trace=simulate(), viz=VIZ), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)


@app.get("/api/materials", response_model=MaterialLedger)
def get_materials(level: int = Level) -> MaterialLedger:
    """The trace's 10,000 kg split by material (TI-047). Additive: the trace
    is untouched."""
    return leveled(materials.build(), level)


def _levers(repaired: float, second: float, yield_: float, level: int) -> Levers:
    return leveled(
        levers.build(
            mass_kg=engine.COHORT_MASS_KG,
            devices=engine.COHORT_DEVICES,
            reused_kg=engine.REUSED_KG,
            reclaimed_kg=engine.RECLAIMED_KG,
            first_share=engine.FIRST_PASS_RECYCLED_PERCENT / 100,
            unrepaired_years=engine.UNREPAIRED_SERVICE_YEARS,
            repaired_years=repaired,
            second_life_years=second,
            feedstock_yield=yield_,
        ),
        level,
    )


@app.get("/api/levers", response_model=Levers)
def get_levers(
    level: int = Level,
    repairedYears: float = Query(7, ge=4, le=12),
    secondLifeYears: float = Query(levers.SECOND_LIFE_YEARS, ge=0, le=8),
    feedstockYield: float = Query(levers.FEEDSTOCK_YIELD, ge=0, le=1),
) -> Levers:
    """Virgin material per device-year, lever by lever (DCI-200). Additive:
    the trace is untouched."""
    return _levers(repairedYears, secondLifeYears, feedstockYield, level)


@app.post("/api/levers", response_model=Levers)
def post_levers(req: LeverRequest) -> Levers:
    """The same table for the panel's sliders. A POST so the hosted build can
    answer any slider position with this code."""
    return _levers(req.repaired_years, req.second_life_years, req.feedstock_yield, req.level)
