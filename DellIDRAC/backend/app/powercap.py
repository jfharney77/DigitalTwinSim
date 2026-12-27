"""A power cap is a request with a floor (TI-050).

Pure: inputs in, one :class:`PowerCapResponse` out. No clock, no I/O.

The host is split into a fixed part no cap touches (fans, drives, NICs,
memory) and a CPU that can be slowed down to a minimum frequency and no
further. Delivered power is the cap or the floor, whichever is higher, and
never more than the server wants:

    floor     = min(demand, FIXED_W + CPU_FLOOR_W)
    delivered = min(demand, max(cap, floor))

**Every watt, the reaction time and the performance curve below are
estimates.** Dell's documents (in ``SOURCES``) give the behaviour: the licence
tier, that the cap is enforced by adjusting performance, that power may exceed
it until the adjustment completes, and that a cap under the minimum
recommended value may not hold. They give none of the numbers. Treating memory,
fans, drives and NICs as untouchable is this model's simplification.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    PowerCapPart,
    PowerCapPoint,
    PowerCapRack,
    PowerCapRequest,
    PowerCapResponse,
    PowerCapServer,
    SourceLink,
)

# --- constants, all estimates -------------------------------------------------

#: (id, name, watts): the part of the server no cap removes.
FIXED_PARTS: tuple[tuple[str, str, int], ...] = (
    ("fans", "Fans", 70),
    ("memory", "Memory", 60),
    ("drives", "Drives", 60),
    ("nics", "Network cards and board", 30),
)
FIXED_W = sum(w for _, _, w in FIXED_PARTS)  # 220 W
CPU_IDLE_W = 60  # processors with nothing to do
CPU_MAX_W = 400  # processors flat out, uncapped
CPU_FLOOR_W = 130  # processors at minimum frequency under heavy load
HARDWARE_FLOOR_W = FIXED_W + CPU_FLOOR_W  # 350 W

STEP_AT_S = 2  # when the load arrives
REACT_S = 2  # how long the controller takes to start acting
SETTLE_S = 2  # how long it takes to bring power down
TIMELINE_S = 10

#: Relative performance = (CPU watts delivered / CPU watts wanted) ** this.
#: A square root: power falls faster than speed, because voltage falls with
#: the clock.
PERF_EXPONENT = 0.5

SOURCES: list[SourceLink] = [
    SourceLink(
        label="Dell iDRAC9 User's Guide: licensed features (power capping: Enterprise and Datacenter)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-t140/idrac9_4.00.00.00_ug_new/licensed-features-in-idrac9?guid=guid-e8a767a7-3648-48d7-945a-a700da1d5c96&lang=en-us",
    ),
    SourceLink(
        label="Dell iDRAC9 User's Guide: viewing and configuring power cap policy",
        url="https://www.dell.com/support/manuals/en-us/oth-r240/idrac9_7.xx_ug/viewing-and-configuring-power-cap-policy?guid=guid-8b420aae-ecdb-4d50-9cc9-13ac6669afd5&lang=en-us",
    ),
    SourceLink(
        label="Dell KB 000202926: PowerEdge power settings",
        url="https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings",
    ),
]

# --- prose ---------------------------------------------------------------------

INTRO = L(
    standard=(
        "A power cap tells iDRAC the most a server should draw, so that more "
        "servers can share a circuit. It works by slowing the processors, and "
        "it can only slow them so far."
    ),
    novice=(
        "A power cap is a ceiling you ask the server to stay under, measured "
        "in watts. People set one so that more servers fit on the same "
        "electrical circuit. iDRAC, the small management computer in the "
        "server, keeps to it by making the processors run slower. It cannot "
        "slow the fans, disks, network cards or memory in this model, and the "
        "processors have a slowest speed. So there is a lowest draw that no "
        "cap goes under."
    ),
    expert=(
        "Cap = request. Actuator: processor frequency, with a floor. Fixed "
        "draw is outside the loop."
    ),
    plain=(
        "A power cap is the most you ask a server to draw, so more servers "
        "fit on one circuit. iDRAC keeps to it by slowing the processors. "
        "There is a limit to how slow they go, so there is a lowest draw no "
        "cap gets under."
    ),
    technical=(
        "A cap is enforced by processor performance adjustment, so it is "
        "bounded below by fixed draw plus processors at minimum frequency."
    ),
)

VERDICT_IDLE_CAP = L(
    standard=(
        "The cap is above what this server wants at this load, so it changes "
        "nothing: same power, same performance."
    ),
    novice=(
        "The ceiling you set is higher than what the server is asking for at "
        "this amount of work. Nothing is slowed down and no power is saved. "
        "The cap would only start to matter if the server got busier."
    ),
    expert="Cap not binding at this load.",
    plain=(
        "The cap is higher than the server needs right now. Nothing slows "
        "down and nothing is saved."
    ),
    technical="Cap exceeds demand at this load; the controller never engages.",
)

VERDICT_MET = L(
    standard=(
        "The cap holds. The processors are slowed until the server draws the "
        "cap, and the performance figure is what that costs."
    ),
    novice=(
        "The server does what you asked. It slows its processors until the "
        "whole machine draws no more than your ceiling. Work still gets "
        "done, only more slowly, and the performance figure shows how much "
        "more slowly."
    ),
    expert="Cap met; processors throttled, performance per the curve.",
    plain=(
        "The cap holds. The processors run slower, so the work takes longer."
    ),
    technical=(
        "Cap met by processor throttling; the performance cost follows the "
        "stated power curve."
    ),
)

VERDICT_NOT_MET = L(
    standard=(
        "The cap is not met. The server is already as low as it can be driven "
        "at this load, and it goes on drawing the floor however far below it "
        "the cap is set."
    ),
    novice=(
        "The server cannot do what you asked. It has slowed its processors as "
        "far as they go, and the fans, disks, network cards and memory still "
        "need their power. It keeps drawing that lowest amount, which is more "
        "than your ceiling. Setting the ceiling lower again saves nothing."
    ),
    expert="Cap below floor: not met. Draw pins at the floor.",
    plain=(
        "The cap is not met. The server cannot draw less than its floor, so "
        "it draws the floor, which is above your cap."
    ),
    technical=(
        "Cap sits under the floor: the actuator saturates and draw holds at "
        "the floor, above the setting."
    ),
)

RACK_BELOW_FLOOR = L(
    standard=(
        "This budget is servers times cap, and it is below servers times "
        "floor. The circuit has been planned on watts the servers cannot get "
        "down to."
    ),
    novice=(
        "The rack budget here is the number of servers multiplied by the cap "
        "on each. That total is less than the number of servers multiplied by "
        "the lowest each one can draw. The plan on paper counts on a saving "
        "that will not happen, so the real draw is higher than the budget."
    ),
    expert="N x cap < N x floor: the budget is fiction.",
    plain=(
        "The budget adds up the caps, but the servers cannot get that low. "
        "They draw more than the plan says."
    ),
    technical=(
        "N x cap is under N x floor, so planned rack draw is unattainable."
    ),
)

RACK_OVER_CIRCUIT = L(
    standard=(
        "The caps can be met, but added together they are more than the "
        "circuit allows. Fit fewer servers or set a lower cap."
    ),
    novice=(
        "Each server can keep to its cap. The trouble is the total: all the "
        "caps added together are more than the circuit is allowed to carry. "
        "Either put fewer servers on it or give each one a lower ceiling."
    ),
    expert="Caps attainable; N x cap exceeds the circuit.",
    plain=(
        "Each cap works, but all of them together are too much for the "
        "circuit."
    ),
    technical=(
        "Per-server caps are attainable but their sum exceeds the circuit."
    ),
)

RACK_FITS = L(
    standard=(
        "The caps can be met and their sum fits the circuit once the servers "
        "have settled. The moment before the cap acts is a separate question."
    ),
    novice=(
        "Each server can keep to its cap, and all of them added together fit "
        "on the circuit after things calm down. For a short moment when work "
        "arrives, the servers can draw more, so check that figure as well."
    ),
    expert="Settled sum fits; check the pre-cap peak separately.",
    plain=(
        "The caps add up to less than the circuit allows. Check the short "
        "peak too."
    ),
    technical=(
        "Settled rack draw fits the circuit; the transient before enforcement "
        "is not covered by the cap."
    ),
)

BREAKER_NOTE = L(
    standard=(
        "A cap is not circuit protection. Size breakers for the nameplate or "
        "the measured peak: a cap can be exceeded while it takes effect, "
        "cannot go under the floor, and can be switched off."
    ),
    novice=(
        "Do not rely on a power cap to keep a circuit safe. A breaker is the "
        "switch that cuts the power when too much flows. Size it for the most "
        "the server is rated to draw, or the most you have measured. A cap "
        "can be exceeded for a moment, cannot push the server under its "
        "floor, and someone can turn it off."
    ),
    expert="Not protection: size on nameplate or measured peak.",
    plain=(
        "A cap does not protect the circuit. Plan breakers for the highest "
        "draw the server can reach."
    ),
    technical=(
        "A software cap is no substitute for branch protection; size on "
        "nameplate or measured peak."
    ),
)

TIMELINE_NOTE = L(
    standard=(
        "Dell says power may exceed the cap until performance adjustments are "
        "complete, and gives no time for it in the pages read here. The "
        "seconds in this chart are an estimate."
    ),
    novice=(
        "When a lot of work arrives at once, the server draws what it wants "
        "for a short while, and then iDRAC pulls it down. Dell says this can "
        "happen. The Dell pages read for this twin do not say how long it "
        "lasts, so the number of seconds drawn here is a guess."
    ),
    expert="Overshoot documented; duration here is an estimate.",
    plain=(
        "Power can go over the cap for a moment before the server slows down. "
        "How long that takes here is a guess."
    ),
    technical=(
        "Transient excursion above the cap is documented; the reaction and "
        "settling times here are estimates."
    ),
)

LICENSE = "iDRAC Enterprise or Datacenter licence (not Basic or Express)"

BASIS = L(
    standard=(
        "Sourced from Dell: the licence tier, enforcement by adjusting "
        "performance, the momentary excess, and that a cap under the minimum "
        "recommended value may not hold. Estimated: every watt, every second "
        "and the performance curve."
    ),
    novice=(
        "Some of this comes from Dell and some is made up to show the idea. "
        "Dell's documents say which licence you need, that the server slows "
        "itself to keep to a cap, that it can go over for a moment, and that "
        "a very low cap may not hold. All the watts, all the seconds and the "
        "link between power and speed are this twin's estimates."
    ),
    expert="Behaviour sourced; all magnitudes estimated.",
    plain=(
        "The rules come from Dell. The numbers are this twin's estimates."
    ),
    technical=(
        "Licence and control behaviour follow Dell's documents; magnitudes, "
        "timing and the performance curve are estimates."
    ),
)


# --- the model -----------------------------------------------------------------


def demand_w(load: int) -> int:
    """What the server draws with no cap at this CPU load."""
    return FIXED_W + CPU_IDLE_W + round((CPU_MAX_W - CPU_IDLE_W) * load / 100)


def floor_w(load: int) -> int:
    """The lowest it can be driven at this load: never more than it wants."""
    return min(demand_w(load), HARDWARE_FLOOR_W)


def delivered_w(cap: int, load: int) -> int:
    return min(demand_w(load), max(cap, floor_w(load)))


def performance_pct(cap: int, load: int) -> float:
    wanted = demand_w(load) - FIXED_W
    got = delivered_w(cap, load) - FIXED_W
    return round(100 * (got / wanted) ** PERF_EXPONENT, 1)


def timeline(cap: int, load: int) -> list[PowerCapPoint]:
    """Idle, a load step, the overshoot while the controller reacts, the cap."""
    idle = delivered_w(cap, 0)
    wanted, settled = demand_w(load), delivered_w(cap, load)
    out = []
    for t in range(TIMELINE_S + 1):
        if t < STEP_AT_S:
            watts, phase = idle, "idle"
        elif settled == wanted:
            watts, phase = wanted, "uncapped"
        elif t < STEP_AT_S + REACT_S:
            watts, phase = wanted, "overshoot"
        elif t < STEP_AT_S + REACT_S + SETTLE_S:
            done = (t - STEP_AT_S - REACT_S + 1) / (SETTLE_S + 1)
            watts, phase = round(wanted - (wanted - settled) * done), "settling"
        else:
            watts, phase = settled, "capped"
        out.append(PowerCapPoint(second=t, watts=watts, phase=phase))
    return out


def server(cap: int, load: int) -> PowerCapServer:
    delivered = delivered_w(cap, load)
    cpu = delivered - FIXED_W
    cpu_floor = floor_w(load) - FIXED_W
    parts = [PowerCapPart(id=i, name=n, watts=w, cappable=False) for i, n, w in FIXED_PARTS]
    parts.append(PowerCapPart(id="cpu-floor", name="Processors at their slowest", watts=cpu_floor, cappable=False))
    parts.append(PowerCapPart(id="cpu-above", name="Processor speed a cap can take", watts=cpu - cpu_floor, cappable=True))
    return PowerCapServer(
        uncapped_w=demand_w(load),
        floor_w=floor_w(load),
        hardware_floor_w=HARDWARE_FLOOR_W,
        delivered_w=delivered,
        cap_met=delivered <= cap,
        performance_pct=performance_pct(cap, load),
        parts=parts,
    )


def rack(one: PowerCapServer, cap: int, servers: int, circuit_w: int) -> PowerCapRack:
    drawn = sum(one.delivered_w for _ in range(servers))
    peak = servers * one.uncapped_w
    return PowerCapRack(
        budget_w=servers * cap,
        delivered_w=drawn,
        floor_sum_w=servers * one.floor_w,
        uncapped_w=peak,
        circuit_w=circuit_w,
        budget_below_floor=servers * cap < servers * one.floor_w,
        budget_fits_circuit=servers * cap <= circuit_w,
        draw_fits_circuit=drawn <= circuit_w,
        peak_fits_circuit=peak <= circuit_w,
        servers_by_cap=circuit_w // cap,
        servers_by_draw=circuit_w // one.delivered_w,
    )


def powercap(request: PowerCapRequest) -> PowerCapResponse:
    one = server(request.cap, request.load)
    whole = rack(one, request.cap, request.servers, request.circuit_w)
    if not one.cap_met:
        verdict = VERDICT_NOT_MET
    elif one.delivered_w < one.uncapped_w:
        verdict = VERDICT_MET
    else:
        verdict = VERDICT_IDLE_CAP
    if whole.budget_below_floor:
        rack_verdict = RACK_BELOW_FLOOR
    elif not whole.budget_fits_circuit:
        rack_verdict = RACK_OVER_CIRCUIT
    else:
        rack_verdict = RACK_FITS
    return PowerCapResponse(
        request=request,
        server=one,
        rack=whole,
        timeline=timeline(request.cap, request.load),
        intro=INTRO,
        verdict=verdict,
        rack_verdict=rack_verdict,
        breaker_note=BREAKER_NOTE,
        timeline_note=TIMELINE_NOTE,
        license=LICENSE,
        basis=BASIS,
        sources=SOURCES,
    )
