"""FastAPI app: serves the co-packaged-optics switch map, the light-path
trace, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LIGHTPATH_INTRO, LIGHTPATH_INTRO_TITLE
from .catalog import CATALOG
from .diagnosis import CAUSE_IDS, DIAGNOSIS
from .engine import ARITHMETIC, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DiagnosisResponse,
    LightpathResponse,
    ResiliencyResponse,
    RingLockResponse,
    Scenario,
    SwitchAnatomy,
    UseCase,
)
from .resiliency import RESILIENCY
from .ringlock import RING_LOCK
from .scenarios import HEALTHY, ONE_PORT_DARK, SCENARIO_TITLES, SCENARIOS, TRACES
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Co-Packaged Optics Switch",
    frontend_port=5274,
)


@app.get("/api/anatomy", response_model=SwitchAnatomy)
def get_anatomy(level: int = Level) -> SwitchAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/lightpath", response_model=LightpathResponse)
def get_lightpath(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    cause: str = Query("", description="one-port-dark only: a cause id from /api/diagnosis"),
) -> LightpathResponse:
    """The light-path trace. Without ``?scenario=`` this is the happy path,
    exactly as before; ``?scenario=laser-source-fails`` is the failure trace
    (``app/scenarios.py``), with that scenario's own landing prose."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    if cause:
        if scenario != ONE_PORT_DARK or cause not in CAUSE_IDS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown cause {cause!r} for {scenario!r}; see /api/diagnosis",
            )
        hunt = produce
        produce = lambda: hunt(cause)  # noqa: E731
    chosen = next(s for s in SCENARIOS if s.id == scenario)
    return leveled(
        LightpathResponse(
            trace=produce(),
            viz=VIZ,
            arithmetic=ARITHMETIC,
            intro_title=SCENARIO_TITLES.get(scenario, LIGHTPATH_INTRO_TITLE),
            intro=chosen.intro or LIGHTPATH_INTRO,
            scenario=scenario,
        ),
        level,
    )


@app.get("/api/diagnosis", response_model=DiagnosisResponse)
def get_diagnosis(level: int = Level) -> DiagnosisResponse:
    """The dark-port decision table, the causes the one-port-dark scenario can
    be given, and both builds' sequences (``app/diagnosis.py``)."""
    return leveled(DIAGNOSIS, level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the happy path first, each failure with the
    sources its behaviour rests on."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/resiliency", response_model=ResiliencyResponse)
def get_resiliency(level: int = Level) -> ResiliencyResponse:
    """NVIDIA's ten-times resiliency claim held against a stated model
    (``app/availability.py``): the estimated rates, the part counts, the
    result at the defaults and the break-even table."""
    return leveled(RESILIENCY, level)


@app.get("/api/ring-lock", response_model=RingLockResponse)
def get_ring_lock(level: int = Level) -> RingLockResponse:
    """Why liquid, asked of a micro-ring lock model (``app/ringlock.py``):
    three mechanisms against their limits for three rings, the sweep, and
    every constant with its range and source."""
    return leveled(RING_LOCK, level)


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
