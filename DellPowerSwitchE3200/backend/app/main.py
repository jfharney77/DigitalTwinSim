"""FastAPI app: serves the E3200-ON switch anatomy, boot trace, catalog, and
use cases, narrated tour, the PoE planner and its lab, and the Wi-Fi access-point planner. All content is static
data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.labs import Lab, LabResult
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import SCENARIOS, WIFI_EDGE, simulate
from .labs import LABS, LABS_BY_ID, grade_scenario
from .leveling import leveled, leveled_all
from .models import (
    BootResponse,
    BootScenario,
    CatalogCategory,
    ChassisAnatomy,
    PoeBootResponse,
    ReloadBootResponse,
    UseCase,
    WifiBootResponse,
)
from .poe import EXPLAINS, Explain, PoePage, PoeReport, PoeRequest, poe_page, report
from .tour import TOUR_RESPONSE
from .wifi_edge import WifiPage, WifiReport, WifiRequest, wifi_page
from .wifi_edge import report as wifi_report
from .usecases import USE_CASES
from .reload import RELOAD, assumption, device_groups, planner
from .viz import RELOAD_VIZ, VIZ

app = make_app(
    title="PowerSwitch E3200-ON Inside",
    frontend_port=5332,
)


@app.get("/api/anatomy", response_model=ChassisAnatomy)
def get_anatomy(level: int = Level) -> ChassisAnatomy:
    return leveled(ANATOMY, level)


# No response_model: the scenario's steps carry extra fields that the declared
# BootResponse would drop. Without a scenario the answer is unchanged.
@app.get("/api/boot", response_model=None)
def get_boot(
    level: int = Level, scenario: str | None = None
) -> BootResponse | PoeBootResponse | ReloadBootResponse | WifiBootResponse:
    if scenario is None:
        return leveled(BootResponse(viz=VIZ, trace=simulate()), level)
    if scenario not in {s.id for s in SCENARIOS}:
        raise HTTPException(404, f"unknown scenario {scenario!r}")
    if scenario == RELOAD:
        groups = device_groups()
        return leveled(ReloadBootResponse(
            viz=RELOAD_VIZ, trace=simulate(scenario), devices=groups,
            assumption=assumption(), planner=planner(groups),
        ), level)
    if scenario == WIFI_EDGE:
        return leveled(WifiBootResponse(viz=VIZ, trace=simulate(scenario)), level)
    return leveled(PoeBootResponse(viz=VIZ, trace=simulate(scenario)), level)


@app.get("/api/scenarios", response_model=list[BootScenario])
def get_scenarios() -> list[BootScenario]:
    return SCENARIOS


@app.get("/api/poe", response_model=PoePage)
def get_poe(level: int = Level) -> PoePage:
    return leveled(poe_page(), level)


@app.post("/api/poe/plan", response_model=PoeReport)
def post_poe_plan(request: PoeRequest, level: int = Level) -> PoeReport:
    return leveled(report(request), level)


@app.get("/api/wifi-edge", response_model=WifiPage)
def get_wifi_edge(level: int = Level) -> WifiPage:
    """The Wi-Fi access-point planner's opening answer, its presets and the
    fixed tables beside it (DCI-338). Every figure is a model estimate."""
    return leveled(wifi_page(), level)


@app.post("/api/wifi-edge/plan", response_model=WifiReport)
def post_wifi_edge_plan(request: WifiRequest, level: int = Level) -> WifiReport:
    return leveled(wifi_report(request), level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, request: PoeRequest, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(404, f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, request), level)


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
