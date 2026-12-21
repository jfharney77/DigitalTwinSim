"""FastAPI app: serves the NVIDIA Reflex click-to-photon map, the click trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CLICK_INTRO, CLICK_INTRO_TITLE
from .catalog import CATALOG
from .ceiling import (
    CEILING_ID,
    CEILING_INFO,
    ceiling_mode_rows,
    simulate_ceiling,
    study as ceiling_study,
)
from .engine import mode_rows, simulate
from .ledger_study import (
    DEFAULT_MOUSE_RATE_HZ,
    MAX_MOUSE_RATE_HZ,
    MIN_MOUSE_RATE_HZ,
    study as ledger_study,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    CeilingClickResponse,
    ClickResponse,
    JitterClickResponse,
    LedgerResponse,
    PipelineAnatomy,
    ScenarioClickResponse,
    ScenarioInfo,
    UseCase,
)
from .jitter_study import study
from .monitors import BY_ID as MONITORS_BY_ID, DEFAULT_MONITOR_ID
from .scenarios import (
    DEFAULT_ID,
    JITTER_ID,
    JITTER_INFO,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    saved_ms,
    simulate_cpu_bound,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Reflex Inside",
    frontend_port=5280,
)


def click_response() -> ClickResponse:
    trace = simulate()
    last = trace[-1]
    return ClickResponse(
        trace=trace,
        viz=VIZ,
        end_to_end_ms=last.click_age_ms,
        cf_end_to_end_ms=last.cf_click_age_ms,
        saved_ms=last.cf_click_age_ms - last.click_age_ms,
        stage_sum_ms=last.stage_sum_ms,
        cf_stage_sum_ms=last.cf_stage_sum_ms,
        modes=mode_rows(),
        intro_title=CLICK_INTRO_TITLE,
        intro=CLICK_INTRO,
    )


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


def cpu_bound_response() -> ScenarioClickResponse:
    trace = simulate_cpu_bound()
    last = trace[-1]
    return ScenarioClickResponse(
        scenario=SCENARIO,
        trace=trace,
        viz=VIZ,
        end_to_end_ms=last.click_age_ms,
        cf_end_to_end_ms=last.cf_click_age_ms,
        saved_ms=saved_ms(),
        stage_sum_ms=last.stage_sum_ms,
        cf_stage_sum_ms=last.cf_stage_sum_ms,
        modes=mode_rows(),
        intro_title=CLICK_INTRO_TITLE,
        intro=CLICK_INTRO,
    )


def jitter_response() -> JitterClickResponse:
    """The happy-path click, unchanged, plus the margin study."""
    base = click_response()
    return JitterClickResponse(
        scenario=JITTER_INFO, jitter=study(), **dict(base)
    )


def ceiling_response() -> CeilingClickResponse:
    trace = simulate_ceiling()
    last = trace[-1]
    return CeilingClickResponse(
        scenario=CEILING_INFO,
        ceiling=ceiling_study(),
        trace=trace,
        viz=VIZ,
        end_to_end_ms=last.click_age_ms,
        cf_end_to_end_ms=last.cf_click_age_ms,
        saved_ms=round(last.cf_click_age_ms - last.click_age_ms, 2),
        stage_sum_ms=last.stage_sum_ms,
        cf_stage_sum_ms=last.cf_stage_sum_ms,
        modes=ceiling_mode_rows(),
        intro_title=CLICK_INTRO_TITLE,
        intro=CLICK_INTRO,
    )


@app.get(
    "/api/click",
    response_model=ClickResponse
    | ScenarioClickResponse
    | JitterClickResponse
    | CeilingClickResponse,
)
def get_click(
    level: int = Level, scenario: str = DEFAULT_ID
) -> ClickResponse | ScenarioClickResponse | JitterClickResponse | CeilingClickResponse:
    """The trace. With no ``scenario`` (or ``gpu-bound``) this is the click
    exactly as before; ``?scenario=cpu-bound`` serves the failure trace, and
    ``?scenario=jitter`` the click beside the margin study, and
    ``?scenario=refresh-ceiling`` the display-bound click."""
    if scenario == DEFAULT_ID:
        return leveled(click_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(cpu_bound_response(), level)
    if scenario == JITTER_ID:
        return leveled(jitter_response(), level)
    if scenario == CEILING_ID:
        return leveled(ceiling_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/ledger", response_model=LedgerResponse)
def get_ledger(
    level: int = Level,
    monitor: str = DEFAULT_MONITOR_ID,
    mouseRateHz: int = Query(DEFAULT_MOUSE_RATE_HZ, ge=MIN_MOUSE_RATE_HZ, le=MAX_MOUSE_RATE_HZ),  # noqa: N803
) -> LedgerResponse:
    """The click's ledger with a monitor's scanout and a mouse's report rate
    in place of the trace's two constants (DCI-339, DCI-347). The trace at
    ``/api/click`` is not touched; with no parameter this reproduces its
    23.5 ms and 40 ms."""
    if monitor not in MONITORS_BY_ID:
        raise HTTPException(
            status_code=404,
            detail=f"unknown monitor {monitor!r}; one of {', '.join(MONITORS_BY_ID)}",
        )
    return leveled(ledger_study(monitor, mouseRateHz), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the GPU-bound click and its failure."""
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
