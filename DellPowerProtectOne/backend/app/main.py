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
from .week import GB_PER_HOUR, SLICE_GB, STREAMS, WINDOW_H, WeekResponse
from .week import answer as week_answer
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


WEEK_RULE = L(
    standard=(
        "A night is at least as long as its work divided by the streams, and at "
        "least as long as its single longest job. The week cannot beat the "
        "longest job that has to run on some night, so spreading bytes evenly "
        "does not spread hours evenly, and once the longest job sets the "
        "busiest night no placement shortens it. Splitting that job, or not "
        "running it as a full at all, moves the floor to the next longest."
    ),
    novice=(
        "Think of the streams as checkout lanes and each backup as one "
        "customer who cannot change lanes. A night ends when the last lane "
        "empties. More lanes help a crowd of small backups, but one huge "
        "backup still takes as long as it takes, alone in its lane. So the "
        "longest single backup sets the shortest possible night, however the "
        "rest are arranged. The only ways past it are to cut that backup into "
        "pieces that run side by side, or to stop copying it in full each week."
    ),
    plain=(
        "Each backup job uses one stream from start to finish. A night cannot "
        "end before its longest job does, and cannot end before all its work "
        "has been shared out over the streams. Giving every night the same "
        "number of bytes therefore does not give every night the same length. "
        "When one large job sets the busiest night, moving other jobs around "
        "changes nothing. Cutting the large job into slices does."
    ),
    technical=(
        "Each night is P||Cmax on S streams, scheduled LPT. Night bounds: "
        "sum(p)/S and max(p). Week floor: the larger of the week's work over "
        "7S and the longest job that must run. A plan whose busiest night "
        "equals the floor is optimal by the bound; otherwise the gap is shown "
        "and nothing is claimed."
    ),
    expert=(
        "Per night P||Cmax by LPT, bounds sum(p)/S and max(p). Week floor "
        "max(W/7S, p_max); at_floor is a proof, a gap is not."
    ),
)

WEEK_NOTE = L(
    standard=(
        "The estate, the 16 streams, the 468 GB an hour per stream, the change "
        "rates and the 8-hour window are illustrative estimates, not Dell's "
        "figures and not any customer's. Dell's papers say a NAS share is cut "
        "into slices of 200 GB or 1 million files with one stream each, and "
        "that after the first full, NAS and virtual machine backups move only "
        "what changed; the first two choices above are therefore what-ifs. "
        "Nothing read says how a database job is split, so databases are never "
        "split here. Slices are taken as equal and free to use every stream; "
        "Dell's default is eight streams for one share."
    ),
    novice=(
        "Every size and speed on this panel is a made-up example. Nobody's "
        "real system is shown. Two things come from Dell's own papers: a "
        "shared file store can be backed up in 200 GB pieces at the same "
        "time, and after the very first backup, file stores and virtual "
        "machines only send what changed. That is why the last choice, "
        "databases only, is the closest to how the product is described. "
        "Dell's papers do not say a database backup can be cut up, so this "
        "panel never cuts one."
    ),
    plain=(
        "All sizes, the stream count, the stream speed, the change rates and "
        "the window are examples chosen for this twin. From Dell's papers: "
        "NAS shares are backed up in slices of 200 GB or 1 million files, one "
        "stream a slice, and NAS and virtual machine backups after the first "
        "send only changes. Weekly fulls of those two kinds are shown as "
        "what-ifs. Databases are never split, because no Dell page read says "
        "how they would be."
    ),
    technical=(
        "Estimates: estate (seed 371), S = 16, 468 GB/h per stream, change "
        "rates, 8 h window. Sourced: Dynamic NAS slices of 200 GB or 1M files, "
        "one stream each, forever incremental; VM backups after L0 move "
        "changed blocks only. Not modelled: the file-count limit, the 30% "
        "slice tolerance, the default of 8 streams per share, any DD stream "
        "limit. Databases unsplit for want of a source."
    ),
    expert=(
        "All inputs illustrative except the 200 GB slice and forever-incremental "
        "NAS/VM (Dell white papers). DD stream limits unread; DB splitting unsourced."
    ),
)


@app.get("/api/week", response_model=WeekResponse)
def get_week(
    level: int = Level,
    streams: int = Query(STREAMS, ge=1, le=256),
    gb_per_hour: float = Query(GB_PER_HOUR, ge=10, le=10000),
    slice_gb: int = Query(SLICE_GB, ge=10, le=10000),
    window_h: float = Query(WINDOW_H, ge=0.5, le=24),
) -> WeekResponse:
    """DCI-373, opt-in: which night each weekly full runs on, and the floor."""
    return leveled(
        week_answer(streams, gb_per_hour, slice_gb, window_h, rule=WEEK_RULE, note=WEEK_NOTE),
        level,
    )
