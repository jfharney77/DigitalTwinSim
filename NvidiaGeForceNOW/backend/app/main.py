"""FastAPI app: serves the GeForce NOW map, the stream trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, STREAM_INTRO, STREAM_INTRO_TITLE
from .catalog import CATALOG
from .datacap import ALLOWANCE_HOURS, DEFAULT_CAP_GB, DEFAULT_OTHER_GB, datacap_response
from .engine import arithmetic
from .jitter import PATHS, jitter_response
from .leveling import leveled, leveled_all
from .models import DataCapResponse, JitterResponse, RateControlResponse
from .ratecontrol import ratecontrol_response
from .models import CatalogCategory, Scenario, StackAnatomy, StreamResponse, UseCase
from .scenarios import HEALTHY, SCENARIOS, TRACES
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA GeForce NOW Inside",
    frontend_port=5281,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/stream", response_model=StreamResponse)
def get_stream(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
) -> StreamResponse:
    """The stream trace. Without ``?scenario=`` this is the happy path,
    exactly as before; ``?scenario=path-collapses`` is the failure trace."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    chosen = next(s for s in SCENARIOS if s.id == scenario)
    return leveled(
        StreamResponse(
            trace=produce(),
            scenario=scenario,
            viz=VIZ,
            arithmetic=arithmetic(),
            intro_title=chosen.intro_title or STREAM_INTRO_TITLE,
            intro=chosen.intro or STREAM_INTRO,
        ),
        level,
    )


@app.get("/api/jitter", response_model=JitterResponse)
def get_jitter(
    level: int = Level,
    path: str = Query("none", description="none, wired or wifi-busy"),
) -> JitterResponse:
    """The receiver's jitter buffer sized from the path (DCI-140): the sizing
    table, the degrade window's jitter terms, the adaptive estimator on a
    seeded series, and the happy path run with this path's buffer.
    ``/api/stream`` is unchanged; ``path=none`` here is the same trace."""
    if path not in PATHS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown path {path!r}; one of {', '.join(PATHS)}",
        )
    return leveled(jitter_response(path), level)


@app.get("/api/ratecontrol", response_model=RateControlResponse)
def get_ratecontrol(level: int = Level) -> RateControlResponse:
    """A rate controller for the stream on a path that changes (DCI-308):
    detect the drop from queue delay, back off below the measured capacity,
    climb back in bounded steps. Lag, jitter and every setting are estimates
    or choices; ``/api/stream`` is unchanged."""
    return leveled(ratecontrol_response(), level)


@app.get("/api/datacap", response_model=DataCapResponse)
def get_datacap(
    level: int = Level,
    hours: float = Query(ALLOWANCE_HOURS, ge=0, le=744, description="Hours played in the month"),
    capGb: float = Query(DEFAULT_CAP_GB, ge=0, le=1_000_000, description="The connection's monthly data cap"),
    otherGb: float = Query(DEFAULT_OTHER_GB, ge=0, le=1_000_000, description="The household's other use"),
) -> DataCapResponse:
    """The month's data by stream rung against a cap (TI-073). Bitrates are
    illustrative; the cap is the reader's input."""
    return leveled(datacap_response(hours, capGb, otherGb), level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the happy path first, the failure with its sources."""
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
