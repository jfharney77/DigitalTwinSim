"""Pure engine for a wiring closet on one PowerSwitch N2248PX-ON.

``simulate()`` returns the deterministic trace of one 48-port PoE switch in
a school wing's closet: one supply on a 120 V outlet, cameras and access
points plugged in, a second supply added, both cords moved to a 240 V
circuit, every port filled, and then one supply pulled under load. Same
purity rule as every other twin in this repo: no FastAPI, no IO, no timers.

The one idea is that the outlet sets the PoE budget. Dell's table gives the
same switch 624 W for devices on one supply at 100 to 120 V and 2,160 W on
two supplies at 200 to 240 V. Every counter comes from ``app.budget``: the
budget is Dell's printed row for the feed, and what is reserved is that
budget handed to the plugged-in ports in priority order. Nothing is typed in.

The other runs (``simulate(run_id)``) are the same closet with the budget
handed out by what each device asked for, or with the circuit left on
120 V. The default trace does not change when one is asked for.

Sourced, quoted and estimated figures are split in ``app/budget.py`` and the
README. Illustrative here: the school wing, its 18 cameras and 14 access
points, the order of the work, the priorities, and every elapsed time.
"""

from __future__ import annotations

from typing import NamedTuple

from .budget import (
    AP_ASK_W,
    AP_DRAW_W,
    BTU_PER_HOUR_PER_WATT,
    BUDGET_TABLE,
    CAMERA_ASK_W,
    CAMERA_DRAW_W,
    LINE_RANGE,
    LINE_VOLTS,
    MAX_BTU_PER_HOUR,
    MAX_DRAW_W,
    OWN_DRAW_W,
    PORTS,
    PSU_OUTPUT_W,
    QUOTED_PRICE_CAD,
    QUOTED_PRICE_DATE,
    READ,
    REPRODUCING_FACTOR_TWO_INTERNAL,
    STATED_FACTOR_TWO_INTERNAL,
    TOTAL_POE_BUDGET_W,
    TYPE2_CLASS,
    TYPE2_PORTS,
    TYPE2_W,
    TYPE3_CLASS,
    TYPE3_PORTS,
    TYPE3_W,
    Port,
    access_point,
    allocate,
    budget_w,
    buys_rows,
    camera,
    derive_w,
    explain,
    guard_band_range,
    port_sum_w,
    port_type,
    power_order,
    reserve_w,
    supply_output_w,
)
from .leveling import L
from .models import (
    Arithmetic,
    BudgetRow,
    BuysRow,
    DeviceAssumption,
    OutletState,
    PortInfo,
)

OUTLET = "outlet"
SUPPLY_1 = "supply-1"
SUPPLY_2 = "supply-2"
SHELF = "shelf-connector"
FANS = "fans"
POE = "poe-system"
PORTS_T2 = "ports-type2"
PORTS_T3 = "ports-type3"
UPLINKS = "uplinks"
CAMERAS = "cameras"
APS = "access-points"

DEFAULT_PHASES = (
    "off", "boot", "plug", "second-supply", "high-line", "fill", "supply-lost", "restored",
)
LOW_LINE_PHASES = tuple(p for p in DEFAULT_PHASES if p != "high-line")

#: The closet as first cabled: 18 cameras on the 30 W half and 14 access
#: points on the 60 W half. Illustrative.
EARLY_CAMERAS = 18
EARLY_APS = 14


class Run(NamedTuple):
    id: str
    mode: str                 # "class" or "lldp"
    phases: tuple[str, ...]
    final_line: str           # the line the closet ends up on


DEFAULT_RUN = Run("default", "class", DEFAULT_PHASES, "high")
RUNS = (
    DEFAULT_RUN,
    Run("lldp-negotiated", "lldp", DEFAULT_PHASES, "high"),
    Run("stays-on-120v", "class", LOW_LINE_PHASES, "low"),
)
RUN_BY_ID = {r.id: r for r in RUNS}

_ELAPSED = {
    "off": 0,
    "boot": 60,
    "plug": 1_800,
    "second-supply": 86_400,
    "high-line": 14 * 86_400,
    "fill": 60 * 86_400,
    "supply-lost": 90 * 86_400,
    "restored": 91 * 86_400,
}

_ACTIVE = {
    "off": [],
    "boot": [OUTLET, SUPPLY_1, FANS, POE],
    "plug": [POE, PORTS_T2, PORTS_T3, CAMERAS, APS],
    "second-supply": [OUTLET, SUPPLY_1, SUPPLY_2, POE, PORTS_T2, PORTS_T3, CAMERAS, APS],
    "high-line": [OUTLET, SUPPLY_1, SUPPLY_2, POE],
    "fill": [POE, PORTS_T2, PORTS_T3, CAMERAS, APS],
    "supply-lost": [SUPPLY_1, POE, PORTS_T2, PORTS_T3, CAMERAS, APS],
    "restored": [OUTLET, SUPPLY_1, SUPPLY_2, POE, PORTS_T2, PORTS_T3, CAMERAS, APS],
}


def early_devices() -> list[Port]:
    return [camera(n) for n in range(1, EARLY_CAMERAS + 1)] + [
        access_point(TYPE2_PORTS + n) for n in range(1, EARLY_APS + 1)
    ]


def full_devices() -> list[Port]:
    return [camera(n) for n in range(1, TYPE2_PORTS + 1)] + [
        access_point(TYPE2_PORTS + n) for n in range(1, TYPE3_PORTS + 1)
    ]


def feed_of(run: Run, phase: str) -> tuple[int, str, bool]:
    """(supplies live, line, switch on) for a phase of a run."""
    if phase == "off":
        return 1, "low", False
    if phase in ("boot", "plug"):
        return 1, "low", True
    if phase == "second-supply":
        return 2, "low", True
    if phase == "high-line":
        return 2, "high", True
    if phase == "supply-lost":
        return 1, run.final_line, True
    return 2, run.final_line, True  # fill, restored


def devices_of(phase: str) -> list[Port]:
    if phase in ("off", "boot"):
        return []
    if phase in ("plug", "second-supply", "high-line"):
        return early_devices()
    return full_devices()


def w(x: float) -> str:
    """Watts for prose: 1,274 or 2,096.5."""
    return f"{x:,.0f}" if x == int(x) else f"{x:,.1f}"


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


class _Step(NamedTuple):
    phase: str
    supplies: int
    line: str
    on: bool
    budget: int
    devices: list[Port]
    powered: tuple[int, ...]
    denied: tuple[int, ...]
    reserved: float
    demand: float
    drawn: float
    shed_order: tuple[int, ...]
    shed_w: float


def _steps(run: Run) -> list[_Step]:
    out: list[_Step] = []
    before: tuple[int, ...] = ()
    before_devices: list[Port] = []
    for phase in run.phases:
        supplies, line, on = feed_of(run, phase)
        devices = devices_of(phase)
        budget = budget_w(supplies, line) if on else 0
        a = allocate(devices, budget, run.mode)
        now = set(a.powered)
        # Ports that held power on the step before and do not now, in the
        # order they go: lowest priority first, highest port number first.
        lost = [p for p in reversed(power_order(before_devices)) if p.number in before and p.number not in now]
        out.append(_Step(
            phase, supplies, line, on, budget, devices, a.powered, a.denied,
            a.reserved_w, a.demand_w, a.drawn_w,
            tuple(p.number for p in lost), sum(reserve_w(p, run.mode) for p in lost),
        ))
        before, before_devices = a.powered, devices
    return out


def _state(i: int, s: _Step, label: str, description: str) -> OutletState:
    by_number = {p.number: p for p in s.devices}
    powered, shed = set(s.powered), set(s.shed_order)
    states = []
    for n in range(1, PORTS + 1):
        if n not in by_number:
            states.append("empty")
        elif not s.on:
            states.append("off")
        elif n in powered:
            states.append("powered")
        elif n in shed:
            states.append("shed")
        else:
            states.append("denied")
    return OutletState(
        step=i,
        phase=s.phase,
        label=label,
        description=description,
        active_regions=list(_ACTIVE[s.phase]),
        line_voltage=LINE_VOLTS[s.line],
        line=s.line,
        supplies_installed=s.supplies,
        switch_on=s.on,
        supply_output_w=supply_output_w(s.supplies, s.line) if s.on else 0.0,
        switch_draw_w=OWN_DRAW_W if s.on else 0,
        poe_budget_w=s.budget,
        poe_reserved_w=s.reserved,
        poe_demand_w=s.demand,
        poe_drawn_w=s.drawn,
        headroom_w=s.budget - s.reserved,
        shortfall_w=max(0.0, s.demand - s.budget),
        reserved_over_budget_w=max(0.0, s.reserved - s.budget),
        devices_connected=len(s.devices),
        ports_powered=len(s.powered),
        ports_denied=(len(s.denied) - len(s.shed_order)) if s.on else 0,
        ports_shed=len(s.shed_order),
        shed_order=list(s.shed_order),
        shed_w=s.shed_w,
        cameras_powered=sum(1 for n in s.powered if by_number[n].device == "camera"),
        aps_powered=sum(1 for n in s.powered if by_number[n].device == "ap"),
        port_states=states,
        elapsed_seconds=_ELAPSED[s.phase],
        cycle_cost={"off": 1, "boot": 1, "plug": 3, "fill": 3, "supply-lost": 4}.get(s.phase, 2),
    )


# --- the words ----------------------------------------------------------------

_ONE_LOW = budget_w(1, "low")
_TWO_LOW = budget_w(2, "low")
_ONE_HIGH = budget_w(1, "high")
_TWO_HIGH = budget_w(2, "high")
_LOW_PSU = PSU_OUTPUT_W["low"]
_HIGH_PSU = PSU_OUTPUT_W["high"]
_STATED_TWO_LOW = derive_w(2, "low", 0, STATED_FACTOR_TWO_INTERNAL)


def _how(mode: str) -> dict[str, str]:
    """How a port's reservation is set, in each register."""
    if mode == "lldp":
        return {
            "novice": (
                f"In this run the switch sets aside what each device asked "
                f"for when it was plugged in: {w(CAMERA_ASK_W)} watts for a "
                f"camera and {w(AP_ASK_W)} for an access point. Both figures "
                f"are this project's estimates."
            ),
            "plain": (
                f"Each port reserves what its device asked for over LLDP: "
                f"{w(CAMERA_ASK_W)} W for a camera, {w(AP_ASK_W)} W for an "
                f"access point (estimates)."
            ),
            "standard": (
                f"Each port reserves what its device negotiated over LLDP: "
                f"{w(CAMERA_ASK_W)} W for a camera and {w(AP_ASK_W)} W for "
                f"an access point, both estimates of this project."
            ),
            "technical": (
                f"LLDP-negotiated reservation: camera {w(CAMERA_ASK_W)} W, "
                f"AP {w(AP_ASK_W)} W at the PSE (estimates)."
            ),
            "expert": f"LLDP: {w(CAMERA_ASK_W)} W / {w(AP_ASK_W)} W (est.).",
        }
    return {
        "novice": (
            f"The switch sets aside a round figure for each device by its "
            f"type: {TYPE2_W} watts for a camera and {TYPE3_W} for an access "
            f"point, whatever the device really uses."
        ),
        "plain": (
            f"Each port reserves its class figure: {TYPE2_W} W for a camera, "
            f"{TYPE3_W} W for an access point, whatever the device draws."
        ),
        "standard": (
            f"Each port reserves by class: {TYPE2_W} W for a class {TYPE2_CLASS} "
            f"camera and {TYPE3_W} W for a class {TYPE3_CLASS} access point, "
            f"whatever the device draws."
        ),
        "technical": (
            f"Class-based reservation: {TYPE2_W} W per class {TYPE2_CLASS} "
            f"port, {TYPE3_W} W per class {TYPE3_CLASS} port."
        ),
        "expert": f"Class-based: {TYPE2_W} W / {TYPE3_W} W.",
    }


def _off(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    return (
        "A closet with a 120 V outlet, and one supply in the switch",
        L(
            novice=(
                "This is a wiring closet in one wing of a school. In the "
                "rack is a network switch with 48 sockets on its front. It "
                "does two jobs through each socket: it carries data, and it "
                "sends electrical power down the same cable, so a camera or "
                "a Wi-Fi access point needs no power socket of its own. The "
                "switch came with one power supply, and the closet has an "
                "ordinary 120-volt wall outlet. Nothing is switched on yet. "
                "The question for the rest of this page is how much power "
                "the switch will have to give away, and the answer depends "
                "on that outlet."
            ),
            plain=(
                "A school wing's wiring closet with one N2248PX-ON. It has "
                "48 ports that carry data and power on the same cable. One "
                "supply is installed, and the outlet is 120 volts. Nothing "
                "is on yet."
            ),
            standard=(
                f"One PowerSwitch N2248PX-ON in a school wing's closet: 48 "
                f"multigigabit PoE ports, {TYPE2_PORTS} of 802.3at "
                f"({TYPE2_W} W) and {TYPE3_PORTS} of 802.3bt Type 3 "
                f"({TYPE3_W} W). It shipped with one 1,600 W supply and the "
                f"closet circuit is 120 V. Dark: no budget, no port powered."
            ),
            technical=(
                f"N2248PX-ON, {TYPE2_PORTS} x 802.3at + {TYPE3_PORTS} x "
                f"802.3bt Type 3, one DPS-1600 fitted, 120 V branch circuit. "
                f"Cord not live: PoE budget 0."
            ),
            expert="N2248PX-ON, 1 PSU, 120 V. Dark.",
        ),
    )


def _boot(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    return (
        f"One supply on 120 V: {s.budget:,} W for devices",
        L(
            novice=(
                f"The cord is plugged in and the switch starts. Its power "
                f"supply is rated at 1,600 watts, but that rating is for a "
                f"higher-voltage circuit. On a 120-volt outlet the same "
                f"supply gives {_LOW_PSU} watts. The switch needs up to "
                f"{OWN_DRAW_W} of those for itself: its chips and its three "
                f"fans. What is left, {_LOW_PSU} minus {OWN_DRAW_W}, is "
                f"{s.budget} watts. That is all the power this switch can "
                f"hand out to cameras and access points while it is fed "
                f"this way. On a 240-volt circuit the same single supply "
                f"would leave {_ONE_HIGH:,} watts, about twice as much."
            ),
            plain=(
                f"The switch is up on one supply. On 120 volts that supply "
                f"gives {_LOW_PSU} watts, the switch itself can use "
                f"{OWN_DRAW_W}, and {s.budget} watts are left for devices. "
                f"On 240 volts the same supply would leave {_ONE_HIGH:,}."
            ),
            standard=(
                f"The switch boots on one supply at 120 V. Dell's budget "
                f"for this feed is {s.budget} W (Getting Started Guide, "
                f"read today). It is the supply's low-line output less the "
                f"switch's own maximum: {_LOW_PSU} - {OWN_DRAW_W} = "
                f"{s.budget} W. The same supply on 200 to 240 V gives "
                f"{_HIGH_PSU:,} - {OWN_DRAW_W} = {_ONE_HIGH:,} W (Dell's "
                f"Installation Guide as quoted, not re-read). Dell gives the "
                f"boot as about 60 seconds."
            ),
            technical=(
                f"1 x DPS-1600 on low line: {_LOW_PSU} W out, {OWN_DRAW_W} W "
                f"system, PoE budget {s.budget} W (Dell). High line: "
                f"{_HIGH_PSU:,} - {OWN_DRAW_W} = {_ONE_HIGH:,} W (quoted, "
                f"not re-read)."
            ),
            expert=f"1 PSU, low line: {_LOW_PSU} - {OWN_DRAW_W} = {s.budget} W PoE.",
        ),
    )


def _plug(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    n = len(s.devices)
    on, wait = len(s.powered), len(s.denied)
    aps = sum(1 for p in s.devices if p.device == "ap" and p.number in s.powered)
    cams = on - aps
    how = _how(run.mode)
    who = f"{aps} access points" + (f" and {_plural(cams, 'camera')}" if cams else "")
    dell = (
        f" Dell's Getting Started Guide says this budget can power 9 ports "
        f"at 60 W where the round arithmetic gives {aps}; both are shown, "
        f"and the twin does not know the reason for the difference."
        if run.mode == "class" else ""
    )
    return (
        f"{n} devices ask for {w(s.demand)} W: {on} power, {wait} wait",
        L(
            novice=(
                f"The wing's devices are plugged in: {EARLY_CAMERAS} cameras "
                f"and {EARLY_APS} Wi-Fi access points. {how['novice']} "
                f"Added up, the {n} devices ask for {w(s.demand)} watts and "
                f"the switch has {s.budget}. The school set the access "
                f"points to go first, so the switch powers them in order "
                f"until the next one would not fit. {who.capitalize()} come "
                f"on, using {w(s.reserved)} of the {s.budget} watts. The "
                f"other {wait} devices are connected and stay dark. Nothing "
                f"is faulty. The outlet decided this."
                + (
                    " Dell's own guide says 9 access points at this budget, "
                    "one fewer than this sum; the page shows both."
                    if run.mode == "class" else ""
                )
            ),
            plain=(
                f"{EARLY_CAMERAS} cameras and {EARLY_APS} access points are "
                f"plugged in. {how['plain']} They ask for {w(s.demand)} W "
                f"against a budget of {s.budget} W. Access points have "
                f"priority: {who} power ({w(s.reserved)} W) and {wait} "
                f"devices wait."
                + (" Dell's guide prints 9 at 60 W for this budget." if run.mode == "class" else "")
            ),
            standard=(
                f"{EARLY_CAMERAS} cameras go on ports 1 to {EARLY_CAMERAS} "
                f"and {EARLY_APS} access points on ports 25 to "
                f"{TYPE2_PORTS + EARLY_APS}. {how['standard']} Demand is "
                f"{w(s.demand)} W against {s.budget} W. The access points "
                f"are set to high priority and the cameras to low (the "
                f"school's choice; illustrative), so power is offered to "
                f"the access points first, lowest port number first: {who} "
                f"power, {w(s.reserved)} W is reserved, {w(s.budget - s.reserved)} "
                f"W is left, and {wait} ports are denied." + dell
            ),
            technical=(
                f"{EARLY_CAMERAS} class {TYPE2_CLASS} + {EARLY_APS} class "
                f"{TYPE3_CLASS} PDs. {how['technical']} Demand {w(s.demand)} "
                f"W vs {s.budget} W. Static priority, APs high: {aps} APs"
                + (f" + {cams} cameras" if cams else "")
                + f" powered, {w(s.reserved)} W reserved, {wait} denied."
                + (" Dell prints 9 x 60 W for this budget." if run.mode == "class" else "")
            ),
            expert=f"{w(s.demand)} W asked of {s.budget} W: {on} up, {wait} denied.",
        ),
    )


def _second(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    n = len(s.devices)
    return (
        f"A second supply: {s.budget:,} W, and all {n} devices power",
        L(
            novice=(
                f"The school buys a second power supply and slides it into "
                f"the empty bay at the back, on the same 120-volt circuit. "
                f"Two supplies do not give exactly twice the power of one, "
                f"because they share the load unevenly and some margin is "
                f"kept. Dell's figure for two supplies on this voltage is "
                f"{s.budget:,} watts for devices, up from {_ONE_LOW}. The "
                f"{n} devices need {w(s.demand)} watts, so now all of them "
                f"come on, with {w(s.budget - s.reserved)} watts to spare. "
                f"The switch still could not power all 48 of its sockets at "
                f"full strength: that would take {port_sum_w():,} watts."
            ),
            plain=(
                f"A second supply goes in on the same 120-volt circuit. "
                f"Dell's budget for two supplies on this voltage is "
                f"{s.budget:,} watts. All {n} devices power, reserving "
                f"{w(s.reserved)} watts. Every port at full power would "
                f"need {port_sum_w():,}."
            ),
            standard=(
                f"A second 1,600 W supply goes in the empty bay, still on "
                f"120 V. Dell's budget becomes {s.budget:,} W (Getting "
                f"Started Guide, read today). That is 2 x {_LOW_PSU} x "
                f"{REPRODUCING_FACTOR_TWO_INTERNAL:g} - {OWN_DRAW_W}; the "
                f"sharing factor Dell's Installation Guide states is "
                f"{STATED_FACTOR_TWO_INTERNAL:g}, which would give "
                f"{w(_STATED_TWO_LOW)} W, so the twin pins Dell's row and "
                f"marks the factor as its own reading. All {n} devices "
                f"power: {w(s.reserved)} W reserved, {w(s.budget - s.reserved)} "
                f"W of headroom. A full faceplate needs {port_sum_w():,} W, "
                f"{port_sum_w() - s.budget} W more than this feed has."
            ),
            technical=(
                f"2 x DPS-1600, low line: {s.budget:,} W (Dell) = 2 x "
                f"{_LOW_PSU} x {REPRODUCING_FACTOR_TWO_INTERNAL:g} - "
                f"{OWN_DRAW_W}; stated factor {STATED_FACTOR_TWO_INTERNAL:g} "
                f"gives {w(_STATED_TWO_LOW)} W. {n}/{n} PDs up, "
                f"{w(s.reserved)} W reserved. Faceplate sum {port_sum_w():,} "
                f"W is {port_sum_w() - s.budget} W over."
            ),
            expert=f"2 PSU, low line: {s.budget:,} W. {n}/{n} up, {w(s.reserved)} W.",
        ),
    )


def _high(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    before = prev.budget if prev else _TWO_LOW
    return (
        f"Moved to 240 V: the same two supplies give {s.budget:,} W, not {before:,} W",
        L(
            novice=(
                f"An electrician runs a 240-volt circuit to the closet and "
                f"both power cords move to it. Nothing about the switch "
                f"changes: the same box, the same two supplies. But each "
                f"supply can now give its full 1,600 watts where it gave "
                f"{_LOW_PSU} on 120 volts. The power the switch can hand "
                f"out rises from {before:,} watts to {s.budget:,}. That is "
                f"the most it can ever use, because {s.budget:,} watts is "
                f"what all 48 sockets add up to: 24 at {TYPE2_W} watts and "
                f"24 at {TYPE3_W}. This is the one idea of the page. The "
                f"wall outlet set the budget, and changing the outlet "
                f"changed it."
            ),
            plain=(
                f"Both cords move to a 240-volt circuit. Each supply now "
                f"gives 1,600 watts, where it gave {_LOW_PSU}, and the "
                f"budget rises from {before:,} to {s.budget:,} watts. That "
                f"is every port at full power: 24 x {TYPE2_W} + 24 x "
                f"{TYPE3_W}. The switch did not change. The outlet did."
            ),
            standard=(
                f"Both cords move to a 200 to 240 V circuit. Each supply's "
                f"output goes from {_LOW_PSU} W to {_HIGH_PSU:,} W and "
                f"Dell's budget for two supplies on the high line is "
                f"{s.budget:,} W (Installation Guide as quoted, not "
                f"re-read; the same {TOTAL_POE_BUDGET_W:,} W is the total "
                f"PoE budget in Dell's specifications, read today). The "
                f"supplies could give more: 2 x {_HIGH_PSU:,} x "
                f"{STATED_FACTOR_TWO_INTERNAL:g} - {OWN_DRAW_W} = "
                f"{w(derive_w(2, 'high', 0, STATED_FACTOR_TWO_INTERNAL))} W. "
                f"The cap is the ports' own sum, {TYPE2_PORTS} x {TYPE2_W} "
                f"+ {TYPE3_PORTS} x {TYPE3_W} = {port_sum_w():,} W. Same "
                f"switch, same supplies, {s.budget - before} W more budget."
            ),
            technical=(
                f"High line: {_HIGH_PSU:,} W per PSU vs {_LOW_PSU} W. "
                f"Budget {before:,} -> {s.budget:,} W, capped by the port "
                f"sum ({TYPE2_PORTS} x {TYPE2_W} + {TYPE3_PORTS} x "
                f"{TYPE3_W}), not by the supplies. High-line row quoted, "
                f"not re-read."
            ),
            expert=f"Low -> high line: {before:,} -> {s.budget:,} W (port-sum cap).",
        ),
    )


def _fill(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    on = len(s.powered)
    how = _how(run.mode)
    volts = LINE_VOLTS[s.line]
    if s.shed_order:
        # Low line: the new access points outrank cameras already powered.
        lost = len(s.shed_order)
        short = s.demand - s.budget
        aps = sum(1 for p in s.devices if p.device == "ap" and p.number in s.powered)
        cams = on - aps
        return (
            f"Every port in use on {volts} V: {w(short)} W short, {len(s.denied)} ports dark",
            L(
                novice=(
                    f"Two months on, the wing has grown. Every one of the "
                    f"48 sockets now has a device: 24 cameras and 24 access "
                    f"points. Together they ask for {w(s.demand)} watts, "
                    f"and on 120 volts the two supplies give {s.budget:,}. "
                    f"That is {w(short)} watts short. The access points go "
                    f"first, as the school set them, and all 24 take "
                    f"{24 * TYPE3_W:,} watts. That leaves room for "
                    f"{_plural(cams, 'camera')}. So plugging in ten more "
                    f"access points switched off {lost} cameras that had "
                    f"been working, and {len(s.denied)} sockets are now "
                    f"dark. The closet needs a different outlet, not a "
                    f"different switch."
                ),
                plain=(
                    f"All 48 ports are in use and ask for {w(s.demand)} W. "
                    f"On 120 volts the budget is {s.budget:,} W, "
                    f"{w(short)} W short. The 24 access points have "
                    f"priority and take {24 * TYPE3_W:,} W; "
                    f"{_plural(cams, 'camera')} fits after them. {lost} "
                    f"cameras that were powered turn off."
                ),
                standard=(
                    f"The wing fills: 24 cameras and 24 access points, "
                    f"{w(s.demand)} W by class against {s.budget:,} W on "
                    f"the low line. The shortfall is {w(short)} W. The ten "
                    f"new access points are high priority, so they are "
                    f"powered ahead of cameras that already held power: 24 "
                    f"access points reserve {24 * TYPE3_W:,} W, "
                    f"{_plural(cams, 'camera')} fits in the "
                    f"{s.budget - 24 * TYPE3_W} W left, and {lost} cameras "
                    f"turn off, highest port number first. {on} ports "
                    f"powered, {len(s.denied)} denied. On 240 V the same "
                    f"two supplies cover all 48."
                ),
                technical=(
                    f"48 PDs, {w(s.demand)} W by class vs {s.budget:,} W "
                    f"(low line): {w(short)} W short. Priority preemption: "
                    f"24 APs ({24 * TYPE3_W:,} W) + {cams} camera; {lost} "
                    f"cameras shed, {len(s.denied)} ports denied."
                ),
                expert=f"48 PDs on low line: {w(short)} W short, {on} up, {lost} cameras preempted.",
            ),
        )
    spare = s.budget - s.reserved
    tail_n = (
        f"That is exactly the {s.budget:,} watts the switch has, with nothing to spare."
        if spare == 0 else
        f"The switch has {s.budget:,}, so {w(spare)} watts are still free."
    )
    tail_s = (
        f"Reserved equals budget: {w(s.reserved)} of {s.budget:,} W, no headroom."
        if spare == 0 else
        f"{w(s.reserved)} of {s.budget:,} W is reserved and {w(spare)} W is headroom."
    )
    return (
        f"Every port in use: {w(s.reserved)} W reserved of {s.budget:,} W",
        L(
            novice=(
                f"Two months on, the wing has grown. Every one of the 48 "
                f"sockets now has a device: 24 cameras and 24 access "
                f"points. {how['novice']} All 48 are powered, and together "
                f"they hold {w(s.reserved)} watts. {tail_n} The devices "
                f"themselves use less than is set aside for them: about "
                f"{w(s.drawn)} watts by this project's estimate."
            ),
            plain=(
                f"All 48 ports are in use: 24 cameras and 24 access points. "
                f"{how['plain']} {tail_s} The devices draw an estimated "
                f"{w(s.drawn)} W."
            ),
            standard=(
                f"The wing fills: 24 cameras on the 30 W half and 24 access "
                f"points on the 60 W half. {how['standard']} {tail_s} The "
                f"devices draw an estimated {w(s.drawn)} W "
                f"({w(CAMERA_DRAW_W)} W a camera, {w(AP_DRAW_W)} W an access "
                f"point), so with the switch's own {OWN_DRAW_W} W the "
                f"supplies deliver about {w(s.drawn + OWN_DRAW_W)} W. "
                f"Dell's maximum for the switch is {MAX_DRAW_W:,} W, which "
                f"is {TOTAL_POE_BUDGET_W:,} + {OWN_DRAW_W}."
            ),
            technical=(
                f"48/48 PDs up. {how['technical']} Reserved {w(s.reserved)} "
                f"W of {s.budget:,} W; estimated draw {w(s.drawn)} W + "
                f"{OWN_DRAW_W} W system. Dell max {MAX_DRAW_W:,} W = "
                f"{TOTAL_POE_BUDGET_W:,} + {OWN_DRAW_W}."
            ),
            expert=f"48/48 up, {w(s.reserved)}/{s.budget:,} W reserved, ~{w(s.drawn)} W drawn.",
        ),
    )


def _lost(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    assert prev is not None
    by_number = {p.number: p for p in s.devices}
    lost = len(s.shed_order)
    lost_cams = sum(1 for n in s.shed_order if by_number[n].device == "camera")
    lost_aps = lost - lost_cams
    over = prev.reserved - s.budget
    on = len(s.powered)
    volts = LINE_VOLTS[s.line]
    which = _plural(lost_cams, "camera") if lost_cams else ""
    if lost_aps:
        which += (" and " if which else "") + _plural(lost_aps, "access point")
    spare = s.budget - s.reserved
    drawn_note_s = (
        f" The devices were drawing an estimated {w(prev.drawn)} W, under "
        f"the new budget; the switch sheds on what is reserved, not on "
        f"what is drawn."
        if prev.drawn <= s.budget else ""
    )
    return (
        f"One supply pulled: {s.budget:,} W left, {lost} ports turned off",
        L(
            novice=(
                f"A month later one of the two power supplies is pulled "
                f"out while everything is running. The switch stays on, "
                f"because the other supply carries it. But one supply on "
                f"{volts} volts leaves {s.budget:,} watts for devices, and "
                f"{w(prev.reserved)} were set aside. That is {w(over)} "
                f"watts too many, so some devices have to go dark, and the "
                f"switch has a rule for which. It turns off the ones "
                f"marked least important first, and among those the "
                f"highest-numbered socket first, until what is left fits. "
                f"Here that is {which}: {lost} sockets and {w(s.shed_w)} "
                f"watts. {on} devices stay on. A device uses a whole "
                f"socket's share or none, so {w(spare)} watts end up "
                f"unused."
            ),
            plain=(
                f"One supply is pulled under load. One supply on {volts} "
                f"volts gives a budget of {s.budget:,} W and "
                f"{w(prev.reserved)} W was reserved: {w(over)} W over. "
                f"Low-priority ports go first, highest port number first: "
                f"{which} turn off ({w(s.shed_w)} W). {on} ports stay "
                f"powered and {w(spare)} W is unused."
            ),
            standard=(
                f"Supply 2 is pulled with every port loaded. The budget "
                f"falls to Dell's one-supply figure for {volts} V, "
                f"{s.budget:,} W, against {w(prev.reserved)} W reserved: "
                f"{w(over)} W must be shed. Ports go by priority, low "
                f"before high, and by highest port number within a "
                f"priority (the twin's assumption; Dell's OS6 guide was "
                f"not read). {which.capitalize()} turn off, "
                f"{w(s.shed_w)} W, because ports are whole: {on} ports "
                f"stay up on {w(s.reserved)} W and {w(spare)} W is left."
                + drawn_note_s
            ),
            technical=(
                f"PSU 2 removed: budget {prev.budget:,} -> {s.budget:,} W, "
                f"{w(over)} W over. Shed order low then high priority, "
                f"descending port (assumed): {lost_cams} cameras"
                + (f" + {lost_aps} APs" if lost_aps else "")
                + f", {w(s.shed_w)} W. {on} up, {w(s.reserved)} W reserved."
                + (f" Prior draw ~{w(prev.drawn)} W." if prev.drawn <= s.budget else "")
            ),
            expert=f"PSU lost: {s.budget:,} W, shed {lost} ports ({w(s.shed_w)} W), {on} up.",
        ),
    )


def _restored(run: Run, s: _Step, prev: _Step | None) -> tuple[str, str]:
    on, dark = len(s.powered), len(s.denied)
    volts = LINE_VOLTS[s.line]
    if dark:
        end_n = (
            f"That brings back the {on} devices it could power before the "
            f"fault. The other {dark} stay dark, as they were, and they "
            f"will until the closet has a 240-volt circuit: the same two "
            f"supplies would then give {_TWO_HIGH:,} watts, enough for "
            f"every socket."
        )
        end_s = (
            f"{on} ports power and {dark} stay denied, as before the "
            f"fault. On 200 to 240 V the same two supplies have "
            f"{_TWO_HIGH:,} W (quoted, not re-read), which covers all 48."
        )
    else:
        end_n = (
            f"All {on} devices come back. For full power with a supply "
            f"missing, Dell's notes point to an external power shelf that "
            f"plugs into the back of the switch; this page does not model "
            f"one."
        )
        end_s = (
            f"All {on} ports power again. Dell's specifications say to use "
            f"the external power shelf for full-load PoE redundancy; the "
            f"shelf rows are in the budget table as quoted and are not "
            f"traced here."
        )
    return (
        f"The supply is back: {s.budget:,} W, {on} ports powered",
        L(
            novice=(
                f"A replacement supply goes into the empty bay the next "
                f"day. The switch never stopped; it only had less to give. "
                f"With two supplies on {volts} volts the budget is "
                f"{s.budget:,} watts again. {end_n} The switch was the "
                f"same box on every step of this page. What changed its "
                f"budget was the voltage of the outlet and the number of "
                f"supplies behind it."
            ),
            plain=(
                f"The supply is replaced and the budget returns to "
                f"{s.budget:,} W on {volts} volts. {end_s} The budget "
                f"followed the outlet's voltage and the supply count on "
                f"every step."
            ),
            standard=(
                f"A replacement supply restores the two-supply budget for "
                f"{volts} V: {s.budget:,} W. {end_s} The ledger for this "
                f"switch: {_ONE_LOW} W and {_TWO_LOW:,} W on the low line, "
                f"{_ONE_HIGH:,} W and {_TWO_HIGH:,} W on the high line."
            ),
            technical=(
                f"PSU replaced: {s.budget:,} W, {on} up"
                + (f", {dark} denied" if dark else "")
                + f". Table: {_ONE_LOW}/{_TWO_LOW:,} W low line, "
                f"{_ONE_HIGH:,}/{_TWO_HIGH:,} W high line."
            ),
            expert=f"Restored: {s.budget:,} W, {on} up.",
        ),
    )


_WORDS = {
    "off": _off,
    "boot": _boot,
    "plug": _plug,
    "second-supply": _second,
    "high-line": _high,
    "fill": _fill,
    "supply-lost": _lost,
    "restored": _restored,
}


def simulate(run_id: str = DEFAULT_RUN.id) -> list[OutletState]:
    """The trace of one run. Deterministic; the default is the school wing
    with class-based reservation, moved to 240 V."""
    run = RUN_BY_ID[run_id]
    steps = _steps(run)
    out = []
    for i, s in enumerate(steps):
        label, description = _WORDS[s.phase](run, s, steps[i - 1] if i else None)
        out.append(_state(i, s, label, description))
    return out


# --- the arithmetic block -----------------------------------------------------


def budget_rows() -> list[BudgetRow]:
    rows = []
    for r in BUDGET_TABLE:
        e = explain(r.internal, r.line, r.shelf_psus)
        rows.append(BudgetRow(
            internal_supplies=r.internal,
            line=r.line,
            line_range=LINE_RANGE[r.line],
            shelf=r.shelf,
            shelf_supplies=r.shelf_psus,
            dell_w=r.dell_w,
            provenance=r.provenance,
            read_today=r.provenance == READ,
            arithmetic=e.text,
            computed_w=e.capped_w,
            turn_on=r.turn_on,
        ))
    return rows


def buys_table() -> list[BuysRow]:
    return [
        BuysRow(
            internal_supplies=b.internal,
            line=b.line,
            line_range=LINE_RANGE[b.line],
            budget_w=b.budget,
            type3_alone=b.type3_alone,
            type2_alone=b.type2_alone,
            both_halves_fit=b.both_short_w == 0,
            both_short_w=b.both_short_w,
            dell_turn_on=b.dell_turn_on,
        )
        for b in buys_rows()
    ]


PRICE_NOTE = (
    "CAD $7,959.00 on dell.com (Canada) as the catalog spec read it on "
    "2026-12-17. Not re-read: on 2026-12-18 the product addresses this "
    "project tried redirected to the store's home page."
)


def arithmetic(run_id: str = DEFAULT_RUN.id) -> Arithmetic:
    run = RUN_BY_ID[run_id]
    above, at_most = guard_band_range()
    return Arithmetic(
        scenario_id=run.id,
        mode=run.mode,
        type2_ports=TYPE2_PORTS,
        type3_ports=TYPE3_PORTS,
        type2_w=TYPE2_W,
        type3_w=TYPE3_W,
        port_sum_w=port_sum_w(),
        own_draw_w=OWN_DRAW_W,
        total_poe_budget_w=TOTAL_POE_BUDGET_W,
        max_draw_w=MAX_DRAW_W,
        max_draw_computed_w=TOTAL_POE_BUDGET_W + OWN_DRAW_W,
        max_btu_per_hour=MAX_BTU_PER_HOUR,
        max_btu_computed=MAX_DRAW_W * BTU_PER_HOUR_PER_WATT,
        psu_low_w=_LOW_PSU,
        psu_high_w=_HIGH_PSU,
        stated_factor=STATED_FACTOR_TWO_INTERNAL,
        reproducing_factor=REPRODUCING_FACTOR_TWO_INTERNAL,
        stated_low_two_w=_STATED_TWO_LOW,
        guard_above_w=above,
        guard_at_most_w=at_most,
        budget_table=budget_rows(),
        buys=buys_table(),
        devices=[
            DeviceAssumption(
                id="camera", name="Camera", port_type=2, poe_class=TYPE2_CLASS,
                priority="low", class_reserve_w=TYPE2_W, ask_w=CAMERA_ASK_W, draw_w=CAMERA_DRAW_W,
            ),
            DeviceAssumption(
                id="ap", name="Access point", port_type=3, poe_class=TYPE3_CLASS,
                priority="high", class_reserve_w=TYPE3_W, ask_w=AP_ASK_W, draw_w=AP_DRAW_W,
            ),
        ],
        ports=[
            PortInfo(number=n, port_type=port_type(n), max_w=TYPE2_W if port_type(n) == 2 else TYPE3_W)
            for n in range(1, PORTS + 1)
        ],
        price_cad=QUOTED_PRICE_CAD,
        price_date=QUOTED_PRICE_DATE,
        price_note=PRICE_NOTE,
    )


ARITHMETIC = arithmetic()
