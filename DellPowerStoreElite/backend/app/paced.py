"""The join trace with the copy paced from the service floor (DCI-314).

An opt-in scenario: ``GET /api/join?scenario=paced-copy``, with an optional
``&share=<1..15>`` (the copy's share of the prior array, default the cap). The
default trace (``engine.simulate()``) is unchanged and stays the one the tour
plays; this module rewrites the rebalance from the law in ``pace.py`` instead
of the default trace's hand-set clock.

What changes, and why:

* The copy takes a share ``u`` of the prior array, at most the
  ``1 - SERVICE_FLOOR_PCT / 100`` (15 %) the floor allows. It runs at
  ``u * mu / k`` MB/s, and the window is the reduced estate over that rate: at
  the cap 240 TB at 1,875 MB/s is 128,000 s, about 35.6 hours, where the
  default trace gives the copy 20,880 s (5.8 hours). The window's end moves to
  ``720 +`` that many seconds and every later step moves by the same amount.
* Hosts whose volumes are still on the prior array get ``1 - u`` of what they
  would get without the copy (the shared-server result: the queue depth
  cancels). Volumes already on the Elite are served as in the default trace,
  which rises from the baseline to its 1.2x workload limit in proportion to
  the share moved. So served IOPS is
  ``250 * (1 - m) * (1 - u) + 300 * m`` thousands, ``m`` the share moved. The
  Elite's side is not charged: the model is the prior array alone.
* The default trace's mid-copy step keeps its place in the window, so the
  same 66 % of volumes have moved there; only its clock, IOPS and prose move.
* One step is added at the start of the copy, an hour in, so the dip is
  visible: the default trace has no step there. The trace therefore has
  twelve steps, not eleven; ``#step=`` links into it are its own.

Every constant is the pace model's estimate (``pace.py`` lists them with
their sources). Pure like the engine: no FastAPI, no IO, no timers.
"""

from __future__ import annotations

from .engine import (
    _BASE_IOPS,
    _COPY_END_S,
    _COPY_START_S,
    _MOVE_LIMIT_IOPS,
    SERVICE_FLOOR_PCT,
    simulate,
)
from .leveling import L
from .models import JoinState, PacedPlan, ScenarioInfo, SourceLink
from .pace import (
    CAP_PCT,
    DELL_CLUSTERING_PAPER,
    DELL_ELITE_BLOG,
    ESTATE_EFFECTIVE_TB,
    PRIOR_REDUCTION,
    SECONDS_PER_HOUR,
    copy_hours,
    copy_rate_mb_s,
)

DEFAULT_ID = "live-join"
SCENARIO_ID = "paced-copy"

#: Shares of the prior array the copy may take, percent: up to the floor's cap.
SHARES = tuple(range(1, CAP_PCT + 1))
_DEFAULT_SPAN_S = _COPY_END_S - _COPY_START_S
FIRST_HOUR_S = _COPY_START_S + SECONDS_PER_HOUR
_MOVED_TB = round(ESTATE_EFFECTIVE_TB / PRIOR_REDUCTION)


def _check(share_pct: int) -> None:
    if share_pct not in SHARES:
        raise ValueError(f"copy share must be 1 to {CAP_PCT} %, got {share_pct}")


def copy_seconds(share_pct: int) -> int:
    """Seconds to move the reduced estate at this share: the pace model's
    figure, to the whole second (exactly 128,000 at the cap)."""
    _check(share_pct)
    return round(
        copy_hours(ESTATE_EFFECTIVE_TB, PRIOR_REDUCTION, share_pct / 100)
        * SECONDS_PER_HOUR
    )


def moved_pct(elapsed_s: int, span: int) -> int:
    """Share of the estate's volumes on the Elite, whole percent, rounded half
    up: the default trace's constant-rate assumption over a window of ``span``
    seconds."""
    done = min(max(elapsed_s - _COPY_START_S, 0), span)
    return (200 * done + span) // (2 * span)


def served_iops(pct_moved: int, copy_share_pct: int) -> int:
    """Served IOPS (thousands), rounded half up. Volumes still on the prior
    array are served at ``1 - u`` of the baseline; moved volumes as in the
    default trace (baseline rising to the 1.2x limit with the share moved)."""
    prior = _BASE_IOPS * (100 - pct_moved) * (100 - copy_share_pct)  # x 10^4
    elite = _MOVE_LIMIT_IOPS * pct_moved * 100  # x 10^4
    return (2 * (prior + elite) + 10_000) // 20_000


def _hours(seconds: int) -> float:
    return round(seconds / SECONDS_PER_HOUR, 1)


_DEFAULT_H = _hours(_DEFAULT_SPAN_S)


def _first_hour_prose(share: int, m: int, iops: int, rate: str, hours: float,
                      seconds: int) -> str:
    keep = 100 - share
    pct = f"{m}%" if m else "under 1%"
    cap = (" That is the most the rule allows." if share == CAP_PCT
           else f" The rule would allow {CAP_PCT}%.")
    return L(
        novice=(
            f"The move begins, and this time the old array is told how hard "
            f"it may work at copying. The rule from the start of the story is "
            f"that the computers using it keep at least {SERVICE_FLOOR_PCT}% "
            f"of their usual speed. Here the copy gets {share}% of the old "
            f"array's effort.{cap} An hour in, {pct} of the volumes have "
            f"moved, and the computers whose data is still on the old array "
            f"feel the copy: the speed reads {iops}K, down from "
            f"{_BASE_IOPS}K. That is slow on purpose. At this pace the whole "
            f"move takes about {hours:g} hours, not the {_DEFAULT_H:g} hours "
            f"the main story shows. The numbers behind it are estimates."
        ),
        plain=(
            f"The copy begins with {share}% of the prior array.{cap} That "
            f"share moves about {rate} MB a second. An hour in, {pct} of the "
            f"volumes are on the Elite. Hosts still on the prior array get "
            f"{keep}% of their normal rate, so served IOPS dips to {iops}K. "
            f"At this rate the move takes about {hours:g} hours. All of it "
            f"rests on the pace model's estimates."
        ),
        standard=(
            f"The copy starts with {share}% of the prior array (the "
            f"{SERVICE_FLOOR_PCT}% service floor leaves at most {CAP_PCT}%), "
            f"which the pace model turns into {rate} MB/s. Hosts whose volumes "
            f"are still on the prior array are served at {keep}% of their "
            f"rate, so an hour in, with {pct} of the volumes moved, served "
            f"IOPS reads {iops}K against the {_BASE_IOPS}K baseline. The "
            f"{_MOVED_TB} TB of reduced data takes about {hours:g} hours at "
            f"this pace, where the default trace draws {_DEFAULT_H:g}. "
            f"Estimates, from the pace model."
        ),
        technical=(
            f"u = {share}% (cap {CAP_PCT}%), c = u*mu/k = {rate} MB/s, T = "
            f"{_MOVED_TB} TB / c = {seconds:,} s ({hours:g} h). At t = "
            f"{FIRST_HOUR_S:,} s, m = {pct}: X = 250(1 - m)(1 - u) + 300m = "
            f"{iops}K. Prior-array hosts at {keep}%; downtime 0. Estimated "
            f"mu, k, reduction."
        ),
        expert=(
            f"u = {share}% (cap {CAP_PCT}%): {rate} MB/s, {hours:g} h for "
            f"{_MOVED_TB} TB. m = {pct}, {iops}K; prior hosts {keep}%."
        ),
    )


def _middle_prose(share: int, m: int, iops: int, at_s: int, end_s: int) -> str:
    keep = 100 - share
    at_h, left_h = _hours(at_s), _hours(end_s - at_s)
    return L(
        novice=(
            f"About {at_h:g} hours have passed on the clock, and the copy is "
            f"still running at the same careful pace. About two thirds of the "
            f"volumes ({m}%) now live on the Elite, and the Elite answers for "
            f"them. The rest are still on the old array, and the computers "
            f"using those still get {keep}% of their usual speed. Because more "
            f"of the work is now on the faster box, the overall speed has "
            f"climbed to {iops}K. Nobody has been cut off at any point. The "
            f"move still has about {left_h:g} hours to go."
        ),
        plain=(
            f"About {at_h:g} hours in, {m}% of the volumes are on the Elite "
            f"and served by it. The rest are on the prior array, whose hosts "
            f"still get {keep}% of their rate while the copy runs. With most "
            f"volumes moved, served IOPS is {iops}K. The downtime counter has "
            f"not moved, and the copy needs about {left_h:g} more hours."
        ),
        standard=(
            f"Still at the {share}% share, about {at_h:g} hours in: {m}% of "
            f"the volumes are on the Elite and served through its ports, the "
            f"rest on the prior array, whose hosts stay at {keep}% of their "
            f"rate while the copy runs. Served IOPS is {iops}K, the taxed "
            f"prior share plus the moved share under the trace's 1.2x limit. "
            f"This is the longest stage: the copy ends at about "
            f"{_hours(end_s):g} hours on this clock."
        ),
        technical=(
            f"t = {at_s:,} s, m = {m}%: X = 250(1 - m)(1 - u) + 300m = "
            f"{iops}K at u = {share}%. Both front ends active; "
            f"served_by_elite_pct == data_on_elite_pct. Copy ends at t = "
            f"{end_s:,} s. Floor and downtime 0 hold."
        ),
        expert=(
            f"t = {at_h:g} h, m = {m}%, u = {share}%: {iops}K. Copy ends at "
            f"{end_s:,} s; downtime 0."
        ),
    )


def simulate_paced(share_pct: int = CAP_PCT) -> list[JoinState]:
    """The join with the copy taking ``share_pct`` % of the prior array: twelve
    steps, the same phases, downtime still zero, and a copy that takes about
    35.6 hours at the cap and longer below it."""
    span = copy_seconds(share_pct)
    end = _COPY_START_S + span
    shift = end - _COPY_END_S
    base = simulate()
    copy_step, last_move = [s for s in base if s.phase == "rebalance"]
    before = [s for s in base if s.step < copy_step.step]
    after = [s for s in base if s.step > last_move.step]
    n = copy_step.step

    m = moved_pct(FIRST_HOUR_S, span)
    iops = served_iops(m, share_pct)
    first_hour = copy_step.model_copy(update=dict(
        label="The copy starts at the chosen pace",
        description=_first_hour_prose(
            share_pct, m, iops, f"{copy_rate_mb_s(share_pct / 100):,.0f}",
            _hours(span), span),
        iops_thousands=iops,
        elapsed_seconds=FIRST_HOUR_S,
        data_on_elite_pct=m,
        served_by_elite_pct=m,
        cycle_cost=2,
    ))

    # The default step's place in its window, (t - start) / span, half up.
    into = copy_step.elapsed_seconds - _COPY_START_S
    at = _COPY_START_S + (2 * into * span + _DEFAULT_SPAN_S) // (2 * _DEFAULT_SPAN_S)
    m = moved_pct(at, span)
    iops = served_iops(m, share_pct)
    middle = copy_step.model_copy(update=dict(
        step=n + 1,
        label="Two thirds of the volumes have moved",
        description=_middle_prose(share_pct, m, iops, at, end),
        iops_thousands=iops,
        elapsed_seconds=at,
        data_on_elite_pct=m,
        served_by_elite_pct=m,
    ))

    # Nothing is left on the prior array to charge, so only the clock moves.
    later = [
        s.model_copy(update=dict(
            step=s.step + 1, elapsed_seconds=s.elapsed_seconds + shift))
        for s in [last_move, *after]
    ]
    return [*before, first_hour, middle, *later]


def paced_plan(share_pct: int = CAP_PCT) -> PacedPlan:
    span = copy_seconds(share_pct)
    return PacedPlan(
        copy_share_pct=share_pct,
        cap_pct=CAP_PCT,
        floor_pct=SERVICE_FLOOR_PCT,
        prior_hosts_iops_thousands=_BASE_IOPS * (100 - share_pct) / 100,
        copy_rate_mb_per_s=round(copy_rate_mb_s(share_pct / 100), 1),
        moved_tb=_MOVED_TB,
        reduction=PRIOR_REDUCTION,
        copy_seconds=span,
        copy_hours=_hours(span),
        copy_end_seconds=_COPY_START_S + span,
        default_copy_hours=_DEFAULT_H,
        shift_seconds=span - _DEFAULT_SPAN_S,
    )


#: Every share, built once at import so the leveled prose is registered.
PACED = {p: (simulate_paced(p), paced_plan(p)) for p in SHARES}
_CAP_PLAN = PACED[CAP_PCT][1]
_COPY_H = _CAP_PLAN.copy_hours
_RATE = f"{_CAP_PLAN.copy_rate_mb_per_s:,.0f}"

_SOURCES = [
    SourceLink(
        label="Dell blog: Introducing PowerStore Elite (the 5:1 to 6:1 guarantee)",
        url=DELL_ELITE_BLOG,
    ),
    SourceLink(
        label="Dell PowerStore: Clustering and High Availability (H18157), Migration",
        url=DELL_CLUSTERING_PAPER,
    ),
]

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    name="The join as drawn",
    summary=L(
        novice=(
            "The main story: the new Elite joins the old array's cluster, the "
            "volumes move across, and nobody is ever cut off. Its clock is a "
            "drawing, chosen so the whole thing fits on one page, and the "
            "copy in it is not slowed down by the old array's other work."
        ),
        plain=(
            "The default trace: the Elite joins, volumes move live, the "
            "downtime counter stays at zero. Its clock is illustrative, and "
            "the copy in it costs the hosts nothing."
        ),
        standard=(
            "The default trace: join, live rebalance and cutover with zero "
            "downtime, on an illustrative clock whose copy charges the hosts "
            "nothing."
        ),
        technical=(
            "Default trace; illustrative clock (20,880 s copy window); copy "
            "untaxed; downtime 0."
        ),
        expert="Default trace; illustrative, untaxed copy.",
    ),
    hero_metric="downtime, zero seconds",
    basis=(
        "Timings, IOPS and capacities are the trace's own illustrative "
        "figures, shaped by Dell's launch claims."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="Copy paced from the service floor (estimate)",
    summary=L(
        novice=(
            f"The same move, but the copy is held to a speed the old array "
            f"can spare. The computers using it must keep "
            f"{SERVICE_FLOOR_PCT}% of their usual speed, so copying gets at "
            f"most {CAP_PCT}% of the old array's effort. At that limit the "
            f"move takes about {_COPY_H:g} hours instead of {_DEFAULT_H:g}; "
            f"giving the copy less is kinder to those computers and takes "
            f"longer. Still no downtime."
        ),
        plain=(
            f"The rebalance redrawn from the pace model: the copy takes a "
            f"share of the prior array, at most the {CAP_PCT}% the "
            f"{SERVICE_FLOOR_PCT}% floor leaves, and hosts still there lose "
            f"that share. At the limit the copy takes about {_COPY_H:g} hours, "
            f"not {_DEFAULT_H:g}; a smaller share takes longer. Downtime "
            f"stays at zero."
        ),
        standard=(
            f"The rebalance with the copy paced by its share of the prior "
            f"array, at most the {CAP_PCT}% the {SERVICE_FLOOR_PCT}% floor "
            f"leaves. At that cap it runs at {_RATE} MB/s and takes about "
            f"{_COPY_H:g} hours for {_MOVED_TB} TB of reduced data, against "
            f"the default trace's {_DEFAULT_H:g}; a smaller share costs the "
            f"hosts less and takes longer."
        ),
        technical=(
            f"u <= {CAP_PCT}%; at the cap {_RATE} MB/s, T = "
            f"{_CAP_PLAN.copy_seconds:,} s ({_COPY_H:g} h, {_MOVED_TB} TB at "
            f"{PRIOR_REDUCTION:g}:1), T ~ 1/u. X = 250(1 - m)(1 - u) + 300m; "
            f"later steps shift with the window."
        ),
        expert=(
            f"u <= {CAP_PCT}%, T ~ 1/u, {_COPY_H:g} h at the cap; prior hosts "
            f"at 1 - u."
        ),
    ),
    hero_metric=f"copy hours, about {_COPY_H:g} at the cap",
    basis=(
        f"An estimate. The prior array's capacity (400,000 IOPS-equivalents) "
        f"and the copy's cost (32 per MB/s) are the twin's guesses; the "
        f"{PRIOR_REDUCTION:g}:1 reduction is Dell's guarantee for the "
        f"generation before Elite (Dell's Elite launch blog, read on "
        f"2026-12-19; it returned HTTP 403 when re-checked on 2026-12-26), "
        f"taken as this estate's actual ratio. "
        f"Dell's clustering paper names no copy-rate setting, so the pace is "
        f"the model's, not a PowerStore control. Moved unreduced, the copy "
        f"would take about five times as long."
    ),
    sources=_SOURCES,
)

SCENARIOS = [DEFAULT, SCENARIO]
