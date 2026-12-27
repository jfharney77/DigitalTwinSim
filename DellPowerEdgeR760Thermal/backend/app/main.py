"""FastAPI app: serves the chassis map, constants, presets, guided
scenarios, explain entries, and the simulator itself. The engine is pure;
this file is the only impure edge. ``POST /api/simulate`` takes a Scenario
and returns the deterministic trace (the Alienware twin's pattern);
``GET /api/simulate`` runs the default scenario so the CustomerSetup
liveness enrichment — which expects a GET — has something to read."""

from __future__ import annotations

from twinkit.api import Level, make_app

from . import airfield, fanloop, ridethrough
from .anatomy import ANATOMY
from .constants import CONSTANTS, PSU_CURVE_SOURCE, PSU_EFFICIENCY_CURVE, value as C
from .engine import simulate, simulate_air
from .leveling import L, leveled, leveled_all
from .models import (
    AirFieldResponse,
    AirFrame,
    AirKernel,
    ChassisMap,
    ConfigPreset,
    Explain,
    FanLoopResponse,
    GuidedScenario,
    RideThroughResponse,
    Scenario,
    SimResponse,
    WorkloadPreset,
)
from .presets import CONFIG_PRESETS, EXPLAINS, GUIDED_SCENARIOS, WORKLOAD_PRESETS
from .validation import validate

# Graded labs (docs/LAB_PATTERN.md). app/labs.py is pure; this is its HTTP edge.
from fastapi import HTTPException
from twinkit.labs import Lab, LabResult

from .labs import LABS, LABS_BY_ID, grade_scenario

app = make_app(
    title="R760 Power & Thermal Simulator",
    frontend_port=5203,
)


@app.get("/api/anatomy", response_model=ChassisMap)
def get_anatomy(level: int = Level) -> ChassisMap:
    return leveled(ANATOMY, level)


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    """The whole constants table, sources and all — so the UI can badge
    estimate-derived readouts and there is no second copy of any value."""
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
        "psuEfficiencyCurve": PSU_EFFICIENCY_CURVE,
        "psuCurveSource": PSU_CURVE_SOURCE,
    }


@app.get("/api/presets/configs", response_model=list[ConfigPreset])
def get_config_presets() -> list[ConfigPreset]:
    return CONFIG_PRESETS


@app.get("/api/presets/workloads", response_model=list[WorkloadPreset])
def get_workload_presets() -> list[WorkloadPreset]:
    return WORKLOAD_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


def _run(scenario: Scenario, level: int = 3) -> SimResponse:
    trace, log, summary = simulate(scenario)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        # The trace is numbers; the event log is prose, so it is leveled
        # here — resolution stays out of the pure engine, as everywhere.
        log=leveled_all(log, level),
        summary=summary,
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario, level: int = Level) -> SimResponse:
    return _run(scenario, level)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate(level: int = Level) -> SimResponse:
    """The default scenario (Balanced build, database workload) — for the
    CustomerSetup chip enrichment and for a zero-click first paint."""
    from .presets import BALANCED, DATABASE

    return _run(Scenario(config=BALANCED, workload=DATABASE), level)


AIR_GEOMETRY = airfield.geometry(
    [(r.id, r.kind, r.x, r.y, r.w, r.h) for r in ANATOMY.regions],
    ANATOMY.width, ANATOMY.height,
)

AIR_LABEL = L(
    novice=(
        "Illustrative air temperature: a rough picture of how the air warms "
        "as it passes the parts, not a measurement"
    ),
    standard="Illustrative air temperature",
    expert="Air temperature (illustrative)",
)

AIR_NOTE = L(
    novice=(
        "This picture shows roughly where the air gets warm on its way from "
        "the cold front of the server to the hot back. It spreads the heat "
        "the simulator has already worked out across lanes of air, one pair "
        "of lanes behind each fan. A lane behind a dead fan gets less air, "
        "so it warms more. It is a simple sketch for teaching. It is not a "
        "full airflow simulation, and it does not change any temperature in "
        "the instruments."
    ),
    standard=(
        "The field spreads the heat the engine has released over lanes of "
        "air, two behind each fan. A lane behind a dead fan carries less "
        "air and warms more. The flow-weighted average at the rear equals "
        "the exhaust reading. It illustrates; it is not CFD and it does not "
        "feed back into component temperatures."
    ),
    expert=(
        "Lane-wise advection of released heat with weak lateral mixing; "
        "energy-conserving per column, mean rear cell equals exhaust. "
        "Illustrative, no feedback to the engine."
    ),
)


@app.post("/api/airfield", response_model=AirFieldResponse)
def post_airfield(scenario: Scenario, level: int = Level) -> AirFieldResponse:
    """The illustrative air temperature field for a scenario (airfield.py):
    one set of shapes per dead-fan set, and per tick the inlet and each
    source's fully mixed rise. Kept off /api/simulate so that response is
    unchanged."""
    _, inputs = simulate_air(scenario)
    cp = C("air_cp")
    dead_share = C("air_dead_lane_flow_fraction")
    mix = C("air_lateral_mix_fraction")
    ntu = C("air_heatsink_ntu")
    flow_n = C("heatsink_flow_exponent")
    kernels: list[AirKernel] = []
    index: dict[tuple[int, ...], int] = {}
    frames: list[AirFrame] = []
    for t, inp in enumerate(inputs):
        if inp.dead_fans not in index:
            index[inp.dead_fans] = len(kernels)
            sh = airfield.shapes(
                AIR_GEOMETRY, inp.dead_fans, dead_share, mix,
                ntu=ntu, flow_exponent=flow_n,
            )
            kernels.append(AirKernel(
                dead_fans=list(inp.dead_fans),
                flow_shares=[
                    round(v, 5) for v in
                    airfield.flow_shares(AIR_GEOMETRY, inp.dead_fans, dead_share)
                ],
                shapes=[
                    [round(v, 4) for row in sh[s] for v in row]
                    for s in airfield.SOURCES
                ],
            ))
        frames.append(AirFrame(
            t=t,
            kernel=index[inp.dead_fans],
            inlet_c=round(inp.inlet_c, 2),
            rise_k=[round(v, 4) for v in airfield.rises(inp, cp)],
        ))
    return leveled(AirFieldResponse(
        label=AIR_LABEL,
        note=AIR_NOTE,
        cols=airfield.COLS,
        rows=airfield.ROWS,
        width=ANATOMY.width,
        height=ANATOMY.height,
        sources=list(airfield.SOURCES),
        row_fan=airfield.row_fans(AIR_GEOMETRY),
        kernels=kernels,
        frames=frames,
    ), level)


@app.post("/api/fanloop", response_model=FanLoopResponse)
def post_fanloop(scenario: Scenario, level: int = Level) -> FanLoopResponse:
    """Why the fans hunt (DCI-098): the scenario under the integral, the
    scheduled-PI and the fixed-PI fan law, and the integral loop's predicted
    ring and margins. Kept off /api/simulate so that response is unchanged."""
    runs, prediction = fanloop.compare(scenario)
    return leveled(FanLoopResponse(
        scenario=scenario, runs=runs, prediction=prediction, note=fanloop.NOTE,
    ), level)


@app.post("/api/ridethrough", response_model=RideThroughResponse)
def post_ridethrough(scenario: Scenario, level: int = Level) -> RideThroughResponse:
    """When the cooling stops (DCI-283): the room this row stands in under
    each choice of what is on the UPS, the servers' own response, and the
    range the room's estimates give. Reads ``environment.room`` (defaults if
    absent). Kept off /api/simulate so that response is unchanged."""
    return leveled(RideThroughResponse(
        **ridethrough.compute(scenario), note=ridethrough.NOTE,
    ), level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario. Reference
    solutions stay server-side."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the learner's scenario through the engine and grade the trace.
    Stateless and deterministic; the prose in the result is leveled."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)
