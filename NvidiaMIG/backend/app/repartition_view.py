"""The "Repartition or wait" payload and prose (DCI-134): pure data built
from ``repartition.py`` and the engine's own trace.

Every number here is computed. The demands are the ``saturate`` step's, the
demand to return to is the step before it, the backlog's length is that
step's share of the trace's clock, and the layout is ``anatomy.LAYOUT``.
Nothing is written into the trace: ``engine.py`` does not import this
module, and the sentence shown beside the ``saturate`` step travels in this
payload, not in the step.

Prose is leveled with ``L(...)``. Level resolution happens in ``main.py``.
"""

from __future__ import annotations

from fractions import Fraction

from .anatomy import LAYOUT, MEMORY_SLICES, PROFILES
from .engine import simulate
from .leveling import L
from .models import (
    RepartitionAdvice,
    RepartitionOption,
    RepartitionPlacement,
    RepartitionResponse,
    RepartitionVariant,
    SourceLink,
)
from .presets import EXPLAINS_BY_ID
from .repartition import (
    AFFECTED,
    DRAIN_MINUTES,
    GPU,
    REPARTITION,
    Layout,
    advice,
    delivered,
    options,
    shortlist,
    size,
)

#: The stage the question is asked on.
STAGE = "saturate"
#: At most one tenant may be left without an instance.
MAX_EVICT = 1
#: The drain times the panel's slider offers, in whole minutes.
DRAIN_MIN = 1
#: Options listed per table; the rest are counted.
MAX_LISTED = 4

CURRENT: Layout = {t: (v["profile"], v["start"]) for t, v in LAYOUT.items()}
TENANTS = sorted(CURRENT)


def _stage() -> tuple[dict[int, int], dict[int, int], int]:
    """The saturate step's demand, the demand before it, and its length in
    whole minutes, read from the trace."""
    trace = simulate()
    at = next(i for i, s in enumerate(trace) if s.phase == STAGE)
    step, before = trace[at], trace[at - 1]
    seconds = step.elapsed_seconds - before.elapsed_seconds
    return (
        dict(zip(TENANTS, step.demand_units)),
        dict(zip(TENANTS, before.demand_units)),
        seconds // 60,
    )


DEMAND, DEMAND_AFTER, BACKLOG_MINUTES = _stage()
DRAIN_MAX = BACKLOG_MINUTES


def _fmt(minutes: Fraction) -> str:
    return f"{round(float(minutes), 1):g}"


def _names(tenants: list[int]) -> str:
    if len(tenants) == 1:
        return f"tenant {tenants[0]}"
    head = ", ".join(str(t) for t in tenants[:-1])
    return f"tenants {head} and {tenants[-1]}"


def _placements(layout: Layout) -> list[RepartitionPlacement]:
    return [
        RepartitionPlacement(
            tenant=t,
            profile=profile,
            start=start,
            memory_slices=PROFILES[profile]["mem"],
            sm_slices=PROFILES[profile]["sm"],
            demand_units=DEMAND[t],
            delivered_units=min(DEMAND[t], size(profile)),
            kept=CURRENT.get(t) == (profile, start),
        )
        for t, (profile, start) in sorted(layout.items(), key=lambda kv: kv[1][1])
    ]


def _layout_text(o: dict) -> str:
    parts = [
        f"{profile} at {start} (tenant {t})"
        for t, (profile, start) in sorted(o["layout"].items(), key=lambda kv: kv[1][1])
    ]
    text = ", ".join(parts)
    if o["evicted"]:
        text += f"; {_names(o['evicted'])} evicted"
    return text


def _option(letter: str, o: dict) -> RepartitionOption:
    return RepartitionOption(
        id=letter,
        placements=_placements(o["layout"]),
        layout_text=_layout_text(o),
        evicted=o["evicted"],
        drained=o["drained"],
        shrunk=o["shrunk"],
        delivered_units=o["delivered"],
        gain_units=o["gain"],
        drain_loss_units=o["drain_loss"],
        return_loss_units=o["return_loss"],
        break_even_drains=round(float(o["break_even"]), 2),
        round_trip_drains=round(float(o["round_trip"]), 2),
    )


def _advice(drain: int, scope: str, shrink: bool) -> RepartitionAdvice:
    """The answer at one drain time. The backlog runs from the moment the
    demand rises, so the new layout serves it for what the drain leaves."""
    served = BACKLOG_MINUTES - drain
    a = advice(
        CURRENT, DEMAND, drain, served,
        max_evict=MAX_EVICT, demand_after=DEMAND_AFTER, scope=scope, shrink=shrink,
    )
    if a["option"] is None:
        return RepartitionAdvice(
            drain_minutes=drain, served_minutes=served, verdict=a["verdict"],
            text="Wait. No layout the rules allow delivers more than the one in place.",
        )
    needed, one_way = _fmt(a["needed_min"]), _fmt(a["one_way_min"])
    if served <= 0:
        text = (
            f"Wait. A {drain}-minute drain takes the whole {BACKLOG_MINUTES}-minute "
            "backlog and leaves nothing for the new layout."
        )
    elif a["verdict"] == REPARTITION:
        text = (
            f"Repartition to option A. A {drain}-minute drain leaves {served} of "
            f"the backlog's {BACKLOG_MINUTES} minutes for the new layout, and "
            f"option A needs {needed} to pay for the trip out and back."
        )
    else:
        text = (
            f"Wait. A {drain}-minute drain leaves {served} of the backlog's "
            f"{BACKLOG_MINUTES} minutes for the new layout. Option A needs "
            f"{needed} minutes there to pay for the trip out and back, and "
            f"{one_way} to pay for the trip out alone."
        )
    return RepartitionAdvice(
        drain_minutes=drain,
        served_minutes=served,
        needed_minutes=round(float(a["needed_min"]), 1),
        one_way_minutes=round(float(a["one_way_min"]), 1),
        verdict=a["verdict"],
        option_id="A",
        text=text,
    )


def _variant(scope: str, shrink: bool) -> RepartitionVariant:
    found = options(
        CURRENT, DEMAND,
        max_evict=MAX_EVICT, demand_after=DEMAND_AFTER, scope=scope, shrink=shrink,
    )
    listed = shortlist(found)[:MAX_LISTED]
    return RepartitionVariant(
        id=scope + ("-shrink" if shrink else ""),
        scope=scope,
        shrink=shrink,
        options=[_option("ABCDEFGH"[i], o) for i, o in enumerate(listed)],
        other_options=len(found) - len(listed),
        advice=[_advice(d, scope, shrink) for d in range(DRAIN_MIN, DRAIN_MAX + 1)],
    )


VARIANTS = [
    _variant(AFFECTED, False),
    _variant(GPU, False),
    _variant(AFFECTED, True),
    _variant(GPU, True),
]

_BEST = VARIANTS[0].options[0]
_AT_DEFAULT = next(a for a in VARIANTS[0].advice if a.drain_minutes == DRAIN_MINUTES)
_NOW = delivered(CURRENT, DEMAND)
_QUEUED = sum(DEMAND.values()) - _NOW
_BUSY = max(TENANTS, key=lambda t: DEMAND[t] - size(CURRENT[t][0]))
_BUSY_PROFILE = next(p.profile for p in _BEST.placements if p.tenant == _BUSY)
_REBUILT = [t for t in _BEST.drained if t not in _BEST.evicted]
_NEEDED = f"{_AT_DEFAULT.needed_minutes:g}"

TITLE = "Repartition or wait"

INTRO = L(
    standard=(
        f"While instance {_BUSY} queues work, the administrator can leave the "
        "layout alone or change it. MIG can give the busy tenant a larger "
        "instance, but only by destroying instances and creating new ones, "
        "and an instance has to be idle before it is destroyed. The table "
        "lists the layouts that would deliver more on the trace's own "
        f"numbers (demand {', '.join(str(DEMAND[t]) for t in TENANTS)} units), "
        "what stopping the tenants they touch costs, and how long the higher "
        "demand must last before the change has paid for itself."
    ),
    novice=(
        f"The user in row {_BUSY} has more work than that row can do, and the "
        "rest waits in a queue. The person who runs the chip has two "
        "choices: leave the rows as they are, or cut the chip a different "
        "way so the busy user gets a bigger row. Cutting it differently is "
        "not free. A row has to be removed and made again, and it cannot be "
        "removed while someone is working in it, so those users have to stop "
        "for a while. The table below works out, from the same numbers the "
        "story uses, which new cuts would get more work done, how much work "
        "is lost while users are stopped, and how long the busy spell has "
        "to last before the change was worth making."
    ),
    expert=(
        f"Instance {_BUSY} is saturated. Options: every layout the planner "
        "accepts that delivers more at the trace's demand, with drain loss "
        "and break-even duration, one way and round trip."
    ),
)

SATURATE_NOTE = L(
    standard=(
        "Should the administrator change the layout now? The best change "
        f"gives tenant {_BUSY} a {_BUSY_PROFILE} instance and delivers "
        f"{_BEST.delivered_units} units where the GPU delivers {_NOW}, but "
        f"it evicts {_names(_BEST.evicted)} and stops {_names(_REBUILT)} for "
        f"the rebuild; at an "
        f"estimated {DRAIN_MINUTES}-minute drain that pays for itself only if "
        f"the new layout serves this demand for more than {_NEEDED} minutes, "
        f"and this stage lasts {BACKLOG_MINUTES}, so the answer here is to "
        "wait."
    ),
    novice=(
        "Should the chip be cut a different way now, so the busy user gets "
        f"a bigger row? The best new cut would do {_BEST.delivered_units} "
        f"units of work where the chip now does {_NOW}. But it would take "
        f"the row away from {_names(_BEST.evicted)} altogether, and it "
        f"would stop {_names(_REBUILT)} while the rows are remade. If stopping takes about {DRAIN_MINUTES} minutes, which is "
        "a guess, the change is worth it only when the busy spell goes on "
        f"for more than {_NEEDED} minutes after that. This one lasts "
        f"{BACKLOG_MINUTES} minutes in all, so the better choice here is to "
        "wait."
    ),
    expert=(
        f"Repartition? Best option: {_BUSY_PROFILE} for tenant {_BUSY}, "
        f"{_BEST.delivered_units} vs {_NOW} units, {_names(_BEST.evicted)} "
        f"evicted. Round-trip break-even {_BEST.round_trip_drains:g} drain "
        f"times, {_NEEDED} min at {DRAIN_MINUTES}; the stage is "
        f"{BACKLOG_MINUTES} min. Wait."
    ),
)

MODEL_NOTE = L(
    standard=(
        "How the figures are made. Demand is held as a rate for as long as "
        "the backlog lasts, the way the trace holds it. Gain is the work "
        "delivered per unit time after the change minus before. A drained "
        "tenant delivers nothing for one drain time, so the loss on the way "
        "out is what the drained tenants were delivering, times the drain "
        "time. Putting the old layout back when the demand falls drains the "
        "same tenants again, at what they deliver in the new layout by "
        "then. Break-even is loss divided by gain. Every layout shown that "
        f"helps tenant {_BUSY} leaves one tenant without an instance: a real "
        "scheduler could move that tenant to another GPU, and this twin has "
        "one GPU, so the tenant is shown as evicted. Not counted: the work "
        "a stopped tenant loses since its last checkpoint, and that a "
        "backlog of fixed size would end sooner on a larger instance."
    ),
    novice=(
        "How the numbers are worked out. Each user is taken to ask for the "
        "same amount of work every minute for as long as the busy spell "
        "lasts, as in the story. The gain is how much more work the chip "
        "does each minute after the change than before it. A user who has "
        "been stopped does no work until the stop is over, so the loss on "
        "the way out is the work those users were doing each minute, "
        "multiplied by how long the stop takes. When the busy spell ends "
        "the rows are put back the way they were, and the same users stop a "
        "second time. The break-even time is the loss divided by the gain. "
        f"Every new cut that helps the user in row {_BUSY} leaves one user "
        "with no row at all. In a real data centre that user could be moved "
        "to another chip. This page has only one chip, so the user is shown "
        "as put off it. Two things are left out: the work a stopped user "
        "loses because it was not saved, and the fact that a fixed pile of "
        "work would be finished sooner in a bigger row."
    ),
    expert=(
        "Rate model. Gain = Δ delivered. Loss out = Σ delivered by drained "
        "tenants × T_d; loss back = the same tenants at their post-backlog "
        "delivery in the new layout. Break-even = loss ÷ gain. One GPU, so "
        "a displaced tenant is evicted, not migrated. Checkpoint loss and "
        "fixed-size backlogs are not modelled."
    ),
)

DRAIN_NOTE = L(
    standard=(
        f"The drain time is an estimate and it decides the answer. "
        f"{DRAIN_MINUTES} minutes stands for stopping a workload at a safe "
        "point, destroying and creating the instances, and restarting the "
        "workload until it is back at full rate. NVIDIA publishes no figure; "
        "the pages of its MIG guide on creating and destroying instances "
        "give no timing, and most of the time is the workload's own "
        "checkpoint and reload. Move the slider to your own figure."
    ),
    novice=(
        "How long a stop takes is a guess, and the whole answer turns on "
        f"it. The page starts at {DRAIN_MINUTES} minutes. That is meant to "
        "cover bringing a job to a point where it can safely stop, removing "
        "the old rows and making the new ones, and starting the job again "
        "until it is working at full speed. NVIDIA does not publish a "
        "number for this. Its guide shows the commands and gives no time "
        "for them, and most of the time is taken by the job saving and "
        "reloading its own work, which differs from job to job. Move the "
        "slider to the number that fits the jobs you have in mind."
    ),
    expert=(
        f"T_d = {DRAIN_MINUTES} min is an estimate (checkpoint, destroy and "
        "create, restart to full rate). NVIDIA publishes none. It dominates "
        "the result."
    ),
)

SCOPE_NOTE = L(
    standard=(
        "Who has to stop. NVIDIA's guide destroys GPU instances one at a "
        "time by ID with nvidia-smi, and its concepts page lists MIG as "
        "reconfigurable when idle. That only the instances being changed "
        "must be idle, while the others keep running, is this twin's "
        "reading, the same one the map's configuration block makes; the "
        "pages read do not say it in those words. On Kubernetes it is "
        "different and documented: the GPU Operator's MIG Manager stops "
        "every GPU workload on the node before it applies a configuration. "
        "The first switch above charges every tenant for the drain."
    ),
    novice=(
        "Which users have to stop? There are two answers. With NVIDIA's own "
        "command-line tool an operator removes the rows one at a time by "
        "number, and NVIDIA's guide says the cut can be changed when the "
        "chip is idle. This page takes that to mean only the rows being "
        "changed have to be empty, and the other users carry on. That is "
        "this page's reading. The NVIDIA pages it was built from do not say "
        "so in those words. In a Kubernetes cluster the answer is written "
        "down and it is harsher: NVIDIA's tool for clusters, the MIG "
        "Manager, stops every job on the chip before it changes the cut. "
        "The first switch above works the numbers out that way, with every user "
        "stopped."
    ),
    expert=(
        "Default: only tenants whose (profile, start) changes are drained "
        "(the twin's reading of 'reconfigure when idle'; nvidia-smi destroys "
        "GIs by ID). Switch: whole-GPU drain, as documented for the GPU "
        "Operator's MIG Manager."
    ),
)

SHRINK_NOTE = L(
    standard=(
        "By default no tenant that keeps an instance is given a smaller "
        "one. The twin knows what each tenant asks for, not what it could "
        "give up, and a profile fixes memory as well as compute. The "
        "second switch above lifts that rule. Layouts that pay sooner then "
        "appear, because a tenant using little of its instance can be "
        "moved to a 1g profile; a tenant listed as shrunk may be delivered "
        "less than it asks for, and the table shows it."
    ),
    novice=(
        "Unless you say otherwise, no user who keeps a row is given a "
        "smaller row than they have now. The page knows how much work each "
        "user asks for. It does not know what a user could manage without, "
        "and a smaller row has less memory as well as less calculating "
        "power. The second switch above drops that rule. More new cuts then show "
        "up, and some pay for themselves sooner, because a user who is "
        "using only a little of a row can be moved to the smallest kind. A "
        "user marked as shrunk may then get less work done than they asked "
        "for, and the table says so when that happens."
    ),
    expert=(
        "Default: kept tenants are never given fewer SM or memory slices. "
        "Switch: shrinking allowed; a shrunk tenant may go short."
    ),
)

PLACEMENTS_NOTE = L(
    standard=(
        "Every layout here passes the same four rules as the panel above. "
        "The start positions are the ones NVIDIA's guide prints for an "
        "A100; NVIDIA prints none for an H100, and a cloud provider's H100 "
        "PCIe output shows the same list. The options inherit that caveat."
    ),
    novice=(
        "Every new cut in this table is checked against the same four "
        "rules as the panel above. One caution carries over from there. "
        "The list of positions where each kind of row may start is the one "
        "NVIDIA's guide prints for an A100, an older chip. NVIDIA prints no "
        "such list for the H100 drawn here. A cloud provider, Scaleway, "
        "shows the same list taken from an H100 PCIe card. So the new cuts "
        "are as sure as that list is."
    ),
    expert=(
        "All options pass planner.fits. Starts are NVIDIA's A100 listing; "
        "none is printed for H100 (a third party's H100 PCIe output "
        "matches)."
    ),
)

SCOPE_LABEL = "Stop every tenant on the GPU while it changes, as the GPU Operator's MIG Manager does"
SHRINK_LABEL = "Allow a tenant that keeps an instance to be given a smaller one"

SOURCES = [
    SourceLink(
        label="NVIDIA MIG User Guide: getting started (creating and destroying GPU instances by ID; the placements listing on an A100; no timing given)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html",
    ),
    SourceLink(
        label="NVIDIA MIG User Guide: concepts (MIG is reconfigured when idle)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/concepts.html",
    ),
    SourceLink(
        label="NVIDIA GPU Operator: MIG support (MIG Manager stops every GPU workload on the node to reconfigure)",
        url="https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html",
    ),
]

REPARTITION_RESPONSE = RepartitionResponse(
    title=TITLE,
    intro=INTRO,
    saturate_note=SATURATE_NOTE,
    model_note=MODEL_NOTE,
    drain_note=DRAIN_NOTE,
    scope_note=SCOPE_NOTE,
    shrink_note=SHRINK_NOTE,
    placements_note=PLACEMENTS_NOTE,
    scope_label=SCOPE_LABEL,
    shrink_label=SHRINK_LABEL,
    explain=EXPLAINS_BY_ID["repartition-break-even"],
    memory_slices=MEMORY_SLICES,
    tenants=TENANTS,
    demand_units=[DEMAND[t] for t in TENANTS],
    demand_after_units=[DEMAND_AFTER[t] for t in TENANTS],
    current=_placements(CURRENT),
    delivered_units=_NOW,
    queued_units=_QUEUED,
    backlog_minutes=BACKLOG_MINUTES,
    drain_minutes_default=DRAIN_MINUTES,
    drain_minutes_min=DRAIN_MIN,
    drain_minutes_max=DRAIN_MAX,
    variants=VARIANTS,
    sources=SOURCES,
)
