"""FastAPI app: serves the IGX board anatomy, the frame-and-stop trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FRAME_INTRO, FRAME_INTRO_TITLE
from .catalog import CATALOG
from .engine import FRAME_LEDGER, STOP_LATENCY_MS, STOP_LEDGER, simulate
from .leveling import leveled, leveled_all
from .motion import DEFAULT_MACHINE, machines_response, motion
from .models import (
    BoardAnatomy,
    CatalogCategory,
    FrameResponse,
    ScenarioInfo,
    MachinesResponse,
    SilentResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .smcusilent import (
    DEFAULT,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    SILENT_STOP_LEDGER,
    SILENT_STOP_MS,
    simulate_smcu_silent,
)
from .viz import SILENT_VIZ, VIZ

app = make_app(
    title="NVIDIA IGX Inside",
    frontend_port=5271,
)


@app.get("/api/anatomy", response_model=BoardAnatomy)
def get_anatomy(level: int = Level) -> BoardAnatomy:
    return leveled(ANATOMY, level)


def frame_response() -> FrameResponse:
    return FrameResponse(
        trace=simulate(),
        viz=VIZ,
        frame_ledger=FRAME_LEDGER,
        stop_ledger=STOP_LEDGER,
        motion=motion(DEFAULT_MACHINE, STOP_LATENCY_MS),
        intro_title=FRAME_INTRO_TITLE,
        intro=FRAME_INTRO,
    )


def silent_response() -> SilentResponse:
    return SilentResponse(
        scenario=SCENARIO,
        trace=simulate_smcu_silent(),
        viz=SILENT_VIZ,
        frame_ledger=FRAME_LEDGER,
        stop_ledger=SILENT_STOP_LEDGER,
        motion=motion(DEFAULT_MACHINE, SILENT_STOP_MS),
        intro_title=FRAME_INTRO_TITLE,
        intro=FRAME_INTRO,
    )


@app.get("/api/frame", response_model=FrameResponse | SilentResponse)
def get_frame(
    level: int = Level, scenario: str = DEFAULT.id
) -> FrameResponse | SilentResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=safety-mcu-heartbeat-lost`` serves the failure
    trace."""
    if scenario == DEFAULT.id:
        return leveled(frame_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(silent_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/machines", response_model=MachinesResponse)
def get_machines(level: int = Level) -> MachinesResponse:
    """The machine presets and what each does after the happy path's stop
    signal reaches its drive (``app/motion.py``)."""
    return leveled(machines_response(STOP_LATENCY_MS), level)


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


# --- The heartbeat window sized from both sides (DCI-149) ----------------------
# app/heartbeat.py prices a heartbeat setting in false stops and distance and
# plans the window. ``GET /api/frame`` and its trace are unchanged: under
# ``window_mode=planned`` only the ledger this route returns changes.
from fastapi import Query  # noqa: E402

from .heartbeat import (  # noqa: E402
    DEFAULT_PAUSE_MEAN_MS,
    DEFAULT_PAUSE_RATE,
    DEFAULT_Q,
    DEFAULT_STOPPING_MS,
    EXAMPLE_HOURS,
    INDEPENDENT,
    TARGET_PER_YEAR,
    heartbeat_response,
    parse_histogram,
)
from .engine import HEARTBEAT_PERIOD_MS, HEARTBEATS_IN_WINDOW  # noqa: E402
from .models import HeartbeatResponse  # noqa: E402


@app.get("/api/heartbeat", response_model=HeartbeatResponse)
def get_heartbeat(
    level: int = Level,
    window_mode: str = Query("fixed", description="fixed or planned"),
    model: str = Query(INDEPENDENT, description="independent, pauses or empirical"),
    period_ms: int = Query(HEARTBEAT_PERIOD_MS, ge=1, le=100),
    beats: int = Query(HEARTBEATS_IN_WINDOW, ge=1, le=64),
    q: float = Query(DEFAULT_Q, gt=0, lt=1),
    pause_rate_per_s: float = Query(DEFAULT_PAUSE_RATE, gt=0, le=1000),
    pause_mean_ms: float = Query(DEFAULT_PAUSE_MEAN_MS, gt=0, le=1000),
    target_per_year: float = Query(TARGET_PER_YEAR, gt=0),
    histogram: str = Query("", description="ms:count,ms:count (empirical model)"),
    histogram_hours: float = Query(EXAMPLE_HOURS, gt=0),
    stopping_ms: int = Query(
        DEFAULT_STOPPING_MS, ge=0, le=10_000,
        description="ms from torque removal to standstill, for the distance",
    ),
) -> HeartbeatResponse:
    """False stops a year and distance for a heartbeat setting, the
    planner's picks, and the comparison table."""
    try:
        hist = parse_histogram(histogram) if histogram else None
        body = heartbeat_response(
            window_mode, model, period_ms, beats, q, pause_rate_per_s,
            pause_mean_ms, target_per_year, hist, histogram_hours,
            stopping_ms,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return leveled(body, level)
