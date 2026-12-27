"""FastAPI app: serves the loop map, constants, presets, guided
scenarios, explain entries, and the simulator itself. The engine is
pure; this file is the only impure edge. ``POST /api/simulate`` takes a
Scenario and returns the deterministic trace; ``GET /api/simulate`` runs
the default scenario so a liveness check that expects a GET has
something to read."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.labs import Lab, LabResult

from . import economizer
from . import inventory
from .anatomy import ANATOMY
from .constants import (
    CONSTANTS,
    ECONOMIZER_CONSTANTS,
    INVENTORY_CONSTANTS,
    MANIFOLD_CONSTANTS,
    NPSH_CONSTANTS,
    STRAINER_CONSTANTS,
)
from .engine import simulate
from .labs import LABS, LABS_BY_ID, grade_scenario
from .leveling import leveled, leveled_all
from .models import (
    ConfigPreset,
    Explain,
    GuidedScenario,
    LeakRequest,
    LeakRun,
    LoopMap,
    Scenario,
    SimResponse,
    WorkloadPreset,
)
from .presets import CONFIG_PRESETS, EXPLAINS, GUIDED_SCENARIOS, WORKLOAD_PRESETS
from .validation import validate
from .viz import viz_for

app = make_app(
    title="PowerCool CDU Physics Simulator",
    frontend_port=5216,
)


@app.get("/api/anatomy", response_model=LoopMap)
def get_anatomy(level: int = Level) -> LoopMap:
    return leveled(ANATOMY, level)


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    """The whole constants table, sources and all — so the UI can badge
    estimate-derived readouts and there is no second copy of any value."""
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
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
    if scenario.economizer is not None:
        summary = summary.model_copy(update={
            "economizer": economizer.block(scenario, trace, summary)})
    return SimResponse(
        # Rule messages carry reading levels; the trace is numbers.
        validations=leveled_all(validate(scenario), level),
        trace=trace,
        log=log,
        summary=summary,
        viz=viz_for(scenario.config.policy),
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario, level: int = Level) -> SimResponse:
    return _run(scenario, level)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate(level: int = Level) -> SimResponse:
    """The default scenario (Standard build, full-tilt workload) — for
    liveness checks and a zero-click first paint."""
    from .presets import FULL_TILT, STANDARD

    return _run(Scenario(config=STANDARD, workload=FULL_TILT), level)


# --- Graded labs (docs/LAB_PATTERN.md) ---------------------------------------

@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The labs — goals, criteria, hints, start scenarios. Reference
    solutions stay server-side."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"no lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)


# --- The manifold (DCI-068) and the year view (DCI-079) ----------------------------

def _dump(table: dict) -> dict[str, object]:
    return {k: v.model_dump(by_alias=True) for k, v in table.items()}


@app.get("/api/manifold")
def get_manifold() -> dict[str, object]:
    """The manifold's constants (all estimates, each with its source) and
    the closed forms the page quotes beside ε."""
    from . import manifold as mf
    from .constants import value as C

    r = mf.ratio_matching_power_law(C("pump_parallel_exponent"))
    return {
        "constants": _dump(MANIFOLD_CONSTANTS),
        "closedForms": {
            "directCoefficient6": round(mf.discrete_coefficient("direct", 6), 4),
            "reverseCoefficient6": round(mf.discrete_coefficient("reverse", 6), 4),
            "directContinuum": 0.25,
            "reverseContinuum": 0.125,
            "pumpRatio": round(r, 3),
            "twoPumpsCurve": round(mf.parallel_pump_ratio(2, r), 3),
            "threePumpsCurve": round(mf.parallel_pump_ratio(3, r), 3),
            "threePumpsPowerLaw": round(3 ** C("pump_parallel_exponent"), 3),
        },
    }


@app.get("/api/strainer")
def get_strainer() -> dict[str, object]:
    """The strainer model's constants (TI-045), each with its source."""
    return {"constants": _dump(STRAINER_CONSTANTS)}


@app.get("/api/npsh")
def get_npsh() -> dict[str, object]:
    """Suction pressure and cavitation (DCI-318): the constants (estimates
    except where a source is named) and the tables ``spec_npsh.md`` derives,
    computed here from ``npsh.py``."""
    from . import npsh
    from . import strainer as st
    from .constants import value as C

    head = sum(st.drops(C("flow_nominal_lpm"), 1.0, 5))
    return {"constants": _dump(NPSH_CONSTANTS),
            **npsh.tables(head, C("loop_volume_l"))}


@app.get("/api/economizer/stations")
def get_economizer_stations() -> dict[str, object]:
    """The climates the year view can use, where their hours came from, and
    the year view's constants."""
    return {
        "stations": [{"id": "synthetic", "name": "Synthetic (not a city)"}]
        + [{"id": s["id"], "name": s["name"]} for s in economizer.stations()],
        "source": economizer.CLIMATE["source"],
        "sourceUrl": economizer.CLIMATE["sourceUrl"],
        "licence": economizer.CLIMATE["licence"],
        "period": economizer.CLIMATE["period"],
        "constants": _dump(ECONOMIZER_CONSTANTS),
    }


# --- The leak bench (DCI-123) --------------------------------------------------------

@app.get("/api/leak/constants")
def get_leak_constants() -> dict[str, object]:
    return {"constants": _dump(INVENTORY_CONSTANTS),
            "thresholdsMl": {k: round(v * 1000, 2)
                             for k, v in inventory.THRESHOLDS_L.items()}}


@app.post("/api/leak", response_model=LeakRun)
def post_leak(req: LeakRequest) -> LeakRun:
    return inventory.bench(req)


@app.get("/api/leak", response_model=LeakRun)
def get_leak() -> LeakRun:
    """The default bench: a 0.2 mL/min weep from hour 80, ten days."""
    return inventory.bench(LeakRequest())
