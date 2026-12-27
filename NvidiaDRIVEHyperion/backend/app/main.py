"""FastAPI app: serves the DRIVE Hyperion architecture map, the drive trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DRIVE_INTRO, DRIVE_INTRO_TITLE
from .catalog import CATALOG
from .engine import counterfactuals, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DoubleFaultResponse,
    DriveResponse,
    HoldCostResponse,
    ScenarioInfo,
    UseCase,
    VehicleAnatomy,
    WrongOutputResponse,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .doublefault import (
    DEFAULT,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_double_fault,
)
from . import wrongoutput
from .holdcost import hold_cost_response
from .viz import DOUBLE_FAULT_VIZ, VIZ, WRONG_OUTPUT_VIZ

app = make_app(
    title="NVIDIA DRIVE Hyperion Inside",
    frontend_port=5270,
)


@app.get("/api/anatomy", response_model=VehicleAnatomy)
def get_anatomy(level: int = Level) -> VehicleAnatomy:
    return leveled(ANATOMY, level)


def drive_response() -> DriveResponse:
    return DriveResponse(
        trace=simulate(),
        viz=VIZ,
        intro_title=DRIVE_INTRO_TITLE,
        intro=DRIVE_INTRO,
        counterfactuals=counterfactuals(),
    )


def double_fault_response() -> DoubleFaultResponse:
    return DoubleFaultResponse(
        scenario=SCENARIO,
        trace=simulate_double_fault(),
        viz=DOUBLE_FAULT_VIZ,
        intro_title=DRIVE_INTRO_TITLE,
        intro=DRIVE_INTRO,
    )


def wrong_output_response(rule: str) -> WrongOutputResponse:
    return WrongOutputResponse(
        scenario=wrongoutput.SCENARIO,
        trace=wrongoutput.simulate_wrong_output(rule),
        viz=WRONG_OUTPUT_VIZ,
        intro_title=DRIVE_INTRO_TITLE,
        intro=DRIVE_INTRO,
        rule=rule,
        rules=list(wrongoutput.RULES.values()),
        lane_margin_mm=wrongoutput.LANE_MARGIN_MM,
        lane_edge_ms=wrongoutput.lane_edge_ms(),
        wrong_accel_mm_s2=wrongoutput.WRONG_ACCEL_MM_S2,
    )


@app.get(
    "/api/drive",
    response_model=DriveResponse | DoubleFaultResponse | WrongOutputResponse,
)
def get_drive(
    level: int = Level, scenario: str = DEFAULT.id, rule: str | None = None
) -> DriveResponse | DoubleFaultResponse | WrongOutputResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=both-computers-fault`` serves the failure trace, and
    ``?scenario=silent-wrong-answer`` the wrong-answer trace, whose arbiting
    rule is ``rule`` (none when omitted). ``rule`` belongs to that scenario
    only."""
    if scenario == wrongoutput.SCENARIO_ID:
        chosen = wrongoutput.NO_RULE if rule is None else rule
        if chosen not in wrongoutput.RULES:
            raise HTTPException(status_code=404, detail=f"unknown rule {rule!r}")
        return leveled(wrong_output_response(chosen), level)
    if rule is not None:
        raise HTTPException(
            status_code=404,
            detail=f"rule applies only to scenario {wrongoutput.SCENARIO_ID!r}",
        )
    if scenario == DEFAULT.id:
        return leveled(drive_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(double_fault_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
    return leveled_all([*SCENARIOS, wrongoutput.SCENARIO], level)


@app.get("/api/holdcost", response_model=HoldCostResponse)
def get_hold_cost(level: int = Level) -> HoldCostResponse:
    """What the trace's command hold costs in four manoeuvres (DCI-354).
    Beside the trace, which it does not change."""
    return leveled(hold_cost_response(), level)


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
