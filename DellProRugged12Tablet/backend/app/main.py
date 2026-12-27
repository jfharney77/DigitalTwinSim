"""FastAPI app: serves the Pro Rugged 12 Tablet heat map, the shift trace under
either thermal policy, catalog, use cases, and narrated tour. All content is
static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SHIFT_INTRO, SHIFT_INTRO_TITLE
from .catalog import CATALOG
from .constants import PANEL_MAX_NITS
from .engine import BATTERY_WH_INSTALLED, DEFAULT_POLICY, POLICIES, SKIN_C, simulate
from .leveling import L, leveled, leveled_all
from .models import CatalogCategory, ScenarioInfo, ShiftResponse, SunResponse, TabletAnatomy, UseCase
from .sun import DIRECT_WM2, SLIDER_MAX_DEG, sun_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Rugged 12 Tablet",
    frontend_port=5305,
)

SCENARIOS = [
    ScenarioInfo(
        id="screen-first",
        title="Screen first",
        summary=L(
            novice="In the sun the screen stays bright enough to read, and the processor slows down.",
            standard="At the skin limit the backlight keeps its readable brightness and the processor's watts are cut, never below 8 W.",
            expert="Skin-bound: hold nits, cut CPU to the 8 W floor.",
        ),
    ),
    ScenarioInfo(
        id="clock-first",
        title="Clock first",
        summary=L(
            novice="In the sun the processor keeps its speed, and the screen dims until it is hard to read.",
            standard="At the skin limit the processor keeps its watts and the backlight dims, never below the 200-nit comfort floor.",
            expert="Skin-bound: hold CPU, dim to the 200-nit floor.",
        ),
    ),
]


@app.get("/api/anatomy", response_model=TabletAnatomy)
def get_anatomy(level: int = Level) -> TabletAnatomy:
    return leveled(ANATOMY, level)


def shift_response(policy: str = DEFAULT_POLICY) -> ShiftResponse:
    return ShiftResponse(
        viz=VIZ,
        trace=simulate(policy),
        scenario=policy,
        skin_limit_c=SKIN_C,
        panel_max_nits=PANEL_MAX_NITS.value,
        battery_wh_installed=BATTERY_WH_INSTALLED,
        intro_title=SHIFT_INTRO_TITLE,
        intro=SHIFT_INTRO,
    )


@app.get("/api/shift", response_model=ShiftResponse)
def get_shift(level: int = Level, scenario: str = DEFAULT_POLICY) -> ShiftResponse:
    """The shift under a thermal policy. With no ``scenario`` it is screen-first."""
    if scenario not in POLICIES:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(shift_response(scenario), level)


@app.get("/api/sun", response_model=SunResponse)
def get_sun(
    level: int = Level,
    policy: str = DEFAULT_POLICY,
    angle: float | None = Query(None, ge=0, le=SLIDER_MAX_DEG),
    direct: float = Query(DIRECT_WM2, ge=0, le=1100),
) -> SunResponse:
    """The sun stretch with the face turned ``angle`` degrees off the sun.
    With no ``angle`` it is the as-held one."""
    if policy not in POLICIES:
        raise HTTPException(status_code=404, detail=f"unknown policy {policy!r}; see /api/scenarios")
    return leveled(sun_response(policy, angle, direct), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
