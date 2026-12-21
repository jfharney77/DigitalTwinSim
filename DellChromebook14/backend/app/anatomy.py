"""A schematic of a classroom's wall circuit, a charging cart and one Dell
Chromebook 14, as data.

The blocks are the things a class set needs and Dell's page names; where they
sit is the twin's drawing, not a board layout, and nothing here was taken
from a teardown. The cart is no vendor's product: Dell's page names none.
The left column is the room (circuit, cart, two banks of 15 slots); the rest
is one laptop, with its 45 Wh pack the biggest block.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, SourceLink, Stat
from .profiles import FACTS, SOURCES


def source(key: str) -> SourceLink:
    label, url = SOURCES[key]
    return SourceLink(label=label, url=url)


def _region(id, kind, label, x, y, w, h, description):
    return BoardRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h,
                       description=description)


def _bank(first: int, last: int):
    return L(
        standard=(
            f"Slots {first} to {last} of the cart. The drawing splits 30 "
            "slots into two banks of 15 so a cart that charges in turns can "
            "be shown; a cart that charges all at once lights both."
        ),
        novice=(
            f"Half of the cart: the shelves for laptops {first} to {last}. "
            "Some carts charge one half and then the other, so that the wall "
            "socket is never asked for too much at once."
        ),
        expert=f"Slots {first} to {last}; one of two banks of 15.",
    )


ANATOMY = LaptopAnatomy(
    id="dell-chromebook14",
    name="Dell Chromebook 14 and a charging cart, schematic",
    vendor="Dell Technologies",
    form_factor="14-inch clamshell, 336 x 236 x 23.55 mm, from 1.72 kg (Dell)",
    generation="Intel Processor N150, ChromeOS",
    year=2026,
    width=100,
    height=64,
    overview=L(
        standard=(
            "The Dell Chromebook 14 (CC14260) is the laptop Dell sells for "
            "classrooms: a 6 W Intel N150, a 3-cell 45 Wh pack and a 65 W "
            "USB-C adapter. A school buys it thirty at a time and charges it "
            "in a cart, so the twin draws the room as well as the laptop: "
            "one 120 V, 15 A wall circuit, a cart with two banks of 15 "
            "slots, and one laptop opened up. Dell publishes no battery-life "
            "figure for it, so the day it runs here is the twin's estimate."
        ),
        novice=(
            "This is a laptop Dell makes for schools. It has a small, cool "
            "processor, a battery that holds 45 watt-hours of energy and a "
            "65 watt charger. A school does not buy one of these. It buys a "
            "class set of thirty and keeps them in a cart that charges them "
            "all from one wall socket. So this drawing shows the wall "
            "socket and the cart on the left, and the inside of one laptop "
            "on the right. Dell does not say how long the battery lasts, so "
            "the school day shown here is a careful guess."
        ),
        plain=(
            "A school laptop with a 45 Wh battery and a 65 W charger. "
            "Schools buy it in sets of 30 and charge it in a cart on one "
            "wall socket. The drawing shows the socket, the cart and one "
            "laptop. The day's power figures are estimates, because Dell "
            "publishes no battery life for it."
        ),
        technical=(
            "CC14260: Intel N150 (6 W), 3-cell 45 Wh, 65 W USB-C PD, 14-inch "
            "FHD+ TN, LPDDR5, eMMC or UFS. Modelled with its fleet context: "
            "a 30-slot cart in two banks on a 120 V, 15 A branch circuit "
            "held to 80 percent. No runtime claim is published; loads are "
            "estimated."
        ),
        expert=(
            "CC14260: N150 6 W, 45 Wh, 65 W PD. 30-slot cart, 2 x 15, on "
            "120 V 15 A at 80%. Loads estimated."
        ),
    ),
    regions=[
        _region("outlet", "outlet", "Wall circuit", 2, 4, 20, 10, L(
            standard=(
                "One classroom circuit: 120 V behind a 15 A breaker, 1,800 "
                "W at its rating. US practice holds a load like a cart to "
                "80 percent of that, 12 A or 1,440 W. The circuit is an "
                "input to the twin, not a fact about any school."
            ),
            novice=(
                "The wall socket and the wiring behind it. In the United "
                "States an ordinary circuit is protected by a 15 amp "
                "breaker, a switch that turns the power off if too much is "
                "drawn. Good practice is to use only four fifths of that "
                "for something left plugged in, which is 1,440 watts."
            ),
            expert="120 V, 15 A: 1,800 W rated, 1,440 W at 80%. An input.",
        )),
        _region("cart-strip", "power", "Cart", 2, 18, 20, 8, L(
            standard=(
                "The cart's power strip: one plug to the wall, 30 outlets "
                "inside, and in some carts a timer that feeds one bank at a "
                "time. No cart product is modelled; Dell's page names none."
            ),
            novice=(
                "The trolley the laptops are kept in. Inside it is a long "
                "row of sockets, one for each laptop's charger, and a "
                "single cable that goes to the wall. Some carts switch the "
                "power between halves on a timer."
            ),
            expert="30 outlets on one plug; optional bank sequencing. Generic.",
        )),
        _region("bank-a", "chassis", "Bank A", 2, 30, 20, 14, _bank(1, 15)),
        _region("bank-b", "chassis", "Bank B", 2, 47, 20, 14, _bank(16, 30)),
        _region("adapter", "power", "65 W adapter", 27, 4, 14, 10, L(
            standard=(
                "Dell's 65 W USB-C AC adapter, one per laptop. The twin "
                "takes it as 90 percent efficient, an estimate, so 42.1 W "
                "at the wall becomes 37.9 W at the plug on ExpressCharge."
            ),
            novice=(
                "The charger that comes with each laptop. It turns mains "
                "electricity into the low voltage a laptop uses and can "
                "supply up to 65 watts. About a tenth of what it takes "
                "from the wall is lost as warmth, by this twin's guess."
            ),
            expert="65 W USB-C (Dell); 0.90 efficiency assumed.",
        )),
        _region("usbc", "io", "USB-C", 27, 18, 14, 8, L(
            standard=(
                "Two USB 3.2 Gen 1 Type-C ports with DisplayPort Alt Mode "
                "and Power Delivery. Either one takes the charger. The "
                "laptop also has one USB-A port and a headset jack."
            ),
            novice=(
                "The small oval sockets on the side. The charger plugs "
                "into either of them, and they also carry data and can "
                "drive a monitor."
            ),
            expert="2 x USB-C 5 Gbps, DP Alt Mode, PD; 1 x USB-A; headset.",
        )),
        _region("charger", "power", "Charger", 27, 30, 14, 8, L(
            standard=(
                "The charging circuit on the board. It sets how fast the "
                "pack fills: "
                + term("ExpressCharge", "Dell's fast-charging mode")
                + ", quoted as about 80 percent in an hour, and Boost, "
                "quoted as 35 percent in about 20 minutes. "
                "The twin takes 95 percent of what reaches it as stored, "
                "an estimate."
            ),
            novice=(
                "A small circuit inside the laptop that decides how fast "
                "the battery is filled. Dell's fast mode fills four fifths "
                "of the battery in about an hour. An even faster mode, "
                "Boost, fills the first third in about twenty minutes."
            ),
            expert="Charger IC: Express 36 W, Boost 47.25 W to 35%; 0.95 assumed.",
        )),
        _region("panel", "display", "Panel: 14-inch FHD+", 45, 4, 53, 10, L(
            standard=(
                "A 14-inch FHD+ (1920 x 1200) "
                + term(
                    "TN panel",
                    "a twisted-nematic LCD, the cheapest kind, with narrower "
                    "viewing angles than IPS",
                )
                + ", anti-glare and non-touch on the base build; two 8 GB "
                "builds add touch. Its power is not published; the twin's "
                "day folds it into each stretch's watts."
            ),
            novice=(
                "The screen. It measures 14 inches corner to corner and is "
                "an inexpensive kind of screen that looks best from "
                "straight in front. A light behind it is one of the "
                "biggest users of the battery."
            ),
            expert="14-inch 1920 x 1200 TN, anti-glare; touch on two builds.",
        )),
        _region("soc", "soc", "Intel N150", 45, 18, 16, 14, L(
            standard=(
                "Intel Processor N150: 4 cores, 4 threads, 6 MB cache, up "
                "to 3.60 GHz, 6 W, as Dell's option line gives it. Six "
                "watts is the processor's design power, not the laptop's "
                "draw."
            ),
            novice=(
                "The processor, the part that does the computing. It is a "
                "small one that uses about 6 watts when busy, which is why "
                "the battery can be modest."
            ),
            expert="N150: 4C/4T, 6 MB, 3.60 GHz, 6 W (Dell).",
        )),
        _region("memory", "memory", "LPDDR5", 64, 18, 15, 14, L(
            standard="4 GB of LPDDR5 at up to 6400 MT/s, integrated; 8 GB builds cost $100 more.",
            novice=(
                "The working memory, fixed to the board. The basic laptop "
                "has 4 gigabytes, and Dell sells versions with 8."
            ),
            expert="4 GB LPDDR5-6400 soldered; 8 GB optional.",
        )),
        _region("storage", "storage", "eMMC", 82, 18, 16, 6, L(
            standard=(
                "64 GB of "
                + term(
                    "eMMC",
                    "flash storage soldered to the board, slower and cheaper "
                    "than an SSD",
                )
                + "; one 8 GB build has 128 GB UFS."
            ),
            novice=(
                "The storage where files are kept. It holds 64 gigabytes "
                "and is a simple, inexpensive kind fixed to the board."
            ),
            expert="64 GB eMMC; 128 GB UFS optional.",
        )),
        _region("wifi", "wireless", "Wi-Fi", 82, 26, 16, 6, L(
            standard="Intel AX211, the wireless card on Dell's page. It is busy in lessons and on the call.",
            novice=(
                "The part that connects to the school's wireless network. "
                "It works hardest during a video call."
            ),
            expert="Intel AX211.",
        )),
        _region("battery", "battery", "Battery: 45 Wh", 45, 38, 53, 23, L(
            standard=(
                "Three cells, 45 Wh, ExpressCharge and ExpressCharge Boost "
                "capable. Dell also sells a Long lifecycle battery with a "
                "3-year warranty for $20 more and does not say what "
                "differs. Health here is an input: 100, 90 or 80 percent "
                "of 45 Wh."
            ),
            novice=(
                "The battery. It holds 45 watt-hours, enough to supply 45 "
                "watts for one hour or 4.5 watts for ten. A battery holds "
                "less as it ages. Dell sells a longer-lasting version for "
                "20 dollars more and does not explain what is different "
                "about it."
            ),
            expert="3-cell 45 Wh (Dell). Long-life option +$20, terms unpublished.",
        )),
    ],
    stats=[
        Stat(label="Processor (Dell)", value=FACTS["processor"]),
        Stat(label="Battery (Dell)", value=FACTS["battery"]),
        Stat(label="Adapter (Dell)", value=FACTS["adapter"]),
        Stat(label="Memory and storage (Dell)", value="4GB LPDDR5; 64GB eMMC"),
        Stat(label="Size and weight (Dell)", value=FACTS["size"]),
        Stat(label="Price (Dell)", value=FACTS["price"]),
        Stat(label="Battery life (Dell)", value="not published"),
    ],
    sources=[source("page"), source("charge-modes")],
)
