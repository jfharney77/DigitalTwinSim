"""FastAPI app: serves the Cyber Detect detection map, incident trace,
catalog, and use cases. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DetectAnatomy,
    DetectResponse,
    ScenarioInfo,
    UseCase,
)
from . import restore as restore_model
from .scenario_flood import SNAPSHOT_FLOOD, simulate_snapshot_flood
from .scenario_intermittent import INTERMITTENT, intermittent_panel, intermittent_tables
from .scenarios import BASELINE, SCENARIOS, SLOW_START, restore_panel, simulate_scenario
from .tour import TOUR_RESPONSE
from .viz import VIZ, VIZ_INTERMITTENT
from .usecases import USE_CASES

app = make_app(
    title="Dell Cyber Detect Inside",
    frontend_port=5192,
)


@app.get("/api/anatomy", response_model=DetectAnatomy)
def get_anatomy(level: int = Level) -> DetectAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/detect", response_model=DetectResponse)
def get_detect(
    level: int = Level,
    scenario: str = Query(BASELINE),
    locked: bool = Query(False),
) -> DetectResponse:
    # ?scenario= selects a failure trace; without it this is the original
    # incident, unchanged. GET /api/scenarios lists the ids.
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    # ?locked=true is snapshot-flood's second branch; other scenarios ignore it.
    lock = None
    if scenario == SNAPSHOT_FLOOD:
        lock = locked
        trace = simulate_snapshot_flood(locked)
    # slow-start runs the "posterior" verdict model (DCI-153) and carries the
    # restore-point panel; every other scenario is the "fixed" model and its
    # answer is unchanged.
    panel = restore_panel() if scenario == SLOW_START else None
    # intermittent (DCI-223) carries the scan-policy panel and draws two more
    # fields; no other scenario's answer changes.
    scans = intermittent_panel() if scenario == INTERMITTENT else None
    viz = VIZ_INTERMITTENT if scenario == INTERMITTENT else VIZ
    return leveled(
        DetectResponse(
            trace=trace, scenario=scenario, viz=viz, restore=panel, intermittent=scans,
            locked=lock,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


_RESTORE_TABLES: dict = {}


@app.get("/api/restore")
def get_restore() -> dict:
    """DCI-153's tables: the count threshold, power, Bayes factors, the
    first-night sweep, prior sensitivity, and the seeded rule comparison.
    Computed once (the comparison takes a few seconds) and kept."""
    if not _RESTORE_TABLES:
        r = restore_model
        counts = r.SLOW_START_COUNTS
        _RESTORE_TABLES.update(
            {
                "parameters": {
                    "files": r.N_FILES,
                    "alpha": r.ALPHA,
                    "beta": r.BETA,
                    "slowRampFiles": list(r.SLOW_RAMP_FILES),
                    "prior": r.prior(),
                    "source": r.ESTIMATE,
                },
                "threshold": r.count_threshold(),
                "perCopyFalseAlarm": r.pois_tail(r.count_threshold(), r.CLEAN_MEAN),
                "powerAt20Files": r.power(20),
                "minFractionFor90Power": r.min_fraction_for_power(0.9),
                "bayesFactors": {str(x): r.bayes_factor(x) for x in (100, 110, 120, 130, 140, 150)},
                "slowStartCounts": counts,
                "pDirty": r.p_dirty(r.onset_posterior(counts)),
                "pDirtyMonotone": r.p_dirty(r.onset_posterior(counts, version="monotone")),
                "firstNightSweep": {
                    str(n): r.p_dirty(r.onset_posterior(r.ramp_counts(n)))[3]
                    for n in (10, 20, 50, 100)
                },
                "earlyPriorSensitivity": {
                    str(e): r.p_dirty(r.onset_posterior(counts, r.prior(early=e)))[2]
                    for e in (0.0, 0.005, 0.02, 0.05)
                },
                "bisection": r.bisect_order(),
                "compareRules": r.compare_rules(),
            }
        )
    return _RESTORE_TABLES


@app.get("/api/intermittent")
def get_intermittent() -> dict:
    """DCI-223's tables: mixture entropy, alarm lines, attacked files needed
    by sample size and pattern, and the sweeps."""
    return intermittent_tables()


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
