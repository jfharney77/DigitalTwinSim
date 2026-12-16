"""Pure order engine for the Dell PowerEdge XR5610.

``simulate(chassis, build_id, altitude_m, psu_state)`` returns the deterministic trace
of one XR5610 order: the build picked, the chassis picked (once: Dell says
the front- and rear-accessed chassis cannot be converted), racked, powered
from a -48 V DC plant, and the cabinet warmed to the build's line, then the
bezel filter. Every ceiling is a lookup in ``rules.py`` (Dell's matrix on the
shared ``twinkit.restrictions`` type); nothing here is physics.

The one idea: **which way it faces is a thermal choice made on the order
form.** The default build carries two NVIDIA L4s, which Dell supports to
50 °C in the front-accessed chassis and 40 °C in the rear-accessed one.

``psu_state="fail"`` plays a second story instead (TI-035): the cabinet
warms, one supply fails, and the line drops to Dell's single-supply figure
while the server stays up.

Illustrative: the 25 °C cabinet at rack time, the 5 °C warming steps and the
52 °C the failure story warms to.
Pure: no I/O, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

from .leveling import L
from .models import OrderState
from .rules import (
    BUILDS,
    CHASSIS,
    DEFAULT_BUILD,
    DEFAULT_CHASSIS,
    PARTS,
    SCENARIO_BUILDS,
    ceiling,
    orientation_cost,
    part_ceiling,
    with_one_supply,
)

__all__ = [
    "HOT_CABINET_C", "PART_REGIONS", "RACK_AMBIENT_C", "WARM_STEPS_C", "parts_above", "parts_at", "simulate",
    "other", "chassis_name",
]

#: Illustrative: the cabinet when the server is racked, and the warming steps.
RACK_AMBIENT_C = 25.0
WARM_STEPS_C = (35.0, 40.0, 45.0, 50.0, 55.0)
#: Illustrative: how hot the cabinet is when the supply fails (scenario).
HOT_CABINET_C = 52.0

#: The map regions each kind of part lives in.
PART_REGIONS = {
    "cpu": ["cpu"],
    "memory": ["dimms-1", "dimms-2"],
    "gpu": ["gpu-1", "gpu-2"],
    "drive": ["drive-bays"],
    "boot": ["boss"],
    "optics": ["ocp"],
    "ocp": ["ocp"],
    "psu": ["psu-1", "psu-2"],
}


def other(chassis: str) -> str:
    return "rear" if chassis == "front" else "front"


def chassis_name(chassis: str) -> str:
    return "front-accessed" if chassis == "front" else "rear-accessed"


def _name(part: str) -> str:
    return PARTS[part].name


def parts_above(build: tuple[str, ...], chassis: str, ambient_c: float, altitude_m: float = 0) -> list[str]:
    """Parts in the build whose own ceiling in ``chassis`` is below the
    ambient. A part with no supported class at all counts as above."""
    out = []
    for p in dict.fromkeys(build):
        c = part_ceiling(p, chassis, altitude_m)
        if c is None or ambient_c > c + 1e-9:
            out.append(p)
    return out


def parts_at(build: tuple[str, ...], chassis: str, ambient_c: float, altitude_m: float = 0) -> list[str]:
    return [p for p in dict.fromkeys(build)
            if (c := part_ceiling(p, chassis, altitude_m)) is not None and abs(c - ambient_c) < 1e-9]


def _regions(parts: list[str] | tuple[str, ...]) -> list[str]:
    out: list[str] = []
    for p in parts:
        for r in PART_REGIONS[PARTS[p].kind]:
            if r not in out:
                out.append(r)
    return out


def simulate(chassis: str = DEFAULT_CHASSIS, build_id: str = DEFAULT_BUILD,
             altitude_m: int = 0, psu_state: str | None = None) -> list[OrderState]:
    """The trace of one order. ``psu_state="fail"`` plays the supply failure.
    Raises ``KeyError`` for an unknown build and ``ValueError`` for an unknown
    chassis or supply state, or a build the chassis refuses."""
    if chassis not in CHASSIS:
        raise ValueError(f"unknown chassis {chassis!r}")
    if psu_state not in (None, "fail"):
        raise ValueError(f"unknown supply state {psu_state!r}")
    build = {**BUILDS, **SCENARIO_BUILDS}[build_id]
    if psu_state == "fail":
        return _supply_failure(chassis, build, altitude_m)
    parts = build.parts
    mine = ceiling(parts, chassis, altitude_m)
    theirs = ceiling(parts, other(chassis), altitude_m)
    if mine.limit_c is None:
        raise ValueError(f"{build_id} cannot be ordered in the {chassis} chassis")
    cost = orientation_cost(parts, altitude_m) or 0.0
    lim = mine.limit_c
    other_lim = theirs.limit_c if theirs.limit_c is not None else 0.0
    binding = list(mine.binding_parts)
    bind_names = " and ".join(_name(p) for p in binding)
    other_bind = " and ".join(_name(p) for p in theirs.binding_parts)
    here, there = chassis_name(chassis), chassis_name(other(chassis))
    out: list[OrderState] = []

    def add(phase: str, label: str, description: str, *, ambient: float, chosen: bool,
            lit: list[str], feed: str = "", psus: int = 0, filter_due: bool = False,
            cost_ticks: int = 1) -> None:
        out.append(OrderState(
            step=len(out), phase=phase, label=label, description=description,
            active_regions=lit, chassis=chassis if chosen else "", chassis_chosen=chosen,
            altitude_m=altitude_m, ambient_c=ambient,
            ceiling_c=lim if chosen else 0.0,
            other_ceiling_c=other_lim if chosen else 0.0,
            orientation_cost_c=cost,
            binding_parts=binding if chosen else [],
            headroom_c=round(lim - ambient, 2) if chosen and ambient else 0.0,
            parts_at_their_line=parts_at(parts, chassis, ambient, altitude_m) if ambient else [],
            parts_running_above_their_line=len(parts_above(parts, chassis, ambient, altitude_m)) if ambient else 0,
            other_chassis_parts_above_their_line=(
                len(parts_above(parts, other(chassis), ambient, altitude_m)) if ambient else 0),
            feed=feed, psus_online=psus, filter_change_due=filter_due, cycle_cost=cost_ticks,
        ))

    add("order", "The build is picked",
        L(
            novice=(
                f"An order is being filled in: {build.name}. Dell sells this "
                f"server in two boxes that look almost the same. In one, the "
                f"cables, power supplies and service access are at the front; "
                f"in the other, at the back. The same parts are allowed to run "
                f"in hotter rooms in one box than in the other. For this build "
                f"the difference is {cost:g} degrees."
            ),
            standard=(
                f"{build.name}. Dell's thermal restriction matrix gives this "
                f"build {ceiling(parts, 'front', altitude_m).limit_c:g} °C in the "
                f"front-accessed chassis and {ceiling(parts, 'rear', altitude_m).limit_c:g} °C "
                f"in the rear-accessed one: an orientation cost of {cost:g} °C. "
                f"No chassis is chosen yet."
            ),
            expert=f"Build {build_id}: front {ceiling(parts, 'front', altitude_m).limit_c:g} °C, rear {ceiling(parts, 'rear', altitude_m).limit_c:g} °C, cost {cost:g} °C.",
        ),
        ambient=0.0, chosen=False, lit=_regions(parts))

    add("order", f"Ordered {here}: {lim:g} °C here, {other_lim:g} °C the other way, for good",
        L(
            novice=(
                f"The {here} box is chosen. That choice is permanent: Dell says "
                f"the two boxes cannot be converted into each other, and even "
                f"their power supplies are keyed so they will not swap. In this "
                f"box the build may run in a room up to {lim:g} °C, held there "
                f"by the {bind_names}. Had the order said {there}, the limit "
                f"would be {other_lim:g} °C, held by the {other_bind}. Which way "
                f"the server faces was a decision about heat, made on the form."
            ),
            standard=(
                f"Chassis: {here}. Dell's matrix puts this build's ceiling at "
                f"{lim:g} °C, set by the {bind_names}; the {there} chassis would "
                f"give {other_lim:g} °C, set by the {other_bind}. Dell says the "
                f"two chassis cannot be converted and their supplies are keyed, "
                f"so the {cost:g} °C is fixed at order time."
            ),
            expert=f"{here}: {lim:g} °C ({bind_names}); {there} {other_lim:g} °C ({other_bind}). Not convertible.",
        ),
        ambient=0.0, chosen=True, lit=_regions(binding), cost_ticks=6)

    cable_side = "front" if chassis == "front" else "back"
    add("rack", f"Racked, cabled from the {cable_side}",
        L(
            novice=(
                f"The server goes into its cabinet with every cable on the "
                f"{cable_side}, the side a technician will open. The cabinet is "
                f"at {RACK_AMBIENT_C:g} °C, well inside every part's limit."
            ),
            standard=(
                f"Racked with power, network and service on the {cable_side} "
                f"side. Cabinet inlet {RACK_AMBIENT_C:g} °C (illustrative): "
                f"{lim - RACK_AMBIENT_C:g} °C of headroom to the build's line."
            ),
            expert=f"Racked, {cable_side} cabling. Inlet {RACK_AMBIENT_C:g} °C (illus.).",
        ),
        ambient=RACK_AMBIENT_C, chosen=True, lit=["psu-1", "psu-2", "ocp"])

    add("power-on", "Fed from the -48 V DC plant",
        L(
            novice=(
                "Power comes from a telephone-exchange style supply at -48 "
                "volts DC, the kind telecom sites run on. Both power supplies "
                "come on. Above 50 °C Dell requires both, sharing the load, "
                "so either can fail without the server stopping."
            ),
            standard=(
                "Both 1,100 W -48 V DC supplies online, redundant. Dell lists "
                "800 W and 1,100 W -48 V DC units; its matrix requires a "
                "redundant pair above 50 °C and does not support a single "
                "supply there."
            ),
            expert="2 x 1,100 W -48 VDC, redundant (required above 50 °C).",
        ),
        ambient=RACK_AMBIENT_C, chosen=True, lit=["psu-1", "psu-2"], feed="-48 V DC", psus=2)

    for amb in [a for a in WARM_STEPS_C if a <= lim + 1e-9]:
        at = parts_at(parts, chassis, amb, altitude_m)
        over_there = parts_above(parts, other(chassis), amb, altitude_m)
        at_names = " and ".join(_name(p) for p in at)
        there_names = " and ".join(_name(p) for p in over_there)
        if abs(amb - lim) < 1e-9:
            label = f"{amb:g} °C: the {at_names} at its line, nothing over"
            ticks = 4
        else:
            label = f"The cabinet at {amb:g} °C"
            ticks = 1
        desc = L(
            novice=(
                f"The cabinet warms to {amb:g} °C. "
                + (f"The {at_names} has reached the limit Dell sets "
                   f"for it in this box. " if at else "Every part is still inside its limit. ")
                + "No part is running above its limit here. "
                + (f"In the {there} box, the {there_names} would already be "
                   f"over its limit." if over_there else
                   f"The {there} box would still be fine too.")
            ),
            standard=(
                f"Inlet {amb:g} °C. "
                + (f"At its line: {at_names}. " if at else "")
                + f"Parts above their line in this chassis: 0. In the {there} "
                f"chassis: {len(over_there)}"
                + (f" ({there_names})." if over_there else ".")
            ),
            expert=f"{amb:g} °C: 0 over here; {len(over_there)} over {there}.",
        )
        add("warm", label, desc, ambient=amb, chosen=True,
            lit=_regions(at) if at else _regions(parts), feed="-48 V DC", psus=2,
            cost_ticks=ticks)

    sensor = chassis == "front"
    add("filter", "The bezel filter" + (" asks to be changed" if sensor else " is due by the calendar"),
        L(
            novice=(
                "Dust is the other enemy at the edge. The bezel over the front "
                "has a dust filter. "
                + ("On this box a pressure sensor in the bezel notices when the "
                   "filter clogs and says it is time to change it."
                   if sensor else
                   "On this box nothing measures it, so the filter is checked and "
                   "changed every three months by the calendar.")
            ),
            standard=(
                "Bezel dust filter: Dell says to check and change it every three "
                "months. "
                + ("The front-accessed bezel's pressure sensor reports when it "
                   "needs replacing." if sensor else
                   "The pressure sensor belongs to the front-accessed bezel; here "
                   "the interval is the calendar's.")
            ),
            expert="Filter: 3-month check" + ("; pressure sensor flags it." if sensor else "; no sensor."),
        ),
        ambient=out[-1].ambient_c, chosen=True, lit=["bezel-filter"], feed="-48 V DC", psus=2,
        filter_due=sensor, cost_ticks=2)
    return out


def _supply_failure(chassis: str, build, altitude_m: int) -> list[OrderState]:
    """One supply of the pair fails in a warm cabinet (TI-035).

    The server stays up on every step: the other supply carries it. What
    changes is Dell's table, which supports a single supply only to Edge1.
    What iDRAC or firmware does above that line is not published, so the trace
    shows no warning and no throttling.
    """
    pair, single = build.parts, with_one_supply(build.parts)
    two = ceiling(pair, chassis, altitude_m).limit_c
    one = ceiling(single, chassis, altitude_m).limit_c
    if two is None or one is None:
        raise ValueError(f"{build.id} cannot be ordered in the {chassis} chassis")
    theirs = ceiling(pair, other(chassis), altitude_m).limit_c or 0.0
    cost = orientation_cost(pair, altitude_m) or 0.0
    hot = min(HOT_CABINET_C, two)
    here = chassis_name(chassis)
    cable_side = "front" if chassis == "front" else "back"
    out: list[OrderState] = []

    def add(phase: str, label: str, description: str, *, ambient: float, lit: list[str],
            psus: int = 2, failed: bool = False, chosen: bool = True, feed: str = "-48 V DC",
            cost_ticks: int = 1) -> None:
        live = single if failed else pair
        now = one if failed else two
        above = parts_above(live, chassis, ambient, altitude_m) if ambient else []
        out.append(OrderState(
            step=len(out), phase=phase, label=label, description=description,
            active_regions=lit, chassis=chassis if chosen else "", chassis_chosen=chosen,
            altitude_m=altitude_m, ambient_c=ambient,
            ceiling_c=two if chosen else 0.0,
            other_ceiling_c=theirs if chosen else 0.0,
            orientation_cost_c=cost,
            binding_parts=list(ceiling(live, chassis, altitude_m).binding_parts) if chosen else [],
            headroom_c=round(now - ambient, 2) if chosen and ambient else 0.0,
            parts_at_their_line=parts_at(live, chassis, ambient, altitude_m) if ambient else [],
            parts_running_above_their_line=len(above),
            other_chassis_parts_above_their_line=(
                len(parts_above(live, other(chassis), ambient, altitude_m)) if ambient else 0),
            feed=feed, psus_online=psus, filter_change_due=False, cycle_cost=cost_ticks,
            server_up=True if psus else False,
            ceiling_now_c=now if chosen else None,
            failed_supply="psu-2" if failed else None,
            parts_above_their_line=above,
        ))

    add("order", f"The build is picked: {two:g} °C with two supplies",
        L(
            novice=(
                f"An order is being filled in: {build.name}. A second power "
                f"supply is bought so that one can stop and the server carries "
                f"on. Here the second supply also has a say in how hot the room "
                f"may be: Dell allows these parts up to {two:g} degrees with "
                f"both supplies and {one:g} degrees with one."
            ),
            standard=(
                f"{build.name}. Dell's matrix gives these parts {two:g} °C with "
                f"a redundant supply pair and {one:g} °C with a single supply. "
                f"No chassis is chosen yet."
            ),
            expert=f"Build {build.id}: pair {two:g} °C, single {one:g} °C.",
        ),
        ambient=0.0, chosen=False, psus=0, feed="", lit=_regions(pair))

    add("order", f"Ordered {here}: {two:g} °C on two supplies",
        L(
            novice=(
                f"The {here} box is chosen. With both power supplies working "
                f"this build may run in a room up to {two:g} degrees; the other "
                f"box would allow {theirs:g}."
            ),
            standard=(
                f"Chassis: {here}. Ceiling {two:g} °C with the pair; the "
                f"{chassis_name(other(chassis))} chassis gives {theirs:g} °C."
            ),
            expert=f"{here}: {two:g} °C; {chassis_name(other(chassis))} {theirs:g} °C.",
        ),
        ambient=0.0, chosen=True, psus=0, feed="", lit=_regions(pair), cost_ticks=2)

    add("rack", f"Racked, cabled from the {cable_side}",
        L(
            novice=(
                f"The server goes into its cabinet, cabled from the {cable_side}. "
                f"The cabinet is at {RACK_AMBIENT_C:g} °C."
            ),
            standard=f"Racked, cabled from the {cable_side}. Cabinet inlet {RACK_AMBIENT_C:g} °C (illustrative).",
            expert=f"Racked. Inlet {RACK_AMBIENT_C:g} °C (illus.).",
        ),
        ambient=RACK_AMBIENT_C, psus=0, feed="", lit=["psu-1", "psu-2", "ocp"])

    add("power-on", "Fed from the -48 V DC plant, two supplies",
        L(
            novice=(
                "Both power supplies come on. They are a redundant pair: either "
                "one can carry the server if the other stops."
            ),
            standard="Both -48 V DC supplies online, redundant.",
            expert="2 x -48 VDC, redundant.",
        ),
        ambient=RACK_AMBIENT_C, lit=["psu-1", "psu-2"])

    for amb in [a for a in (40.0, 50.0) if a < hot] + [hot]:
        add("warm",
            f"{amb:g} °C: inside the table on two supplies" if amb == hot else f"The cabinet at {amb:g} °C",
            L(
                novice=f"The cabinet warms to {amb:g} °C. No part is above its limit.",
                standard=f"Inlet {amb:g} °C on two supplies. Line {two:g} °C; parts above their line: 0.",
                expert=f"{amb:g} °C, pair: 0 over.",
            ),
            ambient=amb, lit=["psu-1", "psu-2"], cost_ticks=4 if amb == hot else 1)

    over = hot > one + 1e-9
    add("psu-failed",
        f"PSU 2 fails: the server stays up, the line {'falls to' if one < two else 'stays at'} {one:g} °C",
        L(
            novice=(
                f"One power supply stops. The server keeps running on the other, "
                f"which is what the pair was bought for. The permitted room "
                f"temperature is another matter. With one supply Dell allows "
                f"{one:g} degrees, and the cabinet is at {hot:g}. "
                + ("The server is now outside what Dell's table supports. That "
                   "does not mean it will fail: it means Dell does not stand "
                   "behind it there. Dell does not say what the server itself "
                   "does about it, so nothing is shown." if over else
                   "The cabinet is still inside that, so no part is over its limit.")
            ),
            standard=(
                f"PSU 2 fails; PSU 1 carries the load and the server stays up. "
                f"Dell's matrix requires a redundant pair above 50 °C, so the "
                f"build's line is now {one:g} °C against a {hot:g} °C inlet. "
                + ("The supply configuration is above its line: outside Dell's "
                   "table, not a predicted failure. No iDRAC or firmware "
                   "response is claimed; none was read." if over else
                   "Parts above their line: 0.")
            ),
            expert=f"PSU 2 out. Line {two:g} to {one:g} °C at {hot:g} °C inlet: {1 if over else 0} over; service up.",
        ),
        ambient=hot, lit=["psu-1", "psu-2"], psus=1, failed=True, cost_ticks=6)

    if over:
        add("cooled", f"Cabinet cooled to {one:g} °C: inside the table on one supply",
            L(
                novice=(
                    f"One remedy is to cool the cabinet to {one:g} degrees. The "
                    f"dead supply is still dead, but the server is back inside "
                    f"Dell's table."
                ),
                standard=(
                    f"Remedy one: cool the cabinet to {one:g} °C (how is not "
                    f"modelled). Still one supply; parts above their line: 0."
                ),
                expert=f"Cooled to {one:g} °C on one PSU: 0 over.",
            ),
            ambient=one, lit=["psu-1", "fans"], psus=1, failed=True, cost_ticks=3)

    add("replaced", f"PSU 2 replaced: the line is {two:g} °C again",
        L(
            novice=(
                f"The dead supply is swapped for a new one while the server "
                f"keeps running (assumed here; Dell's removal steps for this "
                f"model were not read). With two supplies the limit is "
                f"{two:g} degrees again."
            ),
            standard=(
                f"Remedy two: replace the failed supply, with the server running "
                f"(an assumption; the XR5610 removal procedure was not read). "
                f"Pair restored: line {two:g} °C."
            ),
            expert=f"PSU 2 replaced (live swap assumed). Line {two:g} °C.",
        ),
        ambient=one if over else hot, lit=["psu-1", "psu-2"], cost_ticks=3)

    if over:
        add("replaced", f"Back to {hot:g} °C on two supplies: inside the table",
            L(
                novice=(
                    f"The cabinet may warm to {hot:g} degrees again. Nothing "
                    f"is over its limit."
                ),
                standard=f"Inlet {hot:g} °C on two supplies; parts above their line: 0.",
                expert=f"{hot:g} °C, pair: 0 over.",
            ),
            ambient=hot, lit=["psu-1", "psu-2"], cost_ticks=2)
    return out
