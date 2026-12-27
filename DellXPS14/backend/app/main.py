"""FastAPI app: serves the XPS 14 board map, the day trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import (
    ANATOMY, DAY_INTRO, DAY_INTRO_TITLE, XPS13_INTRO, XPS13_INTRO_TITLE,
)
from .catalog import CATALOG
from .claims import claims, machines
from . import estimate, night
from .engine import LIGHT_PACKAGE_CEILING_W, SCENARIOS, simulate, wh_at_lid_close
from .leveling import leveled, leveled_all
from .machines import MACHINES
from .models import (
    CatalogCategory, ClaimsResponse, DayResponse, EstimateResponse, EstimateRow,
    LaptopAnatomy, MachineInfo,
    NightSummary, ScenarioInfo, UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell XPS 14 Inside",
    frontend_port=5226,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(
    level: int = Level,
    machine: str = "xps14",
    scenario: str | None = None,
    # Optional[int], not "int | None": twinkit's static dispatcher only
    # coerces the former.
    deep_idle_share_pct: Optional[int] = Query(None, ge=0, le=100),
) -> DayResponse:
    if machine not in MACHINES:
        raise HTTPException(status_code=404, detail=f"unknown machine {machine!r}")
    if scenario is not None and scenario not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}")
    if scenario is None and deep_idle_share_pct is not None:
        raise HTTPException(
            status_code=422,
            detail="deep_idle_share_pct applies only to scenario=hot-bag",
        )
    summary = None
    if scenario is not None:
        share = (night.DEFAULT_DEEP_IDLE_SHARE_PCT
                 if deep_idle_share_pct is None else deep_idle_share_pct)
        summary = NightSummary(**night.summary(
            wh_at_lid_close(machine), MACHINES[machine]["battery_wh"][0], share,
        ))
    title, intro = (
        (DAY_INTRO_TITLE, DAY_INTRO) if machine == "xps14"
        else (XPS13_INTRO_TITLE, XPS13_INTRO)
    )
    return leveled(
        DayResponse(
            viz=VIZ, trace=simulate(machine, scenario, deep_idle_share_pct),
            night=summary,
            battery_wh_full=MACHINES[machine]["battery_wh"][0],
            light_package_ceiling_watts=LIGHT_PACKAGE_CEILING_W,
            intro_title=title,
            intro=intro,
        ),
        level,
    )


@app.get("/api/estimate", response_model=EstimateResponse)
def get_estimate(
    level: int = Level,
    machine: str = "xps14",
    scenario: str | None = None,
) -> EstimateResponse:
    """Time remaining two ways (DCI-375): the charge over the draw right now,
    and over a weighted average of the draw, for 0, 5, 30 and 60 minutes of
    averaging. Computed from the same stretches ``/api/day`` serves; the day
    trace is not changed. Every figure is an estimate."""
    if machine not in MACHINES:
        raise HTTPException(status_code=404, detail=f"unknown machine {machine!r}")
    if scenario is not None and scenario not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}")
    trace = simulate(machine, scenario)
    steps = [(s.package_watts + s.platform_watts, s.duration_seconds) for s in trace]
    pack = MACHINES[machine]["battery_wh"][0]
    rows = [
        EstimateRow(phase=s.phase, label=s.label, **row)
        for s, row in zip(trace, estimate.table(pack, steps))
    ]
    standby = [i for i, s in enumerate(trace) if s.phase == "standby"]
    bursts = [i for i, s in enumerate(trace) if s.phase == "burst"]
    settle = [i for i, s in enumerate(trace) if s.phase == "settle"]
    standby_days = None
    if len(standby) == 1:
        h = estimate.hours(trace[standby[0]].battery_wh_remaining, steps[standby[0]][0])
        standby_days = None if h is None else round(h / 24.0, 1)
    return leveled(
        EstimateResponse(
            machine=machine,
            battery_wh_full=pack,
            typical_tau_minutes=estimate.TYPICAL_TAU_MIN,
            taus_minutes=list(estimate.TABLE_TAUS_MIN),
            rows=rows,
            standby_days=standby_days,
            burst_cost_hours=(
                round(estimate.burst_cost_hours(steps, bursts, steps[settle[0]][0]), 2)
                if bursts and settle else None
            ),
            note=estimate.NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios() -> list[ScenarioInfo]:
    return [ScenarioInfo(
        id=night.SCENARIO_ID,
        title="A night in a bag",
        summary="The closed laptop keeps waking, and the guard does not fire.",
    )]


@app.get("/api/machines", response_model=list[MachineInfo])
def get_machines() -> list[MachineInfo]:
    """The two laptops, every figure with the document it was read from."""
    return machines()


@app.get("/api/claims", response_model=ClaimsResponse)
def get_claims(level: int = Level) -> ClaimsResponse:
    """The claim ledger: Dell's two streaming claims as two average draws, and
    the difference split into rows, the last of them unexplained."""
    return leveled(claims(), level)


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
