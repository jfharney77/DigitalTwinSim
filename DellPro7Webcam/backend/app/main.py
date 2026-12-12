"""FastAPI app: serves the Pro 7 Webcam map, the call trace under each
scenario, a reader's own call, the graded lab, catalog, use cases and the
narrated tour. Static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.labs import Lab, LabResult
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import DEFAULT_SCENARIO, SCENARIOS, simulate_scenario, table
from .labs import LABS, LABS_BY_ID, grade_scenario
from .leveling import L, leveled, leveled_all
from .models import (
    CamAnatomy,
    CallResponse,
    CatalogCategory,
    Explain,
    Scenario,
    ScenarioInfo,
    UseCase,
)
from .presets import EXPLAINS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell Pro 7 Webcam", frontend_port=5307)

SCENARIO_INFO = [
    ScenarioInfo(
        id="sunset-2160p60",
        title="4K at 60 fps all call",
        summary=L(
            novice="The camera stays in its sharpest, smoothest mode while the room goes dark.",
            standard="2160p60 for the whole hour: SNR below 20 at minute 7, below 10 at minute 31, 4.2 at the end.",
            expert="2160p60 throughout: SNR 20 at min 7, 10 at min 31, end 4.2.",
        ),
    ),
    ScenarioInfo(id="switch-1080p30", title="Switch to 1080p30 at minute 30",
                 summary="Twice the exposure and four sensor pixels per output pixel: SNR 10.3 becomes 29.3 at the same lux."),
    ScenarioInfo(id="lamp-on", title="Lamp on at minute 30",
                 summary="200 lux more on the face keeps 2160p60 at SNR 17.3 to the end."),
    ScenarioInfo(id="hdr-on", title="DOL-HDR on at minute 30",
                 summary="Two exposures in one frame: the face gets half the time, and the call ends at SNR 2.8."),
]
assert [s.id for s in SCENARIO_INFO] == list(SCENARIOS)

TABLE = table()


def call_response(scenario_id: str, inputs: Scenario) -> CallResponse:
    return CallResponse(
        trace=simulate_scenario(inputs),
        viz=VIZ,
        scenario=scenario_id,
        inputs=inputs,
        table=TABLE,
        intro_title=INTRO_TITLE,
        intro=INTRO,
    )


@app.get("/api/anatomy", response_model=CamAnatomy)
def get_anatomy(level: int = Level) -> CamAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/call", response_model=CallResponse)
def get_call(level: int = Level, scenario: str = DEFAULT_SCENARIO) -> CallResponse:
    """One call through a sunset. With no ``scenario`` it stays in 2160p60."""
    if scenario not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(call_response(scenario, SCENARIOS[scenario]), level)


@app.post("/api/call", response_model=CallResponse)
def post_call(inputs: Scenario, level: int = Level) -> CallResponse:
    """The reader's own call: starting mode, switches, lamp, HDR, length."""
    return leveled(call_response("custom", inputs), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIO_INFO, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, inputs: Scenario, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, inputs), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
