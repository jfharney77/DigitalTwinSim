"""FastAPI app: serves the Jetson Orin Nano Super map, the power-mode trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, MODE_INTRO, MODE_INTRO_TITLE
from .catalog import CATALOG
from .decode import decode_report
from .engine import MEMORY_TOTAL_GB, THROTTLE_TRIP_C, mode_table, rate_roof
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DecodeReport,
    KitAnatomy,
    PowerModeResponse,
    Scenario,
    UseCase,
)
from .scenarios import HEALTHY, SCENARIOS, TRACES
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

#: Built once: the report is a pure function of constants.
DECODE_REPORT = decode_report()

app = make_app(
    title="NVIDIA Jetson Orin Nano Super Inside",
    frontend_port=5269,
)


@app.get("/api/anatomy", response_model=KitAnatomy)
def get_anatomy(level: int = Level) -> KitAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/powermode", response_model=PowerModeResponse)
def get_powermode(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
) -> PowerModeResponse:
    """The power-mode trace. Without ``?scenario=`` this is the healthy
    session, exactly as before; ``?scenario=model-does-not-fit`` is the
    failure trace."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        PowerModeResponse(
            trace=produce(),
            viz=VIZ,
            modes=mode_table(),
            memory_total_gb=MEMORY_TOTAL_GB,
            throttle_trip_c=THROTTLE_TRIP_C,
            intro_title=MODE_INTRO_TITLE,
            intro=MODE_INTRO,
            scenario=scenario,
            rate_roof=rate_roof() if scenario == HEALTHY else None,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, healthy first, the failure with its sources."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/decode", response_model=DecodeReport)
def get_decode(level: int = Level) -> DecodeReport:
    """Where a token's time goes (``app/decode.py``): a second reading of
    the 25 W rate, beside the trace's line. No trace number comes from it."""
    return leveled(DECODE_REPORT, level)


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
