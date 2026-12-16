"""Failure scenario: the 16-pin plug is not pushed fully home.

A second pure trace over the same map as ``engine.simulate()``. The cable
goes in and stops short. The six power pins and their grounds touch, but
the two sense pins, which are the short ones, do not. The card reads
open/open, which the sense-pin table defines as no power, and draws nothing
through the connector. The limits and the arithmetic are the engine's own
sense table (``engine.SENSE_STATES``, ``engine.sense_row``).

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is sourced and what is not. The open/open row (0 W at power-up, 0 W
sustained) and the rule that a card must monitor the sense pins to draw
connector power are the PCI Express card specification's as Intel's ATX
3.1 design guide reproduces them. That the sense pins are shorter than the
power pins, so that they mate last, is from the same guide (direction) and
HWBusters (lengths). Everything else is this twin's reading: that this
card stays dark with its logic awake on the slot, the watts on the slot,
the order of events and the timings. The trace also says what the sense
pins do not catch: a plug in far enough for the sense pins to mate can
still have poor power contacts, and the card measures only the total.
"""

from __future__ import annotations

from .engine import (
    CARD_TGP_W,
    PINS_MONITORED_INDIVIDUALLY,
    PIN_RATING_A,
    RAIL_VOLTS,
    SENSE_STATES,
    above_limit,
    even_share_amps,
    pin_margin,
    sense_row,
)
from .leveling import L
from .models import HalfSeatedState, ScenarioInfo, SourceLink

SCENARIO_ID = "half-seated-connector"
DEFAULT_ID = "fully-seated"

PHASE_ORDER = ["seated", "cabled", "power", "sense", "boot", "done"]

#: What a plug that stops short of home reads: both sense pins open.
READ_SENSE = "open-open"

#: Illustrative: what the card's logic takes from the slot while awake. The
#: same figure the happy path uses on its ``power`` step.
LOGIC_ON_SLOT_W = 4

_INTEL = SourceLink(
    label=(
        "Intel — ATX 3.1 design guide, rev. 2.1a: Table 3-6 sense-pin "
        "limits (open/open is 0 W) and the shortened sideband pins"
    ),
    url="https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf",
)
_HWB = SourceLink(
    label="HWBusters — 12VHPWR and 12V-2x6: pin lengths in millimetres",
    url="https://hwbusters.com/gpu/will-my-atx-v3-0-psu-or-my-gpu-be-compatible-with-12v-2x6-do-i-need-a-new-cable-psu-gpu-everything-you-need-to-know/",
)
_NVIDIA = SourceLink(
    label="NVIDIA — GeForce RTX 5090 product page: 575 W, connectors",
    url="https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/",
)

SEATED_INFO = ScenarioInfo(
    id=DEFAULT_ID,
    name="Plug fully seated",
    summary=(
        "The sense pins state a 600 W limit before the card draws through "
        "the connector, and the card runs at 575 W under it."
    ),
    hero_metric="sustained watts above the sensed limit",
    basis=(
        "The 575 W is NVIDIA's and the sense-pin table is the "
        "specification's as Intel reproduces it. Per-component watts, the "
        "order of events and timings are illustrative."
    ),
    sources=[_NVIDIA, _INTEL],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="Plug not fully seated",
    summary=(
        "The plug stops short, the short sense pins never mate, and the "
        "card reads a limit of 0 W. The connector carries nothing and the "
        "card stays dark."
    ),
    hero_metric="sustained watts above the sensed limit",
    basis=(
        "Documented: open/open means 0 W, a card must read the sense pins "
        "before it draws connector power, and the sense pins are shorter "
        "than the power pins (Intel's ATX 3.1 guide; lengths from "
        "HWBusters). This twin's reading: that this card stays dark with "
        "its logic awake on the slot, the slot watts and the timings. Not "
        "caught by the sense pins: a plug in far enough for them to mate "
        "but with poor power contacts."
    ),
    sources=[_INTEL, _HWB],
)

SCENARIOS = [SEATED_INFO, SCENARIO]

_SENSE = ["sense0", "sense1"]
_PINS = [f"pin-{i}" for i in range(1, 7)]
_AWAKE = ["psu", "board", "pcie-slot", "controller"]


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    *,
    failed: list[str],
    read: bool,
    slot_w: int,
    elapsed: int,
    cycle_cost: int = 1,
) -> HalfSeatedState:
    """One state. The connector's watts are not authored: they are what an
    obedient card may draw under the limit in force, which is 0 W before
    the pins are read and the open/open row's 0 W after."""
    sense = SENSE_STATES[READ_SENSE]
    row = sense_row(READ_SENSE)
    limit_w = sense.initial_w if read else 0
    connector_w = min(row.connector_watts, limit_w)
    return HalfSeatedState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        sense_pins_read=read,
        sense_code=sense.code if read else "unread",
        sensed_limit_watts=sense.sustained_w if read else 0,
        active_limit_watts=limit_w,
        slot_watts=slot_w,
        connector_watts=connector_w,
        card_watts=slot_w + connector_w,
        gpu_watts=0,
        memory_watts=0,
        regulator_loss_watts=0,
        rest_watts=slot_w,
        headroom_watts=limit_w - connector_w,
        watts_drawn_above_sensed_limit=above_limit(connector_w, limit_w),
        connector_amps=round(connector_w / RAIL_VOLTS, 2),
        even_share_pin_amps=even_share_amps(connector_w),
        pin_rating_amps=PIN_RATING_A,
        pin_margin=pin_margin(connector_w),
        pins_monitored_individually=PINS_MONITORED_INDIVIDUALLY,
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
        failed_regions=failed,
        plug_fully_seated=False,
        card_powers_on=row.powers_on,
        demand_watts=CARD_TGP_W,
        ignored_above_limit_watts=row.ignored_above_limit_watts if read else 0,
    )


def simulate_half_seated() -> list[HalfSeatedState]:
    """Seated, cabled short of home, powered, read, dark: as pure data."""
    return [
        _state(
            0, "seated", "Seated in the slot, no cable yet",
            L(
                novice=(
                    "The graphics card has just been pushed into its slot "
                    "on the motherboard, and the PC is off. This card can "
                    "use up to 575 watts, and nearly all of that has to "
                    "arrive through one cable with a 16-pin plug. Twelve of "
                    "the pins carry power. Two small ones, the sense pins, "
                    "carry no power at all: they tell the card how much "
                    "the cable is allowed to deliver. The cable is not "
                    "plugged in yet. Every counter reads zero, including "
                    "the sustained watts drawn above the limit."
                ),
                standard=(
                    "The card is in the slot and the PC is off. Nearly all "
                    "of its 575 W must arrive through one 16-pin 12V-2x6 "
                    "connector, whose two sense pins state the limit the "
                    "card may draw. The cable has not been connected. All "
                    "counters read zero. This is the same first step as "
                    "the fully seated trace."
                ),
                expert="Seated, PC off, no cable. All counters 0.",
            ),
            [],
            failed=[], read=False, slot_w=0, elapsed=0,
        ),
        _state(
            1, "cabled", "The cable goes in, and stops short of home",
            L(
                novice=(
                    "The cable is pushed into the card, but not all the "
                    "way. It feels connected. The twelve power pins are "
                    "long enough to touch. The two sense pins are made "
                    "shorter on purpose, so they are the last to touch, "
                    "and here they have not. Nothing looks wrong from the "
                    "outside, which is exactly why the pins were made this "
                    "way: the card will be able to tell even though the "
                    "person cannot. On the map the two sense pins are "
                    "drawn in red."
                ),
                standard=(
                    "The plug is inserted but not fully seated. The power "
                    "pins and their grounds make contact; the two sense "
                    "pins, which the 12V-2x6 revision made shorter than "
                    "the power pins, do not. With the PC off nothing is "
                    "read and nothing flows. The sense pins are drawn as "
                    "failed. Documented: the pins' relative lengths. How "
                    "far short this plug stopped is not modelled; the "
                    "trace only needs the sense pins open."
                ),
                expert="Plug short of home: power pins mated, SENSE0/SENSE1 open.",
            ),
            ["cable"],
            failed=list(_SENSE), read=False, slot_w=0, elapsed=60,
        ),
        _state(
            2, "power", "Power button: the card's logic wakes on the slot",
            L(
                novice=(
                    "The power button is pressed. The power supply starts, "
                    "and the motherboard passes a little power to the card "
                    "through the slot. That is enough to wake the small "
                    "part of the card that decides how much power it may "
                    "take. It uses about 4 watts. The big cable has 12 "
                    "volts waiting on its power pins, but the card has not "
                    "taken any of it. It has not yet looked at the sense "
                    "pins, and it will not draw from the cable before it "
                    "does."
                ),
                standard=(
                    "The supply's rails come up and the card's power logic "
                    "wakes on the slot, about 4 W (illustrative, the same "
                    "as the fully seated trace). 12 V is present on the "
                    "six power pins, which are mated, and the connector "
                    "carries 0 W: the specification has a card read the "
                    "sense pins before it draws connector power."
                ),
                expert="Rails up. Logic on slot, 4 W. Connector 0 W; sense unread.",
            ),
            list(_AWAKE),
            failed=list(_SENSE), read=False, slot_w=LOGIC_ON_SLOT_W, elapsed=120,
        ),
        _state(
            3, "sense", "The sense pins read open/open: the limit is 0 W",
            L(
                novice=(
                    "The card looks at the two sense pins. A properly "
                    "seated 600 watt cable connects both of them to "
                    "ground. Here neither is connected to anything, "
                    "because they never touched. The rule for that reading "
                    "is simple: no power. The card now has a limit, and "
                    "the limit is 0 watts. A card that ignored the pins "
                    "and ran at full power would be drawing 563 watts "
                    "through a plug that is not properly in. This card "
                    "draws none."
                ),
                standard=(
                    "The power logic reads SENSE0 and SENSE1 and finds "
                    "both open. In the sense-pin table that is the fifth "
                    "state: 0 W at power-up and 0 W sustained. The limit "
                    "in force is 0 W, the connector carries 0 W and the "
                    "counter of sustained watts above the limit reads 0. The "
                    "same table gives the counterfactual: a card that "
                    "ignored the pins would put 563 W through the "
                    "connector at full load, all 563 of it above the "
                    "limit. Documented: the open/open row. The card "
                    "cannot tell an unseated plug from a missing cable; "
                    "both read the same."
                ),
                expert="open/open: 0 W initial, 0 W sustained. Connector 0 W; ignored-pins cf 563 W over.",
            ),
            [*_AWAKE, "cable"],
            failed=list(_SENSE), read=True, slot_w=LOGIC_ON_SLOT_W, elapsed=121,
        ),
        _state(
            4, "boot", "No boot from this card: the connector stays at 0 W",
            L(
                novice=(
                    "The PC tries to start, and the screen stays black. "
                    "The graphics processor, its memory and the regulators "
                    "that feed them never switch on, because they can only "
                    "be fed through the cable and the card will not use "
                    "the cable. The six power pins carry no current at "
                    "all. This is a failure, and it is the safe one: a "
                    "black screen is a nuisance, and it sends the owner "
                    "back to push the plug in. That this particular card "
                    "sits dark like this is this twin's reading of the "
                    "rule, not a measured fact."
                ),
                standard=(
                    "Firmware starts and the card does not come up. The "
                    "regulators, the GPU and the memory stay off, so the "
                    "six 12 V pins carry 0 A and the even share per pin is "
                    "0 A. The card's draw is the 4 W its logic takes from "
                    "the slot. The supply ledger still closes: slot 4 + "
                    "connector 0 = card 4. The specification gives the "
                    "limit; that this card stays dark with its logic awake "
                    "is the twin's reading. The remedy is mechanical: "
                    "power off and seat the plug until it latches."
                ),
                expert="GPU, VRM, memory off. Connector 0 W, 0 A per pin. Card 4 W on slot.",
            ),
            [*_AWAKE, "cable"],
            failed=[*_SENSE, "vrm", "gpu", "gddr7"], read=True,
            slot_w=LOGIC_ON_SLOT_W, elapsed=150, cycle_cost=2,
        ),
        _state(
            5, "done", "The limit held, and what the sense pins cannot see",
            L(
                novice=(
                    "From the first step to the last, the cable carried "
                    "nothing, so the count of sustained watts above the limit "
                    "stayed at zero. The short pins did their job. They "
                    "have a blind spot, though. Push the plug in a little "
                    "further, just far enough for the sense pins to touch, "
                    "and the card reads 600 watts and runs. If some of the "
                    "power pins are still touching badly, the current can "
                    "crowd into the good ones and overheat them. The card "
                    "measures only the total across all six pins, so it "
                    "would not notice. Seating the plug until it clicks is "
                    "still the owner's job."
                ),
                standard=(
                    "The trace ends as it began for the connector: 0 W, "
                    "0 W of sustained draw above the limit on every step. What the sense "
                    "pins establish is that the plug is in far enough for "
                    "them to mate. They say nothing about how well each "
                    "power contact is made. A plug seated just past that "
                    "point reads ground/ground and the card runs at up to "
                    "575 W; if contact resistance is uneven, the sharing "
                    "table on the fully seated page shows two pins far "
                    "over their 9.2 A rating with the total unchanged, and "
                    "this card measures zero pins individually."
                ),
                expert="0 W sustained above limit throughout. Sense pins gate insertion depth, not per-pin contact.",
            ),
            [*_AWAKE, "cable"],
            failed=[*_SENSE, "vrm", "gpu", "gddr7"], read=True,
            slot_w=LOGIC_ON_SLOT_W, elapsed=180,
        ),
    ]
