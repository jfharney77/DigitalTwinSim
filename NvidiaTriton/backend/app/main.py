"""FastAPI app: serves the Dynamo-Triton request-path map, the dynamic
batching trace, catalog, use cases, and narrated tour. All content is static
data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BATCH_INTRO, BATCH_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CONFIG_TEXT,
    SETTINGS,
    batch_records,
    comparison,
    dynamic_run,
    single_run,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    BatchResponse,
    CatalogCategory,
    OverflowResponse,
    PipelineAnatomy,
    ScenarioInfo,
    UseCase,
)
from .overflow import (
    CONFIG_TEXT as OVERFLOW_CONFIG_TEXT,
    DEFAULT,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    SETTINGS as OVERFLOW_SETTINGS,
    dynamic_run as overflow_run,
    single_run as overflow_single_run,
    simulate_overflow,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import OVERFLOW_VIZ, VIZ

app = make_app(
    title="NVIDIA Dynamo-Triton",
    frontend_port=5284,
)


def batch_response() -> BatchResponse:
    return BatchResponse(
        trace=simulate(),
        viz=VIZ,
        settings=SETTINGS,
        batches=batch_records(dynamic_run()),
        single_batches=batch_records(single_run()),
        comparison=comparison(),
        config_text=CONFIG_TEXT,
        intro_title=BATCH_INTRO_TITLE,
        intro=BATCH_INTRO,
    )


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


def overflow_response() -> OverflowResponse:
    return OverflowResponse(
        scenario=SCENARIO,
        trace=simulate_overflow(),
        viz=OVERFLOW_VIZ,
        settings=OVERFLOW_SETTINGS,
        batches=batch_records(overflow_run()),
        single_batches=batch_records(overflow_single_run()),
        comparison=[],
        config_text=OVERFLOW_CONFIG_TEXT,
        intro_title=BATCH_INTRO_TITLE,
        intro=BATCH_INTRO,
    )


@app.get("/api/batch", response_model=BatchResponse | OverflowResponse)
def get_batch(
    level: int = Level, scenario: str = DEFAULT.id
) -> BatchResponse | OverflowResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=queue-overflows`` serves the failure trace."""
    if scenario == DEFAULT.id:
        return leveled(batch_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(overflow_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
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


# The other configuration's map, for the side-by-side view
# (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)


# --- A reader's own scenario, and the graded labs (docs/LAB_PATTERN.md) ------
# ``GET /api/batch`` above is unchanged. ``POST /api/batch`` runs the same
# scheduler on the configuration and arrivals in the body. app/labs.py is
# pure; this is its HTTP edge, and the only place lab prose is resolved to a
# reading level. Reference solutions are never served.
from twinkit.labs import Lab, LabResult  # noqa: E402
from twinkit.viz import Viz  # noqa: E402

from .engine import (  # noqa: E402
    scenario_comparison,
    scenario_config_text,
    scenario_runs,
    scenario_settings,
    scenario_summary,
    simulate_scenario,
)
from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402
from .models import Explain, RunResponse, Scenario  # noqa: E402
from .presets import EXPLAINS  # noqa: E402
from .viz import HERO_COUNTERS  # noqa: E402

# The same two counters as the default trace. No timeline note: which step
# is longest depends on what the reader configured.
RUN_VIZ = Viz(hero_counters=HERO_COUNTERS)


def run_response(scenario: Scenario) -> RunResponse:
    return RunResponse(
        trace=simulate_scenario(scenario),
        viz=RUN_VIZ,
        settings=scenario_settings(scenario),
        batches=batch_records(scenario_runs(scenario)[0]),
        single_batches=batch_records(scenario_runs(scenario)[1]),
        comparison=scenario_comparison(scenario),
        config_text=scenario_config_text(scenario),
        intro_title=BATCH_INTRO_TITLE,
        intro=BATCH_INTRO,
        inputs=scenario,
        summary=scenario_summary(scenario),
    )


@app.post("/api/batch", response_model=RunResponse)
def post_batch(scenario: Scenario, level: int = Level) -> RunResponse:
    """The reader's scenario through the engine's scheduler."""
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


# --- What the batch delay buys (duet_claw_improvements/DCI-034) ---------------
# A sweep of the engine's scheduler over generated arrivals, in
# app/frontier.py. It is not a trace and takes no scenario: ``GET /api/batch``
# and both of its traces are untouched. The sweep is a pure function of
# constants, so it is computed once, on the first request.
from functools import lru_cache  # noqa: E402

from .frontier import frontier_response  # noqa: E402
from .models import FrontierResponse  # noqa: E402


@lru_cache(maxsize=1)
def _frontier() -> FrontierResponse:
    return frontier_response()


@app.get("/api/frontier", response_model=FrontierResponse)
def get_frontier(level: int = Level) -> FrontierResponse:
    """GPU time per request against p99, per request rate and queue delay."""
    return leveled(_frontier(), level)


# --- In-flight batching for a model that generates (DCI-119) -------------------
# app/generate.py runs two schedulers over seeded token-generating requests. It
# is not the trace and takes no parameter: every run the page draws (each
# batching_strategy, both batch sizes, both batch_scheduler_policy values) is
# in the one answer, computed once on the first request.
from .generate import generate_response  # noqa: E402
from .models import GenerateResponse  # noqa: E402


@lru_cache(maxsize=1)
def _generate() -> GenerateResponse:
    return generate_response()


@app.get("/api/generate", response_model=GenerateResponse)
def get_generate(level: int = Level) -> GenerateResponse:
    """Run to completion (V1) against inflight_fused_batching, and the two
    KV cache policies, on a model that writes one token per step."""
    return leveled(_generate(), level)


# --- Prefill beside in-flight decode (DCI-303) ---------------------------------
# app/prefill.py prices the prompt's own pass, which app/generate.py leaves
# out: closed forms, a seeded event simulation that checks them, and what a
# max_utilization resume costs. A route of its own, so GET /api/generate is
# byte-identical.
from .generate import MAX_UTIL  # noqa: E402
from .models import PrefillResponse  # noqa: E402
from .prefill import prefill_response  # noqa: E402


@lru_cache(maxsize=1)
def _prefill() -> PrefillResponse:
    kv = next(k for k in _generate().kv if k.batch_scheduler_policy == MAX_UTIL)
    return prefill_response(kv)


@app.get("/api/prefill", response_model=PrefillResponse)
def get_prefill(level: int = Level) -> PrefillResponse:
    """A prompt run whole, in chunks beside decode steps, or on other GPUs:
    step time, requests per GPU, token gap and time to first token. Every
    figure is an estimate from a roofline model."""
    return leveled(_prefill(), level)


# --- The prefill lab and the utilisation control (DCI-303) -------------------
# app/prefill_lab.py prices one reader-chosen configuration (mode, prompt,
# slots, chunk, split pool, mu) on the same roofline. A prefill configuration
# is not a batching Scenario, so the lab has routes of its own and
# GET /api/labs and GET /api/explain are byte-identical. Reference solutions
# are never served.
from .models import PrefillAttempt, PrefillOutcome  # noqa: E402
from .prefill_lab import EXPLAINS as PREFILL_EXPLAINS  # noqa: E402
from .prefill_lab import LABS as PREFILL_LABS  # noqa: E402
from .prefill_lab import LABS_BY_ID as PREFILL_LABS_BY_ID  # noqa: E402
from .prefill_lab import grade_attempt, outcome  # noqa: E402


@app.post("/api/prefill/attempt", response_model=PrefillOutcome)
def post_prefill_attempt(attempt: PrefillAttempt) -> PrefillOutcome:
    """One configuration at full decode load: token gaps, requests per GPU
    and time to first token. Estimates."""
    return outcome(attempt)


@app.get("/api/prefill/explain", response_model=list[Explain])
def get_prefill_explain(level: int = Level) -> list[Explain]:
    """The equations the prefill lab tests."""
    return leveled_all(PREFILL_EXPLAINS, level)


@app.get("/api/prefill/labs", response_model=list[Lab])
def get_prefill_labs(level: int = Level) -> list[Lab]:
    """The prefill lab: goal, criteria, hints and start configuration."""
    return leveled_all(PREFILL_LABS, level)


@app.post("/api/prefill/labs/{lab_id}/grade", response_model=LabResult)
def post_prefill_lab_grade(lab_id: str, attempt: PrefillAttempt, level: int = Level) -> LabResult:
    """Grade one prefill configuration against the lab."""
    if lab_id not in PREFILL_LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_attempt(lab_id, attempt), level)


# --- Inputs of different shapes -----------------------------------------------
# app/shapes.py runs the engine's scheduler over the trace's arrivals with a
# shape on each request. Not a trace; ``GET /api/batch`` is untouched.
from .models import ShapesResponse  # noqa: E402
from .shapes import shapes_response  # noqa: E402


@lru_cache(maxsize=1)
def _shapes() -> ShapesResponse:
    return shapes_response()


@app.get("/api/shapes", response_model=ShapesResponse)
def get_shapes(level: int = Level) -> ShapesResponse:
    """Four traffic mixes: which requests can share an execution."""
    return leveled(_shapes(), level)
