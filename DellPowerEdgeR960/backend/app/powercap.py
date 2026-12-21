"""Where the R960's watts go under a processor power cap (DCI-253).

Pure, like the engine: no FastAPI, no IO, no clock, no randomness. Served on
its own route (``GET /api/cap``); the placement trace is untouched and still
states no wattage.

The clock and power law and the two splits are ``twinkit.dvfs``. This module
supplies the R960's four sockets, the twin's own latency ratio between the two
placements, and the estimates, and turns the answers into plain data.
``R960/spec_cap.md`` has the derivation, the proofs and the tables;
``tools/r960_cap_tables.py`` works the same tables a second time without this
code, and ``tests/test_powercap_tool.py`` compares the two.

Every power and timing constant here is an estimate. Dell and Intel publish
no per-socket power-versus-clock curve for this server, and a per-socket cap
target is a policy question the twin asks, not a Dell feature it describes.
"""

from __future__ import annotations

from twinkit import dvfs

from . import engine
from .leveling import L
from .models import (
    CapAssumption, CapEvenRow, CapHotRow, CapResponse, CapSensitivity,
    CapSensitivityRow, CapState, SocketCap,
)

# --- Estimates (none is Dell's or Intel's) ----------------------------------

STATIC_W = 100.0       # watts a socket draws whatever its clock
DYNAMIC_W = 250.0      # watts added at full clock; goes as the clock cubed
CLOCK_FLOOR = 0.4      # the lowest clock fraction a socket is held at
COMPUTE_SHARE = 0.45   # share of a NUMA-aware query's time that scales with the clock
HOT_SOCKET = 4         # the socket that holds the hot shard
HOT_LOAD = 2.0         # its load, as a multiple of each other socket's

# --- Derived ----------------------------------------------------------------

SOCKETS = engine.SOCKETS
LAW = dvfs.ClockLaw(static_w=STATIC_W, dynamic_w=DYNAMIC_W, x_min=CLOCK_FLOOR)
FULL_W = SOCKETS * LAW.full_watts    # 1,400
FLOOR_W = SOCKETS * LAW.floor_watts  # 464
MEMORY_SHARE = 1.0 - COMPUTE_SHARE   # 0.55


def latency_ratio() -> float:
    """Interleaved over NUMA-aware average access latency, from the trace's
    own figures (1.525 / 1.07)."""
    inter = engine.latency_milli(engine.local_per_10k("interleaved", SOCKETS))
    aware = engine.latency_milli(engine.local_per_10k("numa-aware", SOCKETS))
    return inter / aware


#: The memory part of an interleaved query: the NUMA-aware one, longer by the
#: twin's own latency ratio.
MEMORY_SHARE_INTERLEAVED = MEMORY_SHARE * latency_ratio()  # 0.784

WORK = {
    "numa-aware": dvfs.Work(compute=COMPUTE_SHARE, memory=MEMORY_SHARE),
    "interleaved": dvfs.Work(compute=COMPUTE_SHARE, memory=MEMORY_SHARE_INTERLEAVED),
}

LOADS = {
    "even": (1.0,) * SOCKETS,
    "hot-shard": tuple(HOT_LOAD if s == HOT_SOCKET else 1.0 for s in range(1, SOCKETS + 1)),
}

#: The workloads the model covers. An interleaved query reads every socket's
#: memory, so there is no shard for one socket to hold.
WORKLOADS = (("even", "numa-aware"), ("even", "interleaved"), ("hot-shard", "numa-aware"))
POLICIES = ("even", "by-load")

GRID_CAPS = tuple(range(500, 1401, 50))
TABLE_EVEN_CAPS = (1400, 1200, 1000, 800, 700)
TABLE_HOT_CAPS = (1400, 1200, 1000, 800, 700, 600)

SWEEP_FROM_W, SWEEP_TO_W = 1400, 1000
SWEEP_COMPUTE = (0.2, 0.7)
SWEEP_RATIOS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)


def split(cap_w: float, policy: str, load: str, placement: str) -> dvfs.Split | None:
    """The clocks a policy sets under a cap. ``None`` below four floors."""
    if (load, placement) not in WORKLOADS:
        raise ValueError(f"no {load} workload with {placement} placement")
    works = [WORK[placement]] * SOCKETS
    loads = LOADS[load]
    if policy == "even":
        return dvfs.even_split(LAW, works, loads, cap_w)
    if policy == "by-load":
        return dvfs.water_fill(LAW, works, loads, cap_w)
    raise ValueError(f"unknown policy {policy!r}")


def uncapped_service(load: str, placement: str) -> float:
    return min(WORK[placement].rate(1.0) / l for l in LOADS[load])


def hold_watts() -> float:
    """The smallest cap at which the by-load split still gives the hot-shard
    mix its uncapped service: one socket at full clock and three at the floor."""
    return dvfs.hold_watts(LAW, [WORK["numa-aware"]] * SOCKETS, LOADS["hot-shard"])


def state(cap_w: int, policy: str, load: str, placement: str,
          label: str = "", description: str = "") -> CapState:
    s = split(cap_w, policy, load, placement)
    if s is None:
        raise ValueError(f"{cap_w} W is below four sockets at the floor ({FLOOR_W:g} W)")
    loads = LOADS[load]
    gain = (split(cap_w, "by-load", load, placement).service
            / split(cap_w, "even", load, placement).service - 1)
    return CapState(
        cap_watts=cap_w, policy=policy, placement=placement, load=load,
        sockets=[
            SocketCap(
                socket=i + 1,
                load_share=loads[i],
                clock_fraction=round(s.clocks[i], 4),
                watts=round(s.watts[i], 1),
                rate=round(s.rates[i], 4),
                service=round(s.rates[i] / loads[i], 4),
                at_floor=s.clocks[i] <= CLOCK_FLOOR + 1e-9,
            )
            for i in range(SOCKETS)
        ],
        service_level=round(s.service, 4),
        service_of_uncapped=round(s.service / uncapped_service(load, placement), 4),
        watts_used=round(s.watts_used, 1),
        watts_unused=round(cap_w - s.watts_used, 1),
        by_load_gain_percent=round(100 * gain + 1e-9, 1) + 0.0,
        label=label, description=description,
    )


def even_table() -> list[CapEvenRow]:
    rows = []
    full_inter = WORK["interleaved"].rate(1.0)
    for cap in TABLE_EVEN_CAPS:
        aware = split(cap, "even", "even", "numa-aware")
        inter = split(cap, "even", "even", "interleaved")
        rows.append(CapEvenRow(
            cap_watts=cap,
            clock_fraction=round(aware.clocks[0], 4),
            aware_rate=round(aware.rates[0], 4),
            interleaved_rate=round(inter.rates[0], 4),
            interleaved_of_own_full=round(inter.rates[0] / full_inter, 4),
        ))
    return rows


def hot_table() -> list[CapHotRow]:
    rows = []
    for cap in TABLE_HOT_CAPS:
        even = split(cap, "even", "hot-shard", "numa-aware")
        best = split(cap, "by-load", "hot-shard", "numa-aware")
        rows.append(CapHotRow(
            cap_watts=cap,
            even_service=round(even.service, 4),
            by_load_service=round(best.service, 4),
            by_load_watts=[round(w, 1) for w in best.watts],
            by_load_watts_used=round(best.watts_used, 1),
            gain_percent=round(100 * (best.service / even.service - 1), 1),
        ))
    return rows


# --- Sensitivity ------------------------------------------------------------


def cut_cost(compute_share: float, ratio: float,
             from_w: float = SWEEP_FROM_W, to_w: float = SWEEP_TO_W) -> tuple[float, float]:
    """Clock fraction and the share of NUMA-aware throughput lost when an even
    cap falls from ``from_w`` to ``to_w``, with ``D / P_s = ratio`` and a full
    socket still drawing ``from_w / 4``."""
    full = from_w / SOCKETS
    static = full / (1.0 + ratio)
    law = dvfs.ClockLaw(static_w=static, dynamic_w=full - static, x_min=CLOCK_FLOOR)
    x = law.clock_for_watts(to_w / SOCKETS)
    work = dvfs.Work(compute=compute_share, memory=1.0 - compute_share)
    return x, 1.0 - work.rate(x)


def compute_share_for_cost(cost: float, clock: float) -> float:
    """The compute share at which a clock of ``clock`` costs ``cost`` of the
    rate: from ``cost = a (1 - x) / (a + (1 - a) x)``,
    ``a = cost x / ((1 - x)(1 - cost))``."""
    return cost * clock / ((1.0 - clock) * (1.0 - cost))


def sensitivity() -> CapSensitivity:
    lo, hi = SWEEP_COMPUTE

    def inside(a: float) -> float | None:
        return round(a, 3) if lo <= a <= hi else None

    rows = []
    for ratio in SWEEP_RATIOS:
        x, cost = cut_cost(COMPUTE_SHARE, ratio)
        rows.append(CapSensitivityRow(
            dynamic_to_static=ratio,
            clock_fraction=round(x, 4),
            cost_percent=round(100 * cost, 1),
            compute_share_at_five_percent=inside(compute_share_for_cost(0.05, x)),
            compute_share_at_fifteen_percent=inside(compute_share_for_cost(0.15, x)),
        ))
    here = DYNAMIC_W / STATIC_W
    return CapSensitivity(
        from_watts=SWEEP_FROM_W, to_watts=SWEEP_TO_W,
        cut_percent=round(100 * (1 - SWEEP_TO_W / SWEEP_FROM_W), 1),
        compute_share_low=lo, compute_share_high=hi,
        cost_percent_low=round(100 * cut_cost(lo, here)[1], 1),
        cost_percent_high=round(100 * cut_cost(hi, here)[1], 1),
        rows=rows,
    )


# --- Prose ------------------------------------------------------------------

CAP_INTRO_TITLE = L(
    novice="When the power is rationed, which processor should give up its share?",
    plain="A power limit on four processors: who slows down?",
    standard="Where the watts go when the four processors are power-capped",
    technical="Splitting a processor power cap over four sockets",
    expert="R960 per-socket cap allocation",
)

CAP_INTRO = L(
    novice=(
        "Sometimes a server is told to use less electricity than it would "
        "like, because the rack or the building has a limit. A processor "
        "obeys by running slower. This server has four processors, so "
        "someone has to decide who slows down. If all four are equally busy, "
        "slowing them all by the same amount is the best answer, and it "
        "costs less speed than you might expect. If one processor has twice "
        "the work of the others, it is the one everybody waits for, and "
        "slowing it hurts everyone. Then the better answer is to leave that "
        "one alone and slow the other three. Every watt on this page is the "
        "twin's own estimate. Dell and Intel publish no such figures."
    ),
    plain=(
        "A power cap makes a processor run at a lower clock. With four "
        "processors the question is how to share the cap. When the four are "
        "equally loaded, an equal share is best, and cutting the power by "
        "29% costs about 8% of the work done. When one processor carries "
        "twice the load, it sets the pace, so an equal share slows the wrong "
        "one. Giving that processor full power and holding the other three "
        "at their slowest setting keeps the full pace down to about 700 W. "
        "All watts here are the twin's estimates, not Dell's or Intel's."
    ),
    standard=(
        "A cap is spent through the clock: a socket draws a fixed part plus "
        "a part that goes as the clock cubed, and a query's time has a part "
        "that scales with the clock and a memory part that does not. With "
        "even load the rate is a concave function of a socket's watts, so "
        "the equal split is optimal and a 29% cut (1,400 to 1,000 W) costs "
        "7.7% NUMA-aware and 6.3% interleaved. With a hot shard on socket 4 "
        "the mix is paced by that socket; an even cap slows it, and a split "
        "by load keeps it at full clock with the other three at the floor, "
        "holding full service down to 698 W. Every constant is an estimate "
        "and is listed below. Per-socket targets are a policy question here, "
        "not a Dell feature."
    ),
    technical=(
        "Per socket P = P_s + D x^3 on x in [0.4, 1] and r = x / (a + m x). "
        "r(P) is concave, so equal load takes the equal split: 1,400 to "
        "1,000 W costs 7.7% NUMA-aware, 6.3% interleaved (larger m). Loads "
        "(1, 1, 1, 2) NUMA-aware are paced by socket 4; water-filling on the "
        "service level puts it at x = 1 and the rest at the floor, 698 W, "
        "against 0.461 of 0.5 on an even 1,000 W. All constants estimated; "
        "firmware may not accept per-socket targets."
    ),
    expert=(
        "P = P_s + D x^3, r = x / (a + m x), x >= 0.4. Even load: equal "
        "split by Jensen; -29% watts is -7.7% (aware), -6.3% (interleaved). "
        "L = (1, 1, 1, 2): max-min by bisection, (116, 116, 116, 350) W "
        "holds s = 0.5 to 698 W; even cap gives 0.461 at 1,000 W, 0.409 at "
        "700 W. Estimates throughout."
    ),
)

_STEPS = (
    (1400, "even", "even", "numa-aware", "No cap: four sockets at full clock", L(
        novice=(
            "Nothing is rationed. Each of the four processors takes the 350 "
            "watts the twin estimates for full speed, 1,400 watts in all, "
            "and every processor does a full share of work. This is the "
            "starting point the other steps are measured against."
        ),
        plain=(
            "With no limit, each processor draws an estimated 350 W and runs "
            "at full clock. The four together draw 1,400 W. This is the "
            "baseline for every other step."
        ),
        standard=(
            "The processors' budget is 1,400 W, 350 W a socket at full "
            "clock (estimate: 100 W static and 250 W dynamic). Load is even "
            "and placement NUMA-aware, so each socket serves its own queries "
            "at rate 1. Everything below is measured against this."
        ),
        technical=(
            "C = 1,400 W, x = 1 on every socket, P = 100 + 250 = 350 W each "
            "(estimates). Even load, NUMA-aware: r = 1 per socket, service "
            "level 1."
        ),
        expert="C = 1,400 W: x = (1, 1, 1, 1), 350 W each, s = 1. Baseline.",
    )),
    (1000, "even", "even", "numa-aware", "1,000 W shared evenly, even load", L(
        novice=(
            "Now the four processors may use only 1,000 watts between them, "
            "nearly a third less. Each gets 250. They slow their clocks to "
            "about 84% of full speed. But much of a query's time is spent "
            "waiting for memory, and that wait does not get longer when the "
            "clock slows. So the work done falls by only about 8%. With "
            "every processor equally busy, no other way of sharing the 1,000 "
            "watts does better."
        ),
        plain=(
            "The cap drops to 1,000 W, a 29% cut, and each processor gets "
            "250 W. The clock falls to 84% of full. Work done falls only "
            "7.7%, because the time a query spends waiting on memory does "
            "not depend on the clock. With equal load, an equal share is the "
            "best split there is."
        ),
        standard=(
            "A 29% cut, split evenly: 250 W a socket gives a clock fraction "
            "of 0.843 and a rate of 0.923, a loss of 7.7%. The memory part "
            "of a query (0.55 of its time at full clock, estimate) does not "
            "stretch with the clock, which is why the loss is smaller than "
            "the cut. The rate is concave in watts, so moving watts from one "
            "socket to another would lower the total."
        ),
        technical=(
            "C = 1,000 W even: x = (150 / 250)^(1/3) = 0.843, r = x / (0.45 "
            "+ 0.55 x) = 0.923. A 29% cut costs 7.7%; interleaved (m = "
            "0.784) loses 6.3% of its own full rate. r(P) concave, so the "
            "equal split is the maximum."
        ),
        expert="C = 1,000 W even: x = 0.843, r = 0.923 (-7.7%). Equal split optimal by concavity.",
    )),
    (1000, "even", "hot-shard", "numa-aware", "1,000 W shared evenly, hot shard on socket 4", L(
        novice=(
            "Same limit, but now processor 4 holds the busiest part of the "
            "database and gets twice as many questions as each of the "
            "others. The answers come back in step with the slowest queue, "
            "and that queue is processor 4's. Sharing the 1,000 watts "
            "equally slows processor 4 along with the rest. The whole "
            "service drops to 0.461, where it would be 0.5 with no limit. "
            "The other three processors have speed to spare and nothing to "
            "spend it on."
        ),
        plain=(
            "Processor 4 now holds a hot shard and gets twice the queries of "
            "each other processor. It sets the pace. An equal 250 W each "
            "slows it to 84% clock like the others, and the service level "
            "falls from 0.5 to 0.461, a loss of 7.7%. The three lightly "
            "loaded processors are faster than they need to be."
        ),
        standard=(
            "Loads are (1, 1, 1, 2) and placement is NUMA-aware, so socket 4 "
            "serves its shard alone and the mix moves at the smallest rate "
            "per unit of load. Uncapped that is 1 / 2 = 0.5. An even 1,000 W "
            "puts every socket at 0.843 clock; socket 4 gives 0.923 / 2 = "
            "0.461 and the other three give 0.923 each, twice what the mix "
            "can use."
        ),
        technical=(
            "L = (1, 1, 1, 2), s = min r_i / L_i. Even 1,000 W: x = 0.843 "
            "everywhere, s = 0.923 / 2 = 0.461 against 0.5 uncapped. Sockets "
            "1 to 3 are over-served by a factor of two."
        ),
        expert="L = (1, 1, 1, 2), even 1,000 W: s = 0.461 (0.5 uncapped); sockets 1-3 over-served 2x.",
    )),
    (1000, "by-load", "hot-shard", "numa-aware", "1,000 W shared by load, hot shard on socket 4", L(
        novice=(
            "The same 1,000 watts, shared differently. Processor 4, the one "
            "everybody waits for, keeps its full 350 watts and its full "
            "speed. The other three are turned down to the slowest clock the "
            "twin allows, 116 watts each, and they still keep up, because "
            "they have half the work. The service is back to 0.5, the same "
            "as with no limit at all. And only 698 of the 1,000 watts are "
            "used."
        ),
        plain=(
            "Split by load instead: processor 4 keeps 350 W and full clock, "
            "and the other three drop to the clock floor at 116 W each. They "
            "still serve their lighter load. The service level returns to "
            "0.5, the uncapped figure, 8.4% better than the equal split, and "
            "the plan uses 698 W of the 1,000 W allowed."
        ),
        standard=(
            "Water-filling on the service level: socket 4 needs full clock "
            "(350 W) to give 0.5; the others need a rate of only 0.5, which "
            "a clock of 0.31 would give, so they sit at the 0.4 floor (116 "
            "W) and are still over-served. Total 698 W, service 0.5, 8.4% "
            "above the even cap. The remaining 302 W buy nothing: socket 4 "
            "is already at full clock."
        ),
        technical=(
            "By load: x_4 = 1 (350 W); x_1..3 need a / (1 / 0.5 - m) = 0.31, "
            "clamped to 0.4 (116 W). Sum 698 W, s = 0.5, +8.4% on even. 302 "
            "W unspent; s is bounded by r(1) / 2."
        ),
        expert="By load at 1,000 W: (116, 116, 116, 350) W, s = 0.5 (+8.4%), 302 W unspent.",
    )),
    (700, "even", "hot-shard", "numa-aware", "700 W shared evenly, hot shard on socket 4", L(
        novice=(
            "The limit is now half of full power. Shared equally, each "
            "processor gets 175 watts and runs at about two thirds of full "
            "clock. Processor 4 still sets the pace, and at that speed the "
            "service falls to 0.409. That is 18% below what the server gives "
            "with no limit."
        ),
        plain=(
            "At 700 W, half of full power, an equal share is 175 W each and "
            "a clock of 67%. Processor 4 holds everyone to a service level "
            "of 0.409, which is 18.2% below the uncapped 0.5."
        ),
        standard=(
            "Half the budget, split evenly: 175 W a socket, clock 0.669, "
            "rate 0.818. Socket 4 gives 0.818 / 2 = 0.409, a loss of 18.2% "
            "on the uncapped 0.5. The other sockets again run faster than "
            "the mix can use."
        ),
        technical=(
            "Even 700 W: x = (75 / 250)^(1/3) = 0.669, r = 0.818, s = 0.409 "
            "(-18.2%)."
        ),
        expert="Even 700 W: x = 0.669, s = 0.409 (-18.2%).",
    )),
    (700, "by-load", "hot-shard", "numa-aware", "700 W shared by load, hot shard on socket 4", L(
        novice=(
            "Half power again, shared by load. Processor 4 keeps its full "
            "350 watts and the other three sit at 116 each. That adds up to "
            "698, just inside the limit. The service is still 0.5, as if "
            "there were no limit, and 22% better than the equal share at the "
            "same 700 watts. A little below this, at 698 watts, the plan "
            "runs out of room and processor 4 has to slow down too. Whether "
            "a real server lets you set a target per processor is a question "
            "for its firmware; the twin does not claim Dell's does."
        ),
        plain=(
            "By load at 700 W: 350 W for processor 4 and 116 W for each of "
            "the others, 698 W in all. The service level is 0.5, the "
            "uncapped figure and 22.2% above the equal split. Below 698 W "
            "processor 4 must slow as well. The twin does not say Dell's "
            "firmware offers per-processor targets."
        ),
        standard=(
            "The same plan as at 1,000 W still fits: (116, 116, 116, 350) W "
            "is 698 W, service 0.5, 22.2% above the even cap's 0.409. This "
            "is the edge. Below 698 W the three light sockets are already at "
            "the floor, so every watt removed comes off socket 4: at 600 W "
            "it gets 252 W and the service is 0.462. Per-socket targets are "
            "presented as a policy question, not as something iDRAC does."
        ),
        technical=(
            "By load at 700 W: (116, 116, 116, 350) W = 698 W, s = 0.5 "
            "(+22.2% on even). Hold point 698 W; below it only socket 4 "
            "gives (600 W: 252 W, s = 0.462, +22.0%). Not a claim about "
            "firmware."
        ),
        expert="By load at 700 W: 698 W used, s = 0.5 (+22.2%). Below 698 W socket 4 sheds: 600 W gives 0.462.",
    )),
)


def steps() -> list[CapState]:
    return [state(cap, pol, load, place, label, text)
            for cap, pol, load, place, label, text in _STEPS]


def grid() -> list[CapState]:
    return [state(cap, pol, load, place)
            for load, place in WORKLOADS for pol in POLICIES for cap in GRID_CAPS]


def assumptions() -> list[CapAssumption]:
    return [
        CapAssumption(symbol="P_s", name="static power per socket", value=STATIC_W,
                      unit="W", tag="estimate",
                      note="Drawn at any clock. Not a Dell or Intel figure."),
        CapAssumption(symbol="D", name="dynamic power per socket at full clock",
                      value=DYNAMIC_W, unit="W", tag="estimate",
                      note="Goes as the clock fraction cubed, so a full socket draws 350 W."),
        CapAssumption(symbol="x_min", name="clock floor", value=CLOCK_FLOOR,
                      unit="of full clock", tag="estimate",
                      note="A socket is never held below this; it draws 116 W there."),
        CapAssumption(symbol="a", name="compute share of a NUMA-aware query",
                      value=COMPUTE_SHARE, unit="of its time at full clock", tag="estimate",
                      note="The part of a query's time that stretches as the clock slows."),
        CapAssumption(symbol="m", name="memory share of a NUMA-aware query",
                      value=round(MEMORY_SHARE, 3), unit="of its time at full clock",
                      tag="estimate", note="1 - a. Does not change with the clock."),
        CapAssumption(symbol="m'", name="memory share of an interleaved query",
                      value=round(MEMORY_SHARE_INTERLEAVED, 3),
                      unit="of a NUMA-aware query's time", tag="twin",
                      note="m times the trace's latency ratio, 1.525 / 1.07 (illustrative)."),
        CapAssumption(symbol="L_4", name="load on the hot socket", value=HOT_LOAD,
                      unit="x each other socket", tag="estimate",
                      note="The hot shard sits on socket 4 and is served by it alone."),
    ]


CAVEATS = [
    "Every watt and timing share here is the twin's estimate. Dell and Intel "
    "publish no per-socket power-versus-clock curve for this server.",
    "The cap covers the four processors only. Memory, fans, drives and cards "
    "are outside it; counting them would shrink the share of the box a "
    "clock change can move.",
    "A socket's watts follow its clock, not how busy it is: an over-served "
    "socket under an even cap is charged its full share.",
    "Splitting a cap by load is a policy question. The twin does not claim "
    "that iDRAC or the processors' own power management accept a target per "
    "socket.",
]


def response() -> CapResponse:
    return CapResponse(
        intro_title=CAP_INTRO_TITLE,
        intro=CAP_INTRO,
        assumptions=assumptions(),
        caveats=list(CAVEATS),
        full_watts=int(FULL_W),
        floor_watts=round(FLOOR_W, 1),
        hold_watts=round(hold_watts(), 1),
        steps=steps(),
        grid=grid(),
        even_table=even_table(),
        hot_table=hot_table(),
        sensitivity=sensitivity(),
    )
