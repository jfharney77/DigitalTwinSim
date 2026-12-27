"""Map of the Dell Pro 5 Wireless ANC Headset (WL527), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where charge comes from and where it goes, not a
drawing of the product (project scope guardrail). Dell does not publish the
headset's internal design or where the pack sits; the blocks are functions
the product page names.

The drawing makes the twin's argument in space. Charge enters from the left,
through the USB-C port or the stand. The pack stands alone in the middle, in
its own outlined bay, because it is the one block that can leave. Everything
that draws from it is a column on its right, and the replacement pack waits
on the desk at the lower left with one line to the bay.
"""

from __future__ import annotations

from .leveling import L
from .models import HeadsetAnatomy, HeadsetRegion, MapLink, SourceLink, Stat
from .pack import BUYING_GUIDE, WL327_PAGE, WL5024_DATASHEET, WL527_PAGE

PRODUCT_PAGE = WL527_PAGE

_BLOCK_NOTE = (
    " How the headset's draw divides between its blocks is not published; "
    "Dell gives four run times, and the twin turns each into one current "
    "for the whole headset."
)

ANATOMY = HeadsetAnatomy(
    id="wl527",
    name="Dell Pro 5 Wireless ANC Headset · WL527",
    vendor="Dell Technologies",
    form_factor="On-ear stereo headset with a boom microphone, 7.48 oz, and a USB-C wireless audio receiver (Dell)",
    generation="Bluetooth 6.0, Adaptive ANC, replaceable 750 mAh battery; follows the WL5024",
    year=2026,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is Dell's wireless office headset, the Dell Pro 5 "
            "Wireless ANC Headset, model WL527. It does the usual things: "
            "it connects to a computer and a phone, it has a microphone on "
            "a small arm, and it can cancel background noise. This twin is "
            "about something less usual. A wireless headset runs on a "
            "rechargeable battery, and a rechargeable battery slowly wears "
            "out. On most headsets the battery is sealed inside, so when it "
            "is worn the whole headset is finished. Dell's page for this "
            "one says the battery is replaceable and lists the replacement "
            "as a part. So the map puts the battery pack in the middle, in "
            "a bay of its own. On its left is where charge comes in. On its "
            "right is everything that uses the charge. At the bottom left "
            "is the spare pack. The run times you will see are Dell's. How "
            "fast the pack wears is not published by Dell, so the twin "
            "estimates it and labels every estimate."
        ),
        plain=(
            "The Dell Pro 5 Wireless ANC Headset, WL527, is an office "
            "headset with a 750 mAh battery that Dell's page lists as "
            "replaceable, with a named replacement part. The map is built "
            "around that. Charge comes in on the left, the pack sits in its "
            "own bay in the middle, and the blocks that use the charge are "
            "on the right. The spare pack is at the lower left. Dell's four "
            "run times become four currents by division. The wear of the "
            "pack over the years is the twin's estimate, because Dell "
            "publishes none."
        ),
        standard=(
            "The Dell Pro 5 Wireless ANC Headset (WL527) is Dell's 2026 "
            "mid-range office headset: on-ear, Bluetooth 6.0 with a USB-C "
            "receiver, Adaptive ANC, a boom microphone. What sets it apart "
            "from the WL5024 it follows is one line of the tech specs, "
            "\"Battery Replaceable: Yes\", and a part number for the pack, "
            "HB727. The map is drawn around that line. Charge enters on the "
            "left, the 750 mAh pack stands in its own bay, and the blocks "
            "that draw from it are a column on the right. Dell's four run "
            "times divide into four average currents. How the pack fades "
            "with use and age is not published, so the twin applies a "
            "labelled estimate and asks the question a replaceable pack "
            "raises: when is it changed, and what was it that wore it."
        ),
        technical=(
            "WL527: on-ear, Bluetooth 6.0 and USB-C receiver, Adaptive ANC, "
            "five microphones, 750 mAh lithium-polymer pack, replaceable "
            "(part HB727), 2.5 W USB-C charging. Dell's run times 95 / 60 h "
            "listening and 55 / 35 h talk (ANC off / on) give 7.9 / 12.5 "
            "and 13.6 / 21.4 mA. Fade is the twin's linear estimate: 0.04 % "
            "per cycle plus 2.5 % a year."
        ),
        expert=(
            "WL527: 750 mAh replaceable pack (HB727). 7.9 to 21.4 mA by "
            "mode, from Dell's hours. Fade model assumed, not Dell's."
        ),
    ),
    regions=[
        HeadsetRegion(
            id="usb-c", kind="charger", label="USB-C charging",
            x=3, y=5, w=17, h=10, zone="outside",
            description=(
                "The headset's charging port. Dell: charging interface USB "
                "Type-C, charging method cable, minimum and maximum charging "
                "power 2.50 W, fast charging 15 minutes for up to 25 hours, "
                "maximum recharge time 105 minutes. A USB-C cable is in the "
                "box and a charger is not. The page does not say which of "
                "the four modes the 25 hours is measured in."
            ),
        ),
        HeadsetRegion(
            id="stand", kind="charger", label="Charging stand",
            x=3, y=20, w=17, h=10, zone="outside",
            description=(
                "The Dell Pro 5 Wireless Headset Charging Stand, HC527, "
                "sold separately; Dell's US shop listed it at $39.99 on "
                "2026-12-18. Dell's page lists it as a compatible "
                "accessory. How it connects to the headset and how fast it "
                "charges were not on the pages read. A headset that lives "
                "on a stand rests at full charge, which the twin's second "
                "estimate treats as harder on a pack than resting part "
                "full."
            ),
        ),
        HeadsetRegion(
            id="spare-pack", kind="battery", label="Replacement pack",
            x=3, y=38, w=17, h=11, zone="outside",
            description=(
                "The Dell 750mAh Lithium Ion Replacement Battery for Select "
                "Peripherals, HB727, which Dell's product page lists among "
                "the WL527's compatible parts. Dell's US shop returned no "
                "listing or price for it on 2026-12-18, and the support "
                "pages that would describe the swap were not readable, so "
                "the twin states no price and no procedure."
            ),
        ),
        HeadsetRegion(
            id="pack", kind="battery", label="Battery pack",
            x=30, y=8, w=18, h=30, zone="bay",
            description=(
                "The pack in the headset. Dell: lithium polymer, 750 mAh, "
                "rechargeable, replaceable. Its capacity is the only "
                "battery figure Dell gives besides the run times; voltage, "
                "energy in watt-hours, cycle life and fade are not "
                "published. The level drawn in this block is the twin's "
                "estimate of capacity left. Where in the headset the pack "
                "sits is not something the pages read say, and the bay is "
                "drawn as a function, not a location."
            ),
        ),
        HeadsetRegion(
            id="controller", kind="soc", label="Radio and controller",
            x=58, y=3, w=17, h=10, zone="headset",
            description=(
                "The headset's radio and control electronics. Dell: "
                "Bluetooth 6.0, up to 8 paired devices and 2 simultaneous "
                "connections, wireless range 98.4 ft, plus the Dell "
                "Wireless Audio Receiver. This block draws from the pack "
                "whenever the headset is on." + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="speakers", kind="driver", label="Speakers",
            x=58, y=15.5, w=17, h=10, zone="headset",
            description=(
                "Two speakers. Dell: custom-tuned 40 mm drivers, 32 ohm, "
                "20 Hz to 20 kHz, stereo. Listening with ANC off is the "
                "headset's lightest published load: up to 95 hours, which "
                "is 7.9 mA on average." + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="anc", kind="mode", label="Adaptive ANC",
            x=58, y=28, w=17, h=10, zone="headset",
            description=(
                "Active noise cancellation. Dell calls it Adaptive ANC and "
                "says it re-tunes more than 1,000 times a second. Turning "
                "it on is the difference between Dell's two listening "
                "figures, 95 and 60 hours, and between the two talk "
                "figures, 55 and 35 hours. By division it adds about 4.6 mA "
                "while listening and about 7.8 mA on a call; Dell does not "
                "explain why the two differ, and neither does the twin."
            ),
        ),
        HeadsetRegion(
            id="mics", kind="model", label="Microphones",
            x=58, y=40.5, w=17, h=10, zone="headset",
            description=(
                "Five microphones and what Dell calls an AI-based "
                "noise-cancelling microphone with beam-forming, on a "
                "discreet boom that mutes when flipped up. A call is the "
                "headset's heaviest published load: 35 hours with ANC on, "
                "which is 21.4 mA on average." + _BLOCK_NOTE
            ),
        ),
        HeadsetRegion(
            id="receiver", kind="usb", label="USB-C receiver",
            x=83, y=3, w=14, h=10, zone="outside",
            description=(
                "The Dell Wireless Audio Receiver, HR024, a USB-C dongle in "
                "the box with a USB-A adapter. It gives a computer its own "
                "link to the headset. It is powered by the computer and "
                "takes nothing from the headset's pack beyond the radio "
                "link at the headset's end."
            ),
        ),
        HeadsetRegion(
            id="hosts", kind="host", label="Laptop and phone",
            x=83, y=15.5, w=14, h=10, zone="outside",
            description=(
                "The devices the headset plays from and talks through. "
                "Dell: up to eight paired, two connected at once. Which of "
                "two connected devices is heard is the subject of the Dell "
                "Pro 5 Earbuds twin; here the hosts only stand for where "
                "the calls and the listening come from. The week of 20 "
                "hours of calls and 20 hours of listening is the twin's "
                "assumption."
            ),
        ),
    ],
    links=[
        MapLink(a="usb-c", b="pack", kind="charge"),
        MapLink(a="stand", b="pack", kind="charge"),
        MapLink(a="spare-pack", b="pack", kind="swap"),
        MapLink(a="pack", b="controller", kind="supply"),
        MapLink(a="pack", b="speakers", kind="supply"),
        MapLink(a="pack", b="anc", kind="supply"),
        MapLink(a="pack", b="mics", kind="supply"),
        MapLink(a="controller", b="receiver", kind="radio"),
        MapLink(a="controller", b="hosts", kind="radio"),
    ],
    stats=[
        Stat(label="Battery capacity (Dell)", value="750 mAh, lithium polymer"),
        Stat(label="Battery replaceable (Dell)", value="Yes; replacement pack HB727"),
        Stat(label="Listening time (Dell)", value="Up to 95 h ANC off, 60 h ANC on"),
        Stat(label="Talk time (Dell)", value="55 h ANC off, 35 h ANC on"),
        Stat(label="Average current (Dell's figures divided)", value="7.9 to 21.4 mA by mode"),
        Stat(label="Fast charge (Dell)", value="15 minutes for up to 25 h"),
        Stat(label="Full recharge (Dell)", value="105 minutes maximum, at 2.5 W"),
        Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange"),
        Stat(label="Price (Dell US, 2026-12-18)", value="$209.99; Dell's estimated value $229.99"),
        Stat(label="Years to 80 % on the default week (the twin's estimate)", value="About 4.6"),
        Stat(label="Cycle life and fade", value="Not published"),
        Stat(label="Replacement pack price", value="Not published on the pages read"),
    ],
    sources=[
        SourceLink(
            label="Dell: Dell Pro 5 Wireless ANC Headset WL527 product page (750 mAh, four run times, fast charge, 105 minutes, Battery Replaceable Yes, HB727, warranty, price)",
            url=WL527_PAGE,
        ),
        SourceLink(
            label="Dell: Dell Pro 3 Wireless ANC Headset WL327 product page (500 mAh, four run times, 90 minutes, Battery Replaceable Yes)",
            url=WL327_PAGE,
        ),
        SourceLink(
            label="Dell: audio headset buying guide (the line: WL327, WL527, WL727; replaceable batteries; WL727 coming February 2027)",
            url=BUYING_GUIDE,
        ),
        SourceLink(
            label="Dell: Dell Pro Plus Wireless ANC Headset WL5024 datasheet, v.4 02/2025 (750 mAh, 78 / 50 h listening, 34 / 20 h talk, 2.5 hours to full, parts list)",
            url=WL5024_DATASHEET,
        ),
    ],
)


PACK_INTRO_TITLE = L(
    novice="A headset whose battery you can change",
    plain="The battery is a part, so the pack has a life of its own",
    standard="One pack's life in a headset that outlasts it",
    technical="WL527 pack trace: run times, cycles, fade, swap",
    expert="WL527 pack life",
)

PACK_INTRO = L(
    novice=(
        "Follow one battery pack from its first day to the day it is "
        "changed. Dell says the pack holds 750 mAh and gives four run "
        "times for it, and from those the twin works out how fast each "
        "kind of use drains it. Then it follows a working week, 20 hours "
        "of calls and 20 hours of listening with noise cancelling on, for "
        "year after year, and estimates how the pack wears: a little from "
        "every charge and a little from simply getting older. At about "
        "four and a half years the estimate reaches 80 %. On this headset "
        "that is not the end, because Dell lists the battery as "
        "replaceable. Watch the count of headsets replaced: it stays at "
        "zero. The run times, the capacity and the word replaceable are "
        "Dell's. The week and the wear are the twin's estimates, and Dell "
        "publishes nothing to check them against."
    ),
    plain=(
        "Follow one pack's life. Dell's 750 mAh and four run times give "
        "four currents. A week of 20 h of calls and 20 h of listening "
        "with ANC on uses about 0.9 of a charge, about 47 cycles a year. "
        "The twin's fade estimate takes the pack to 80 % in about four "
        "and a half years, more from age than from charging. Then the "
        "pack is changed and the headset stays. Capacity, hours and "
        "replaceability are Dell's; the week and the fade are estimates."
    ),
    standard=(
        "Follow one battery pack through its life in a WL527. Dell's "
        "capacity and four run times set the currents; an assumed week of "
        "20 hours of calls and 20 hours of listening with ANC on sets the "
        "cycles, about 47 a year; and an assumed fade rule, 0.04 % per "
        "cycle and 2.5 % a year, takes the pack to 80 % in about four and "
        "a half years, past Dell's three-year warranty and with more of "
        "the loss owed to age than to charging. The ledger beside the map "
        "closes on every step: capacity left plus the two losses is 750 "
        "mAh. At 80 % the pack is changed, which Dell's page says it can "
        "be, and the count of headsets replaced stays at zero. The planner "
        "underneath takes other weeks and the other headsets of the line."
    ),
    technical=(
        "Pack trace: new, week, charge, year 1, year 3 (warranty end), "
        "80 %, swap, renewed. Currents from Dell's hours. Assumed: 20 h "
        "talk + 20 h listening a week with ANC on (47 EFC a year), 0.04 % "
        "per EFC, 2.5 % a year, end of life 80 %. Ledger: capacity + "
        "cycle fade + calendar fade = 750 mAh on every step."
    ),
    expert=(
        "750 mAh, 47 EFC a year (assumed week), 80 % at 4.56 y (assumed "
        "fade), then HB727. Headsets replaced 0."
    ),
)
