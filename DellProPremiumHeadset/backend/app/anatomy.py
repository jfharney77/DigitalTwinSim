"""Map of the Dell Pro Premium Wireless ANC Headset (WL7024), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where charge comes from and where it goes, not a
drawing of the product (project scope guardrail). Dell does not publish the
headset's internal design; the blocks are functions the product page names.
The seven microphones are a count, not positions.

The drawing makes the twin's argument in space. Charge enters from the left,
from the dock or the cable. The pack stands alone in the middle. Everything
that draws from it is one column on its right, in the order the twin can
price it: the radio and the ear cups run in every mode, Adaptive ANC is the
3 mA row, the microphones are the call, and the busy light is the one block
Dell's run times leave out.
"""

from __future__ import annotations

from .battery import PRODUCT_PAGE, WL527_PAGE
from .leveling import L
from .models import HeadsetAnatomy, HeadsetRegion, MapLink, SourceLink, Stat

_BLOCK_NOTE = (
    " How the headset's draw divides between its blocks is not published; "
    "Dell gives four run times, and the twin turns each into one current "
    "for the whole headset."
)

ANATOMY = HeadsetAnatomy(
    id="wl7024",
    name="Dell Pro Premium Wireless ANC Headset · WL7024",
    vendor="Dell Technologies",
    form_factor="Over-the-ear boomless stereo headset, 10.48 oz, with a charging dock and a USB-C wireless audio receiver (Dell)",
    generation="Bluetooth 5.3, Adaptive ANC, seven microphones, 750 mAh; Dell's battery footnotes are dated 2024",
    year=2024,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is Dell's top office headset, the Dell Pro Premium "
            "Wireless ANC Headset, model WL7024. It covers both ears, "
            "cancels background noise, and has no microphone arm: seven "
            "small microphones in the ear cups pick up your voice instead. "
            "It charges by sitting on a dock. This twin is about its "
            "battery, and about one puzzle on Dell's page. Dell says the "
            "battery lasts up to 80 hours, and also up to 26 hours. Both "
            "are true, because they describe different uses: 80 hours is "
            "listening with noise cancelling off, and 26 is being on a "
            "call with it on. Dell also says how big the battery is, 750 "
            "mAh. If you divide the size by each run time you get how "
            "fast each kind of use drains it, and the differences tell "
            "you what each feature costs. The map shows it. Charge comes "
            "in on the left, the battery is in the middle, and the parts "
            "that use the charge are on the right. The run times and the "
            "battery size are Dell's. The working day the twin follows is "
            "invented, and every figure that depends on it is labelled as "
            "an estimate."
        ),
        plain=(
            "The Dell Pro Premium Wireless ANC Headset, WL7024, is an "
            "over-ear office headset with no boom: seven microphones "
            "pick up the voice. Dell gives one battery size, 750 mAh, "
            "and four run times, from 80 hours of listening to 26 hours "
            "of calls. Dividing the size by each run time gives four "
            "currents, and the gaps between them are what noise "
            "cancelling and a call cost. On the map, charge comes in on "
            "the left, the pack is in the middle and the blocks that use "
            "it are on the right. Capacity and hours are Dell's; the "
            "working day the trace follows is the twin's."
        ),
        standard=(
            "The Dell Pro Premium Wireless ANC Headset (WL7024) is Dell's "
            "over-the-ear office headset: boomless, with seven "
            "omni-directional microphones, Adaptive ANC, Bluetooth 5.3 "
            "and a charging dock. Its product page gives a 750 mAh pack "
            "and four run times with the busy light off: 80 and 60 hours "
            "of listening, 28 and 26 hours of talk, ANC off and on. A "
            "capacity and its run times are one ledger. Divided, they are "
            "four average currents, 9.4, 12.5, 26.8 and 28.8 mA, and "
            "subtracted they price the features: about 3 mA for ANC and "
            "about 16 to 17 mA for being on a call. Dell's fast-charge "
            "line, 15 minutes for 12 hours, is a fifth figure the same "
            "arithmetic has to agree with, and it does. The map follows "
            "the charge: dock and cable on the left, the pack alone in "
            "the middle, the loads in one column on the right. The day "
            "the trace follows and the cell voltage are the twin's "
            "estimates and are labelled wherever they appear."
        ),
        technical=(
            "WL7024: over-ear, boomless, 7 omni microphones, Adaptive "
            "ANC, Bluetooth 5.3, dock charging at 2.50 W, 750 mAh "
            "lithium polymer. Dell's run times (busy light off): "
            "listening 80 / 60 h, talk 28 / 26 h, ANC off / on. Derived "
            "mean currents 9.38 / 12.5 / 26.79 / 28.85 mA; ANC 3.1 mA "
            "listening; call over listening 16.3 to 17.4 mA. Fast charge "
            "15 min for 12 h (ANC off): 112.5 mAh at 450 mA. Cell "
            "voltage, standby draw, full-charge time and codecs not "
            "published."
        ),
        expert=(
            "750 mAh; 80/60 h listen, 28/26 h talk. 9.4/12.5/26.8/28.8 "
            "mA. ANC +3.1, call +16 to 17. Quick charge 112.5 mAh in 15 "
            "min."
        ),
    ),
    regions=[
        HeadsetRegion(
            id="dock", kind="charger", label="Charging dock",
            x=3, y=9, w=17, h=11, zone="outside",
            description=(
                "The charging dock in the box, with a USB-C plug. Dell: "
                "charging method charging base, power contacts for dock "
                "charging on the headset, minimum and maximum charging "
                "power 2.50 W, and 15 minutes on the dock gives 12 hours "
                "of listening. Dell's footnote measures those 12 hours "
                "with the busy light and ANC off, so the dock puts back "
                "112.5 mAh in a quarter of an hour, an average of 450 mA. "
                "A charger is not included. The time to a full charge is "
                "not on the page read."
            ),
        ),
        HeadsetRegion(
            id="usb-c", kind="charger", label="USB-C cable",
            x=3, y=30, w=17, h=11, zone="outside",
            description=(
                "The headset's own USB-C port and the Type-C to C "
                "charging cable in the box. Dell lists the charging "
                "interface as USB Type-C. The page gives no charging "
                "time over the cable; the 15-minute figure is stated for "
                "the dock. The day in the trace never uses the cable."
            ),
        ),
        HeadsetRegion(
            id="pack", kind="battery", label="Battery pack",
            x=30, y=6, w=18, h=40, zone="bay",
            description=(
                "A 750 mAh lithium polymer pack: Dell's capacity and "
                "chemistry. Every current in this twin is this capacity "
                "divided by one of Dell's run times. The pack's voltage "
                "and watt-hours are not published; where the twin needs "
                "a voltage it assumes 3.7 V and says so. The page does "
                "not list the battery as replaceable and names no "
                "replacement pack, unlike the WL527's page."
            ),
        ),
        HeadsetRegion(
            id="controller", kind="soc", label="Radio and controller",
            x=58, y=2, w=17, h=8.6, zone="headset",
            description=(
                "Bluetooth 5.3, up to eight devices paired and two "
                "connected at once, 98.4 ft of range (Dell). It runs in "
                "every mode. On a call it also sends your voice back, "
                "which is part of why a call draws about 16 to 17 mA "
                "more than listening." + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="speakers", kind="driver", label="Ear cups and drivers",
            x=58, y=12.2, w=17, h=8.6, zone="headset",
            description=(
                "Two over-the-ear cups with 1.57-inch drivers, 32 ohm, "
                "20 Hz to 20 kHz (Dell). A sensor in the headband pauses "
                "playback or mutes when an ear cup is lifted. Dell's run "
                "times do not state the volume they were measured at."
                + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="anc", kind="mode", label="Adaptive ANC",
            x=58, y=22.4, w=17, h=8.6, zone="headset",
            description=(
                "Adaptive active noise cancellation, with a transparency "
                "mode (Dell). Dell's listening times, 80 hours with it "
                "off and 60 with it on, put its cost at about 3.1 mA. "
                "The talk times, 28 and 26 hours, put it at about 2.1 "
                "mA. With Dell's hours read as rounded to the nearest "
                "hour the second figure lies between about 1.0 and 3.1 "
                "mA, so the two are consistent within rounding, and the "
                "twin does not claim ANC costs less on a call."
            ),
        ),
        HeadsetRegion(
            id="mics", kind="model", label="Seven microphones",
            x=58, y=32.6, w=17, h=8.6, zone="headset",
            description=(
                "Seven omni-directional microphones and no boom (Dell). "
                "Dell calls the voice processing dual-directional "
                "AI-based noise cancellation: it reduces noise on your "
                "side and on the far side of the call. The block is one "
                "box because Dell gives a count, not positions, and "
                "publishes no beamforming figure. This block and the "
                "uplink are what a call adds: about 16 mA with ANC on "
                "and about 17 with it off, by Dell's run times."
                + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="busy-light", kind="mode", label="Busy light",
            x=58, y=42.8, w=17, h=8.6, zone="headset",
            description=(
                "Busy light LEDs on the ear cup show others that you are "
                "on a call (Dell). All four of Dell's run times are "
                "measured with the busy light off, and Dell publishes no "
                "figure with it on. So the twin's currents are for a "
                "headset with the light off, this block is never lit in "
                "the trace, and a day with the light on would use more "
                "than the twin says."
            ),
        ),
        HeadsetRegion(
            id="receiver", kind="usb", label="USB-C receiver",
            x=83, y=2, w=14, h=8.6, zone="outside",
            description=(
                "The USB-C wireless audio receiver in the box, with a "
                "USB-A adapter (Dell). It draws from the computer, not "
                "from the headset's pack. Which codec it uses is not on "
                "the page read."
            ),
        ),
        HeadsetRegion(
            id="hosts", kind="host", label="Laptop and phone",
            x=83, y=12.2, w=14, h=8.6, zone="outside",
            description=(
                "The devices the headset plays from and calls through. "
                "Which device each stretch of the day uses is the twin's "
                "assumption: the laptop through the receiver at work, a "
                "phone over Bluetooth on the way home. Dell's run times "
                "do not depend on it."
            ),
        ),
    ],
    links=[
        MapLink(a="dock", b="pack", kind="charge"),
        MapLink(a="usb-c", b="pack", kind="charge"),
        MapLink(a="pack", b="controller", kind="supply"),
        MapLink(a="pack", b="speakers", kind="supply"),
        MapLink(a="pack", b="anc", kind="supply"),
        MapLink(a="pack", b="mics", kind="supply"),
        MapLink(a="pack", b="busy-light", kind="supply"),
        MapLink(a="controller", b="receiver", kind="radio"),
        MapLink(a="controller", b="hosts", kind="radio"),
    ],
    stats=[
        Stat(label="Battery capacity (Dell)", value="750 mAh, lithium polymer"),
        Stat(label="Listening time (Dell)", value="Up to 80 h ANC off, 60 h ANC on, busy light off"),
        Stat(label="Talk time (Dell)", value="Up to 28 h ANC off, 26 h ANC on, busy light off"),
        Stat(label="Average current (Dell's figures divided)", value="9.4 to 28.8 mA by mode"),
        Stat(label="What ANC costs (Dell's figures subtracted)", value="About 3.1 mA while listening"),
        Stat(label="What a call costs over listening (Dell's figures subtracted)", value="About 16 to 17 mA"),
        Stat(label="Fast charge (Dell)", value="15 minutes on the dock for 12 h of listening, ANC off"),
        Stat(label="Charge that puts back (Dell's figures multiplied)", value="112.5 mAh, at 450 mA"),
        Stat(label="Charging power (Dell)", value="2.50 W"),
        Stat(label="Microphones (Dell)", value="7, omni-directional, boomless"),
        Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange"),
        Stat(label="Price (Dell US, 2026-12-19)", value="$359.99"),
        Stat(label="Days per charge, 8 h day with 4 h of calls (the twin's estimate)", value="About 4.5"),
        Stat(label="Cell voltage", value="Not published; the twin assumes 3.7 V"),
        Stat(label="Full charge time, standby draw, codecs", value="Not published on the page read"),
    ],
    sources=[
        SourceLink(
            label="Dell: Dell Pro Premium Wireless ANC Headset WL7024 product page (750 mAh, four run times, fast charge and its footnote, 2.50 W, seven microphones, Bluetooth 5.3, warranty, price)",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell: Dell Pro 5 Wireless ANC Headset WL527 product page (750 mAh, 95 / 60 h listening, 55 / 35 h talk, five microphones, price), for the comparison table",
            url=WL527_PAGE,
        ),
    ],
)


DAY_INTRO_TITLE = L(
    novice="One battery, 80 hours or 26: where the charge goes",
    plain="The battery and its run times are one ledger",
    standard="One charge, one working day, one ledger",
    technical="WL7024 day trace: currents from Dell's run times",
    expert="WL7024 day ledger",
)

DAY_INTRO = L(
    novice=(
        "Dell says this headset's battery lasts up to 80 hours, and also "
        "up to 26 hours. Follow one working day to see why both are true. "
        "The battery holds 750 mAh. Dividing that by each of Dell's four "
        "run times gives how fast each kind of use drains it: music is "
        "cheap, noise cancelling adds a little, and a call costs more "
        "than twice as much as music. The day has four hours of calls and "
        "four of music, and uses about a fifth of the battery. Then "
        "fifteen minutes on the dock puts two thirds of that back. Watch "
        "the ledger gap: the twin counts the charge two different ways, "
        "and the difference stays at zero. The run times and battery size "
        "are Dell's. The day is the twin's, so the totals are estimates."
    ),
    plain=(
        "Follow one charge through a working day. Dell's 750 mAh and four "
        "run times give four currents: 9.4 and 12.5 mA listening, 26.8 "
        "and 28.8 mA on a call. Noise cancelling costs about 3 mA and a "
        "call about 16 to 17 more than music. Eight hours with four of "
        "calls uses about 165 mAh, so a charge lasts about four and a "
        "half days, and 15 minutes on the dock puts back 112.5 mAh. "
        "Capacity and hours are Dell's; the day is the twin's estimate."
    ),
    standard=(
        "Follow one charge through a working day on a WL7024. Dell's "
        "capacity and four run times set the currents, and the "
        "differences between them price the features: about 3 mA for ANC "
        "and 16 to 17 mA for a call over music. An assumed day of eight "
        "hours worn, four of them on calls with ANC on, takes 165.4 mAh, "
        "so a charge lasts about four and a half such days. Dell's fast "
        "charge, 15 minutes for 12 hours of listening with ANC off, is "
        "112.5 mAh, and the trace puts it back before the evening. The "
        "ledger beside the map closes on every step: the full pack plus "
        "what the dock added equals what is held plus what listening and "
        "calls took. The planner underneath takes a day of your own."
    ),
    technical=(
        "Day trace: undocked 08:00, listening, talk, listening, off, "
        "talk, listening, talk, listening, dock 15 min, listening with "
        "ANC off. Currents from Dell's hours. Assumed: the day, a flat "
        "fast charge, zero draw while off, 3.7 V. Ledger: 750 + docked = "
        "held + listening + talk on every step; gap 0."
    ),
    expert=(
        "750 mAh; 4 h talk + 4 h listen = 165.4 mAh (assumed day), 4.5 "
        "days; dock +112.5 mAh. Gap 0."
    ),
)
