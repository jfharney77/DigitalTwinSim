"""Pure cutover planner for the hypervisor switch (DCI-329).

There is no live migration between hypervisors, so every virtual machine in
the tranche takes a cutover restart. The trace's downtime counter reads zero
because it counts services, and a service stays up as long as its instances
are never down together. This module makes that zero a computed number.

**The rule.** No two instances of one service are cut over in the same wave,
and a wave starts only when the wave before it has finished (a health gate),
so its services are whole again. That is graph colouring with the waves as
colours. Services are disjoint cliques (a redundant pair is an edge, a
triplet a triangle), and the chromatic number of disjoint cliques is the size
of the largest one, so "instance j goes to wave j" is optimal: the fewest
waves is the largest service's instance count. Given extra constraints (a VM
that must not share a wave with another service's VM) the graph is no longer
disjoint cliques and the planner falls back to DSatur, which stays valid but
is not guaranteed minimal.

Within a wave the cutovers run on a fixed number of lanes, longest first
(LPT), which is within 4/3 of the best possible makespan.

Single-instance machines have nothing to hide behind: their cutover is a
planned restart, counted separately and not in the service-downtime figure.

Every size, delta and rate here is an estimate; none is a Dell or Nutanix
figure. Real migrations carry more constraints (licences, address changes,
guest tools, order between tiers). This models one.

No FastAPI, no IO, no clock, no randomness.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.models import CamelModel

from .leveling import L

# Estimates, all of them.
FIXED_MIN = 5.0            # power off, convert the last blocks, boot, check
SYNC_GB_PER_MIN = 1.0      # final change since the last replication pass
LANES = 4                  # cutovers running at once
WINDOW_MIN = 240           # one maintenance window
NAIVE_BATCH = 20           # "first 20 this weekend, the rest next"


class Vm(CamelModel):
    id: str
    delta_gb: float = Field(ge=0)


class Service(CamelModel):
    name: str
    code: str
    instances: list[Vm]
    note: str = ""


def _svc(code: str, name: str, deltas: tuple[float, ...], note: str = "") -> Service:
    return Service(
        name=name,
        code=code,
        note=note,
        instances=[
            Vm(id=f"{code}-{i + 1}", delta_gb=d) for i, d in enumerate(deltas)
        ],
    )


#: The illustrative tranche: 40 virtual machines in 20 services. Deltas are
#: the gigabytes changed since the last replication pass (estimates).
TRANCHE: tuple[Service, ...] = (
    # Fourteen redundant pairs.
    _svc("web", "Intranet web", (2, 1)),
    _svc("por", "Customer portal", (3, 3)),
    _svc("api", "API gateway", (2, 1)),
    _svc("dir", "Directory", (4, 3)),
    _svc("dns", "DNS", (1, 1)),
    _svc("mta", "Mail relay", (3, 1)),
    _svc("fil", "File services", (12, 9)),
    _svc("prt", "Print", (1, 1)),
    _svc("mon", "Monitoring", (8, 6)),
    _svc("bld", "Build runners", (6, 11)),
    _svc("mq", "Message queue", (4, 4)),
    _svc("cch", "Cache", (2, 3)),
    _svc("rpt", "Reporting", (5, 4)),
    _svc("pay", "Payments application", (3, 3)),
    # Three triplets: clusters that keep quorum with one member out.
    _svc("odb", "Orders database", (9, 6, 9)),
    _svc("sch", "Search", (7, 6, 8)),
    _svc("cfg", "Configuration store", (2, 2, 3)),
    # Three singletons. The pair behind a single load balancer is not
    # redundant, so the load balancer is counted here.
    _svc("lb", "Load balancer", (20,), "single instance; everything behind it waits"),
    _svc("lic", "Licence server", (5,), "single instance"),
    _svc("bat", "Legacy batch host", (3,), "single instance"),
)


def cutover_minutes(vm: Vm) -> float:
    """Fixed work plus the last changed blocks at the sync rate."""
    return FIXED_MIN + vm.delta_gb / SYNC_GB_PER_MIN


class Slot(CamelModel):
    """One virtual machine's cutover on the schedule."""

    vm: str
    service: str
    code: str
    instances: int       # how many the service has
    wave: int            # 1-based
    lane: int            # 1-based
    start_min: float
    end_min: float
    minutes: float


class WaveSummary(CamelModel):
    wave: int
    vms: int
    cutover_minutes: float     # summed over the wave's machines
    makespan_min: float        # on the lanes, longest first
    lower_bound_min: float     # no schedule on these lanes can beat this
    start_min: float
    end_min: float
    window: int                # 1-based maintenance window


class Plan(CamelModel):
    lanes: int
    window_min: int
    method: str                # "cliques" or "dsatur"
    waves: list[WaveSummary]
    slots: list[Slot]
    total_min: float
    windows: int
    fits_one_window: bool
    #: False if a single wave is longer than a window.
    every_wave_fits_a_window: bool


def _lpt(jobs: list[tuple[str, float]], lanes: int) -> list[tuple[str, int, float, float]]:
    """Longest processing time first onto the least-loaded lane.
    Returns (vm, lane, start, end) relative to the wave's start."""
    load = [0.0] * lanes
    out = []
    for vm, minutes in sorted(jobs, key=lambda j: (-j[1], j[0])):
        lane = min(range(lanes), key=lambda i: (load[i], i))
        out.append((vm, lane + 1, load[lane], load[lane] + minutes))
        load[lane] += minutes
    return out


def lpt_makespan(minutes: list[float], lanes: int) -> float:
    jobs = [(str(i).zfill(4), m) for i, m in enumerate(minutes)]
    return max((end for _, _, _, end in _lpt(jobs, lanes)), default=0.0)


def _clique_waves(services: list[Service]) -> dict[str, int]:
    """Instance j of every multi-instance service to wave j; singletons,
    largest first, to whichever wave is shortest so far."""
    wave_of: dict[str, int] = {}
    totals: dict[int, float] = {}
    for s in services:
        if len(s.instances) > 1:
            for j, vm in enumerate(s.instances):
                wave_of[vm.id] = j
                totals[j] = totals.get(j, 0.0) + cutover_minutes(vm)
    singles = [s.instances[0] for s in services if len(s.instances) == 1]
    if not totals and singles:
        totals[0] = 0.0
    for vm in sorted(singles, key=lambda v: (-cutover_minutes(v), v.id)):
        j = min(totals, key=lambda w: (totals[w], w))
        wave_of[vm.id] = j
        totals[j] += cutover_minutes(vm)
    return wave_of


def _dsatur(services: list[Service], conflicts: list[tuple[str, str]]) -> dict[str, int]:
    """Greedy colouring, most-constrained vertex first."""
    ids = [vm.id for s in services for vm in s.instances]
    adj: dict[str, set[str]] = {i: set() for i in ids}
    for s in services:
        for a in s.instances:
            for b in s.instances:
                if a.id != b.id:
                    adj[a.id].add(b.id)
    for a, b in conflicts:
        if a not in adj or b not in adj:
            raise ValueError(f"conflict names an unknown VM: {a!r}, {b!r}")
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    colour: dict[str, int] = {}
    while len(colour) < len(ids):
        pick = max(
            (i for i in ids if i not in colour),
            key=lambda i: (
                len({colour[n] for n in adj[i] if n in colour}),
                len(adj[i]),
                # Stable: earlier in the list wins a tie.
                -ids.index(i),
            ),
        )
        used = {colour[n] for n in adj[pick] if n in colour}
        colour[pick] = next(c for c in range(len(ids)) if c not in used)
    return colour


def schedule(
    services: list[Service],
    wave_of: dict[str, int],
    lanes: int = LANES,
    window_min: int = WINDOW_MIN,
    method: str = "cliques",
) -> Plan:
    """Lay a wave assignment out in time. Any assignment, valid or not: the
    downtime functions below judge it."""
    owner = {vm.id: s for s in services for vm in s.instances}
    by_id = {vm.id: vm for s in services for vm in s.instances}
    slots: list[Slot] = []
    waves: list[WaveSummary] = []
    clock = 0.0
    window, used = 1, 0.0
    every_fits = True
    for n, w in enumerate(sorted(set(wave_of.values())), start=1):
        jobs = [(i, cutover_minutes(by_id[i])) for i in by_id if wave_of[i] == w]
        laid = _lpt(jobs, lanes)
        span = max(end for _, _, _, end in laid)
        total = sum(m for _, m in jobs)
        if span > window_min:
            every_fits = False
        if used > 0 and used + span > window_min:
            window, used = window + 1, 0.0
        used += span
        waves.append(
            WaveSummary(
                wave=n,
                vms=len(jobs),
                cutover_minutes=total,
                makespan_min=span,
                lower_bound_min=max(total / lanes, max(m for _, m in jobs)),
                start_min=clock,
                end_min=clock + span,
                window=window,
            )
        )
        for vm, lane, start, end in laid:
            s = owner[vm]
            slots.append(
                Slot(
                    vm=vm,
                    service=s.name,
                    code=s.code,
                    instances=len(s.instances),
                    wave=n,
                    lane=lane,
                    start_min=clock + start,
                    end_min=clock + end,
                    minutes=end - start,
                )
            )
        clock += span
    return Plan(
        lanes=lanes,
        window_min=window_min,
        method=method,
        waves=waves,
        slots=slots,
        total_min=clock,
        windows=window,
        fits_one_window=window == 1 and every_fits,
        every_wave_fits_a_window=every_fits,
    )


def plan(
    services: list[Service] | tuple[Service, ...] = TRANCHE,
    lanes: int = LANES,
    window_min: int = WINDOW_MIN,
    conflicts: list[tuple[str, str]] | None = None,
) -> Plan:
    """The wave plan. With ``conflicts`` the colouring is DSatur's."""
    services = list(services)
    if lanes < 1:
        raise ValueError("lanes must be at least 1")
    if conflicts:
        return schedule(services, _dsatur(services, conflicts), lanes, window_min, "dsatur")
    return schedule(services, _clique_waves(services), lanes, window_min, "cliques")


def naive_plan(
    services: list[Service] | tuple[Service, ...] = TRANCHE,
    batch: int = NAIVE_BATCH,
    lanes: int = LANES,
    window_min: int = WINDOW_MIN,
) -> Plan:
    """The counterfactual: batches by position in the list, service unaware."""
    services = list(services)
    ids = [vm.id for s in services for vm in s.instances]
    wave_of = {i: n // batch for n, i in enumerate(ids)}
    return schedule(services, wave_of, lanes, window_min, "naive")


def _all_down(intervals: list[tuple[float, float]]) -> float:
    """Minutes during which every one of the intervals is open."""
    return max(0.0, min(e for _, e in intervals) - max(s for s, _ in intervals))


def service_downtime_by_code(p: Plan) -> dict[str, float]:
    """For each multi-instance service, the minutes during which none of its
    instances is up. Read off the schedule, not assumed."""
    spans: dict[str, list[tuple[float, float]]] = {}
    for s in p.slots:
        if s.instances > 1:
            spans.setdefault(s.code, []).append((s.start_min, s.end_min))
    return {code: _all_down(iv) for code, iv in spans.items()}


def service_downtime_s(p: Plan) -> int:
    """Seconds of service downtime across the plan. Zero for a valid plan."""
    return round(sum(service_downtime_by_code(p).values()) * 60)


def planned_restart_s(p: Plan) -> int:
    """The singletons' cutover seconds, which the counter leaves out."""
    return round(sum(s.minutes for s in p.slots if s.instances == 1) * 60)


def services_whole_in_one_wave(p: Plan) -> list[int]:
    """Per wave, how many multi-instance services have every instance in it."""
    seen: dict[str, set[int]] = {}
    for s in p.slots:
        if s.instances > 1:
            seen.setdefault(s.code, set()).add(s.wave)
    return [
        sum(1 for waves in seen.values() if waves == {w.wave}) for w in p.waves
    ]


def is_valid(p: Plan, conflicts: list[tuple[str, str]] | None = None) -> bool:
    """No wave holds two instances of one service, or a conflicting pair."""
    wave = {s.vm: s.wave for s in p.slots}
    by_code: dict[str, list[int]] = {}
    for s in p.slots:
        by_code.setdefault(s.code, []).append(s.wave)
    if any(len(w) != len(set(w)) for w in by_code.values()):
        return False
    return all(wave[a] != wave[b] for a, b in conflicts or [])


#: The default plan, and the one number the trace's counter takes from it.
PLAN = plan()
SERVICE_DOWNTIME_SECONDS: int = service_downtime_s(PLAN)


# --- The served answer ------------------------------------------------------


class Restart(CamelModel):
    service: str
    vm: str
    minutes: float
    note: str


class NaiveCounterfactual(CamelModel):
    batch: int
    batch_sizes: list[int]
    #: Multi-instance services with every instance in that batch.
    services_whole_per_batch: list[int]
    services_whole_total: int
    #: As this schedule happens to fall on the lanes; another order of the
    #: list gives another number, which is the point.
    service_downtime_seconds: int
    services_dark: int
    worst_service: str
    worst_minutes: float


class Assumption(CamelModel):
    label: str
    value: str


class CutoverResponse(CamelModel):
    title: str
    explanation: str
    naive_text: str
    scope: str
    vms: int
    services: int
    pairs: int
    triplets: int
    singletons: int
    plan: Plan
    service_downtime_seconds: int
    planned_restart_seconds: int
    planned_restarts: list[Restart]
    naive: NaiveCounterfactual
    assumptions: list[Assumption]


def _count(n: int) -> int:
    return sum(1 for s in TRANCHE if len(s.instances) == n)


_VMS = sum(len(s.instances) for s in TRANCHE)
_PAIRS, _TRIPLETS, _SINGLES = _count(2), _count(3), _count(1)
_NAIVE = naive_plan()
_NAIVE_WHOLE = services_whole_in_one_wave(_NAIVE)
_NAIVE_DARK = {c: m for c, m in service_downtime_by_code(_NAIVE).items() if m > 0}
_NAIVE_WORST = max(_NAIVE_DARK, key=lambda c: (_NAIVE_DARK[c], c))
_NAME = {s.code: s.name for s in TRANCHE}
_RESTART_MIN = planned_restart_s(PLAN) // 60
_TOTAL = round(PLAN.total_min)
_WAVES = len(PLAN.waves)
_NAIVE_MIN = service_downtime_s(_NAIVE) // 60

TITLE = L(
    standard="The cutovers, wave by wave",
    novice="Who restarts when, so that nothing people use goes down",
    plain="The order the machines restart in",
    technical="Cutover waves under service anti-affinity",
    expert="Cutover waves",
)

EXPLANATION = L(
    novice=(
        "Every machine that moves to the new hypervisor has to be switched "
        "off and started again there, and that takes a few minutes. Most "
        "services here run as two or three copies, so one copy can restart "
        "while the others carry on. The plan below simply never restarts two "
        f"copies of the same service in the same round. For these {_VMS} "
        f"machines that takes {_WAVES} rounds and about {_TOTAL} minutes "
        f"with {LANES} restarts going at once, and no service is ever "
        f"without a working copy. {_SINGLES} machines have no second copy. "
        f"They are simply off while they restart: {_RESTART_MIN} minutes "
        "between them, announced ahead of time. The zero on the downtime "
        "counter does not include those minutes, so they are shown beside "
        "it. All the sizes and times are this twin's estimates."
    ),
    plain=(
        "No tool moves a running machine between hypervisors, so each one "
        "takes a short restart. A service stays up as long as its copies do "
        "not restart together, so the plan puts each copy of a service in a "
        f"different wave. This tranche of {_VMS} machines ({_PAIRS} pairs, "
        f"{_TRIPLETS} sets of three and {_SINGLES} single machines) moves "
        f"in {_WAVES} waves and about {_TOTAL} minutes at {LANES} cutovers "
        "at a time. Service downtime is 0. The single machines have no "
        f"partner and are down for {_RESTART_MIN} minutes in total, as "
        "planned restarts the counter does not count. Every figure is an "
        "estimate."
    ),
    standard=(
        "The downtime counter reads zero only if no two instances of one "
        "service are cut over in the same wave, and each wave waits for the "
        "one before it to finish. Instance one of every service goes in "
        "wave one, instance two in wave two, and so on, so the fewest waves "
        "is the largest service's instance count. This illustrative tranche "
        f"of {_VMS} virtual machines ({_PAIRS} redundant pairs, {_TRIPLETS} "
        f"triplets, {_SINGLES} singletons) moves in {_WAVES} waves and about "
        f"{_TOTAL} minutes at {LANES} cutovers at a time, inside one "
        f"{WINDOW_MIN // 60}-hour window. Service downtime, read off the "
        f"schedule, is 0. The {_SINGLES} single-instance machines take "
        f"{_RESTART_MIN} minutes of planned restarts between them, which "
        "the counter leaves out and this panel shows beside it. Every size, "
        "delta and rate is an estimate."
    ),
    technical=(
        "Anti-affinity as graph colouring: instances of one service are a "
        "clique, waves are colours, and disjoint cliques need exactly as "
        "many colours as the largest clique. Instance j goes to wave j; "
        "singletons, largest first, go to the shortest wave; within a wave "
        f"the cutovers are placed longest first on {LANES} lanes; a health "
        f"gate separates waves. For {_VMS} VMs ({_PAIRS} pairs, {_TRIPLETS} "
        f"triplets, {_SINGLES} singletons): {_WAVES} waves, {_TOTAL} "
        "minutes, service downtime 0 s computed from the schedule, "
        f"{_RESTART_MIN} minutes of singleton restarts outside the counter. "
        "All inputs are estimates."
    ),
    expert=(
        f"{_VMS} VMs, {_PAIRS}×2 + {_TRIPLETS}×3 + {_SINGLES}×1. Disjoint "
        f"cliques, χ = {_WAVES}; LPT on {LANES} lanes; gated waves: "
        f"{_TOTAL} min, service downtime 0 s (computed), singleton restarts "
        f"{_RESTART_MIN} min (uncounted). Estimates throughout."
    ),
)

NAIVE_TEXT = L(
    novice=(
        f"Now the careless plan: move the first {NAIVE_BATCH} machines on "
        "the list one weekend and the rest the next. Lists are usually "
        "written service by service, so both copies of a service land in "
        f"the same weekend: {_NAIVE_WHOLE[0]} services in the first and "
        f"{_NAIVE_WHOLE[1]} in the second. Whether both copies are off at "
        "the same moment is then luck. As this list happens to fall, "
        f"{len(_NAIVE_DARK)} services go dark for {_NAIVE_MIN} minutes in "
        "all."
    ),
    plain=(
        f"The naive plan moves the first {NAIVE_BATCH} machines on the list "
        "in one batch and the rest in the next. With the list in service "
        f"order, {_NAIVE_WHOLE[0]} services have every copy in the first "
        f"batch and {_NAIVE_WHOLE[1]} in the second. Whether the copies "
        "overlap depends on where they fall in the queue. In this order "
        f"{len(_NAIVE_DARK)} services are down for {_NAIVE_MIN} minutes in "
        "total."
    ),
    standard=(
        f"The naive plan, the first {NAIVE_BATCH} machines this weekend and "
        f"the rest the next, puts every instance of {_NAIVE_WHOLE[0]} "
        f"services into the first batch and of {_NAIVE_WHOLE[1]} into the "
        "second, because inventories list machines service by service. "
        "Whether the instances then overlap depends on luck in the lane "
        f"order. As this list falls on {LANES} lanes, {len(_NAIVE_DARK)} "
        f"services lose every instance at once, for {_NAIVE_MIN} minutes in "
        f"total; the worst is {_NAME[_NAIVE_WORST]} at "
        f"{_NAIVE_DARK[_NAIVE_WORST]:.0f} minutes. The planner removes the "
        "luck."
    ),
    technical=(
        f"Counterfactual: batches of {NAIVE_BATCH} by list position, "
        f"service-unaware. Whole services per batch: {_NAIVE_WHOLE[0]} and "
        f"{_NAIVE_WHOLE[1]}. Overlap is decided by lane order; on this "
        f"order {len(_NAIVE_DARK)} services have a common down interval, "
        f"{_NAIVE_MIN} minutes summed, {_NAME[_NAIVE_WORST]} worst at "
        f"{_NAIVE_DARK[_NAIVE_WORST]:.0f}."
    ),
    expert=(
        f"Naive, batch {NAIVE_BATCH}: {_NAIVE_WHOLE[0]} + {_NAIVE_WHOLE[1]} "
        f"services whole per batch; {len(_NAIVE_DARK)} dark, {_NAIVE_MIN} "
        "min summed on this lane order."
    ),
)

SCOPE = L(
    novice=(
        "What this leaves out: licences, changed network addresses, tools "
        "inside each machine, and the order in which the layers of an "
        "application must move. It checks one rule only. The copying, "
        "converting and testing that fill the rest of this step's five "
        "hours are not on the chart."
    ),
    plain=(
        "The plan checks one rule: copies of a service are never down "
        "together. It ignores licences, address changes, in-guest tools and "
        "the order between application tiers. The load balancer is a single "
        "machine, so the pair behind it is not really redundant while it "
        "restarts, and it is listed with the single machines. The chart "
        "shows cutover minutes only; replication, conversion and testing "
        "take the rest of this step's 300 minutes."
    ),
    standard=(
        "The planner models one constraint: instances of a service are "
        "never down together. Licences, address changes, guest tools and "
        "the order between tiers are out of scope. A pair behind a single "
        "load balancer is not redundant, so the load balancer is counted as "
        "a singleton and its restart is the longest. The plan's minutes are "
        "the cutovers only; replication, conversion and testing fill the "
        "rest of this step's 300 minutes."
    ),
    technical=(
        "Scope: service anti-affinity only. Licensing, re-addressing, guest "
        "tooling and inter-tier ordering are not modelled. The load "
        "balancer is single, so it is scheduled as a singleton and its "
        "restart is the longest job. The schedule covers cutover minutes; "
        "replication, conversion and regression testing account for the "
        "remainder of the step's 300 minutes."
    ),
    expert=(
        "One constraint only (service anti-affinity). No licence, IP, "
        "guest-tool or tier-order modelling. Load balancer is a singleton. "
        "Cutover minutes only; replication, conversion and test are the "
        "rest of the step's 300."
    ),
)

ASSUMPTIONS = [
    Assumption(label="Fixed time per cutover", value=f"{FIXED_MIN:.0f} minutes"),
    Assumption(
        label="Final sync",
        value=f"{SYNC_GB_PER_MIN:.0f} GB a minute of change since the last replication pass",
    ),
    Assumption(label="Cutovers at once", value=f"{LANES}"),
    Assumption(label="Maintenance window", value=f"{WINDOW_MIN} minutes"),
    Assumption(
        label="Tranche",
        value=(
            f"{_VMS} virtual machines in {len(TRANCHE)} services, with "
            f"{sum(vm.delta_gb for s in TRANCHE for vm in s.instances):.0f} GB "
            "of final change between them"
        ),
    ),
]

CUTOVER_RESPONSE = CutoverResponse(
    title=TITLE,
    explanation=EXPLANATION,
    naive_text=NAIVE_TEXT,
    scope=SCOPE,
    vms=_VMS,
    services=len(TRANCHE),
    pairs=_PAIRS,
    triplets=_TRIPLETS,
    singletons=_SINGLES,
    plan=PLAN,
    service_downtime_seconds=SERVICE_DOWNTIME_SECONDS,
    planned_restart_seconds=planned_restart_s(PLAN),
    planned_restarts=[
        Restart(
            service=s.service,
            vm=s.vm,
            minutes=s.minutes,
            note=next(t.note for t in TRANCHE if t.code == s.code),
        )
        for s in sorted(PLAN.slots, key=lambda s: (-s.minutes, s.vm))
        if s.instances == 1
    ],
    naive=NaiveCounterfactual(
        batch=NAIVE_BATCH,
        batch_sizes=[w.vms for w in _NAIVE.waves],
        services_whole_per_batch=_NAIVE_WHOLE,
        services_whole_total=sum(_NAIVE_WHOLE),
        service_downtime_seconds=service_downtime_s(_NAIVE),
        services_dark=len(_NAIVE_DARK),
        worst_service=_NAME[_NAIVE_WORST],
        worst_minutes=_NAIVE_DARK[_NAIVE_WORST],
    ),
    assumptions=ASSUMPTIONS,
)
