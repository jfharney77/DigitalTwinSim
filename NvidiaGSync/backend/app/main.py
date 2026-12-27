"""FastAPI app: serves the G-SYNC signal-chain map, the frame trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FRAMES_INTRO, FRAMES_INTRO_TITLE
from .blur import blur_model
from .lcfit import lc_fit_model
from .lcresponse import lc_response_model
from .lcsettle import DEFAULT_TRANSITION, lc_settle_model
from .overdrive import TAU_MS, TAU_MS_MAX, TAU_MS_MIN, overdrive_model
from .catalog import CATALOG
from .engine import (
    ALL_FRAMES,
    HOLD_TICKS,
    MAX_REFRESH_HZ,
    MIN_REFRESH_HZ,
    PULSAR_MIN_HZ,
    PULSE_DIVISOR,
    SCAN_TICKS,
    TICKS_PER_SECOND,
    fixed_refresh_table,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    BlurModel,
    CatalogCategory,
    ChainAnatomy,
    FixedRefreshRow,
    FramesResponse,
    LcFitModel,
    LcResponseModel,
    LcSettleModel,
    OverdriveModel,
    ScenarioFramesResponse,
    ScenarioInfo,
    UseCase,
)
from .scenarios import (
    ALL_FRAMES as SCENARIO_FRAMES,
    BLUR_CLIFF_FRAMES,
    BLUR_CLIFF_ID,
    BLUR_CLIFF_INFO,
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_below_the_floor,
    simulate_blur_cliff,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA G-SYNC Inside",
    frontend_port=5278,
)


def frames_response() -> FramesResponse:
    return FramesResponse(
        trace=simulate(),
        viz=VIZ,
        ticks_per_second=TICKS_PER_SECOND,
        max_refresh_hz=MAX_REFRESH_HZ,
        min_refresh_hz=MIN_REFRESH_HZ,
        pulsar_min_hz=PULSAR_MIN_HZ,
        scan_ticks=SCAN_TICKS,
        hold_ticks=HOLD_TICKS,
        pulse_duty_percent=100 // PULSE_DIVISOR,
        fixed_refresh_table=[FixedRefreshRow(**row) for row in fixed_refresh_table()],
        intro_title=FRAMES_INTRO_TITLE,
        intro=FRAMES_INTRO,
    )


@app.get("/api/anatomy", response_model=ChainAnatomy)
def get_anatomy(level: int = Level) -> ChainAnatomy:
    return leveled(ANATOMY, level)


def scenario_response() -> ScenarioFramesResponse:
    """The below-the-floor trace in the happy path's shape, with the
    fixed-refresh table recomputed over the scenario's own frames."""
    base = frames_response()
    return ScenarioFramesResponse(
        **{
            **{name: getattr(base, name) for name in FramesResponse.model_fields},
            "trace": simulate_below_the_floor(),
            "fixed_refresh_table": [
                FixedRefreshRow(**row) for row in fixed_refresh_table(SCENARIO_FRAMES)
            ],
        },
        scenario=SCENARIO,
    )


def blur_cliff_response() -> ScenarioFramesResponse:
    """The blur cliff in the same shape, over its own frames."""
    base = frames_response()
    frames = [d for _, batch in BLUR_CLIFF_FRAMES for d in batch]
    return ScenarioFramesResponse(
        **{
            **{name: getattr(base, name) for name in FramesResponse.model_fields},
            "trace": simulate_blur_cliff(),
            "fixed_refresh_table": [
                FixedRefreshRow(**row) for row in fixed_refresh_table(frames)
            ],
        },
        scenario=BLUR_CLIFF_INFO,
    )


@app.get("/api/frames", response_model=FramesResponse | ScenarioFramesResponse)
def get_frames(
    level: int = Level, scenario: str = DEFAULT_ID
) -> FramesResponse | ScenarioFramesResponse:
    """The trace. With no ``scenario`` (or ``frames``) this is the stretch
    of play exactly as before; ``?scenario=below-the-floor`` serves the
    failure trace."""
    if scenario == DEFAULT_ID:
        return leveled(frames_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(scenario_response(), level)
    if scenario == BLUR_CLIFF_ID:
        return leveled(blur_cliff_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the stretch of play and its failure."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/blur", response_model=BlurModel)
def get_blur(level: int = Level) -> BlurModel:
    """The persistence-blur strip's formula, speed and limits."""
    return leveled(blur_model(), level)


@app.get("/api/overdrive", response_model=OverdriveModel)
def get_overdrive(
    level: int = Level,
    scenario: str = DEFAULT_ID,
    policy: Literal["off", "fixed", "variable"] | None = None,
    tau_ms: float = Query(TAU_MS, ge=TAU_MS_MIN, le=TAU_MS_MAX),
    transition: Literal["mid", "full"] = "mid",
) -> OverdriveModel:
    """Pixel error at the next scan, over a trace's own frames. All three
    policies unless ``policy`` names one."""
    if scenario == DEFAULT_ID:
        frames = ALL_FRAMES
    elif scenario == SCENARIO_ID:
        frames = SCENARIO_FRAMES
    elif scenario == BLUR_CLIFF_ID:
        frames = [d for _, batch in BLUR_CLIFF_FRAMES for d in batch]
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(overdrive_model(frames, tau_ms, transition, policy), level)


@app.get("/api/lcresponse", response_model=LcResponseModel)
def get_lcresponse(level: int = Level) -> LcResponseModel:
    """A VA cell's grey-to-grey matrix, one-frame overdrive and the
    variable-refresh study, from the director equation (estimates)."""
    return leveled(lc_response_model(), level)


@app.get("/api/lcfit", response_model=LcFitModel)
def get_lcfit(level: int = Level) -> LcFitModel:
    """The director model fitted to a measured grey-to-grey matrix (a VA
    laboratory cell, Chen and others 2016)."""
    return leveled(lc_fit_model(), level)


@app.get("/api/lcsettle", response_model=LcSettleModel)
def get_lcsettle(
    level: int = Level,
    scenario: str = DEFAULT_ID,
    step: Literal["0-63", "63-127", "0-255", "255-0"] = DEFAULT_TRANSITION,
    policy: Literal["off", "fixed", "variable"] | None = None,
) -> LcSettleModel:
    """Every frame of a trace as one grey step on the director model's VA
    cell: its settle time, overshoot, and smear with settle added
    (estimates). ``step`` is the grey step (named apart from
    ``/api/overdrive``'s ``transition``, whose values differ). All three
    overdrive policies unless ``policy`` names one."""
    if scenario == DEFAULT_ID:
        frames, trace = ALL_FRAMES, simulate()
    elif scenario == SCENARIO_ID:
        frames, trace = SCENARIO_FRAMES, simulate_below_the_floor()
    elif scenario == BLUR_CLIFF_ID:
        frames = [d for _, batch in BLUR_CLIFF_FRAMES for d in batch]
        trace = simulate_blur_cliff()
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(lc_settle_model(frames, trace, scenario, step, policy), level)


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


# --- A reader's own scenario, and the graded labs (docs/LAB_PATTERN.md) ------
# ``GET /api/frames`` above is unchanged. ``POST /api/frames`` runs the same
# three presentations for the panel range, cap and frame list in the body.
# app/labs.py is pure; this is its HTTP edge, and the only place lab prose is
# resolved to a reading level. Reference solutions are never served.
from twinkit.labs import Lab, LabResult  # noqa: E402

from .engine import (  # noqa: E402
    scenario_fixed_refresh_table,
    scenario_hold_ticks,
    scenario_scan_ticks,
    scenario_summary,
    simulate_scenario,
)
from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402
from .models import (  # noqa: E402
    CAP_FPS_CHOICES,
    MAX_HZ_CHOICES,
    MIN_HZ_CHOICES,
    Explain,
    RunResponse,
    Scenario,
)
from .presets import EXPLAINS  # noqa: E402


def run_response(scenario: Scenario) -> RunResponse:
    return RunResponse(
        trace=simulate_scenario(scenario),
        viz=VIZ,
        ticks_per_second=TICKS_PER_SECOND,
        max_refresh_hz=scenario.max_refresh_hz,
        min_refresh_hz=scenario.min_refresh_hz,
        pulsar_min_hz=PULSAR_MIN_HZ,
        scan_ticks=scenario_scan_ticks(scenario),
        hold_ticks=scenario_hold_ticks(scenario),
        pulse_duty_percent=100 // PULSE_DIVISOR,
        fixed_refresh_table=[
            FixedRefreshRow(**row) for row in scenario_fixed_refresh_table(scenario)
        ],
        intro_title=FRAMES_INTRO_TITLE,
        intro=FRAMES_INTRO,
        inputs=scenario,
        summary=scenario_summary(scenario),
        min_hz_choices=list(MIN_HZ_CHOICES),
        max_hz_choices=list(MAX_HZ_CHOICES),
        cap_fps_choices=list(CAP_FPS_CHOICES),
    )


@app.post("/api/frames", response_model=RunResponse)
def post_frames(scenario: Scenario, level: int = Level) -> RunResponse:
    """The reader's scenario through the engine's three presentations."""
    return leveled(run_response(scenario), level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    """The equations the labs test."""
    return leveled_all(EXPLAINS, level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the reader's scenario through the engine and grade the trace."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)
