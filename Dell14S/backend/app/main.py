"""FastAPI app for the Dell 14S and 16S twin. Static data and a pure engine."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .compare import compare
from .engine import DEFAULT_CONFIG, CONFIGS, simulate
from .leveling import leveled, leveled_all
from .mix import MIX_RESPONSE
from .models import (
    CatalogCategory, CompareResponse, DayResponse, LaptopAnatomy, MixResponse,
    UseCase,
)
from .profiles import BATTERY_WH
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell 14S and 16S", frontend_port=5316)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(level: int = Level, config: str = DEFAULT_CONFIG) -> DayResponse:
    """One day unplugged on ``machine-processor-panel-nits``."""
    if config not in CONFIGS:
        raise HTTPException(status_code=404, detail=f"unknown configuration {config!r}")
    return leveled(
        DayResponse(
            viz=VIZ, trace=simulate(config), config=config, battery_wh=BATTERY_WH,
            intro_title=DAY_INTRO_TITLE, intro=DAY_INTRO,
        ),
        level,
    )


@app.get("/api/claims", response_model=CompareResponse)
def get_claims(level: int = Level) -> CompareResponse:
    """Dell's six claims as watts, their configurations, and the residuals."""
    return leveled(compare(), level)


@app.get("/api/mix", response_model=MixResponse)
def get_mix(level: int = Level) -> MixResponse:
    """Each workload's watts and hours, per laptop and screen, to mix."""
    return leveled(MIX_RESPONSE, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
