"""When the 90 TB SmartPools move can run, and what it costs the readers.

Pure arithmetic (DCI-243); the derivation, with what is argued and what is
only assumed, is in ``spec_move_schedule.md`` beside the backend. Served by
``GET /api/move-plan``; nothing here touches the trace.

Four parts:

1. **Rate.** The move reads from the F600 pool and writes protected stripes
   to the F910 pool. Its full-speed logical rate is
   ``R_max = min(R_read, R_write / a)``, with ``a`` the write amplification
   of the target pool's stripe.
2. **Impact level.** A Job Engine impact policy gives the job a share
   ``phi`` of that bottleneck.
3. **Latency.** Clients load the same bottleneck with utilisation ``rho``.
   As one M/M/1 server with mean service time ``S`` the response time is
   exponential with mean ``S / (1 - rho - phi)``, so its 99th percentile is
   ``ln(100) S / (1 - rho - phi)``.
4. **Schedule.** Hour by hour, run the highest level whose 99th percentile
   stays under the target, else pause.

Every rate, the service time, the client profile and the target are
assumptions. Dell publishes two of the three shares (LOW "10 percent or
less", MEDIUM "30 percent or less" of Job Engine allocated resources) but
not what share of a pool the Job Engine is allocated, so reading them as
shares of the bottleneck is this twin's assumption too.
"""

from __future__ import annotations

import math

from .engine import (
    F600_NODES,
    F910_NODES,
    HOT_PATH,
    STRIPE_PARITY_UNITS,
    TREE,
    stripe_units,
)
from .heal import BEST_PRACTICES_URL, SMARTPOOLS_URL
from .leveling import L
from .models import (
    HealSource,
    LoadBand,
    MoveConstant,
    MoveHour,
    MoveLevel,
    MovePlan,
    MovePlanResponse,
    TailBracket,
)

LN100 = math.log(100.0)

#: Assumption: sustained read one F600 node gives the job, GB/s.
R_READ_NODE_GBPS = 4.0
#: Assumption: physical write one F910 node takes from the job, GB/s.
R_WRITE_NODE_GBPS = 6.0
#: Assumption: mean service time of one client read at the bottleneck, ms.
SERVICE_MS = 0.5
#: Assumption: the readers' 99th-percentile target, ms.
DEFAULT_TARGET_MS = 5.0
#: Dell: the SmartPools job's default schedule is "every day at 10 p.m.".
DEFAULT_START_HOUR = 22
#: Decimal units, as the trace's TB are.
GB_PER_TB = 1000.0
#: Dell: the F910's back end is 2 x 100 GbE; 100 Gb/s is 12.5 GB/s a port.
BACKEND_PORTS = 2
BACKEND_PORT_GBPS = 12.5

MOVE_TB = TREE[HOT_PATH]

#: Impact levels as shares of the bottleneck, weakest first. LOW and MEDIUM
#: are Dell's stated ceilings on Job Engine resources; HIGH is "maximum
#: amount of Job Engine allocated resources" with no number, so 0.6 is an
#: assumption.
LEVEL_SHARES: dict[str, float] = {"LOW": 0.10, "MEDIUM": 0.30, "HIGH": 0.60}
PAUSED = "PAUSED"
DONE = "DONE"

#: Assumption: how loaded the readers keep the bottleneck, by clock hour.
NIGHT_LOAD, SHOULDER_LOAD, DAY_LOAD = 0.10, 0.30, 0.45
NIGHT_HOURS = (22, 23, 0, 1, 2, 3, 4, 5)
DAY_HOURS = tuple(range(9, 18))
CLIENT_PROFILE: tuple[float, ...] = tuple(
    NIGHT_LOAD if h in NIGHT_HOURS else DAY_LOAD if h in DAY_HOURS else SHOULDER_LOAD
    for h in range(24)
)

#: Assumption for the what-if: a drive in the F910 pool fails this many hours
#: into the move, and the rebuild (FlexProtect) holds the pool this long.
REBUILD_AFTER_H = 3
REBUILD_HOURS = 6
#: Squared coefficient of variation of the service time: 1 is M/M/1.
BURSTY_CV2 = 4.0
#: Plans stop being drawn after this many hours.
HORIZON_H = 24 * 7

EPS = 1e-9


# --- part 1: the rate ----------------------------------------------------------


def write_amplification(nodes: int = len(F910_NODES)) -> float:
    """Physical bytes written per byte of file data on a +2d:1n pool of
    ``nodes``: stripe units over data units, from the engine's own stripe."""
    units = stripe_units(nodes)
    if units is None:
        raise ValueError(f"no stripe is drawn for a pool of {nodes} nodes")
    data, parity = units
    return (data + parity) / data


def read_rate_gbps() -> float:
    return len(F600_NODES) * R_READ_NODE_GBPS


def write_rate_gbps() -> float:
    return len(F910_NODES) * R_WRITE_NODE_GBPS


def r_max_gbps() -> float:
    """Logical GB/s of file data the move does with the whole bottleneck."""
    return min(read_rate_gbps(), write_rate_gbps() / write_amplification())


def bound_by() -> str:
    return "write" if write_rate_gbps() / write_amplification() <= read_rate_gbps() else "read"


def rate_gbps(phi: float) -> float:
    return phi * r_max_gbps()


def tb_per_hour(phi: float) -> float:
    return rate_gbps(phi) * 3600.0 / GB_PER_TB


def hours_for(tb: float, phi: float) -> float:
    return tb / tb_per_hour(phi)


def backend_gbps_per_target_node(phi: float = 1.0) -> float:
    """Stripe writes arriving at one F910 node over the back end, GB/s."""
    return rate_gbps(phi) * write_amplification() / len(F910_NODES)


# --- part 3: latency -----------------------------------------------------------


def p99_ms(client_load: float, phi: float, service_ms: float = SERVICE_MS) -> float:
    """99th-percentile response of an M/M/1 server at utilisation
    ``client_load + phi``; infinite at or past saturation."""
    idle = 1.0 - client_load - phi
    if idle <= EPS:
        return math.inf
    return LN100 * service_ms / idle


def phi_max(client_load: float, target_ms: float, service_ms: float = SERVICE_MS) -> float:
    """Largest share the job may take with the target still met. Negative
    when the clients alone miss it."""
    return 1.0 - client_load - LN100 * service_ms / target_ms


def best_level(client_load: float, target_ms: float, service_ms: float = SERVICE_MS) -> str:
    """The highest impact level whose p99 is at or under the target."""
    cap = phi_max(client_load, target_ms, service_ms)
    best = PAUSED
    for name, share in LEVEL_SHARES.items():
        if share <= cap + EPS:
            best = name
    return best


def _h2(cv2: float, service_ms: float) -> tuple[float, float, float]:
    """A two-phase hyperexponential service time with mean ``service_ms`` and
    squared coefficient of variation ``cv2`` (balanced means): the chance of
    the fast phase and the two rates, per ms."""
    p = 0.5 * (1.0 + math.sqrt((cv2 - 1.0) / (cv2 + 1.0)))
    return p, 2.0 * p / service_ms, 2.0 * (1.0 - p) / service_ms


def bursty_tail(load: float, cv2: float, t_ms: float, service_ms: float = SERVICE_MS) -> float:
    """P(response > t) for an M/G/1 queue whose service time is the
    hyperexponential of ``_h2``. Exact: the response time's transform,
    ``(1 - rho) B(s) s / (s - lambda (1 - B(s)))`` (Pollaczek-Khinchine), is
    a ratio with a quadratic denominator, so the response time is a mix of
    two exponentials whose rates are that quadratic's roots.
    """
    p, mu1, mu2 = _h2(cv2, service_ms)
    lam = load / service_ms
    q = 1.0 - p
    # s^2 + b s + c = (s + r1)(s + r2)
    b = mu1 + mu2 - lam
    c = mu1 * mu2 - lam * (p * mu2 + q * mu1)
    root = math.sqrt(b * b - 4.0 * c)
    r1, r2 = (b - root) / 2.0, (b + root) / 2.0
    c0, c1 = mu1 * mu2, p * mu1 + q * mu2

    def numerator(s: float) -> float:
        return (1.0 - load) * (c0 + c1 * s)

    k1 = numerator(-r1) / (r2 - r1)
    k2 = numerator(-r2) / (r1 - r2)
    return (k1 / r1) * math.exp(-r1 * t_ms) + (k2 / r2) * math.exp(-r2 * t_ms)


def bursty_p99_ms(load: float, cv2: float, service_ms: float = SERVICE_MS) -> float:
    """99th-percentile response at total utilisation ``load``: the M/M/1
    closed form at ``cv2 = 1``, else ``bursty_tail`` solved for 1%."""
    if load >= 1.0 - EPS:
        return math.inf
    if cv2 == 1.0:
        return LN100 * service_ms / (1.0 - load)
    lo, hi = 0.0, service_ms
    while bursty_tail(load, cv2, hi, service_ms) > 0.01:
        hi *= 2.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if bursty_tail(load, cv2, mid, service_ms) > 0.01:
            lo = mid
        else:
            hi = mid
    return hi


def load_limit(cv2: float, target_ms: float, service_ms: float = SERVICE_MS) -> float:
    """Largest total utilisation (clients plus job) whose p99 meets the
    target; 0 when an idle server already misses it."""
    if bursty_p99_ms(0.0, cv2, service_ms) > target_ms:
        return 0.0
    lo, hi = 0.0, 1.0 - 1e-6
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if bursty_p99_ms(mid, cv2, service_ms) <= target_ms:
            lo = mid
        else:
            hi = mid
    return lo


# --- part 4: the schedule ------------------------------------------------------


def _level_for(policy: str, hour: int, load: float, target_ms: float) -> tuple[str, str]:
    """(level, idle reason) a policy runs in one clock hour."""
    if policy == "greedy":
        level = best_level(load, target_ms)
        return level, ("clients" if level == PAUSED else "")
    if policy == "low":
        return "LOW", ""
    if policy == "high":
        return "HIGH", ""
    if policy == "low-by-day":
        return ("LOW", "") if hour in DAY_HOURS else (PAUSED, "window")
    if policy == "medium-by-night":
        return ("MEDIUM", "") if hour in NIGHT_HOURS else (PAUSED, "window")
    raise ValueError(f"unknown policy {policy!r}")


def plan(
    policy: str,
    *,
    plan_id: str,
    title: str,
    rule: str,
    start_hour: int = DEFAULT_START_HOUR,
    target_ms: float = DEFAULT_TARGET_MS,
    tb: float = MOVE_TB,
    profile: tuple[float, ...] = CLIENT_PROFILE,
    rebuild: tuple[int, int] | None = None,
) -> MovePlan:
    """Walk the hours from ``start_hour`` until ``tb`` has moved.

    ``rebuild`` is (hours after the start, duration in hours) of a window in
    which the job is paused whatever the policy says. The list always covers
    at least a day, so the strip the UI draws is whole.
    """
    hours: list[MoveHour] = []
    moved = 0.0
    total_h: float | None = None
    breaks = False
    worst = 0.0
    paused = 0
    for i in range(HORIZON_H):
        hour = (start_hour + i) % 24
        load = profile[hour]
        if total_h is not None:
            if i >= 24:
                break
            hours.append(MoveHour(
                index=i, hour=hour, client_load=load, level=DONE, phi=0.0,
                tb_this_hour=0.0, tb_so_far=round(moved, 2), idle_reason="done",
            ))
            continue
        level, reason = _level_for(policy, hour, load, target_ms)
        if rebuild is not None and rebuild[0] <= i < rebuild[0] + rebuild[1]:
            level, reason = PAUSED, "rebuild"
        phi = LEVEL_SHARES.get(level, 0.0)
        step_tb = tb_per_hour(phi)
        latency: float | None = None
        over = False
        if phi > 0:
            latency = p99_ms(load, phi)
            over = latency > target_ms + EPS
            breaks = breaks or over
            worst = max(worst, latency)
            if moved + step_tb >= tb - EPS:
                total_h = i + (tb - moved) / step_tb
                step_tb = tb - moved
        else:
            paused += 1
        moved += step_tb
        hours.append(MoveHour(
            index=i, hour=hour, client_load=load, level=level, phi=phi,
            tb_this_hour=round(step_tb, 2), tb_so_far=round(moved, 2),
            p99_ms=None if latency is None or math.isinf(latency) else round(latency, 2),
            over_target=over, idle_reason=reason,
        ))
    finished = total_h is not None
    clock = None
    day = None
    nights = None
    if total_h is not None:
        minutes = int(start_hour * 60 + total_h * 60 + EPS)
        day, rest = divmod(minutes, 24 * 60)
        clock = f"{rest // 60:02d}:{rest % 60:02d}"
        nights = math.ceil((total_h - EPS) / 24.0)
    return MovePlan(
        id=plan_id,
        title=title,
        rule=rule,
        hours=hours,
        finished=finished,
        total_h=None if total_h is None else round(total_h, 2),
        finishes_at=clock,
        finish_day=day,
        nights=nights,
        breaks_target=breaks,
        saturated=math.isinf(worst),
        worst_p99_ms=None if worst == 0 or math.isinf(worst) else round(worst, 2),
        paused_hours=paused,
        moved_tb=round(moved, 2),
    )


def plans(start_hour: int, target_ms: float) -> list[MovePlan]:
    fail = (REBUILD_AFTER_H, REBUILD_HOURS)
    common = {"start_hour": start_hour, "target_ms": target_ms}
    return [
        plan("greedy", plan_id="greedy", title="Highest level that keeps the target",
             rule="Each hour, the highest impact level whose p99 is under the target; else pause.",
             **common),
        plan("low", plan_id="dell-default", title="LOW until it is done",
             rule="LOW impact from the start hour, around the clock: Dell's default impact policy for the job.",
             **common),
        plan("high", plan_id="high", title="HIGH until it is done",
             rule="HIGH impact from the start hour, whatever the readers see.",
             **common),
        plan("low-by-day", plan_id="low-by-day", title="LOW in working hours only",
             rule="LOW impact from 09:00 to 18:00, paused otherwise.",
             **common),
        plan("greedy", plan_id="drive-fails", title="A drive fails three hours in",
             rule=(
                 f"The first plan, with the job paused for a {REBUILD_HOURS}-hour "
                 f"rebuild that starts {REBUILD_AFTER_H} hours in (durations assumed)."
             ),
             rebuild=fail, **common),
        plan("medium-by-night", plan_id="drive-fails-night-only",
             title="The same failure, moving by night only",
             rule="MEDIUM from 22:00 to 06:00 only, with the same rebuild pause.",
             rebuild=fail, **common),
    ]


# --- what the endpoint serves --------------------------------------------------


def levels() -> list[MoveLevel]:
    notes = {
        "LOW": (
            "sourced",
            "Dell: \"Use 10 percent or less of Job Engine allocated resources.\" "
            "Read here as a tenth of the bottleneck, which is the twin's assumption.",
        ),
        "MEDIUM": (
            "sourced",
            "Dell: \"Use 30 percent or less of Job Engine allocated resources.\" "
            "Read here as three tenths of the bottleneck, which is the twin's assumption.",
        ),
        "HIGH": (
            "assumption",
            "Dell: \"Use maximum amount of Job Engine allocated resources\", with no "
            "number. Six tenths of the bottleneck is assumed.",
        ),
    }
    return [
        MoveLevel(
            id=name, phi=share, rate_gbps=round(rate_gbps(share), 2),
            tb_per_hour=round(tb_per_hour(share), 2),
            hours_for_move=round(hours_for(MOVE_TB, share), 2),
            provenance=notes[name][0], note=notes[name][1],
        )
        for name, share in LEVEL_SHARES.items()
    ]


def bands(target_ms: float) -> list[LoadBand]:
    rows = [
        ("night", "Night", "22:00 to 06:00", NIGHT_LOAD),
        ("shoulder", "Shoulder", "06:00 to 09:00 and 18:00 to 22:00", SHOULDER_LOAD),
        ("day", "Working day", "09:00 to 18:00", DAY_LOAD),
    ]
    out = []
    for band_id, label, hours, load in rows:
        level = best_level(load, target_ms)
        high = p99_ms(load, LEVEL_SHARES["HIGH"])
        out.append(LoadBand(
            id=band_id, label=label, hours=hours, client_load=load,
            phi_max=round(phi_max(load, target_ms), 3), best_level=level,
            p99_ms=round(p99_ms(load, LEVEL_SHARES.get(level, 0.0)), 2),
            p99_high_ms=None if math.isinf(high) else round(high, 2),
        ))
    return out


def bracket(cv2: float, target_ms: float) -> TailBracket:
    idle = bursty_p99_ms(0.0, cv2)
    limit = load_limit(cv2, target_ms)
    cap = limit - NIGHT_LOAD
    level = PAUSED
    for name, share in LEVEL_SHARES.items():
        if share <= cap + 1e-6:
            level = name
    nights: int | None = None
    if level != PAUSED:
        per_night = tb_per_hour(LEVEL_SHARES[level]) * len(NIGHT_HOURS)
        nights = math.ceil(MOVE_TB / per_night - EPS)
    return TailBracket(
        cv2=cv2, idle_p99_ms=round(idle, 2), attainable=idle <= target_ms,
        load_limit=round(limit, 3), night_phi_max=round(cap, 3),
        night_level=level, nights_for_move=nights,
    )


def constants(target_ms: float) -> list[MoveConstant]:
    amp = write_amplification()
    return [
        MoveConstant(id="move", label="File data to move", value=MOVE_TB, unit="TB",
                     provenance="twin's", note="The trace's /ifs/ai/training; illustrative."),
        MoveConstant(id="read", label="Read rate of one F600 node for the job",
                     value=R_READ_NODE_GBPS, unit="GB/s", provenance="assumption",
                     note=f"{len(F600_NODES)} nodes give {read_rate_gbps():g} GB/s. Dell publishes no job throughput."),
        MoveConstant(id="write", label="Write rate of one F910 node for the job",
                     value=R_WRITE_NODE_GBPS, unit="GB/s", provenance="assumption",
                     note=f"{len(F910_NODES)} nodes give {write_rate_gbps():g} GB/s of stripe writes."),
        MoveConstant(id="amp", label="Write amplification on the F910 pool", value=amp, unit="x",
                     provenance="twin's",
                     note=(
                         f"A {stripe_units(len(F910_NODES))[0]}+{STRIPE_PARITY_UNITS} stripe at the twin's "
                         f"+2d:1n bound, so {MOVE_TB} TB of files is {MOVE_TB * amp:g} TB written."
                     )),
        MoveConstant(id="rmax", label="Full-speed logical rate", value=round(r_max_gbps(), 2),
                     unit="GB/s", provenance="twin's",
                     note=f"The smaller of read and write over amplification; {bound_by()}-bound."),
        MoveConstant(id="backend", label="Back-end ports on an F910 node",
                     value=BACKEND_PORTS * BACKEND_PORT_GBPS, unit="GB/s", provenance="sourced",
                     note=(
                         f"2 x 100 GbE, 12.5 GB/s a port. The move sends "
                         f"{backend_gbps_per_target_node():g} GB/s to each node at full speed, so the "
                         "network is not the bound."
                     )),
        MoveConstant(id="service", label="Mean service time of a read", value=SERVICE_MS, unit="ms",
                     provenance="assumption", note="One M/M/1 server stands for the bottleneck."),
        MoveConstant(id="target", label="99th-percentile read target", value=target_ms, unit="ms",
                     provenance="assumption", note="The reader's choice on this panel."),
        MoveConstant(id="night", label="Client load by night", value=NIGHT_LOAD, unit="share",
                     provenance="assumption", note="22:00 to 06:00."),
        MoveConstant(id="shoulder", label="Client load on the shoulders", value=SHOULDER_LOAD,
                     unit="share", provenance="assumption", note="06:00 to 09:00 and 18:00 to 22:00."),
        MoveConstant(id="day", label="Client load in the working day", value=DAY_LOAD, unit="share",
                     provenance="assumption", note="09:00 to 18:00."),
        MoveConstant(id="rebuild", label="Rebuild in the drive-failure plans", value=REBUILD_HOURS,
                     unit="h", provenance="assumption",
                     note=f"Starts {REBUILD_AFTER_H} hours into the move."),
    ]


SOURCES = [
    HealSource(
        label="Dell: Storage Tiering with PowerScale SmartPools",
        url=SMARTPOOLS_URL,
        quote=(
            "Low: Use 10 percent or less of Job Engine allocated resources. "
            "Medium: Use 30 percent or less of Job Engine allocated "
            "resources. High: Use maximum amount of Job Engine allocated "
            "resources."
        ),
        settles=(
            "Dell states shares for LOW and MEDIUM, of the Job Engine's "
            "resources. It does not say what share of a pool that is, and "
            "gives no number for HIGH."
        ),
    ),
    HealSource(
        label="Dell: Storage Tiering with PowerScale SmartPools",
        url=SMARTPOOLS_URL,
        quote=(
            "The default schedule for the file pool policy engine process "
            "is every day at 10 p.m., and with a low impact policy."
        ),
        settles="The second plan is Dell's default: 22:00, LOW.",
    ),
    HealSource(
        label="Dell: PowerScale OneFS Best Practices",
        url=BEST_PRACTICES_URL,
        quote=(
            "By default, FlexProtect is the only job allowed to run if a "
            "cluster is in degraded mode. Other jobs will automatically be "
            "paused and will not resume until FlexProtect has completed and "
            "the cluster is healthy again."
        ),
        settles="Why a drive failure pauses the move in the last two plans.",
    ),
    HealSource(
        label="Dell: PowerScale OneFS Best Practices",
        url=BEST_PRACTICES_URL,
        quote=(
            "the recommendation is to schedule the SmartPools job to run "
            "during off-hours (nights and/or weekends) when the client "
            "activity is at its lowest."
        ),
        settles="Dell's own answer to when. The model gives a reason and a size.",
    ),
]

CAVEAT = (
    "Estimates. Dell publishes no per-node job throughput, no service time "
    "and no client profile, so the rates, the 0.5 ms read, the load by hour "
    "and the HIGH share are assumed and listed below. Read the hours as a "
    "shape: double the assumed rates and every duration halves."
)


def _clock(hour: int) -> str:
    return f"{hour % 24:02d}:00"


def _reading(first: MovePlan, default: MovePlan, target_ms: float, start_hour: int) -> str:
    start = _clock(start_hour)
    if not first.finished:
        return L(
            novice=(
                f"With a limit of {target_ms:g} thousandths of a second on how "
                "long a reader may wait, there is no hour in the day when the "
                "move can run without breaking it, so this plan never starts. "
                "The limit is tighter than the readers alone can meet at "
                "their busiest. These are estimates."
            ),
            standard=(
                f"At a {target_ms:g} ms target no impact level fits in any "
                "hour, so the plan that keeps the target never moves the "
                "data. Estimates."
            ),
            expert=f"No level fits a {target_ms:g} ms p99 in any hour. Estimates.",
        )
    when = {0: "the same day", 1: "the next day"}.get(
        first.finish_day, f"{first.finish_day} days later"
    )
    low = (
        f"about {default.total_h:g} hours" if default.finished else "more than a week"
    )
    return L(
        novice=(
            "Moving 90 terabytes while people are reading the same files "
            "makes their reads slower, because the move and the readers "
            "share the same disks. This planner picks, for each hour, the "
            "fastest setting for the move that still keeps 99 reads in 100 "
            f"under {target_ms:g} thousandths of a second, and pauses the "
            f"move when no setting does. Started at {start}, the move takes "
            f"{first.total_h:g} hours of work and ends at {first.finishes_at}, "
            f"{when}. Left on the gentlest setting the whole time, it would "
            f"take {low}"
            + (" and would slow readers past the limit in working hours."
               if default.breaks_target else ".")
            + " Every number here is an estimate from assumed speeds, not a "
            "Dell figure."
        ),
        plain=(
            "The move and the readers share one bottleneck, so the faster "
            "the move runs, the longer reads take. Hour by hour the planner "
            f"runs the highest impact level that keeps the 99th-percentile "
            f"read under {target_ms:g} ms, and pauses when none does. From "
            f"{start} it finishes at {first.finishes_at}, {when}, "
            f"{first.total_h:g} hours after it started. LOW around the clock "
            f"takes {low}"
            + (" and breaks the target by day." if default.breaks_target else ".")
            + " All of it is estimated from assumed rates."
        ),
        standard=(
            f"Keeping the readers' p99 under {target_ms:g} ms, the highest "
            f"admissible level each hour from {start} finishes the 90 TB at "
            f"{first.finishes_at}, {when}, {first.total_h:g} hours in"
            + (f", with {first.paused_hours} hours paused" if first.paused_hours else "")
            + f". Dell's default, LOW from 22:00, takes {low} on these rates"
            + (" and runs through the working day over the target."
               if default.breaks_target else ".")
            + " Estimates: the rates and the client load are assumed."
        ),
        technical=(
            f"Greedy on phi_max(rho) = 1 - rho - ln(100) S / L with L = "
            f"{target_ms:g} ms: done at {first.finishes_at} ({when}), "
            f"{first.total_h:g} h, worst p99 {first.worst_p99_ms} ms, "
            f"{first.paused_hours} h paused. LOW throughout: {low}"
            + (", over target by day." if default.breaks_target else ".")
            + " M/M/1, assumed rates."
        ),
        expert=(
            f"Greedy at p99 <= {target_ms:g} ms: {first.total_h:g} h, ends "
            f"{first.finishes_at}. LOW only: {low}. Assumed rates."
        ),
    )


def move_plan(start_hour: int = DEFAULT_START_HOUR,
              target_ms: float = DEFAULT_TARGET_MS) -> MovePlanResponse:
    all_plans = plans(start_hour, target_ms)
    return MovePlanResponse(
        start_hour=start_hour,
        target_p99_ms=target_ms,
        move_tb=MOVE_TB,
        r_max_gbps=round(r_max_gbps(), 2),
        bound_by=bound_by(),
        write_amplification=write_amplification(),
        constants=constants(target_ms),
        levels=levels(),
        profile=list(CLIENT_PROFILE),
        bands=bands(target_ms),
        plans=all_plans,
        brackets=[bracket(1.0, target_ms), bracket(BURSTY_CV2, target_ms)],
        reading=_reading(all_plans[0], all_plans[1], target_ms, start_hour),
        caveat=CAVEAT,
        sources=SOURCES,
    )
