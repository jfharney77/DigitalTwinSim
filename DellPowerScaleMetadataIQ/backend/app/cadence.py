"""How often to export, how stale the answer is, and what a burst does (DCI-328).

Pure: no FastAPI, no IO, no clock, no random numbers. The main trace takes
Dell's example schedule as given and counts ``rate x age`` changes behind the
index. This module works out what sits under that line, from the engine's
constants and six labelled estimates (``ASSUMPTIONS``):

* a changelist holds entries that differ between two snapshots, not change
  events, so repeated edits coalesce: ``unique_changes_k``;
* a cycle costs ``D(P) = c0 + U(P) / X`` minutes, a part of the index is
  between ``D`` and ``D + P`` minutes old, and the job runs ``D / P`` of the
  time: ``age_stats``, ``min_period``, ``best_period``;
* a question across three clusters is as old as its oldest part:
  ``fleet_age``;
* a tick that fires while the job is busy is skipped (assumed; ``"queue"`` is
  the other rule): ``run_schedule``, and the ``bulk-acl`` trace.

Minutes are fractions here. ``simulate_bulk_acl`` samples the schedule at whole
minutes, which is why its ages agree with the main trace's rounded-up cycle.
Derivation and deviations from the catalog spec: ``spec_cadence.md``. A second
implementation that shares no code is ``tools/metadataiq_cadence_tables.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .engine import (
    CHANGELISTS,
    CLUSTERS,
    CYCLE_OVERHEAD_MINUTES,
    DOCS_MATCHED_K,
    EXPORT_RATE_K_PER_MIN,
    NET_NEW_DEN,
    NET_NEW_NUM,
    QUERY_MS,
    SCHEDULE_MINUTES,
    SNAPS,
    TRANSFERS,
    Cluster,
    batches_for,
    directories_walked_k,
    entries_k,
    entries_on_clusters_k,
    fleet_entries_k,
    query_reach,
    simulate,
    timeline,
    tree_walk_dirs_k,
)
from .leveling import L
from .models import (
    BurstOutcome,
    CadenceCluster,
    CadenceInputs,
    CadencePeriodRow,
    CadencePlan,
    CadenceState,
    ClusterPart,
    FleetAge,
    HostLoad,
    ScenarioInfo,
    SizingAssumption,
)

SCENARIO_ID = "bulk-acl"

#: Read on 2026-12-19. Neither says what happens to a tick that fires while a
#: cycle is still running; the skip rule below is this twin's assumption.
METADATAIQ_PAPER = "https://www.dell.com/en-us/infohub/articles/data-indexing-and-discovery-with-powerscale-onefs-metadataiq"
JOB_ENGINE_PAPER = "https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1"

#: Estimates. Share of each cluster's changes that land on a small hot set,
#: and that set's size in thousands of entries.
HOT_SETS: dict[str, tuple[float, int]] = {
    "c1": (0.6, 500),    # documents and mailboxes saved over and over
    "c2": (0.5, 2_000),  # render scratch
    "c3": (0.3, 50),     # the archive's own index files
}
#: Estimate: documents the index host takes per minute, thousands.
INGEST_K_PER_MIN = 1_500
#: Align the schedules while what arrives together stays under this share of
#: what the host can take in one period.
ALIGN_THRESHOLD = 0.1
#: The cluster the burst hits, and how much of its path (estimate: all of it).
BURST_CLUSTER = "c1"

PERIODS = (5, 15, 30, 60, 120)
C0 = float(CYCLE_OVERHEAD_MINUTES)
X = float(EXPORT_RATE_K_PER_MIN)


def cluster(cluster_id: str) -> Cluster:
    return next(c for c in CLUSTERS if c.id == cluster_id)


# --- unique changes ----------------------------------------------------------


def unique_changes_k(c: Cluster, minutes: float, hot: tuple[float, float] | None = None) -> float:
    """Distinct entries changed in ``minutes``, thousands.

    A share ``h`` of the changes falls on ``H`` hot entries, each a Poisson
    process at rate ``h R / H``; the rest fall on entries that are not hit
    twice. ``U(T) = H (1 - exp(-h R T / H)) + (1 - h) R T``.
    """
    h, hot_k = HOT_SETS[c.id] if hot is None else hot
    raw = c.changes_per_minute_k * minutes
    return hot_k * -math.expm1(-h * raw / hot_k) + (1.0 - h) * raw


def created_k(c: Cluster, minutes: float) -> float:
    """Entries that did not exist at the start, by the engine's one in five."""
    return c.changes_per_minute_k * minutes * NET_NEW_NUM / NET_NEW_DEN


def differing_k(c: Cluster, minutes: float, burst_k: float = 0.0) -> float:
    """Entries that differ after ``minutes`` in which a burst touched
    ``burst_k`` of them. No more than every entry that existed plus every
    entry created since: a burst on entries that changed anyway adds nothing.
    """
    ordinary = unique_changes_k(c, minutes)
    if burst_k <= 0:
        return ordinary
    return min(burst_k + ordinary, entries_k(c) + created_k(c, minutes))


# --- one cluster's cycle -----------------------------------------------------


def cycle_minutes_u(c: Cluster, span: float, burst_k: float = 0.0) -> float:
    """``D = c0 + U / X`` for a cycle covering ``span`` minutes of changes."""
    return C0 + differing_k(c, span, burst_k) / X


@dataclass(frozen=True)
class AgeStats:
    cycle_minutes: float
    mean_age: float
    worst_age: float
    job_share: float


def age_stats(c: Cluster, period: float) -> AgeStats:
    """While ``D <= P`` the age at a random moment is uniform on [D, D + P]."""
    d = cycle_minutes_u(c, period)
    return AgeStats(d, d + period / 2, d + period, d / period)


def min_period(c: Cluster, beta: float) -> float:
    """The smallest period whose job share ``D(P) / P`` is at most ``beta``.

    ``U`` is concave, so ``D(P) / P`` falls as ``P`` grows and one crossing
    exists. Bisection between ``c0 / beta`` (too short) and a doubling of it.
    """
    lo = C0 / beta
    hi = lo
    while age_stats(c, hi).job_share > beta:
        hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        if age_stats(c, mid).job_share > beta:
            lo = mid
        else:
            hi = mid
    return hi


def cost(c: Cluster, period: float, w: float) -> float:
    """Mean age plus ``w`` minutes for the whole job share."""
    s = age_stats(c, period)
    return s.mean_age + w * s.job_share


def best_period(c: Cluster, w: float) -> float:
    """The period that minimises ``cost``. Without the change stream it is
    ``sqrt(2 w c0)``; the stream moves it by hundredths of a minute."""
    lo, hi = 1.0, 2_880.0
    for _ in range(120):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if cost(c, a, w) < cost(c, b, w):
            hi = b
        else:
            lo = a
    return (lo + hi) / 2


# --- three clusters, one answer ----------------------------------------------


def part_age(c: Cluster, period: float, phase: float, t: float) -> float:
    d = cycle_minutes_u(c, period)
    return d + (t - phase - d) % period


def fleet_age(period: float, phases: tuple[float, ...] | None) -> tuple[float, float, float]:
    """Mean, worst and youngest age of the oldest part, over a random query time.

    ``phases`` gives each cluster's tick offset. Between two landings every
    part ages one minute a minute, so the oldest does too, and the mean is the
    sum of midpoint values. ``None`` means each cluster's phase is its own
    uniform draw: then ``P(max <= a)`` is a product of three ramps and the mean
    is the integral of one minus it, a cubic on each piece (Simpson is exact).
    """
    ds = [cycle_minutes_u(c, period) for c in CLUSTERS]
    worst = max(ds) + period
    if phases is None:
        cuts = sorted({0.0, *ds, *(d + period for d in ds)})

        def below(a: float) -> float:
            p = 1.0
            for d in ds:
                p *= min(1.0, max(0.0, (a - d) / period))
            return p

        mean = 0.0
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2
            mean += (b - a) * (6 - below(a) - 4 * below(mid) - below(b)) / 6
        return mean, worst, max(ds)
    cuts = sorted({0.0, period, *((p + d) % period for p, d in zip(phases, ds))})
    mean = 0.0
    youngest = worst
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        oldest = max(part_age(c, period, p, mid) for c, p in zip(CLUSTERS, phases))
        mean += (b - a) * oldest
        youngest = min(youngest, oldest - (b - a) / 2)
    return mean / period, worst, youngest


def staggered(period: float) -> tuple[float, ...]:
    n = len(CLUSTERS)
    return tuple(i * period / n for i in range(n))


# --- ticks, skipped or queued ------------------------------------------------


@dataclass(frozen=True)
class Cycle:
    tick: float        # when the snapshot was taken
    span: float        # minutes of changes it covers
    entries_k: float
    started: float     # when the changelist job began
    lands: float       # when the transfer finished

    @property
    def minutes(self) -> float:
        return self.lands - self.started


@dataclass(frozen=True)
class Schedule:
    cycles: tuple[Cycle, ...]
    missed: tuple[float, ...]  # ticks that found the job busy


def run_schedule(
    c: Cluster,
    period: float,
    bursts: tuple[tuple[float, float], ...] = (),
    *,
    start: float = 0.0,
    horizon: float,
    on_busy: str = "skip",
) -> Schedule:
    """Cycles of one cluster from the snapshot at ``start`` to ``horizon``.

    ``bursts`` are ``(minute, entries_k)``. ``on_busy="skip"`` drops a tick
    that fires during a cycle, so the next cycle covers a longer span.
    ``"queue"`` snapshots on every tick and runs the changelists one after
    another. Two cycles never overlap under either rule.
    """
    if on_busy not in ("skip", "queue"):
        raise ValueError(f"unknown rule {on_busy!r}")
    cycles: list[Cycle] = []
    missed: list[float] = []
    last_snapshot = start
    free_at = start
    k = 1
    while start + k * period <= horizon:
        tick = start + k * period
        k += 1
        busy = tick < free_at
        if busy:
            missed.append(tick)
            if on_busy == "skip":
                continue
        span = tick - last_snapshot
        burst = sum(b for at, b in bursts if last_snapshot < at <= tick)
        began = max(tick, free_at)
        took = cycle_minutes_u(c, span, burst)
        cycles.append(Cycle(tick, span, differing_k(c, span, burst), began, began + took))
        last_snapshot = tick
        free_at = began + took
    return Schedule(tuple(cycles), tuple(missed))


def indexed_snapshot(s: Schedule, t: float, start: float) -> float:
    """The snapshot the index reflects at ``t``: the last one that landed."""
    landed = [cy.tick for cy in s.cycles if cy.lands <= t]
    return landed[-1] if landed else start


def recovered_at(s: Schedule, period: float) -> float:
    """When a landing first leaves the index on the newest snapshot there is."""
    return next(
        cy.lands for cy in s.cycles[1:] if cy.lands - cy.tick < period
    )


def burst_outcome(period: float, on_busy: str) -> BurstOutcome:
    c = cluster(BURST_CLUSTER)
    burst = ((period / 2, float(entries_k(c))),)
    first = cycle_minutes_u(c, period, burst[0][1])
    s = run_schedule(c, period, burst, horizon=period + 4 * first + 6 * period, on_busy=on_busy)
    big = s.cycles[0]
    return BurstOutcome(
        rule=on_busy,
        label=(
            "A tick that finds the job busy is skipped (assumed)"
            if on_busy == "skip"
            else "Every tick takes its snapshot and the jobs queue"
        ),
        changelist_k=round(big.entries_k, 1),
        cycle_minutes=round(big.minutes, 2),
        lands_at=round(big.lands, 2),
        worst_age_minutes=round(big.lands, 2),
        ticks_missed=[round(t) for t in s.missed],
        recovered_at=round(recovered_at(s, period), 2),
    )


# --- the planner -------------------------------------------------------------

ASSUMPTIONS = [
    SizingAssumption(
        name="Hot set, ams-prod",
        value="60% of changes fall on 500 thousand entries",
        basis="estimate: documents and mailboxes saved over and over",
    ),
    SizingAssumption(
        name="Hot set, aus-media",
        value="50% of changes fall on 2,000 thousand entries",
        basis="estimate: render scratch",
    ),
    SizingAssumption(
        name="Hot set, sgp-archive",
        value="30% of changes fall on 50 thousand entries",
        basis="estimate: the archive's own index files",
    ),
    SizingAssumption(
        name="Index host ingest",
        value=f"{INGEST_K_PER_MIN:,} thousand documents a minute",
        basis="estimate; Dell publishes none",
    ),
    SizingAssumption(
        name="A tick that fires during a cycle",
        value="skipped; the queued alternative is shown beside it",
        basis=(
            "assumption. Dell's paper, read 2026-12-19, does not say. It does "
            "say the consumer takes the oldest checkpoint first when several "
            "wait. Dell's Job Engine paper lets three jobs run at once and "
            "puts ChangelistCreate in no exclusion set"
        ),
    ),
    SizingAssumption(
        name="The burst",
        value="every ams-prod entry once, halfway to the next tick",
        basis="estimate of a recursive permission change on the whole path",
    ),
    SizingAssumption(
        name="Export rate, cycle overhead, change rates",
        value=(
            f"{EXPORT_RATE_K_PER_MIN:,} thousand entries a minute, "
            f"{CYCLE_OVERHEAD_MINUTES} minutes, 5, 8 and 2 thousand a minute"
        ),
        basis="the twin's illustrative values; Dell publishes none",
    ),
]


def _burst_counts(period: float) -> tuple[int, int, int, float, int]:
    """At the last whole minute before the burst cycle lands: entries the
    index is missing on the burst cluster, and the main trace's rate x age."""
    c = cluster(BURST_CLUSTER)
    n = entries_k(c)
    lands = period + cycle_minutes_u(c, period, float(n))
    minute = math.ceil(lands) - 1
    missing = round(differing_k(c, minute, float(n)))
    linear = c.changes_per_minute_k * minute
    return n, missing, linear, missing / linear, minute


def plan(inputs: CadenceInputs | None = None) -> CadencePlan:
    inputs = inputs or CadenceInputs()
    p, beta, w = inputs.period, inputs.beta, inputs.w
    rows = []
    for c in CLUSTERS:
        s = age_stats(c, p)
        u = unique_changes_k(c, p)
        h, hot_k = HOT_SETS[c.id]
        rows.append(CadenceCluster(
            id=c.id, name=c.name, changes_per_minute_k=c.changes_per_minute_k,
            hot_share=h, hot_entries_k=hot_k,
            unique_k=round(u, 1),
            unique_ratio=round(u / (c.changes_per_minute_k * p), 3),
            cycle_minutes=round(s.cycle_minutes, 2),
            mean_age_minutes=round(s.mean_age, 2),
            worst_age_minutes=round(s.worst_age, 2),
            job_share=round(s.job_share, 4),
            min_period_minutes=round(min_period(c, beta), 2),
            best_period_minutes=round(best_period(c, w), 2),
        ))
    period_rows = []
    for q in PERIODS:
        stats = [age_stats(c, q) for c in CLUSTERS]
        period_rows.append(CadencePeriodRow(
            period=q,
            cycle_low=round(min(s.cycle_minutes for s in stats), 2),
            cycle_high=round(max(s.cycle_minutes for s in stats), 2),
            mean_age_low=round(min(s.mean_age for s in stats), 1),
            mean_age_high=round(max(s.mean_age for s in stats), 1),
            worst_age_low=round(min(s.worst_age for s in stats), 1),
            worst_age_high=round(max(s.worst_age for s in stats), 1),
            job_share_low=round(min(s.job_share for s in stats), 4),
            job_share_high=round(max(s.job_share for s in stats), 4),
        ))
    arriving = sum(unique_changes_k(c, p) for c in CLUSTERS)
    ratio = arriving / (INGEST_K_PER_MIN * p)
    fleet = []
    for fid, label, phases, note in (
        ("aligned", "Aligned: all three tick together", (0.0, 0.0, 0.0),
         "The parts age together, so the oldest is no older than any one of them."),
        ("independent", "Independent: each cluster set up on its own", None,
         "The mean over every way three unrelated schedules can fall."),
        ("staggered", "Staggered by a third of the period", staggered(p),
         "Spreads the load on the index host, and some part is always near its oldest."),
    ):
        mean, worst, youngest = fleet_age(p, phases)
        fleet.append(FleetAge(
            id=fid, label=label, mean_age_minutes=round(mean, 2),
            worst_age_minutes=round(worst, 2),
            youngest_age_minutes=round(youngest, 2), note=note,
        ))
    n, missing, linear, times, _ = _burst_counts(p)
    return CadencePlan(
        inputs=inputs,
        clusters=rows,
        period_rows=period_rows,
        floor_minutes=round(C0 / beta, 2),
        weight_closed_form_minutes=round(math.sqrt(2 * w * C0), 2),
        fleet=fleet,
        host=HostLoad(
            arriving_k=round(arriving, 1),
            ingest_k_per_minute=INGEST_K_PER_MIN,
            minutes=round(arriving / INGEST_K_PER_MIN, 2),
            ratio=round(ratio, 4),
            threshold=ALIGN_THRESHOLD,
            align=ratio < ALIGN_THRESHOLD,
        ),
        burst=[burst_outcome(p, "skip"), burst_outcome(p, "queue")],
        burst_entries_k=n,
        burst_missing_k=missing,
        burst_rate_times_age_k=linear,
        burst_times_too_low=round(times, 1),
        intro=L(
            standard=(
                "The schedule is the one setting a site chooses. A shorter "
                "period gives a fresher index and makes the cluster run its "
                "export job more of the time. This works out both from the "
                "twin's own rates."
            ),
            novice=(
                "Each storage cluster sends its changes to the search index on "
                "a timer, and the timer is the only thing a site gets to pick. "
                "Set it short and the index is closer to the truth, but the "
                "cluster spends more of its day preparing and sending. Set it "
                "long and the opposite happens. The figures below show that "
                "trade, using this example's made-up speeds."
            ),
            expert="Period against age and job share, from the twin's rates.",
        ),
        floor_note=L(
            standard=(
                "Every cycle costs 3 minutes before it sends a single entry, "
                "and at these rates the changes themselves add under a tenth "
                "of a minute. So the shortest period inside a job budget is "
                "close to 3 minutes divided by the budget: the fixed cost sets "
                "the floor, not the amount that changed."
            ),
            novice=(
                "Each round of sending starts with about 3 minutes of setting "
                "up, whatever has changed. The sending itself is quick, a few "
                "seconds here. So if a cluster may spend at most a tenth of "
                "its time on this, a round can start about every 30 minutes, "
                "because 3 is a tenth of 30. The setting-up time decides it. "
                "How busy the users are hardly matters."
            ),
            expert="P_min is about c0 / beta, since R / X is under 0.003.",
        ),
        fleet_note=L(
            standard=(
                "A question across all three clusters is as old as its oldest "
                "part. Staggering the schedules spreads the work on the index "
                "host and makes that answer older; aligning them makes it "
                "youngest. Here what arrives together is a small share of what "
                "the host is assumed to take, so aligning costs nothing."
            ),
            novice=(
                "An answer that covers all three clusters is only as fresh as "
                "the cluster that reported longest ago. If the three report at "
                "the same moment, they are all equally fresh. If they take "
                "turns, one of them is always the stale one, and the combined "
                "answer is older on average. Taking turns is kinder to the "
                "computer that holds the index, but in this example that "
                "computer has plenty to spare."
            ),
            expert="Fleet age is the max of the parts: aligned P/2, independent 3P/4, staggered 5P/6, plus D.",
        ),
        burst_note=L(
            standard=(
                "One recursive permission change touches every entry on "
                "ams-prod, so the next changelist is nearly the whole path and "
                "takes hours to cross. Until it lands the index shows the "
                "snapshot from before the change. Rate times age, the main "
                "trace's count, misses almost all of it."
            ),
            novice=(
                "An administrator changes who may open every file on one "
                "cluster, in a single command. Every file's record is now out "
                "of date at once. The next round has to send all of them "
                "again, which takes hours, not seconds. Until it finishes, the "
                "index still shows the old permissions. The simple sum this "
                "twin uses elsewhere, changes per minute times minutes, has no "
                "way to see a change like that."
            ),
            expert="A whole-path burst: D is about N / X, ticks inside it are missed, rate x age undercounts.",
        ),
        estimate_note=L(
            standard=(
                "Estimates, not Dell figures. Dell publishes no export rate, "
                "no cycle cost and no rule for a tick that fires during a "
                "cycle. The rates are this twin's illustrative values and the "
                "hot sets, the ingest rate and the skip rule are assumed."
            ),
            novice=(
                "None of these numbers comes from Dell. Dell does not say how "
                "fast a cluster sends its records, how long a round takes to "
                "set up, or what happens when the timer goes off while a round "
                "is still running. The speeds are this example's own, and the "
                "rest are stated guesses, listed in the table."
            ),
            expert="Estimates. X, c0 and the busy-tick rule are unpublished.",
        ),
        assumptions=ASSUMPTIONS,
    )


# --- the bulk-acl trace ------------------------------------------------------

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A bulk permission change",
    summary=(
        "Index intact. One recursive permission change touches every entry on "
        "ams-prod, and the next cycle takes hours."
    ),
    hero_metric=f"Oldest part of the index: {_burst_counts(SCHEDULE_MINUTES)[4]} minutes",
    basis=(
        "Change rates, export rate and cycle overhead are the twin's "
        "illustrative figures. The burst, the hot sets and the skipped tick "
        "are assumed."
    ),
)


def _n(x: float) -> str:
    return f"{round(x):,}"


def simulate_bulk_acl() -> list[CadenceState]:
    """From the main trace's last step: every ams-prod entry changes at once.

    The clock is the main trace's. ``base`` is its last snapshot, and the
    steps sit at whole minutes after it; each reads the continuous schedule.
    """
    tl = timeline()
    last = simulate()[-1]
    base = tl.s2
    period = SCHEDULE_MINUTES
    hit = cluster(BURST_CLUSTER)
    n_hit = entries_k(hit)
    burst_at = base + period // 2
    bursts = {hit.id: ((float(burst_at), float(n_hit)),)}
    horizon = base + 8 * period
    runs = {
        c.id: run_schedule(c, period, bursts.get(c.id, ()), start=base, horizon=horizon)
        for c in CLUSTERS
    }
    big = runs[hit.id].cycles[0]
    catch_up = runs[hit.id].cycles[1]
    last_before = math.ceil(big.lands) - 1
    landed_at = math.ceil(big.lands)
    others_landed = math.ceil(max(runs[c.id].cycles[0].lands for c in CLUSTERS if c.id != hit.id))
    recovered = math.ceil(catch_up.lands)
    missed = [round(t) for t in runs[hit.id].missed]
    walk_k = tree_walk_dirs_k()
    walked = directories_walked_k(query_reach())
    out: list[CadenceState] = []

    def add(phase: str, t: int, *, asked: bool = False, **kw) -> None:
        parts: list[ClusterPart] = []
        docs_shift = 0
        batches = last.batches_sent
        in_flight = 0.0
        busy_count = 0
        for c in CLUSTERS:
            run = runs[c.id]
            snap = indexed_snapshot(run, t, base)
            age = t - round(snap)
            burst = sum(b for at, b in bursts.get(c.id, ()) if snap < at <= t)
            flying = [cy for cy in run.cycles if cy.tick <= t < cy.lands]
            for cy in run.cycles:
                if cy.lands <= t:
                    batches += batches_for(round(cy.entries_k))
            in_flight += sum(cy.entries_k for cy in flying)
            busy_count += bool(flying)
            docs_shift += c.changes_per_minute_k * (round(snap) - tl.s0)
            parts.append(ClusterPart(
                id=c.id, name=c.name, age_minutes=age,
                rate_times_age_k=c.changes_per_minute_k * age,
                unique_k=round(differing_k(c, age, burst)),
                busy=bool(flying),
                skipped_ticks=sum(1 for m in run.missed if m <= t),
            ))
        out.append(CadenceState(
            step=len(out), phase=phase, elapsed_minutes=t,
            clusters_indexed=len(CLUSTERS),
            entries_on_clusters_k=entries_on_clusters_k(t),
            docs_in_index_k=fleet_entries_k() + docs_shift * NET_NEW_NUM // NET_NEW_DEN,
            changelist_entries_k=round(in_flight),
            batches_sent=batches,
            snapshots_held=len(CLUSTERS) + busy_count,
            cluster_full_passes=len(CLUSTERS),
            index_age_minutes=max(p.age_minutes for p in parts),
            changes_not_in_index_k=sum(p.rate_times_age_k for p in parts),
            unique_changes_not_in_index_k=sum(p.unique_k for p in parts),
            skipped_ticks=sum(p.skipped_ticks for p in parts),
            parts=parts,
            directories_walked_by_query=walked,
            tree_walk_avoided_dirs_k=walk_k,
            docs_matched_k=DOCS_MATCHED_K if asked else 0,
            query_ms=QUERY_MS if asked else 0,
            **kw,
        ))

    since = lambda t: t - base  # noqa: E731
    name = hit.name
    millions = n_hit // 1000
    big_k = _n(big.entries_k)
    big_min = _n(big.minutes)
    stale = since(last_before)
    linear = hit.changes_per_minute_k * stale
    missing = round(differing_k(hit, stale, float(n_hit)))
    quarter = hit.changes_per_minute_k * (burst_at - base)

    add(
        "steady", tl.cycle2_done,
        label="A cycle has just landed and every part of the index is 4 minutes old",
        description=L(
            standard=(
                "Where the main trace ends. All three clusters were "
                "snapshotted together and their changelists have crossed, so "
                "the index is as fresh as it gets on a 30-minute schedule."
            ),
            novice=(
                "This picks up where the main example stopped. All three "
                "storage clusters have just sent their latest changes, so the "
                "search index is about as up to date as it ever is: a few "
                "minutes behind."
            ),
            plain=(
                "The starting point is the last step of the main trace. Each "
                "cluster's most recent changelist has been transferred, and "
                "the index is 4 minutes behind all three."
            ),
            technical=(
                "Initial state equals the main trace's final step: snapshot "
                f"at minute {base}, transfer complete, every part aged 4 minutes."
            ),
            expert="Main trace's end state. All parts 4 min old.",
        ),
        active_regions=["index", "kibana", "client"],
    )
    add(
        "burst", burst_at,
        label=f"One command changes the permissions on all {millions} million entries of {name}",
        description=L(
            standard=(
                f"An administrator runs a recursive permission change on "
                f"{hit.path}. Each of the {millions} million entries now "
                "differs from the last snapshot, in the same quarter of an "
                f"hour in which users changed about {quarter} thousand. The main "
                "trace's count, rate times age, cannot see it. The size of "
                "the change is an estimate of a realistic admin action."
            ),
            novice=(
                "Someone in charge of the Amsterdam cluster changes who is "
                "allowed to open the files, for every file and folder at "
                f"once. That is {millions} million records that no longer "
                "match what the index holds. Ordinary work changes a few "
                "thousand records a minute, so this one command is thousands "
                "of times more than a normal quarter of an hour."
            ),
            plain=(
                f"A recursive permission change is applied to {hit.path}. "
                f"All {millions} million files and directories now have "
                "different metadata from the last snapshot. Normal activity "
                "on this cluster is 5 thousand changes a minute."
            ),
            technical=(
                f"Recursive ACL change over {hit.path}: {n_hit:,} K entries "
                "modified between snapshots, against 5 K/min of ordinary "
                "change. Burst size is an estimate."
            ),
            expert=f"Recursive ACL change: {n_hit:,} K entries dirty on {name}.",
        ),
        active_regions=[hit.region("fs")],
    )
    add(
        "long-cycle", base + period,
        label=(
            f"The next tick: {name}'s changelist is {big_k} thousand entries, "
            f"not {_n(unique_changes_k(hit, period))}"
        ),
        description=L(
            standard=(
                "All three clusters snapshot on schedule. Two changelists are "
                f"ordinary. {name}'s lists every entry that existed plus the "
                f"{_n(created_k(hit, period))} thousand created since: {big_k} thousand, which at the "
                f"twin's 3,000 thousand a minute is {big_min} minutes of "
                "export. Entries users changed anyway are in the list once, "
                "not twice."
            ),
            novice=(
                "The half-hourly timer goes off and each cluster works out "
                "what has changed. For two of them that is the usual small "
                "list. For Amsterdam the list is every record it has, because "
                "every one was touched. Sending it will take over two hours "
                "at this example's speed, where a normal list takes seconds."
            ),
            plain=(
                "The schedule fires on all three clusters. Austin and "
                "Singapore produce normal changelists. Amsterdam's changelist "
                f"holds {big_k} thousand entries, almost its whole path, and "
                f"needs about {big_min} minutes to transfer."
            ),
            technical=(
                f"Tick at +{period} min. {name}: changelist "
                f"min(burst + U(30), N + created) = {big_k} K, "
                f"D = 3 + {big_k} / 3,000 = {big.minutes:.2f} min. Others: "
                "D about 3.05 min."
            ),
            expert=f"{name} changelist {big_k} K, D {big.minutes:.0f} min.",
        ),
        active_regions=[*SNAPS, *CHANGELISTS],
    )
    add(
        "others-land", others_landed,
        label=f"Two clusters land in {since(others_landed) - period} minutes, and {name} has only started",
        description=L(
            standard=(
                "The index now has three parts of different ages. Austin's "
                "and Singapore's are 4 minutes old. Amsterdam's still shows "
                "the snapshot from before the change, and a question across "
                "all three is as old as that part."
            ),
            novice=(
                "Austin and Singapore finish sending and their part of the "
                "index is fresh again. Amsterdam is still sending. Anyone who "
                "asks about all three clusters gets an answer that is fresh "
                "for two of them and half an hour old, and getting older, "
                "for the third."
            ),
            plain=(
                "The Austin and Singapore changelists have been transferred. "
                "The Amsterdam transfer continues. The index reflects a "
                "recent snapshot for two clusters and the old one for the "
                "third."
            ),
            technical=(
                f"+{since(others_landed)} min: c2 and c3 parts aged 4 min, c1 "
                f"part aged {since(others_landed)} min and in flight. Fleet "
                "age is the maximum."
            ),
            expert="c2, c3 landed. c1 in flight. Fleet age follows c1.",
        ),
        active_regions=[
            hit.region("changelist"), hit.region("transfer"),
            *(c.region("transfer") for c in CLUSTERS if c.id != hit.id),
            "wan", "index",
        ],
    )
    add(
        "skipped", missed[-1], cycle_cost=6,
        label=f"{len(missed)} ticks come and go while {name} is still exporting",
        description=L(
            standard=(
                f"The schedule fired at {', '.join(str(since(m)) for m in missed)} "
                f"minutes and each time {name}'s job was still running, so no "
                "new cycle started there. That a busy tick is skipped is this "
                "twin's assumption; Dell's paper does not say. The other two "
                "clusters cycled normally each time."
            ),
            novice=(
                "The timer keeps going off every half hour. Austin and "
                "Singapore send their small lists each time. Amsterdam is "
                "still busy with the huge one, so its timer going off does "
                "nothing, four times in a row. Dell does not say what really "
                "happens in that case; skipping the turn is this example's "
                "guess."
            ),
            plain=(
                f"{len(missed)} scheduled ticks pass while the {name} export is still "
                "in progress. This twin assumes a tick is skipped when the "
                "previous cycle has not finished. Dell's documentation does "
                "not state the behaviour."
            ),
            technical=(
                f"Ticks at +{', +'.join(str(since(m)) for m in missed)} min "
                "found c1 busy: skipped (assumed rule). c2 and c3 unaffected."
            ),
            expert=f"{len(missed)} ticks skipped on c1 (assumed rule).",
        ),
        active_regions=[
            hit.region("changelist"), hit.region("transfer"),
            *(c.region(p) for c in CLUSTERS if c.id != hit.id for p in ("snap", "changelist")),
            "wan", "index",
        ],
    )
    add(
        "stale", last_before, asked=True,
        label=f"A question is answered from permissions that are {stale} minutes old",
        description=L(
            standard=(
                f"The last minute before the big changelist lands. The index "
                f"still shows {name} as it was before the change: "
                f"{_n(missing)} thousand of its entries differ, where rate "
                f"times age says {linear:,} thousand, about "
                f"{round(missing / linear)} times too few. The question still "
                "walks no directory. It is answered at once, from the old "
                "permissions."
            ),
            novice=(
                "Nearly three hours after the change, someone asks the index "
                "a question. They get an answer straight away, and no folder "
                "on any cluster is opened. But for Amsterdam the answer "
                "describes every file as it was before the permissions "
                "changed. The index is quick, and for now it is wrong about "
                "all of that cluster."
            ),
            plain=(
                f"A query is run {stale} minutes after the last snapshot the "
                f"index holds for {name}. It is answered from the index with "
                f"no directory walk. Every one of the cluster's entries is "
                "out of date in the index, far more than the simple rate "
                "times age estimate suggests."
            ),
            technical=(
                f"+{stale} min: c1 part aged {stale} min. Entries differing "
                f"{_n(missing)} K against rate x age {linear:,} K, a factor "
                f"of {missing / linear:.0f}. Query reach unchanged: Kibana "
                "and the index."
            ),
            expert=f"c1 age {stale} min. {_n(missing)} K stale against {linear:,} K by rate x age.",
        ),
        active_regions=["client", "kibana", "index"],
    )
    add(
        "landed", landed_at,
        label=f"The changelist lands, and that part of the index is already {landed_at - round(big.tick)} minutes old",
        description=L(
            standard=(
                "The new permissions are in the index. It now reflects the "
                f"snapshot the cycle started from, {landed_at - round(big.tick)} "
                "minutes ago, so everything users did during the export is "
                "still to come."
            ),
            novice=(
                "The huge list has finally arrived and the index shows the "
                "new permissions. It shows Amsterdam as it was when the "
                "sending started, though, which was well over two hours ago. "
                "Whatever people have done since then is not in it yet."
            ),
            plain=(
                f"The {name} transfer completes. The index reflects the "
                "snapshot taken when that cycle began, so it is still more "
                "than two hours behind for this cluster."
            ),
            technical=(
                f"+{since(landed_at)} min: c1 lands. Indexed snapshot moves "
                f"to +{period} min; part age {landed_at - round(big.tick)} min."
            ),
            expert=f"c1 landed. Age {landed_at - round(big.tick)} min.",
        ),
        active_regions=[hit.region("transfer"), "wan", "index"],
    )
    add(
        "catch-up", round(catch_up.tick),
        label=f"The first tick that finds {name} free covers {round(catch_up.span)} minutes of changes",
        description=L(
            standard=(
                "One cycle now carries what five would have. Repeated saves "
                f"to the same files count once, so it lists "
                f"{_n(catch_up.entries_k)} thousand entries where the raw "
                f"change count is {hit.changes_per_minute_k * round(catch_up.span):,} "
                f"thousand, and it takes {catch_up.minutes:.1f} minutes."
            ),
            novice=(
                "The timer goes off again and this time Amsterdam is free. "
                "It sends everything that changed in the two and a half hours "
                "it was busy. A file saved ten times in that period is still "
                "only one record to send, so the list is shorter than the "
                "number of changes and crosses in a few minutes."
            ),
            plain=(
                f"The next cycle on {name} covers the {round(catch_up.span)} "
                "minutes since its previous snapshot. Entries changed several "
                "times appear once in the changelist, so it is smaller than "
                "the number of change events."
            ),
            technical=(
                f"+{since(round(catch_up.tick))} min: span "
                f"{round(catch_up.span)} min, U = {_n(catch_up.entries_k)} K "
                f"of {hit.changes_per_minute_k * round(catch_up.span):,} K raw, "
                f"D = {catch_up.minutes:.2f} min."
            ),
            expert=f"Catch-up cycle: {round(catch_up.span)} min span, D {catch_up.minutes:.1f} min.",
        ),
        active_regions=[*SNAPS, *CHANGELISTS],
    )
    add(
        "recovered", recovered,
        label=f"Every part is 4 minutes old again, {since(recovered)} minutes after the last clean snapshot",
        description=L(
            standard=(
                "The index is as fresh as before. One command cost "
                f"{len(missed)} skipped cycles and about three hours in which "
                f"{name}'s part of every answer was out of date. A shorter "
                "period would not have helped: the export rate set the wait."
            ),
            novice=(
                "Everything is back to normal: all three parts of the index "
                "are a few minutes behind. One command on one cluster meant "
                "about three hours of answers that were wrong for that "
                "cluster. Setting the timer shorter would not have changed "
                "that, because the wait was the time needed to send every "
                "record again."
            ),
            plain=(
                "All three clusters are back on the normal cycle and the "
                "index is 4 minutes behind each. The bulk change caused about "
                "three hours of stale results for one cluster. The delay came "
                "from the export rate, not from the schedule."
            ),
            technical=(
                f"+{since(recovered)} min: all parts aged 4 min. Recovery "
                "time is N / X plus one period; the schedule interval does "
                "not shorten it."
            ),
            expert="Recovered. Outage is N / X, independent of P.",
        ),
        active_regions=[*TRANSFERS, "wan", "index"],
    )
    return out
