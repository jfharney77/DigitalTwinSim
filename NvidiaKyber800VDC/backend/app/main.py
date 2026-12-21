"""FastAPI app: serves the 800 VDC power-path anatomy, the energisation
trace with both ledgers, the catalog, use cases and the narrated tour. All
content is static data plus a pure engine; there is no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, BUS_VOLTS, CF_BUS_VOLTS, PATH_INTRO, PATH_INTRO_TITLE
from .catalog import CATALOG
from .crosssection import cross_section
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
        trace = simulate()
        return leveled(
            _response(
                PowerPathResponse,
                trace=trace,
                viz=VIZ,
                cross_section=cross_section(trace, BUS_VOLTS),
            ),
            level,
        )
    if scenario == SCENARIO_ID:
        failure = simulate_rectifier_trips()
        return leveled(
            _response(
                ScenarioPowerPathResponse,
                scenario=SCENARIO,
                trace=failure,
                viz=FAILURE_VIZ,
                cross_section=cross_section(failure, BUS_VOLTS),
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


# --- A reader's own scenario, and the graded labs (docs/LAB_PATTERN.md) ------
# ``GET /api/powerpath`` above is unchanged. ``POST /api/powerpath`` runs the
# same ledger on the voltage, efficiencies and busbar power in the body.
# app/labs.py is pure; this is its HTTP edge, and the only place lab prose is
# resolved to a reading level. Reference solutions are never served.
from twinkit.labs import Lab, LabResult  # noqa: E402
from twinkit.viz import LedgerRowSpec, Viz  # noqa: E402

from .engine import (  # noqa: E402
    scenario_arithmetic,
    scenario_ledger,
    scenario_stages,
    scenario_summary,
    simulate_scenario,
)
from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402
from .models import Explain, RunResponse, RunState, Scenario  # noqa: E402
from .presets import EXPLAINS  # noqa: E402
from .viz import CHARTS, GRID, HERO_COUNTERS, POWER_LEDGER, SILICON  # noqa: E402


def run_viz(scenario: Scenario, trace: list[RunState]) -> Viz:
    """The default trace's drawing declarations, with the ledger's bands
    recomputed for the reader's path. No timeline note: the default one
    names the 800 V bus."""
    stages = scenario_stages(scenario)
    per_step = [ledger(s.busbar_watts, stages, scenario.bus_volts) for s in trace]
    cf_step = [ledger(s.busbar_watts, STAGES_54, CF_BUS_VOLTS) for s in trace]

    def losses(table, steps):
        return [
            LedgerRowSpec(
                source=GRID,
                sink=f"{stage.label} loss",
                values=[rows[i].loss_watts for rows in steps],
            )
            for i, stage in enumerate(table)
        ]

    power = POWER_LEDGER.model_copy(update={
        "label": f"{scenario.bus_volts} V DC, your path",
        "rows": [
            LedgerRowSpec(source=GRID, sink=SILICON, field="deliveredWatts"),
            *losses(stages, per_step),
        ],
        "counterfactual_rows": [
            LedgerRowSpec(
                source=GRID, sink=SILICON,
                values=[rows[-1].out_watts for rows in cf_step],
            ),
            *losses(STAGES_54, cf_step),
        ],
    })
    # The current chart names the default path's voltage; name the reader's.
    charts = [
        c.model_copy(update={"labels": [
            f"busbar current at {scenario.bus_volts} V, your path",
            "busbar current at 54 V today",
        ]})
        if c.fields == ["busbarAmps", "cfBusbarAmps"] else c
        for c in CHARTS
    ]
    return Viz(hero_counters=HERO_COUNTERS, ledgers=[power], charts=charts)


def run_response(scenario: Scenario) -> RunResponse:
    trace = simulate_scenario(scenario)
    return RunResponse(
        trace=trace,
        viz=run_viz(scenario, trace),
        ledger=scenario_ledger(scenario),
        cf_ledger=ledger(scenario.busbar_watts, STAGES_54, CF_BUS_VOLTS),
        arithmetic=scenario_arithmetic(scenario),
        intro_title=PATH_INTRO_TITLE,
        intro=PATH_INTRO,
        inputs=scenario,
        summary=scenario_summary(scenario),
        cross_section=cross_section(trace, scenario.bus_volts),
    )


@app.post("/api/powerpath", response_model=RunResponse)
def post_powerpath(scenario: Scenario, level: int = Level) -> RunResponse:
    """The reader's scenario through the engine's ledger."""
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


# --- The power swing on the DC bus (DCI-043) ---------------------------------
# A separate route and a separate model: the power-path trace above is not
# touched. app/swing.py and app/swing_presets.py are pure.
from .models import SwingResponse  # noqa: E402
from .swing_presets import DEFAULT_PRESET, PRESET_IDS, swing_response  # noqa: E402


@app.get("/api/swing", response_model=SwingResponse)
def get_swing(level: int = Level, preset: str = DEFAULT_PRESET) -> SwingResponse:
    """One load shape through the three storage layers, in periodic steady
    state: samples to draw, each layer's swing, peak and size, and the split
    of which numbers are NVIDIA's, computed here, or illustrative."""
    if preset not in PRESET_IDS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown preset {preset!r}; one of {', '.join(PRESET_IDS)}",
        )
    return leveled(swing_response(preset), level)


# --- A short on the DC bus (TI-044) ------------------------------------------
# Another separate route and model. app/fault.py and app/fault_presets.py are
# pure.
from fastapi import Query  # noqa: E402

from .fault import BRANCH_DEVICES, LOOP_INDUCTANCE_UH, ROW_DEVICES  # noqa: E402
from .fault_presets import (  # noqa: E402
    DEFAULT_DEVICE,
    DEFAULT_RIDE_MS,
    DEFAULT_ROW,
    MAX_INDUCTANCE_UH,
    MAX_RIDE_MS,
    MIN_INDUCTANCE_UH,
    fault_response,
)
from .models import FaultResponse  # noqa: E402


@app.get("/api/fault", response_model=FaultResponse)
def get_fault(
    level: int = Level,
    device: str = DEFAULT_DEVICE,
    inductanceUh: float = Query(
        LOOP_INDUCTANCE_UH.value, ge=MIN_INDUCTANCE_UH, le=MAX_INDUCTANCE_UH
    ),
    ride: float = Query(DEFAULT_RIDE_MS, ge=0, le=MAX_RIDE_MS),
    row: str = DEFAULT_ROW,
) -> FaultResponse:
    """A short on one rack's branch: current, let-through and sag for each
    branch device, and whether the row device above it opens too. ``ride`` is
    the neighbouring racks' hold-up time in milliseconds."""
    for name, value, known in (("device", device, BRANCH_DEVICES), ("row device", row, ROW_DEVICES)):
        if value not in known:
            raise HTTPException(
                status_code=404,
                detail=f"unknown {name} {value!r}; one of {', '.join(known)}",
            )
    return leveled(fault_response(device, inductanceUh, ride, row), level)


# --- The breaker's race (DCI-258) --------------------------------------------
# A third separate route. app/breaker_race.py and app/breaker_race_presets.py
# are pure; /api/fault and the power-path trace are not touched.
from . import breaker_race_presets as _race  # noqa: E402
from .breaker_race import BREAKERS as _RACE_BREAKERS  # noqa: E402
from .breaker_race import DEFAULT_CAP_MF, DEFAULT_DELAY_US, DEFAULT_LOOP_UH  # noqa: E402
from .models import BreakerRaceResponse  # noqa: E402


@app.get("/api/faultrace", response_model=BreakerRaceResponse)
def get_fault_race(
    level: int = Level,
    preset: str = _race.DEFAULT_PRESET,
    cap: float | None = Query(None, ge=_race.MIN_CAP_MF, le=_race.MAX_CAP_MF),
    loop: float | None = Query(None, ge=_race.MIN_LOOP_UH, le=_race.MAX_LOOP_UH),
    delay: float | None = Query(None, ge=_race.MIN_DELAY_US, le=_race.MAX_DELAY_US),
    breaker: str | None = None,
) -> BreakerRaceResponse:
    """A bolted short on the 800 V bus, and a breaker that trips at a
    threshold and opens a delay later. The answer carries every capacitance,
    inductance and delay the page offers, plus one run played step by step:
    a preset (``base``, ``slow-sscb``, ``mccb``, ``54v``), or the caller's own
    ``cap`` (mF), ``loop`` (uH), ``delay`` (us) and ``breaker``. Every circuit
    value is an estimate."""
    if preset not in _race.PRESET_IDS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown preset {preset!r}; one of {', '.join(_race.PRESET_IDS)}",
        )
    if breaker is not None and breaker not in _RACE_BREAKERS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown breaker {breaker!r}; one of {', '.join(_RACE_BREAKERS)}",
        )
    if all(v is None for v in (cap, loop, delay, breaker)):
        return leveled(_race.race_response(preset), level)
    return leveled(
        _race.custom_response(
            DEFAULT_CAP_MF if cap is None else cap,
            DEFAULT_LOOP_UH if loop is None else loop,
            DEFAULT_DELAY_US if delay is None else delay,
            breaker or "sscb",
        ),
        level,
    )
