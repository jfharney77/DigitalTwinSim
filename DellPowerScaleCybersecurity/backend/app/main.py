"""FastAPI app: serves the PowerScale Cybersecurity Suite map, incident trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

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
    CatalogCategory,
    IncidentResponse,
    PlatformAnatomy,
    SlowReport,
    SlowRequest,
    Timing,
    UseCase,
)
from .slow_trace import report, simulate_slow
from .slow import DETECTORS
from .tour import TOUR_RESPONSE
from .viz import VIZ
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


@app.get("/api/anatomy", response_model=PlatformAnatomy)
def get_anatomy(level: int = Level) -> PlatformAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/incident", response_model=IncidentResponse)
def get_incident(
    level: int = Level,
    attacker: str = Query("fast"),
    detector: str = Query("daily-total"),
) -> IncidentResponse:
    """The incident. ``attacker=slow`` replays it paced to stay unseen by
    ``detector``; ``detector`` is ignored for the fast attacker."""
    if attacker == "fast":
        return leveled(incident_response(), level)
    if attacker != "slow":
        raise HTTPException(status_code=404, detail=f"unknown attacker {attacker!r}")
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
