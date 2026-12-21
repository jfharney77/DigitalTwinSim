"""The narrated tour of one PowerSwitch Z9432F-ON — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
from a dark 1U switch, through the direction of its air, the chips under the
lid, the check of 32 optics against that direction (the signature beat),
what the optics add up to, a failed fan, a pulled supply, and back to the
whole box. The frontend player owns the clock; nothing here knows about
time, IO or the web (AST-checked in ``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already makes;
the trace index named in each beat is the step whose description says the
same thing. The numbers are read from ``app.budget``.

Layers (region id -> layer):

    0  what you can reach from outside: air, supplies, fans, cages, SFP+
    1  under the lid: the control processor and the switch chip
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .budget import (
    ALL_PORT_WATTS,
    FORWARDING_BPPS,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    MAX_WATTS,
    NORMAL,
    QSFP_DD_PORTS,
    REVERSE,
    DEFAULT_BUILD,
    all_ports_at_15_watts,
    check_ports,
    optics_ceiling_watts,
    optics_share_of_max,
    over_budget,
    port_sum_gbps,
)
from .leveling import L
from .models import SwitchAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "airflow-picks-the-optics"

_OUTSIDE = 0
_INSIDE = 1

_INSIDE_KINDS = {"cpu", "asic"}
_FANS = [f"fan-{i}" for i in range(1, 8)]
_FANS_LEFT = [f for f in _FANS if f != "fan-4"]
_AIR = ["io-side-air", "psu-side-air"]

_HP, _AP, _K = HIGH_POWER_WATTS, ALL_PORT_WATTS, HIGH_POWER_PORTS
_LOW_N = QSFP_DD_PORTS - _K
_C500 = optics_ceiling_watts(NORMAL)
_C480 = all_ports_at_15_watts()
_SHARE = 100 * optics_share_of_max(_C500)
_REV = over_budget(check_ports(DEFAULT_BUILD.port_watts, REVERSE))


def layer_map(anatomy: SwitchAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_INSIDE if r.kind in _INSIDE_KINDS else _OUTSIDE)
        for r in anatomy.regions
    }


def build_tour(anatomy: SwitchAnatomy) -> Tour:
    """The Z9432F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    front_frame = frame("cpu", "asic", "ports", "sfp-ports", "io-side-air")
    rear_frame = frame("psu-side-air", "psu-1", *_FANS, "psu-2", "cpu", "asic")

    steps = [
        TourStep(
            id="one-rack-unit",
            title="One rack unit, 32 ports",
            script=L(
                novice=(
                    "This is one network switch, drawn from above with its "
                    "lid off. It joins other switches together in the "
                    "middle of a data centre. At the bottom of the picture "
                    "is its front, with 32 sockets. At the top is its "
                    "back, with seven fans and two power supplies. The "
                    "whole box is one rack slot tall. Every socket holds a "
                    "plug-in part called an optic, which turns signals "
                    "into light for a fibre cable and gets hot doing it. "
                    "Everything is switched off. The tour is about one "
                    "choice made when the switch was ordered, the "
                    "direction its fans blow, and what that choice "
                    "decides."
                ),
                standard=(
                    "One PowerSwitch Z9432F-ON in plan view, lid off: 32 "
                    "QSFP56-DD cages at 400 GbE and two SFP+ ports at the "
                    "front, the switch chip and control processor in the "
                    "middle, seven fan modules and two supplies at the "
                    "rear. 1RU, dark, every cage holding an optic. The "
                    "tour follows the air, then checks the optics against "
                    "it."
                ),
                expert="Z9432F-ON, plan view: 32 x 400G, 7 fans, 2 PSUs, 1RU. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="which-way-the-air-goes",
            title="Which way the air goes",
            script=L(
                novice=(
                    "Power is on and the seven fans are turning. They all "
                    "push the same way. In this switch the air comes in at "
                    "the bottom of the picture, where the sockets are, and "
                    "leaves at the top, past the power supplies. Dell also "
                    "sells the same switch with fans that blow the "
                    "opposite way, for rows of racks that are laid out "
                    "differently. You pick one when you order, and you "
                    "cannot change it later with a setting. Keep in mind "
                    "where the optics sit in each case: here they get the "
                    "air first, while it is still cool."
                ),
                standard=(
                    "AC is on and seven fan modules run, 6+1 (quoted, not "
                    "re-read). This switch is I/O to PSU: intake at the "
                    "ports, exhaust at the supplies. The other orderable "
                    "direction is PSU to I/O. With the first, the optics "
                    "sit at the intake; with the second, at the exhaust, "
                    "behind the switch chip and the supplies."
                ),
                expert="7 fans, 6+1 (quoted). I/O-to-PSU: optics at the intake.",
            ),
            camera=whole_map(anatomy),
            region_ids=[*_FANS, *_AIR],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="under-the-lid",
            title="Under the lid",
            script=L(
                novice=(
                    "Between the sockets and the fans are two chips. The "
                    "small one is a computer that runs the switch's "
                    "software. The large one moves the data: Dell says it "
                    f"can look at {FORWARDING_BPPS} billion packets every "
                    "second. Both make heat, and both sit in the same "
                    "stream of air as the optics. The switch has started "
                    "its software, but the optics are still off. Each one "
                    "waits to be asked how much power it wants."
                ),
                standard=(
                    "The control processor has loaded the network OS and "
                    "initialised the switch chip, a Broadcom Trident4-X11 "
                    f"({FORWARDING_BPPS} Bpps, Dell). Both sit between the "
                    "cages and the fans, in the same airstream. The optics "
                    "are still in their low-power state: the switch reads "
                    "each module's power class before turning it up."
                ),
                expert="NOS up, Trident4-X11 initialised; modules still in low power.",
            ),
            camera=rear_frame,
            region_ids=["cpu", "asic"],
            layer_reveal=_INSIDE,
            trace_cursor=2,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"All 32 sockets hold an optic. Four want {_HP} "
                        f"watts each and the other {_LOW_N} want {_AP}. "
                        f"Dell allows {_AP} watts in any socket, and "
                        f"{_HP} watts in four sockets when the air comes "
                        "in at the socket end, as it does here. How many "
                        "optics will the switch accept?"
                    ),
                    standard=(
                        f"The faceplate holds {_K} optics at {_HP} W and "
                        f"{_LOW_N} at {_AP} W. Dell (quoted): {_AP} W in "
                        f"all ports, {_K} ports of {_HP} W on I/O-to-PSU "
                        "airflow. This switch is I/O to PSU. How many "
                        "optics does it accept?"
                    ),
                    expert=f"{_K} x {_HP} W + {_LOW_N} x {_AP} W on I/O-to-PSU: accepted?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            f"All 32. Four sockets may hold {_HP} watts "
                            "with the air this way round"
                        ),
                        standard=f"All 32: {_C500} W of optics",
                        expert=f"32, {_C500} W",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"Only the {_LOW_N} small ones. No socket may "
                            f"hold more than {_AP} watts"
                        ),
                        standard=f"{_LOW_N}: nothing over {_AP} W fits",
                        expert=f"{_LOW_N}, {_AP} W cap",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "All 32, and it would be the same with the "
                            "fans the other way round"
                        ),
                        standard="All 32, on either airflow",
                        expert="32, either direction",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"All 32 are accepted, and only because of the "
                        f"direction of the air. With the fans the other "
                        f"way round, the four {_HP}-watt optics would be "
                        f"refused."
                    ),
                    standard=(
                        f"All 32 fit on I/O-to-PSU airflow: {_K} x {_HP} + "
                        f"{_LOW_N} x {_AP} = {_C500} W. On PSU-to-I/O the "
                        f"{_K} at {_HP} W are refused."
                    ),
                    expert=f"32 on I/O-to-PSU ({_C500} W); PSU-to-I/O refuses {_REV}.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The air's direction picks the optics",
            script=L(
                novice=(
                    "Now the switch checks every optic. Look at the "
                    "sockets. Each one is tinted by how much power its "
                    "optic draws, and four are outlined. Those four hold "
                    f"the {_HP}-watt optics, and Dell allows them because "
                    "the air reaches this end of the switch first. The "
                    f"other {_LOW_N} hold {_AP}-watt optics, which any "
                    f"socket may take. Four times {_HP} plus {_LOW_N} "
                    f"times {_AP} is {_C500} watts. Nothing is refused. "
                    "Now picture the same switch with its fans blowing "
                    "the other way. The same four optics would be turned "
                    "down, because they would sit in air the rest of the "
                    "box has already warmed. Same switch, same optics, "
                    "different answer."
                ),
                standard=(
                    f"The port check. Dell (quoted, not re-read): up to "
                    f"{_AP} W in every QSFP56-DD port, and up to {_K} "
                    f"ports of {_HP} W when airflow is I/O to PSU. Here "
                    f"the optics are at the intake, so the {_K} outlined "
                    f"cages take {_HP} W and the other {_LOW_N} take "
                    f"{_AP} W: {_K} x {_HP} + {_LOW_N} x {_AP} = {_C500} W "
                    f"of optics, 0 refused. The same faceplate on reverse "
                    f"airflow would have {_REV} refused. In 1U the "
                    f"direction of the air is what decides which optics "
                    f"fit."
                ),
                expert=(
                    f"I/O-to-PSU: {_K} x {_HP} W + {_LOW_N} x {_AP} W = "
                    f"{_C500} W, 0 refused. PSU-to-I/O: {_REV} refused."
                ),
            ),
            camera=front_frame,
            region_ids=["ports", "io-side-air"],
            layer_reveal=_INSIDE,
            trace_cursor=3,
            duration_ms=36_000,
        ),
        TourStep(
            id="a-third-of-the-watts",
            title="A third of the watts are optics",
            script=L(
                novice=(
                    "All 32 links are working now, each carrying up to 400 "
                    f"gigabits a second: {port_sum_gbps():,} in all. The "
                    f"optics that make those links draw {_C500} watts "
                    "between them, all the time. Dell says the most this "
                    f"switch ever draws is {MAX_WATTS:,} watts. So about "
                    "a third of the power, and of the heat, comes from "
                    "parts you plug in yourself. That is why a box this "
                    "thin has rules about them."
                ),
                standard=(
                    f"32 links up: 32 x 400 = {port_sum_gbps():,} Gb/s, "
                    f"Dell's 12.8 Tbps. The optics hold {_C500} W, which "
                    f"is {_SHARE:.1f}% of the {MAX_WATTS:,} W maximum "
                    f"(quoted); with every port at {_AP} W they would "
                    f"hold {_C480} W. The buyer chooses that third of the "
                    "heat load, cage by cage."
                ),
                expert=(
                    f"{port_sum_gbps():,} Gb/s up; optics {_C500} W = "
                    f"{_SHARE:.1f}% of {MAX_WATTS:,} W."
                ),
            ),
            camera=front_frame,
            region_ids=["ports", "asic"],
            layer_reveal=_INSIDE,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="six-fans-are-enough",
            title="One fan fails, and six are enough",
            script=L(
                novice=(
                    "A day later one fan has stopped. It is the dark one "
                    "in the row. Dell says the switch is built to run on "
                    "six fans, with the seventh as a spare, so nothing "
                    "else changes. The links stay up and the optics keep "
                    "their power. Someone can slide the dead fan out and "
                    "a new one in without turning anything off. A second "
                    "failure would be outside what Dell promises, and one "
                    "of the other builds on the first page shows that."
                ),
                standard=(
                    "One fan module has failed: six of seven, inside "
                    "Dell's 6+1 (quoted). No optic is turned down and no "
                    f"link drops; the optics still hold {_C500} W. The "
                    "module is hot-swapped. A second failure is outside "
                    "the stated redundancy, and the twin has a build for "
                    "it that models no response, because none was read."
                ),
                expert=f"6/7 fans, within 6+1; {_C500} W of optics unchanged.",
            ),
            camera=rear_frame,
            region_ids=_FANS_LEFT,
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="a-spare-supply-on-high-line",
            title="A spare supply, on 200 to 240 volts",
            script=L(
                novice=(
                    "The fan is replaced, and now one of the two power "
                    "supplies has been pulled out. The switch runs on the "
                    "other one. Nothing drops. That is true here because "
                    "the room feeds the switch at 200 to 240 volts. Dell "
                    "says that at 100 to 127 volts, the kind of outlet "
                    "found in many small rooms in North America, the two "
                    "supplies are not a spare for each other. This twin "
                    "has a build for that room too, and in it this same "
                    "step turns the switch off."
                ),
                standard=(
                    "One supply is pulled on a 200 to 240 V feed. Dell "
                    "(quoted) calls the supplies 1+1, so the other "
                    "carries the switch and all 32 links stay up. The "
                    "same sheet says the 100 to 127 V arrangement is "
                    "non-redundant; in the twin's low-line build this "
                    "step is a power-off. Dell does not publish one "
                    "supply's wattage."
                ),
                expert="PSU pulled at high line: 1+1 holds. Low line: non-redundant (quoted).",
            ),
            camera=rear_frame,
            region_ids=["psu-1"],
            layer_reveal=_INSIDE,
            trace_cursor=7,
            duration_ms=26_000,
        ),
        TourStep(
            id="chosen-on-the-order-form",
            title="Chosen once, on the order form",
            script=L(
                novice=(
                    "The switch is whole again: two supplies, seven fans, "
                    f"32 links and {_C500} watts of optics. Nothing was "
                    "refused, at any point. The reason is a line on the "
                    "order form. Had this switch been bought with its "
                    f"fans the other way round, four of these optics "
                    "would never have been allowed to start. So before "
                    "buying optics for a switch like this one, find out "
                    "which way its air goes."
                ),
                standard=(
                    f"Whole again: 32 links, {_C500} W of optics, 0 "
                    "refused on every step. The same faceplate on reverse "
                    f"airflow reads {_REV} refused. The airflow direction "
                    "is fixed by the fan modules and supplies ordered, so "
                    "the optics list has to be checked against it before "
                    "either is bought."
                ),
                expert=f"0 refused throughout on I/O-to-PSU; {_REV} on PSU-to-I/O.",
            ),
            camera=whole_map(anatomy),
            region_ids=["ports", *_FANS, *_AIR],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="z9432f-tour",
        title="In 1U, the air's direction decides which optics fit",
        intro=L(
            novice=(
                "A guided walk through one thin switch: which way its air "
                "goes, how much power its plug-in optics draw, and why the "
                "first decides the second. Watch, or pause and click "
                "anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from a dark Z9432F-ON to a full faceplate "
                "checked against its airflow, then a fan and a supply "
                "fault. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated Z9432F-ON optics-budget walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: SwitchAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
