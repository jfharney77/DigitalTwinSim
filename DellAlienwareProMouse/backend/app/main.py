"""FastAPI app: serves the Alienware Pro Wireless Gaming Mouse map, the
press trace at each report rate, Dell's figures and what they imply,
catalog, use cases, and narrated tour. All content is static data + a pure
engine, no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .claims import CLAIMS
from .engine import (
    ESTIMATE_NOTE,
    WIDTH_NOTE,
    figures,
    motion_table,
    rate_rows,
    simulate,
    simulate_scenario,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClaimsResponse,
    ClickResponse,
    MouseAnatomy,
    ScenarioInfo,
    UseCase,
)
from .scenarios import INTROS, SCENARIOS, scenario_infos
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Alienware Pro Wireless Gaming Mouse Inside",
    frontend_port=5330,
)


@app.get("/api/anatomy", response_model=MouseAnatomy)
def get_anatomy(level: int = Level) -> MouseAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/click", response_model=ClickResponse)
def get_click(level: int = Level, scenario: str | None = None) -> ClickResponse:
    """One press at 4 kHz wireless. ``?scenario=<id>`` plays the same press
    at another report rate (ids from ``/api/scenarios``)."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        title, intro = INTROS[scenario]
        trace = simulate_scenario(scenario)
    else:
        title, intro = INTRO_TITLE, INTRO
        trace = simulate()
    return leveled(
        ClickResponse(
            scenario=scenario,
            trace=trace,
            viz=VIZ,
            figures=figures(),
            rates=rate_rows(),
            motion=motion_table(),
            intro_title=title,
            intro=intro,
            estimate_note=ESTIMATE_NOTE,
            width_note=WIDTH_NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The other report rates the same press can be played at."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/claims", response_model=ClaimsResponse)
def get_claims(level: int = Level) -> ClaimsResponse:
    """Dell's figures and what each implies (``app/claims.py``)."""
    return leveled(CLAIMS, level)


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
