"""FastAPI app: serves the H710 and A310 cluster map, the file trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .curve import policy_bet
from .drivehealth import AFR_DEFAULT, backtest, drive_health
from .engine import (
    COLD_DAYS,
    CONSTANTS,
    POLICY,
    SCENARIO_ATIME_OFF,
    YOUNG_DAYS,
    ceiling_sweep,
    pools,
    scenario_infos,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    AccessTimeResponse,
    BacktestResponse,
    CatalogCategory,
    ClusterAnatomy,
    DriveHealthResponse,
    NamespaceResponse,
    PolicyBet,
    ScenarioInfo,
    UseCase,
    VibrationResponse,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .vibration import DRIVE_DEFAULT, FORCING_DEFAULT, vibration
from .viz import VIZ, VIZ_ATIME_OFF

app = make_app(
    title="Dell PowerScale H710 and A310",
    frontend_port=5296,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


# No response_model: it would cut the scenario's two extra fields off the
# AccessTimeResponse it returns.
@app.get("/api/namespace", response_model=None)
def get_namespace(level: int = Level, scenario: str | None = None) -> NamespaceResponse:
    """The file trace. ``?scenario=<id>`` plays a what-if instead (ids from
    ``/api/scenarios``)."""
    if scenario is not None and scenario != SCENARIO_ATIME_OFF:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    tracking = scenario is None
    response = NamespaceResponse if tracking else AccessTimeResponse
    return leveled(
        response(
            viz=VIZ if tracking else VIZ_ATIME_OFF,
            trace=simulate(access_time_tracking=tracking),
            pools=pools(),
            policy=POLICY,
            constants=list(CONSTANTS.values()),
            ceiling_sweep=ceiling_sweep(),
        ),
        level,
    )


@app.get("/api/policy", response_model=PolicyBet)
def get_policy(
    curve: Literal["exponential", "longtail"] | None = None,
    young: int = Query(YOUNG_DAYS, ge=1, le=365),
    cold: int = Query(COLD_DAYS, ge=1, le=365),
) -> PolicyBet:
    """What a pair of thresholds costs under two read curves (DCI-235). All
    numbers, no prose, so it takes no reading level."""
    return policy_bet(young, cold, curve)


@app.get("/api/vibration", response_model=VibrationResponse)
def get_vibration(
    drive: Literal["exos-x18", "no-feed-forward"] = DRIVE_DEFAULT,
    forcing: Literal["3", "6", "12"] = str(int(FORCING_DEFAULT)),
) -> VibrationResponse:
    """What the fans' blade-pass tone does to the H710 pool's write rate
    (DCI-323). All numbers, no prose, so it takes no reading level. Every
    input but the ones marked sourced is an estimate."""
    return vibration(drive, float(forcing))


@app.get("/api/drive-health", response_model=DriveHealthResponse)
def get_drive_health(afr: Literal["1.36", "1.55", "1.57"] = AFR_DEFAULT) -> DriveHealthResponse:
    """Which drives to SmartFail before they fail, priced (DCI-268). ``afr``
    is a fleet failure rate Backblaze reports, in percent a year. Every other
    input but Backblaze's two fractions is an estimate."""
    return drive_health(afr)


# DCI-268's backtest: one quarter of Backblaze's daily SMART data beside the
# model's assumptions, and the policy table refitted on it. A route of its
# own, so /api/drive-health answers as before.
@app.get("/api/drive-health/backtest", response_model=BacktestResponse)
def get_drive_health_backtest() -> BacktestResponse:
    return backtest()


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(scenario_infos(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
