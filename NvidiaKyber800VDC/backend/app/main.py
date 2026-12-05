"""FastAPI app: serves the 800 VDC power-path anatomy, the energisation
trace with both ledgers, the catalog, use cases and the narrated tour. All
content is static data plus a pure engine; there is no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BUS_VOLTS, CF_BUS_VOLTS, PATH_INTRO, PATH_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    RATED_BUSBAR_WATTS,
    STAGES_54,
    STAGES_800,
    arithmetic,
    ledger,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    PathAnatomy,
    PowerPathResponse,
    ScenarioInfo,
    ScenarioPowerPathResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_rectifier_trips,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FAILURE_VIZ, VIZ

app = make_app(
    title="NVIDIA 800 VDC and Kyber Inside",
    frontend_port=5276,
)


@app.get("/api/anatomy", response_model=PathAnatomy)
def get_anatomy(level: int = Level) -> PathAnatomy:
    return leveled(ANATOMY, level)


def _response(cls, **extra):
    return cls(
        ledger=ledger(RATED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS),
        cf_ledger=ledger(RATED_BUSBAR_WATTS, STAGES_54, CF_BUS_VOLTS),
        arithmetic=arithmetic(),
        intro_title=PATH_INTRO_TITLE,
        intro=PATH_INTRO,
        **extra,
    )


@app.get("/api/powerpath", response_model=PowerPathResponse | ScenarioPowerPathResponse)
def get_powerpath(
    level: int = Level, scenario: str = DEFAULT_ID
) -> PowerPathResponse | ScenarioPowerPathResponse:
    """The trace. With no ``scenario`` (or ``energise``) this is the
    energisation exactly as before; ``?scenario=rectifier-trips`` serves the
    failure trace, whose states carry the extra failure fields. The two
    ledger tables stay at the rated megawatt in both."""
    if scenario == DEFAULT_ID:
        return leveled(_response(PowerPathResponse, trace=simulate(), viz=VIZ), level)
    if scenario == SCENARIO_ID:
        return leveled(
            _response(
                ScenarioPowerPathResponse,
                scenario=SCENARIO,
                trace=simulate_rectifier_trips(),
                viz=FAILURE_VIZ,
            ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the energisation and its failure."""
    return leveled_all(SCENARIOS, level)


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
