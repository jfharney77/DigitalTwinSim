"""The narrated tour of the N2248PX-ON closet — pure data, built at import.

Eight beats over the closet map and the default trace: a dark closet, one
supply on a 120 V outlet and the 624 W it leaves, ten of 32 devices
powering, a second supply, the move to 240 V that is the product's one idea,
a full faceplate, a supply pulled under load, and the four budgets side by
side. Each beat pins a trace step and lights only regions that step lights.

Layer 0 is what stands outside the switch (the circuit and the powered
devices); layer 1 is the switch's own parts. Numbers in the scripts are read
from ``app.budget`` and the trace. Narration is authored at levels 1, 3
and 5.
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
    OWN_DRAW_W,
    PSU_OUTPUT_W,
    TYPE2_W,
    TYPE3_W,
    budget_w,
    port_sum_w,
)
from .engine import simulate
from .leveling import L
from .models import SwitchAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "outlet-sets-the-budget"

_OUTSIDE = 0
_SWITCH = 1
_OUTSIDE_KINDS = {"outlet", "pd"}

_ONE_LOW, _TWO_LOW = budget_w(1, "low"), budget_w(2, "low")
_ONE_HIGH, _TWO_HIGH = budget_w(1, "high"), budget_w(2, "high")
_LOW, _HIGH = PSU_OUTPUT_W["low"], PSU_OUTPUT_W["high"]
_T = {s.phase: s for s in simulate()}
_CURSOR = {s.phase: s.step for s in simulate()}
_PLUG, _LOST = _T["plug"], _T["supply-lost"]


def layer_map(anatomy: SwitchAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_OUTSIDE if r.kind in _OUTSIDE_KINDS else _SWITCH)
        for r in anatomy.regions
    }


def build_tour(anatomy: SwitchAnatomy) -> Tour:
    """The N2248PX-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    power_frame = frame("outlet", "supply-1", "supply-2", "poe-system")
    port_frame = frame("poe-system", "ports-type2", "ports-type3", "cameras", "access-points")

    steps = [
        TourStep(
            id="one-switch-in-a-closet",
            title="One switch in a wiring closet",
            script=L(
                novice=(
                    "This is a wiring closet in one wing of a school. Read "
                    "the picture from the top down, the way power flows. At "
                    "the top left is the wall outlet. Next to it are two "
                    "slots for power supplies at the back of a network "
                    "switch. Below is the part of the switch that keeps "
                    "count of power, then its 48 sockets, and at the bottom "
                    "the cameras and Wi-Fi access points on the far end of "
                    "the cables. The switch sends power down those cables "
                    "as well as data. Everything is off. The tour is about "
                    "one number, how much power the switch has to give "
                    "away, and what sets it."
                ),
                standard=(
                    "One PowerSwitch N2248PX-ON in a school wing's closet, "
                    "drawn in the order power flows: the AC circuit, two "
                    "supply bays, the PoE system, 48 PoE ports in two "
                    "halves, and the cameras and access points they feed. "
                    "Dark. The tour follows the PoE budget and what sets it."
                ),
                expert="N2248PX-ON, one closet, 48 PoE ports. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=_CURSOR["off"],
            duration_ms=26_000,
        ),
        TourStep(
            id="one-supply-on-120",
            title="One supply on a 120 V outlet",
            script=L(
                novice=(
                    "The cord goes into an ordinary 120-volt outlet and the "
                    "switch starts on its one power supply. The supply's "
                    "label says 1,600 watts, but that is on a higher "
                    f"voltage. On this outlet it gives {_LOW}. The switch "
                    f"uses up to {OWN_DRAW_W} of those to run itself. Take "
                    f"{OWN_DRAW_W} from {_LOW} and {_ONE_LOW} watts are "
                    "left. That is the whole budget for every device this "
                    "switch will power, and you can see it as the bar "
                    "across the middle."
                ),
                standard=(
                    f"One 1,600 W supply on 120 V delivers {_LOW} W. Less "
                    f"the switch's own {OWN_DRAW_W} W, Dell's PoE budget "
                    f"for this feed is {_ONE_LOW} W (read today). The same "
                    f"supply on 200 to 240 V would leave {_HIGH:,} - "
                    f"{OWN_DRAW_W} = {_ONE_HIGH:,} W (quoted, not re-read)."
                ),
                expert=f"1 PSU, low line: {_LOW} - {OWN_DRAW_W} = {_ONE_LOW} W PoE.",
            ),
            camera=power_frame,
            region_ids=["outlet", "supply-1", "poe-system"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["boot"],
            duration_ms=28_000,
        ),
        TourStep(
            id="ten-of-thirty-two",
            title="Thirty-two devices, and ten come on",
            script=L(
                novice=(
                    "Now 18 cameras and 14 access points are plugged in. "
                    f"The switch sets aside {TYPE2_W} watts for each camera "
                    f"and {TYPE3_W} for each access point. All together "
                    f"they ask for {_PLUG.poe_demand_w:,.0f} watts, and "
                    f"there are {_ONE_LOW}. The school said the access "
                    "points matter most, so they go first, one socket "
                    f"after another, until the next would not fit. "
                    f"{_PLUG.aps_powered} access points light up. The "
                    f"other {_PLUG.ports_denied} devices are connected and "
                    "dark. Dell's own guide says nine at this budget, one "
                    "fewer than this sum, and the page shows both numbers."
                ),
                standard=(
                    f"18 cameras and 14 access points ask for "
                    f"{_PLUG.poe_demand_w:,.0f} W by class against "
                    f"{_ONE_LOW} W. Access points have priority: "
                    f"{_PLUG.aps_powered} power on "
                    f"{_PLUG.poe_reserved_w:,.0f} W and "
                    f"{_PLUG.ports_denied} ports are denied. Dell's "
                    f"Getting Started Guide prints 9 x 60 W for this "
                    f"budget; the round sum gives {_PLUG.aps_powered}."
                ),
                expert=(
                    f"{_PLUG.poe_demand_w:,.0f} W asked of {_ONE_LOW} W: "
                    f"{_PLUG.ports_powered}/32 up. Dell prints 9 x 60 W."
                ),
            ),
            camera=port_frame,
            region_ids=["poe-system", "ports-type2", "ports-type3", "cameras", "access-points"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["plug"],
            duration_ms=30_000,
        ),
        TourStep(
            id="a-second-supply",
            title="A second supply, on the same outlet",
            script=L(
                novice=(
                    "The school buys a second power supply and slides it "
                    "into the empty slot, on the same 120-volt circuit. "
                    "Two supplies do not quite give double, because some "
                    f"margin is kept. Dell's figure is {_TWO_LOW:,} watts "
                    f"for devices. The 32 devices need "
                    f"{_T['second-supply'].poe_reserved_w:,.0f}, so all of "
                    "them come on. But every socket at full strength would "
                    f"need {port_sum_w():,} watts, and this outlet cannot "
                    "get the switch there."
                ),
                standard=(
                    f"A second 1,600 W supply on the same 120 V circuit: "
                    f"Dell's budget is {_TWO_LOW:,} W (read today), and "
                    f"all 32 devices power on "
                    f"{_T['second-supply'].poe_reserved_w:,.0f} W. A full "
                    f"faceplate needs {port_sum_w():,} W, "
                    f"{port_sum_w() - _TWO_LOW} W more than the low line "
                    f"gives two supplies."
                ),
                expert=f"2 PSU, low line: {_TWO_LOW:,} W. 32/32 up; port sum {port_sum_w():,} W.",
            ),
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next an electrician moves both power cords to a "
                        "240-volt circuit. The switch and its two supplies "
                        f"stay exactly as they are. The budget is "
                        f"{_TWO_LOW:,} watts now. What happens to it?"
                    ),
                    standard=(
                        f"Both cords move to a 200 to 240 V circuit. Same "
                        f"switch, same two supplies, {_TWO_LOW:,} W today. "
                        f"What is the PoE budget afterwards?"
                    ),
                    expert="Same two PSUs, low line to high line: budget?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            f"It rises to {_TWO_HIGH:,} watts, enough for "
                            f"every socket at full strength"
                        ),
                        standard=f"{_TWO_HIGH:,} W: every port at full power",
                        expert=f"{_TWO_HIGH:,} W",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"It stays at {_TWO_LOW:,} watts, because "
                            f"nothing in the switch was changed"
                        ),
                        standard=f"Still {_TWO_LOW:,} W: the hardware is the same",
                        expert=f"{_TWO_LOW:,} W, unchanged",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"It doubles to {2 * _TWO_LOW:,} watts, because "
                            f"the voltage doubled"
                        ),
                        standard=f"{2 * _TWO_LOW:,} W: double the volts, double the budget",
                        expert=f"{2 * _TWO_LOW:,} W, doubled",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"Each supply gives {_LOW} watts on 120 volts and "
                        f"its full {_HIGH:,} on 240. That is more than "
                        f"enough, so the budget stops at what the 48 "
                        f"sockets add up to: {_TWO_HIGH:,} watts."
                    ),
                    standard=(
                        f"Each supply goes from {_LOW} W to {_HIGH:,} W. "
                        f"The budget is then capped by the ports' own "
                        f"sum, 24 x {TYPE2_W} + 24 x {TYPE3_W} = "
                        f"{_TWO_HIGH:,} W."
                    ),
                    expert=f"{_LOW} -> {_HIGH:,} W per PSU; capped at the {_TWO_HIGH:,} W port sum.",
                ),
            ),
            camera=power_frame,
            region_ids=["supply-1", "supply-2", "poe-system"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["second-supply"],
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The outlet sets the budget",
            script=L(
                novice=(
                    "Both cords now go to a 240-volt circuit. Look at what "
                    "did not change: the switch, its two supplies, the "
                    "devices. Look at what did: the bar. Each supply can "
                    f"give its full {_HIGH:,} watts, where it gave {_LOW}, "
                    f"and the budget goes from {_TWO_LOW:,} watts to "
                    f"{_TWO_HIGH:,}. That is every one of the 48 sockets "
                    "at full strength, the most this switch can ever use. "
                    "So the number on the box was never one number. The "
                    "wall outlet set the budget, and changing the outlet "
                    "changed it."
                ),
                standard=(
                    f"Both cords move to 240 V. Each supply's output rises "
                    f"from {_LOW} W to {_HIGH:,} W and the budget goes "
                    f"from {_TWO_LOW:,} W to {_TWO_HIGH:,} W, the sum of "
                    f"the ports: 24 x {TYPE2_W} + 24 x {TYPE3_W}. Same "
                    f"switch, same supplies. Dell's table gives four "
                    f"budgets for this switch, {_ONE_LOW}, {_TWO_LOW:,}, "
                    f"{_ONE_HIGH:,} and {_TWO_HIGH:,} W, and the outlet "
                    f"picks the row. The high-line rows are quoted, not "
                    f"re-read."
                ),
                expert=(
                    f"Low to high line: {_TWO_LOW:,} W -> {_TWO_HIGH:,} W "
                    f"on the same two PSUs; port-sum cap."
                ),
            ),
            camera=power_frame,
            region_ids=["outlet", "supply-1", "supply-2", "poe-system"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["high-line"],
            duration_ms=30_000,
        ),
        TourStep(
            id="every-port-loaded",
            title="Every port loaded",
            script=L(
                novice=(
                    "Two months later the wing has filled up. All 48 "
                    "sockets have a device: 24 cameras and 24 access "
                    f"points. Together they hold {_T['fill'].poe_reserved_w:,.0f} "
                    "watts, which is exactly the budget. Every square on "
                    "the front of the switch is lit. There is nothing to "
                    "spare, and that matters for what happens next."
                ),
                standard=(
                    f"The wing fills: 24 cameras and 24 access points "
                    f"reserve {_T['fill'].poe_reserved_w:,.0f} W of "
                    f"{_TWO_HIGH:,} W. No headroom. The devices draw an "
                    f"estimated {_T['fill'].poe_drawn_w:,.0f} W."
                ),
                expert=f"48/48 up, {_T['fill'].poe_reserved_w:,.0f}/{_TWO_HIGH:,} W reserved.",
            ),
            camera=port_frame,
            region_ids=["poe-system", "ports-type2", "ports-type3"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["fill"],
            duration_ms=20_000,
        ),
        TourStep(
            id="which-ports-go-dark",
            title="A supply is pulled, and the switch chooses",
            script=L(
                novice=(
                    "One power supply is pulled out while everything is "
                    "running. The switch stays on. But one supply leaves "
                    f"{_ONE_HIGH:,} watts for devices, and "
                    f"{_T['fill'].poe_reserved_w:,.0f} were promised. "
                    f"{_T['fill'].poe_reserved_w - _ONE_HIGH:,.0f} watts "
                    "have to go. The switch turns off the devices marked "
                    "least important first: all 24 cameras, then three "
                    f"access points. {_LOST.ports_shed} sockets go dark and "
                    f"{_LOST.ports_powered} access points stay on. Which "
                    "devices those are was decided long before, by whoever "
                    "set the priorities."
                ),
                standard=(
                    f"Supply 2 is pulled under full load. The budget falls "
                    f"to {_ONE_HIGH:,} W, so "
                    f"{_T['fill'].poe_reserved_w - _ONE_HIGH:,.0f} W must "
                    f"be shed. Low priority goes first, highest port "
                    f"number first: 24 cameras and 3 access points, "
                    f"{_LOST.shed_w:,.0f} W. {_LOST.ports_powered} ports "
                    f"stay up on {_LOST.poe_reserved_w:,.0f} W. The shed "
                    f"order is the twin's assumption; Dell's OS6 guide was "
                    f"not read."
                ),
                expert=(
                    f"PSU loss: {_ONE_HIGH:,} W, shed {_LOST.ports_shed} "
                    f"ports ({_LOST.shed_w:,.0f} W), {_LOST.ports_powered} up."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["supply-1", "poe-system", "ports-type2", "ports-type3", "cameras", "access-points"],
            layer_reveal=_SWITCH,
            trace_cursor=_CURSOR["supply-lost"],
            duration_ms=30_000,
        ),
        TourStep(
            id="one-switch-four-budgets",
            title="One switch, four budgets",
            script=L(
                novice=(
                    "The supply is replaced and every device comes back. "
                    "Here is the whole closet again. The switch was the "
                    "same box on every step. Its budget was "
                    f"{_ONE_LOW} watts, then {_TWO_LOW:,}, then "
                    f"{_TWO_HIGH:,}, then {_ONE_HIGH:,}, and each change "
                    "came from the outlet's voltage or the number of "
                    "supplies. So before buying a switch like this, find "
                    "out what the outlet in the closet is."
                ),
                standard=(
                    f"Restored to {_TWO_HIGH:,} W and 48 ports. Four "
                    f"budgets on one switch: {_ONE_LOW} W and "
                    f"{_TWO_LOW:,} W on the low line, {_ONE_HIGH:,} W and "
                    f"{_TWO_HIGH:,} W on the high line. The site survey "
                    f"question is the closet's line voltage."
                ),
                expert=(
                    f"{_ONE_LOW}/{_TWO_LOW:,} W low line, "
                    f"{_ONE_HIGH:,}/{_TWO_HIGH:,} W high line."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=_CURSOR["restored"],
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="n2248px-tour",
        title="The wall outlet sets the PoE budget",
        intro=L(
            novice=(
                "A guided walk through one wiring closet: a switch that "
                "powers the devices plugged into it, and how the wall "
                "outlet decides how many it can run. Watch, or pause and "
                "click anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from one N2248PX-ON on a 120 V outlet at "
                "624 W to two supplies on 240 V at 2,160 W, and a supply "
                "pulled under load. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated N2248PX-ON PoE budget walk-through. Pause to explore.",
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
