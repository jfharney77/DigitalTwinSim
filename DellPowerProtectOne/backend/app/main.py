"""FastAPI app: serves the PowerProtect One platform map, policy trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POLICY_INTRO, POLICY_INTRO_TITLE
from .catalog import CATALOG
from .engine import SEAMS, simulate
from .history import HistoryResponse
from .history import answer as history_answer
from .leveling import L, leveled, leveled_all
from .models import CatalogCategory, PlatformAnatomy, PolicyResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .window import SCHEDULER_MIN, STORE_MIN, UpdateWindowResponse, answer

app = make_app(
    title="PowerProtect One Control Plane",
    frontend_port=5230,
)


@app.get("/api/anatomy", response_model=PlatformAnatomy)
def get_anatomy(level: int = Level) -> PlatformAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/policy", response_model=PolicyResponse)
def get_policy(level: int = Level) -> PolicyResponse:
    return leveled(
        PolicyResponse(
            trace=simulate(),
            viz=VIZ,
            seams=list(SEAMS),
            intro_title=POLICY_INTRO_TITLE,
            intro=POLICY_INTRO,
        ),
        level,
    )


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


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)


WINDOW_RULE = L(
    standard=(
        "An update window of length W can be hidden from a policy only if W is "
        "no longer than the policy's recovery point objective minus one job's "
        "run time. Open it as a run ends; anything longer either cuts a job off "
        "or makes one wait past its objective."
    ),
    novice=(
        "Each backup rule promises that the newest copy is never older than a "
        "set age. While the system updates, no backup can start. An update can "
        "go unnoticed only if it is no longer than that promised age minus the "
        "time one backup takes, and only if it starts just as a backup ends."
    ),
    expert="Invisible iff W <= R - d, placed at the end of a run (d <= T <= R).",
)

WINDOW_NOTE = L(
    standard=(
        "All durations, schedules and objectives here are illustrative "
        "estimates. Dell has published no update time for PowerProtect One and "
        "not said whether jobs queue or fail during one; this model assumes no "
        "job starts until the window closes. If the two halves can update "
        "partly at the same time, move the overlap: the combined window shrinks. "
        "A schedule whose jobs are spread evenly over the period cannot be "
        "dodged by choosing a start time, which the last column shows."
    ),
    novice=(
        "Every time on this panel is a made-up example. Dell has not said how "
        "long an update takes or what happens to backups meanwhile, so the "
        "panel assumes they wait until it is over. If both halves of the system "
        "could update partly at once, the single pause would be shorter."
    ),
    expert=(
        "Durations and objectives illustrative; update behaviour unpublished; "
        "assumption: no job starts inside the window."
    ),
)


@app.get("/api/history", response_model=HistoryResponse)
def get_history(level: int = Level) -> HistoryResponse:
    """TI-087, opt-in: how deep the history is on each day after the retention edit."""
    return leveled(history_answer(), level)


@app.get("/api/update-window", response_model=UpdateWindowResponse)
def get_update_window(
    level: int = Level,
    scheduler_min: int = Query(SCHEDULER_MIN, ge=1, le=480),
    store_min: int = Query(STORE_MIN, ge=1, le=480),
    overlap_min: int = Query(0, ge=0, le=480),
) -> UpdateWindowResponse:
    """DCI-179, opt-in: what the one update window costs a backup schedule."""
    return leveled(
        answer(scheduler_min, store_min, overlap_min, rule=WINDOW_RULE, note=WINDOW_NOTE),
        level,
    )
