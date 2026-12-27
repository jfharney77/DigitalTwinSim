"""FastAPI app for the network-fabrics simulator. The engine is pure;
this file is the only impure edge."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
# Graded labs (docs/LAB_PATTERN.md). app/labs.py is pure; this is its HTTP edge.
from twinkit.labs import Lab, LabResult

from .anatomy import MAPS
from .bufferreport import buffer_report
from .constants import CONSTANTS
from .engine import simulate
from .labs import LABS, LABS_BY_ID, grade_scenario
from .lanehealth import REPORT as LANE_HEALTH_REPORT
from .linkreport import REPORT as LINK_HEALTH_REPORT
from .media import MEDIA
from .leveling import leveled, leveled_all, resolve
from .models import (
    BufferQuery,
    BufferReport,
    ConfigPreset,
    Explain,
    FabricMap,
    GuidedScenario,
    LaneHealthReport,
    LinkHealthReport,
    Scenario,
    SimResponse,
    WorkloadPreset,
)
from .presets import (
    ALLREDUCE,
    CONFIG_PRESETS,
    EXPLAINS,
    GUIDED_SCENARIOS,
    INTRO,
    SN6000_ADAPTIVE,
    WORKLOAD_PRESETS,
)
from .validation import validate

app = make_app(
    title="Network-Fabrics Physics Simulator",
    frontend_port=5207,
)


@app.get("/api/anatomy", response_model=FabricMap)
def get_anatomy(product: str = Query("sn6000"), level: int = Level) -> FabricMap:
    if product not in MAPS:
        raise HTTPException(404, f"unknown product {product}")
    return leveled(MAPS[product], level)


@app.get("/api/media")
def get_media() -> dict[str, object]:
    """V1/V9 product media — photos/facsimiles with mandatory credits."""
    return {k: v.model_dump(by_alias=True) for k, v in MEDIA.items()}


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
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


@app.get("/api/intro")
def get_intro(level: int = Level) -> dict[str, str]:
    """The page's opening paragraph, at the reader's level."""
    return {"text": resolve(INTRO, level)}


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


@app.get("/api/linkhealth", response_model=LinkHealthReport)
def get_link_health() -> LinkHealthReport:
    """The FEC cliff as a table, its crossing margins and a worked drain
    forecast (DCI-033). Built once from the pure link model."""
    return LINK_HEALTH_REPORT


@app.get("/api/lanehealth", response_model=LaneHealthReport)
def get_lane_health(level: int = Level) -> LaneHealthReport:
    """Seven synthetic lanes read from their lasers' own diagnostics, the
    table that decided each verdict and the seeded catch rates (DCI-348).
    Built once from the pure lane model; the trace does not read it."""
    return leveled(LANE_HEALTH_REPORT, level)


@app.get("/api/buffer", response_model=BufferReport)
def get_buffer() -> BufferReport:
    """Static slices against the dynamic threshold on the SN6000 preset's
    leaf (DCI-139): per-port XOFF, the reserve and the first pause for every
    alpha the slider takes."""
    return buffer_report(BufferQuery())


@app.post("/api/buffer", response_model=BufferReport)
def post_buffer(query: BufferQuery) -> BufferReport:
    """The same table for the build on screen."""
    return buffer_report(query)


def _run(scenario: Scenario) -> SimResponse:
    trace, log, summary = simulate(scenario)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        log=log,
        summary=summary,
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario) -> SimResponse:
    return _run(scenario)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate() -> SimResponse:
    """Default scenario (SN6000 adaptive, all-reduce) — GET liveness."""
    return _run(Scenario(config=SN6000_ADAPTIVE, workload=ALLREDUCE))


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario. Reference
    solutions stay server-side."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the pure engine on the learner's scenario and grade the trace."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)
