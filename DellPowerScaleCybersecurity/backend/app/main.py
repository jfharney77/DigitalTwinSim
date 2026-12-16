"""FastAPI app: serves the PowerScale Cybersecurity Suite map, incident trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import admin
from .anatomy import ANATOMY, INCIDENT_INTRO, INCIDENT_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    ACCESS,
    COMPROMISED,
    ENCRYPT_FILES_PER_SECOND,
    SCHEDULED_SNAPSHOT_AGE_HOURS,
    T,
    T_FIRST_ENCRYPTED,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    AdminIncidentResponse,
    CatalogCategory,
    IncidentResponse,
    PlatformAnatomy,
    ScenarioInfo,
    SlowReport,
    SlowRequest,
    Timing,
    UseCase,
)
from .slow_trace import report, simulate_slow
from .slow import DETECTORS
from .tour import TOUR_RESPONSE
from .viz import ADMIN_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerScale Cybersecurity Suite",
    frontend_port=5258,
)


def incident_response() -> IncidentResponse:
    return IncidentResponse(
        trace=simulate(),
        viz=VIZ,
        access={user: list(shares) for user, shares in ACCESS.items()},
        compromised_user=COMPROMISED,
        intro_title=INCIDENT_INTRO_TITLE,
        intro=INCIDENT_INTRO,
        timing=Timing(
            t=dict(T),
            first_encrypted=T_FIRST_ENCRYPTED,
            encrypt_files_per_second=ENCRYPT_FILES_PER_SECOND,
            scheduled_snapshot_age_hours=SCHEDULED_SNAPSHOT_AGE_HOURS,
        ),
    )


def slow_response(detector: str) -> IncidentResponse:
    """The same map and access, with the paced attack as the trace (DCI-228)."""
    return IncidentResponse(
        trace=simulate_slow(detector),
        access={user: list(shares) for user, shares in ACCESS.items()},
        compromised_user=COMPROMISED,
        intro_title=INCIDENT_INTRO_TITLE,
        intro=INCIDENT_INTRO,
        slow=report(),
    )


def admin_response(mpa: str, vault_age_hours: int) -> AdminIncidentResponse:
    """The stolen-administrator variant (TI-088)."""
    return AdminIncidentResponse(
        trace=admin.simulate_admin(mpa, vault_age_hours),
        viz=ADMIN_VIZ,
        access={user: list(shares) for user, shares in ACCESS.items()},
        compromised_user=COMPROMISED,
        intro_title=admin.intro_title(),
        intro=admin.intro(mpa),
        scenario=admin.SCENARIO_ID,
        mpa=mpa,
        vault_age_hours=vault_age_hours,
        admin=admin.summary(),
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id=admin.SCENARIO_ID,
            name="Stolen administrator",
            summary="The stolen account can delete snapshots; approval off or on.",
        )
    ]


@app.get("/api/anatomy", response_model=PlatformAnatomy)
def get_anatomy(level: int = Level) -> PlatformAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/incident", response_model=AdminIncidentResponse | IncidentResponse)
def get_incident(
    level: int = Level,
    attacker: str = Query("fast"),
    detector: str | None = Query(None),
    scenario: str | None = Query(None),
    mpa: str | None = Query(None),
    vaultAgeHours: int | None = Query(
        None, ge=admin.SCHEDULED_SNAPSHOT_AGE_HOURS, le=admin.VAULT_AGE_HOURS_MAX
    ),
) -> IncidentResponse:
    """The incident. ``attacker=slow`` replays it paced to stay unseen by
    ``detector`` (default ``daily-total``); ``detector`` is ignored for the
    fast attacker. ``scenario=stolen-admin`` is the fast attack by an account
    that can delete snapshots, with ``mpa=off`` (default) or ``on``."""
    if scenario is not None:
        if scenario != admin.SCENARIO_ID:
            raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}")
        if attacker != "fast" or detector is not None:
            raise HTTPException(status_code=404, detail="stolen-admin has no attacker or detector")
        setting = mpa or "off"
        if setting not in admin.MPA_SETTINGS:
            raise HTTPException(status_code=404, detail=f"unknown mpa {mpa!r}")
        age = vaultAgeHours or admin.VAULT_AGE_HOURS_DEFAULT
        return leveled(admin_response(setting, age), level)
    if mpa is not None or vaultAgeHours is not None:
        raise HTTPException(status_code=404, detail="mpa and vaultAgeHours need scenario=stolen-admin")
    if attacker == "fast":
        return leveled(incident_response(), level)
    if attacker != "slow":
        raise HTTPException(status_code=404, detail=f"unknown attacker {attacker!r}")
    detector = detector or "daily-total"
    if detector not in DETECTORS:
        raise HTTPException(status_code=404, detail=f"unknown detector {detector!r}")
    return leveled(slow_response(detector), level)


@app.post("/api/slow", response_model=SlowReport)
def post_slow(request: SlowRequest, level: int = Level) -> SlowReport:
    """The thresholds for an owner the reader has edited."""
    return leveled(report(request.profile), level)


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
