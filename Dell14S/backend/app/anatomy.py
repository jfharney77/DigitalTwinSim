"""A schematic of a Dell 14S or 16S, as data.

The blocks are the things a laptop needs and Dell's pages name; where they sit
is the twin's drawing, not a board layout, and nothing here was taken from a
teardown. One map serves both sizes. The one thing it is drawn to say: the
battery is the biggest block and is the same 70 Wh on both machines.
"""

from __future__ import annotations

from .compare import source
from .leveling import L
from .models import BoardRegion, LaptopAnatomy, Stat


def _region(id, kind, label, x, y, w, h, description):
    return BoardRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h,
                       description=description)


_SPEAKER = L(
    standard="A speaker. Dell's blog says the speakers are Dolby Atmos tuned.",
    novice=(
        "One of the speakers. Dell says the sound is tuned with a system "
        "called Dolby Atmos. It uses a little power when a film plays."
    ),
    expert="Speaker; Dolby Atmos tuned (blog).",
)

ANATOMY = LaptopAnatomy(
    id="dell14s-16s",
    name="Dell 14S and 16S, schematic",
    vendor="Dell Technologies",
    form_factor="14-inch and 16-inch clamshells, 15.4 mm (Dell)",
    generation="Intel Core Ultra Series 3; AMD Ryzen AI 400 configurations also offered",
    year=2026,
    width=100,
    height=64,
    overview=L(
        standard=(
            "Two laptops launched on 14 May 2026 with the same 3-cell 70 Wh "
            "battery. Dell quotes three battery times for each. Because the "
            "energy is fixed, every one of those times is an average power: "
            "70 Wh divided by the hours, from 1.79 W to 5.00 W. The drawing "
            "is a schematic of either machine, not a board layout."
        ),
        novice=(
            "These are two new Dell laptops, one with a 14-inch screen and "
            "one with a 16-inch screen. Both have a battery that holds the "
            "same amount of energy, 70 watt-hours. Dell gives three different "
            "battery times for each laptop, from 14 hours to 39. Since the "
            "battery is the same, a longer time only means less power used "
            "each hour. This drawing shows the main parts and is not an "
            "exact picture of the inside."
        ),
        expert=(
            "DS14260 and DS16260, one 70 Wh pack, six claims = six average "
            "draws (1.79 to 5.00 W). Schematic."
        ),
    ),
    regions=[
        _region("panel", "display", "Panel: 14-inch or 16-inch", 14, 2, 72, 10, L(
            standard=(
                "FHD+ LCD or OLED, or QHD+ on the 16S. A backlit LCD draws by "
                "its area and brightness whatever it shows; an OLED draws "
                "more for a white page than a dark film. The watts this twin "
                "gives it are estimates."
            ),
            novice=(
                "The screen. There are two kinds. An LCD has a light behind "
                "it, so it uses the same power whatever picture is on it. An "
                "OLED makes its own light in each dot, so a white page costs "
                "more than a dark scene. How many watts either uses is this "
                "twin's guess."
            ),
            expert="LCD: area x nits. OLED: also picture level. Coefficients estimated.",
        )),
        _region("soc", "soc", "Core Ultra", 32, 16, 20, 16, L(
            standard=(
                "The processor. Dell's claims name three: the Core Ultra 5 "
                "322, Core Ultra 7 355 and Core Ultra 9 386H. Which one is "
                "inside changes what a claim means."
            ),
            novice=(
                "The processor, the part that does the computing. Dell tested "
                "its battery times with three different ones, so two battery "
                "times are not always a fair comparison."
            ),
            expert="322, 355 or 386H, per claim footnote.",
        )),
        _region("memory", "memory", "LPDDR5X", 55, 16, 12, 16, L(
            standard=(
                "LPDDR5X soldered to the board; the claims were tested with "
                "16 GB, and one with 32 GB."
            ),
            novice=(
                "The working memory. It is fixed in place and cannot be "
                "upgraded. Dell's tests used 16 gigabytes, except one that "
                "used 32."
            ),
            expert="Onboard LPDDR5X; 16 GB in five claims, 32 GB in one.",
        )),
        _region("ssd", "storage", "SSD", 70, 16, 14, 7, L(
            standard="The solid-state drive: 512 GB or 1 TB in Dell's test configurations.",
            novice=(
                "The storage drive where files are kept. Dell tested with "
                "drives of 512 gigabytes and 1 terabyte."
            ),
            expert="SSD, 512 GB or 1 TB in the footnotes.",
        )),
        _region("wifi", "wireless", "Wi-Fi", 70, 25, 14, 7, L(
            standard="The wireless module. It was on in all six tests and carries the streamed film.",
            novice=(
                "The part that connects to the internet without a cable. Dell "
                "left it switched on for every battery test."
            ),
            expert="Wireless on in all six tests.",
        )),
        _region("fan", "cooling", "Fan", 14, 16, 15, 16, L(
            standard="Cooling. How many fans there are was not read, so one block is drawn.",
            novice=(
                "A fan that carries heat away when the laptop works hard. The "
                "pages read for this twin do not say how many there are."
            ),
            expert="Fan count unread.",
        )),
        _region("ports-thunderbolt", "io", "Thunderbolt 4", 2, 16, 9, 20, L(
            standard=(
                "Two Thunderbolt 4 ports at 40 Gbps with Power Delivery and "
                "DisplayPort 2.1, on both machines. Charging comes in here."
            ),
            novice=(
                "Two fast USB-C sockets of the Thunderbolt 4 kind. They move "
                "data, drive a monitor and charge the laptop."
            ),
            expert="2 x TB4, PD, DP 2.1.",
        )),
        _region("ports-usb", "io", "USB, HDMI", 89, 16, 9, 20, L(
            standard="HDMI 2.1, two USB 3.2 Gen 1 ports and a headset jack.",
            novice=(
                "Sockets for a television or monitor cable, two ordinary USB "
                "devices and a headset."
            ),
            expert="HDMI 2.1, 2 x USB 3.2 Gen 1, headset.",
        )),
        _region("ec", "power", "EC", 34, 34, 16, 5, L(
            standard="The embedded controller: it watches the lid and the pack and runs charging.",
            novice=(
                "A tiny always-on chip that notices the lid opening, keeps "
                "count of the battery and manages charging."
            ),
            expert="EC: lid, pack, charge.",
        )),
        _region("battery", "battery", "Battery: 70 Wh, both sizes", 16, 41, 68, 21, L(
            standard=(
                "Three cells, 70 Wh, on the 14S and the 16S alike. It is the "
                "numerator of every claim."
            ),
            novice=(
                "The battery. It holds 70 watt-hours on both laptops, enough "
                "to supply one watt for seventy hours, or seventy watts for "
                "one."
            ),
            expert="3-cell 70 Wh, both.",
        )),
        _region("speaker-left", "audio", "Speaker", 2, 42, 11, 18, _SPEAKER),
        _region("speaker-right", "audio", "Speaker", 87, 42, 11, 18, _SPEAKER),
    ],
    stats=[
        Stat(label="Battery (Dell)", value="3-cell, 70 Wh, both sizes"),
        Stat(label="Dell's claims, 14S", value="24 h productivity, 18 h streaming, 39 h local video"),
        Stat(label="Dell's claims, 16S", value="14 h productivity, 26 h streaming, 29 h local video"),
        Stat(label="Weight (Dell)", value="14S from 1.49 kg, 16S from 1.79 kg"),
        Stat(label="Ports (Dell)", value="2 x Thunderbolt 4, HDMI 2.1, 2 x USB 3.2 Gen 1"),
    ],
    sources=[source("blog"), source("page-14s"), source("page-16s")],
)

DAY_INTRO_TITLE = L(
    standard="A battery-life figure is a wattage",
    novice="Battery hours are just another way of saying watts",
    expert="Six claims, one pack",
)

DAY_INTRO = L(
    standard=(
        "Pick a laptop, a processor, a screen and a brightness, then follow a "
        "day unplugged. Where Dell tested that machine and processor, the "
        "draw at 150 nits on an LCD is Dell's claim turned into watts. "
        "Everything else is the twin's estimate and is labelled. The ledger "
        "always adds up to 70 Wh."
    ),
    novice=(
        "Choose a laptop and how it is fitted out, then watch one day on "
        "battery. Some of the power numbers come from Dell's battery times, "
        "by sharing the battery out over the hours. The others are this "
        "twin's guesses, and each step says which. What is used plus what is "
        "left is always 70 watt-hours."
    ),
    expert="Config picker; claim-derived, borrowed or estimated per step; 70 Wh ledger.",
)
