"""How fast the live rebalance may copy (DCI-314).

The join trace states a service floor (``SERVICE_FLOOR_PCT``: hosts keep at
least 85 % of baseline) and a copy window on its own clock, and sets each by
hand. This module is the law that connects them. It is pure arithmetic, it is
served on its own route (``GET /api/pace``), and it changes nothing in the
trace.

The model. The prior array is one shared server of capacity ``mu``
(IOPS-equivalents a second). Hosts keep ``q`` I/Os outstanding, so they are
served ``X = q / R`` with response time ``R = 1 / (mu' - X)``, where ``mu'``
is the capacity the copy leaves them. The copy runs at ``c`` MB/s and each
MB/s costs ``k`` IOPS-equivalents, so ``mu' = mu - k*c``. Solving the two
together:

    X = q * (mu - k*c) / (1 + q)        so        X / X0 = 1 - u,  u = k*c / mu

The queue depth cancels: the served share depends only on the share ``u`` of
the array the copy takes. So a floor on service is a cap on the copy's share,
and the share sets the copy rate and therefore the hours.

Every constant below is an estimate unless its ``source`` names a page. The
structure (floor, then share, then hours) is the result; the hours move by
large factors with the constants, and the page shows them beside the answer.
"""

from __future__ import annotations

from .engine import SERVICE_FLOOR_PCT, simulate
from .leveling import L
from .models import PaceConstant, PaceResponse, PaceRow, PaceWindow

# Where the estate figures come from: the trace's own steps.
_TRACE = simulate()
BASE_IOPS_THOUSANDS = _TRACE[0].iops_thousands
ESTATE_EFFECTIVE_TB = _TRACE[0].effective_tb
_REBALANCE = [s for s in _TRACE if s.phase == "rebalance"]
_MESH = [s for s in _TRACE if s.phase == "mesh"]
# The copy window on the trace's illustrative clock: from the step that
# brings the cluster network up to the last rebalance step.
WINDOW_S = _REBALANCE[-1].elapsed_seconds - _MESH[-1].elapsed_seconds

# The prior array's capacity, in IOPS-equivalents a second. An estimate: no
# Dell performance figure for a named prior model was read. It is set above
# the 250k the trace has the array serving, so the array is busy, not full.
ARRAY_CAPACITY_IOPS = 400_000
# What one MB/s of copy costs the array, in IOPS-equivalents. An estimate: a
# streamed megabyte is taken to cost as much as 32 random 8 KiB reads.
COPY_COST_IOPS_PER_MB_S = 32
# The data reduction ratio of the bytes that move, if the copy moves reduced
# data. Dell's guarantee for the generation before Elite is 5:1 (the Elite
# launch blog: "from 5:1 to 6:1"). Taking this estate to reduce at exactly
# the guaranteed rate is the twin's assumption. The catalog item that asked
# for this model assumed 4:1; the tests pin its table beside this one.
PRIOR_REDUCTION = 5.0
SPEC_REDUCTION = 4.0

DELL_ELITE_BLOG = "https://www.dell.com/en-us/blog/introducing-powerstore-elite-built-to-lead-in-an-unpredictable-world/"
DELL_CLUSTERING_PAPER = "https://infohub.delltechnologies.com/en-us/l/dell-powerstore-clustering-and-high-availability/migration-11/"

MB_PER_TB = 1_000_000
SECONDS_PER_HOUR = 3600


def served_share(u: float) -> float:
    """Share of baseline the hosts are served while the copy takes ``u``."""
    return 1.0 - u


def served_iops(q: float, capacity_iops: float, cost_per_mb_s: float,
                copy_mb_s: float) -> float:
    """The closed form itself, with the queue depth left in: hosts holding
    ``q`` I/Os outstanding against the capacity the copy leaves."""
    return q * (capacity_iops - cost_per_mb_s * copy_mb_s) / (1.0 + q)


def max_copy_share(floor_pct: float) -> float:
    """The largest share the copy may take with hosts at the floor."""
    return (100.0 - floor_pct) / 100.0


def copy_rate_mb_s(u: float, capacity_iops: float = ARRAY_CAPACITY_IOPS,
                   cost_per_mb_s: float = COPY_COST_IOPS_PER_MB_S) -> float:
    """MB/s the copy runs at when it takes share ``u`` of the array."""
    return u * capacity_iops / cost_per_mb_s


def copy_hours(tb: float, reduction: float, u: float,
               capacity_iops: float = ARRAY_CAPACITY_IOPS,
               cost_per_mb_s: float = COPY_COST_IOPS_PER_MB_S) -> float:
    """Hours to move ``tb`` effective terabytes that occupy ``tb / reduction``
    on the wire, at share ``u``."""
    rate = copy_rate_mb_s(u, capacity_iops, cost_per_mb_s)
    return (tb / reduction) * MB_PER_TB / rate / SECONDS_PER_HOUR


def window_needs_share(tb: float, reduction: float, window_s: float,
                       capacity_iops: float = ARRAY_CAPACITY_IOPS,
                       cost_per_mb_s: float = COPY_COST_IOPS_PER_MB_S) -> float:
    """The share of the array a copy would need to finish in ``window_s``."""
    rate = (tb / reduction) * MB_PER_TB / window_s
    return rate * cost_per_mb_s / capacity_iops


def window_check(tb: float, reduction: float, window_s: float,
                 floor_pct: float = SERVICE_FLOOR_PCT,
                 capacity_iops: float = ARRAY_CAPACITY_IOPS,
                 cost_per_mb_s: float = COPY_COST_IOPS_PER_MB_S) -> tuple[float, bool]:
    """(share the window needs, whether that share is inside the floor's cap)."""
    need = window_needs_share(tb, reduction, window_s, capacity_iops, cost_per_mb_s)
    return need, need <= max_copy_share(floor_pct)


def _row(share_pct: int) -> PaceRow:
    u = share_pct / 100.0
    return PaceRow(
        copy_share_pct=share_pct,
        host_iops_thousands=round(BASE_IOPS_THOUSANDS * served_share(u), 1),
        host_share_pct=round(100.0 * served_share(u), 1),
        copy_rate_mb_per_s=round(copy_rate_mb_s(u), 1),
        reduced_hours=round(copy_hours(ESTATE_EFFECTIVE_TB, PRIOR_REDUCTION, u), 1),
        unreduced_hours=round(copy_hours(ESTATE_EFFECTIVE_TB, 1.0, u), 1),
    )


def _window(reduction: float) -> PaceWindow:
    need, fits = window_check(ESTATE_EFFECTIVE_TB, reduction, WINDOW_S)
    return PaceWindow(
        moved_tb=round(ESTATE_EFFECTIVE_TB / reduction, 1),
        needs_rate_mb_per_s=round(
            ESTATE_EFFECTIVE_TB / reduction * MB_PER_TB / WINDOW_S, 1
        ),
        needs_share_pct=round(100.0 * need, 1),
        fits=fits,
    )


CAP_PCT = round(100.0 * max_copy_share(SERVICE_FLOOR_PCT))
ROWS = [_row(p) for p in range(1, CAP_PCT + 1)]
_CAP = ROWS[-1]
_WIN_REDUCED = _window(PRIOR_REDUCTION)
_WIN_UNREDUCED = _window(1.0)
_WINDOW_H = round(WINDOW_S / SECONDS_PER_HOUR, 1)
_MOVE_PEAK = max(s.iops_thousands for s in _REBALANCE)


def _h(x: float) -> str:
    return f"{x:,.1f}".rstrip("0").rstrip(".") if x % 1 else f"{x:,.0f}"


PACE = PaceResponse(
    title="How fast the copy may run",
    intro=L(
        standard=(
            f"The trace holds one rule during the rebalance: hosts keep at "
            f"least {SERVICE_FLOOR_PCT}% of the baseline. This estimate turns "
            f"that rule into a speed. Treat the prior array as one shared "
            f"server. Whatever share of it the copy takes, the hosts lose the "
            f"same share, however many I/Os they keep outstanding. So the "
            f"floor is a cap on the copy: at most {CAP_PCT}% of the prior "
            f"array. The share sets the copy rate, and the rate sets the hours."
        ),
        novice=(
            f"While data moves from the old storage array to the new one, the "
            f"old array is doing two jobs at once: answering the computers "
            f"that use it, and copying its data out. It only has so much "
            f"effort to give, so every bit spent on copying is taken from the "
            f"computers. The trace promises those computers at least "
            f"{SERVICE_FLOOR_PCT}% of their usual speed. That leaves at most "
            f"{CAP_PCT}% of the old array for copying. A small share means a "
            f"slow copy, and a slow copy means many hours. This panel works "
            f"out how many, from guesses that are listed below it."
        ),
        plain=(
            f"During the move the old array serves its hosts and copies data "
            f"out at the same time. The trace's rule is that hosts keep at "
            f"least {SERVICE_FLOOR_PCT}% of their normal rate. If the copy "
            f"takes a share of the array, the hosts lose that same share, so "
            f"the rule allows the copy at most {CAP_PCT}%. That share fixes "
            f"how many megabytes a second can move, and that fixes how long "
            f"the whole move takes. The inputs are estimates and are listed."
        ),
        technical=(
            f"Closed-loop hosts at queue depth Q on a shared server of "
            f"capacity mu, with the copy taking k*c of it, are served "
            f"X = Q(mu - k*c)/(1 + Q). X/X0 = 1 - u with u = k*c/mu, "
            f"independent of Q. The {SERVICE_FLOOR_PCT}% floor is therefore "
            f"u <= {CAP_PCT}%, c = u*mu/k, and hours = bytes / c. mu, k and "
            f"the reduction ratio are estimates."
        ),
        expert=(
            f"Shared-server model: X/X0 = 1 - u, u = k*c/mu, Q cancels. "
            f"Floor {SERVICE_FLOOR_PCT}% gives u <= {CAP_PCT}%. "
            f"Estimated mu, k, reduction."
        ),
    ),
    verdict=L(
        standard=(
            f"At the {CAP_PCT}% cap the copy runs at "
            f"{_h(_CAP.copy_rate_mb_per_s)} MB/s and hosts on the prior array "
            f"get {_h(_CAP.host_iops_thousands)}K IOPS. Moving the "
            f"{_h(ESTATE_EFFECTIVE_TB)} TB estate as reduced data "
            f"({_h(_WIN_REDUCED.moved_tb)} TB at {_h(PRIOR_REDUCTION)}:1) "
            f"takes about {_h(_CAP.reduced_hours)} hours; unreduced, about "
            f"{_h(_CAP.unreduced_hours)} hours. The trace's clock gives the "
            f"copy {_h(_WINDOW_H)} hours. Finishing in that window would need "
            f"{_h(_WIN_REDUCED.needs_share_pct)}% of the array for reduced "
            f"data, more than six times the cap, so under these estimates the "
            f"trace's window and its floor cannot both hold. The trace's "
            f"clock is illustrative and is left as it was."
        ),
        novice=(
            f"The answer, with these guesses: copying as fast as the promise "
            f"allows, the move takes about {_h(_CAP.reduced_hours)} hours if "
            f"the data travels in its squeezed-down form, and about "
            f"{_h(_CAP.unreduced_hours)} hours if it travels at full size. "
            f"The story on this page shows the copy done in "
            f"{_h(_WINDOW_H)} hours. To be that quick the old array would "
            f"have to spend {_h(_WIN_REDUCED.needs_share_pct)}% of its effort "
            f"on copying, far more than the {CAP_PCT}% the promise leaves. "
            f"So the story's clock is too fast for its own promise. The clock "
            f"was always labelled as an illustration, and it has not been "
            f"changed."
        ),
        plain=(
            f"At the {CAP_PCT}% limit the copy moves "
            f"{_h(_CAP.copy_rate_mb_per_s)} MB every second. The estate then "
            f"takes about {_h(_CAP.reduced_hours)} hours to move as reduced "
            f"data, or about {_h(_CAP.unreduced_hours)} hours unreduced. The "
            f"trace shows {_h(_WINDOW_H)} hours. That would need "
            f"{_h(_WIN_REDUCED.needs_share_pct)}% of the old array, against a "
            f"limit of {CAP_PCT}%, so the trace's time and its service rule "
            f"do not agree under these estimates. The trace's time is "
            f"illustrative and is unchanged."
        ),
        technical=(
            f"u = {CAP_PCT}%: c = {_h(_CAP.copy_rate_mb_per_s)} MB/s, hosts "
            f"{_h(_CAP.host_iops_thousands)}K IOPS, "
            f"{_h(_WIN_REDUCED.moved_tb)} TB reduced in "
            f"{_h(_CAP.reduced_hours)} h, {_h(ESTATE_EFFECTIVE_TB)} TB "
            f"unreduced in {_h(_CAP.unreduced_hours)} h. The trace's "
            f"{_h(_WINDOW_H)} h window needs "
            f"{_h(_WIN_REDUCED.needs_rate_mb_per_s)} MB/s, u = "
            f"{_h(_WIN_REDUCED.needs_share_pct)}% reduced and "
            f"{_h(_WIN_UNREDUCED.needs_share_pct)}% unreduced: infeasible "
            f"under the floor. Trace clock unchanged (illustrative)."
        ),
        expert=(
            f"Cap {CAP_PCT}%: {_h(_CAP.copy_rate_mb_per_s)} MB/s, "
            f"{_h(_CAP.reduced_hours)} h reduced, "
            f"{_h(_CAP.unreduced_hours)} h unreduced. Trace window "
            f"{_h(_WINDOW_H)} h needs u = "
            f"{_h(_WIN_REDUCED.needs_share_pct)}%: does not fit."
        ),
    ),
    trace_note=(
        f"The trace charges the copy nothing: its served IOPS never fall "
        f"below the {BASE_IOPS_THOUSANDS}K baseline and rise to "
        f"{_MOVE_PEAK}K as volumes land on the Elite. That figure is the "
        f"whole cluster. This panel is the prior array alone at the start of "
        f"the copy, when every volume is still on it."
    ),
    model_note=(
        "A real array may hold the copy back by host latency, not by a fixed "
        "share; the shared-server model treats the two as one. Dell's "
        "clustering paper describes migration sessions that can be paused "
        "and resumed and names no rate or priority setting, so the slider is "
        "the model's, not a PowerStore control. The paper does not say "
        "whether a migration sends reduced data, so both cases are shown."
    ),
    floor_pct=SERVICE_FLOOR_PCT,
    cap_pct=CAP_PCT,
    base_iops_thousands=BASE_IOPS_THOUSANDS,
    estate_tb=ESTATE_EFFECTIVE_TB,
    reduction=PRIOR_REDUCTION,
    reduced_tb=_WIN_REDUCED.moved_tb,
    window_seconds=WINDOW_S,
    window_hours=_WINDOW_H,
    window_reduced=_WIN_REDUCED,
    window_unreduced=_WIN_UNREDUCED,
    rows=ROWS,
    constants=[
        PaceConstant(
            name="Prior array capacity",
            value=f"{ARRAY_CAPACITY_IOPS:,} IOPS-equivalents",
            estimated=True,
            source="Estimate. No Dell performance figure for a named prior model was read.",
        ),
        PaceConstant(
            name="Cost of the copy",
            value=f"{COPY_COST_IOPS_PER_MB_S} IOPS-equivalents per MB/s",
            estimated=True,
            source="Estimate: a streamed megabyte costs as much as 32 random 8 KiB reads.",
        ),
        PaceConstant(
            name="Estate",
            value=f"{ESTATE_EFFECTIVE_TB:,} TB effective",
            estimated=True,
            source="The trace's own illustrative figure for the prior array (effectiveTb before the join).",
        ),
        PaceConstant(
            name="Reduction of the moved data",
            value=f"{_h(PRIOR_REDUCTION)}:1",
            estimated=True,
            source=(
                "Dell's guarantee for the generation before Elite is 5:1 "
                "(Elite launch blog: \"from 5:1 to 6:1\"). That this estate "
                "reduces at the guaranteed rate is the twin's assumption."
            ),
            url=DELL_ELITE_BLOG,
        ),
        PaceConstant(
            name="Service floor",
            value=f"{SERVICE_FLOOR_PCT}% of baseline",
            estimated=True,
            source="The trace's own design rule, not a Dell figure.",
        ),
        PaceConstant(
            name="How a migration moves data",
            value="asynchronous replication; sessions pause and resume",
            estimated=False,
            source=(
                "Dell PowerStore: Clustering and High Availability "
                "(H18157.12, PowerStoreOS 5.0). It names no rate setting and "
                "does not say whether the data crosses reduced."
            ),
            url=DELL_CLUSTERING_PAPER,
        ),
    ],
)
