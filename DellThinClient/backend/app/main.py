"""FastAPI app: serves the thin-client map, the session trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.labs import Lab, LabResult
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SESSION_INTRO, SESSION_INTRO_TITLE
from .call_panel import INTRO, INTRO_TITLE, SCENARIOS, table as call_table
from .catalog import CATALOG
from .drops_panel import DROPS
from .engine import DEFAULT_SCENARIO, DEVICE_CONFIG_KB, simulate
from .labs import EXPLAINS, LABS, LABS_BY_ID, grade_inputs
from .latency_panel import LATENCY
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DropsResponse,
    Explain,
    LatencyLabInputs,
    LatencyResponse,
    Mount,
    ScenarioInfo,
    SessionResponse,
    StackAnatomy,
    ThermalResponse,
    UseCase,
)
from .thermal import build as build_thermal
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Thin Client Inside",
    frontend_port=5235,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/session", response_model=SessionResponse)
def get_session(
    level: int = Level,
    scenario: str = Query(DEFAULT_SCENARIO),
) -> SessionResponse:
    """The trace. ``?scenario=call-offloaded`` or ``call-not-offloaded`` plays a
    video call after ``connect``; without it this is the recorded session."""
    try:
        trace = simulate(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios") from None
    calling = scenario != DEFAULT_SCENARIO
    return leveled(
        SessionResponse(
            trace=trace,
            viz=VIZ,
            device_config_kb=DEVICE_CONFIG_KB,
            intro_title=INTRO_TITLE if calling else SESSION_INTRO_TITLE,
            intro=INTRO if calling else SESSION_INTRO,
            scenario=scenario if calling else None,
            call_table=call_table() if calling else None,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play."""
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


@app.get("/api/drops", response_model=DropsResponse)
def get_drops(level: int = Level) -> DropsResponse:
    """A link drop against the broker's timers (DCI-184), at every slider stop."""
    return leveled(DROPS, level)


@app.get("/api/latency", response_model=LatencyResponse)
def get_latency(level: int = Level) -> LatencyResponse:
    """A key press split into fixed work and fibre, and the reach of each budget (DCI-289)."""
    return leveled(LATENCY, level)


# --- The graded lab (DCI-289, docs/LAB_PATTERN.md) ----------------------------
# app/labs.py is pure; this is its HTTP edge and the only place lab prose is
# resolved to a reading level. Reference solutions are never served.


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    """The equations the lab tests."""
    return leveled_all(EXPLAINS, level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded lab: goal, criteria, hints and start inputs."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, inputs: LatencyLabInputs, level: int = Level) -> LabResult:
    """Run the reader's reach-panel inputs through app/latency.py and grade them."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_inputs(lab_id, inputs), level)


@app.get("/api/thermal", response_model=ThermalResponse)
def get_thermal(
    room: float = Query(25.0, ge=10, le=45),
    mount: Mount = Query("flat"),
    level: int = Level,
) -> ThermalResponse:
    """Where the fanless box's heat goes (DCI-213)."""
    return leveled(build_thermal(float(room), mount), level)
