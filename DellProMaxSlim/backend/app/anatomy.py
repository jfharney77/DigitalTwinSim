"""The Dell Pro Max Slim drawn as a map of its three ceilings.

Data, not code. On the left, a side view with the cover off, stylised from the
owner's manual's major-components and system-board figures: the supply and
its three 12 V rails along the top, the processor under its cooler, the two
cooler sizes side by side, memory, drives, and the half-height card in its x16
slot. On the right, the box end on: 95 mm wide, and beside it a low-profile
card at 68.6 mm, to the same scale. Positions are illustrative; the widths of
the two end-view bars are not.
"""

from __future__ import annotations

from twinkit.flow import FlowPath

from .engine import (
    CARD_HEIGHT_MM,
    CHASSIS_WIDTH_MM,
    RAIL_AMPS,
    RATING_W,
    REST_W,
    SLOT_LIMIT_W,
    VR_EFFICIENCY,
    rail_cap_w,
)
from .leveling import L
from .models import SourceLink, Stat, TowerAnatomy, TowerRegion

#: Map units per millimetre of the end view.
_END_SCALE = 24.0 / CHASSIS_WIDTH_MM

_MANUAL = "https://www.jarcomputers.com/images/custom/docs/dell-pro-max-small-f0s1250-owners-manual-en-us-1762903828.pdf"


def _r(id, kind, label, x, y, w, h, description) -> TowerRegion:
    return TowerRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


ANATOMY = TowerAnatomy(
    id="promax-slim",
    name="Dell Pro Max Slim · small-form-factor workstation",
    vendor="Dell Technologies",
    form_factor="Small form factor, 303.5 × 95.0 × 293.0 mm, 3.97 to 6.11 kg",
    generation="Intel Core Ultra 200S (Series 2) on the Intel W880 chipset",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is a slim desktop workstation: a box only 95 millimetres wide, about the width of a "
            "hand, holding the same family of processors as Dell's full-size tower. Its power supply is "
            "rated for 360 watts, but that number is not what you run into first. Three smaller limits "
            "come before it. The graphics card has to be a short card that takes all its power from the "
            "slot it plugs into, which gives at most 75 watts. The metal cooler on the processor comes in "
            "a 65 watt and a 125 watt size, and it decides how much power the processor can keep using "
            "over a long job. And the supply hands out power along separate lines, called rails, and one "
            "line can carry less than the processor would like to take in a sprint. The drawing shows all "
            "three, and the story counts how many of the builds Dell offers ask the slot for more than it "
            "can give. The answer is meant to be none."
        ),
        plain=(
            "The Dell Pro Max Slim (FCS1250) is Dell's small-form-factor workstation: Intel Core Ultra "
            "200S processors up to the 285K, one half-height x16 slot, two other low-profile slots and a "
            "360 W supply. Its limits are not the supply's total. The slot picks the card (75 W, "
            "half-height). The cooler, 65 W or 125 W, picks the watts the processor can hold for hours. "
            "And the supply's 12 V output is split into rails of 18 A, 18 A and 13 A, so a processor fed "
            "from one 18 A rail can take about 194 W, short of its 250 W turbo figure. Dell does not say "
            "which rail feeds the processor, so the twin lets you choose."
        ),
        standard=(
            "The Dell Pro Max Slim (model FCS1250) is a 95 mm-wide workstation with the Tower T2's "
            "processor family, one half-height PCIe Gen4 x16 slot and, on the US configurator, one 360 W "
            "80 PLUS Platinum supply. The one idea is three ceilings that are not the supply's total. The "
            "slot picks the card: every graphics option is a half-height card with no power cable, so "
            "75 W bounds it. The cooler picks the sustained watts: Dell sells a 65 W and a 125 W CPU air "
            "cooler for the same socket. And the rails may cap the turbo: the owner's manual gives the "
            "360 W unit 18 A, 18 A and 13 A on three 12 V rails, and one 18 A rail through a 90% "
            "regulator is 194.4 W at the socket against Intel's 250 W for the 285K. The system board has "
            "two 4-pin processor connectors (ATX CPU1 and CPU2); whether they sit on one rail or two is "
            "not published, so it is a setting here. The total is tight too: 250 + 70 + 90 is 410 W, "
            "50 W over the rating, so either Dell caps the processor in this chassis or the rest draws "
            "far less than the Tower T2's allowance. Dell's pages do not say which."
        ),
        technical=(
            "FCS1250: 303.5 × 95 × 293 mm, W880, Core Ultra 200S, 4 UDIMM, HH Gen4 x16 + HH Gen3 x4 and "
            "x1, 360 W Platinum (12VA 18 A, 12VB 18 A, 12VC 13 A; 260 W Bronze in the manual). Ledger: dc "
            "= cpu + gpu + rest (90 W, estimate, VR loss inside it) <= 360. CPU ceiling = min(Intel "
            "turbo, rail cap at eta 0.90, 360 - gpu - rest); sustained adds cooler and base power. CPU "
            "connectors: ATX CPU1/CPU2, rail mapping unpublished. Per-cooler PL1/PL2 unpublished."
        ),
        expert=(
            "FCS1250. Card: HH, slot-fed, <= 75 W. CPU sustained = cooler. Burst = one 18 A rail 194.4 W "
            "or, split, the 360 W total (200 W at full card)."
        ),
    ),
    regions=[
        _r("ac-inlet", "wall", "AC inlet", 2, 2, 9, 8, L(
            standard="Mains in, 90 to 264 V. The manual gives the 360 W supply a maximum input of 5 A.",
            novice="Where the mains lead plugs in. The supply can draw at most 5 amps from the wall.",
        )),
        _r("psu", "supply", "360 W Platinum supply", 13, 2, 37, 8, L(
            standard=(
                "One 360 W 80 PLUS Platinum supply. Dell's US configurator sells it with or without a "
                "system fan; the owner's manual also lists a 260 W Bronze unit that the configurator did "
                "not show."
            ),
            novice=(
                "The power supply, rated to give up to 360 watts to everything inside. It can be ordered "
                "with or without an extra fan for the case."
            ),
        )),
        _r("sys-fan", "cooling", "System fan", 52, 2, 13, 8, L(
            standard=(
                "The chassis fan of the 'with system fan' supply option. The 'no system fan' option "
                "leaves this space without one; Dell's pages do not say which builds require it."
            ),
            novice="An extra fan that moves air through the case. Some versions are sold without it.",
        )),
        _r("rail-12va", "rail", "12VA · 18 A", 13, 12, 11.5, 4, L(
            standard=(
                f"A 12 V rail limited to {RAIL_AMPS} A, 216 W. In the one-rail setting it feeds the "
                f"processor's regulator, which at {VR_EFFICIENCY:.0%} efficiency can then give the "
                f"processor {rail_cap_w('one-rail'):g} W. That assignment is an assumption."
            ),
            novice=(
                "One of the supply's three output lines. It can carry 18 amps, or 216 watts. This page "
                "assumes it is the line that feeds the processor; Dell does not say."
            ),
        )),
        _r("rail-12vb", "rail", "12VB · 18 A", 25.5, 12, 11.5, 4, L(
            standard=(
                "The second 18 A rail. In the two-rail setting it carries half the processor's current "
                f"and the rail cap rises to {rail_cap_w('two-rail'):g} W, which no longer binds."
            ),
            novice=(
                "The second output line. If the processor is fed by two lines instead of one, this is "
                "the other, and then the lines stop being the limit."
            ),
        )),
        _r("rail-12vc", "rail", "12VC · 13 A", 38, 12, 11, 4, L(
            standard=(
                "The third rail, 13 A or 156 W. Which parts it serves is not published; the twin assigns "
                "no load to it."
            ),
            novice="The smallest of the three output lines, 13 amps. Dell does not say what it powers.",
        )),
        _r("cooler-125", "cooling", "125 W cooler", 3, 19, 19, 11, L(
            standard=(
                "Dell's '125W CPU Air Cooler', an extra $70 on the US page the twin's spec read. It is the "
                "one the drawn build uses, and it sets how many watts the processor can hold."
            ),
            novice=(
                "The bigger of the two processor coolers. It can carry away 125 watts of heat for as long "
                "as needed."
            ),
        )),
        _r("cooler-65", "cooling", "65 W cooler", 27, 19, 14, 7, L(
            standard=(
                "Dell's '65W CPU Air Cooler', the smaller heatsink for the same socket. A 125 W processor "
                "on it is held near 65 W once the heatsink is warm. Which processors Dell allows with it "
                "is not published."
            ),
            novice=(
                "The smaller cooler. With it, even a processor labelled 125 watts ends up running at about "
                "65 watts on a long job."
            ),
        )),
        _r("cpu", "cpu", "Core Ultra 9 285K", 3, 31, 19, 10, L(
            standard=(
                "Intel Core Ultra 9 285K: 125 W base power, 250 W maximum turbo power (Intel's figures). "
                "The other eight processors Dell lists range from 65 W parts to the 265K."
            ),
            novice=(
                "The processor. Its everyday rating is 125 watts, and for short bursts Intel allows it "
                "250 watts."
            ),
        )),
        _r("ddr5", "memory", "DDR5", 27, 28, 10, 13, L(
            standard=(
                "Four UDIMM slots, up to 128 GB of DDR5. The manual gives 5600 MT/s for one DIMM per "
                "channel and 4400 MT/s for four 32 GB modules."
            ),
            novice="The memory, in up to four slots. Filling all four makes it run a little slower.",
        )),
        _r("nvme", "storage", "M.2 NVMe", 52, 20, 13, 7, L(
            standard="M.2 solid-state drives on the system board; the manual also lists SATA drive bays.",
            novice="The solid-state drives that hold the operating system and files.",
        )),
        _r("board", "board", "Board and drives", 52, 34, 13, 13, L(
            standard=(
                f"Chipset, drives, ports and fans: the rest, given {REST_W} W (an estimate taken from the "
                "Tower T2 twin, read as including the processor regulator's losses). The board is fed by "
                "one 6-pin connector; which rail that is on is not published."
            ),
            novice=(
                f"Everything else: the circuit board, drives, ports and fans. This page guesses {REST_W} "
                "watts for all of it."
            ),
        )),
        _r("gpu", "gpu", "Half-height card · 70 W", 3, 43, 38, 8, L(
            standard=(
                "A half-height card: the drawn build has the RTX PRO 4000 Blackwell SFF Edition (70 W, "
                "NVIDIA's figure). No option takes a power cable, so the card's whole draw comes through "
                "the slot."
            ),
            novice=(
                "A short graphics card. It has no power cable of its own; everything it uses comes "
                "through the slot."
            ),
        )),
        _r("pcie-slot", "slot", "x16 slot · 75 W", 3, 52.5, 38, 3.5, L(
            standard=(
                f"The half-height Gen4 x16 slot. A x16 slot delivers at most {SLOT_LIMIT_W} W, and here "
                "that is the whole of the card's supply."
            ),
            novice=f"The socket the graphics card plugs into. It can deliver at most {SLOT_LIMIT_W} watts.",
        )),
        _r("pcie-other", "slot", "x4 and x1 slots", 3, 57.5, 30, 3.5, L(
            standard="A half-height Gen3 x4 slot and a half-height Gen3 x1 slot, for network or other cards.",
            novice="Two smaller sockets for other add-in cards, such as a network card.",
        )),
        _r("chassis-width", "chassis", "Box, end on: 95 mm", 72, 20,
           round(CHASSIS_WIDTH_MM * _END_SCALE, 2), 9, L(
               standard=(
                   "The chassis is 95 mm wide. That is why the cards are half-height and the coolers low: "
                   "the box's smallest dimension sets what fits, before any watt does."
               ),
               novice="Seen from the end, the whole computer is 95 millimetres wide.",
           )),
        _r("card-height", "chassis", "Card: 68.6 mm", 72, 31,
           round(CARD_HEIGHT_MM * _END_SCALE, 2), 9, L(
               standard=(
                   "A low-profile card is 68.6 mm (2.7 in, NVIDIA's figure) tall and stands across the "
                   "95 mm width. A full-height card would not."
               ),
               novice="The short graphics card, drawn to the same scale: it just fits across the box.",
           )),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Max Slim (FCS1250)"),
        Stat(label="Size", value="303.5 × 95.0 × 293.0 mm, 3.97 to 6.11 kg"),
        Stat(label="Processor", value="Intel Core Ultra 200S, up to Core Ultra 9 285K (125 W base, 250 W turbo)"),
        Stat(label="Coolers", value="65W CPU Air Cooler or 125W CPU Air Cooler"),
        Stat(label="Graphics", value="RTX A400, RTX A1000, RTX PRO 2000, RTX PRO 4000 Blackwell SFF, Radeon Pro W7400"),
        Stat(label="Slots", value="1 half-height Gen4 x16; 1 half-height Gen3 x4; 1 half-height Gen3 x1"),
        Stat(label="Memory", value="4 DDR5 UDIMMs, up to 128 GB, up to 5600 MT/s"),
        Stat(label="Supply", value=f"{RATING_W} W 80 PLUS Platinum; rails 18 / 18 / 13 A (260 W Bronze also in the manual)"),
        Stat(label="Board power connectors", value="ATX CPU1 and CPU2 (4-pin each), ATX SYS (6-pin)"),
        Stat(label="Not published", value="Which rail feeds the processor; processor limits per cooler"),
    ],
    sources=[
        SourceLink(label="Dell Pro Max Slim FCS1250 Owner's Manual, Rev. A00 (March 2025), third-party mirror: dimensions, rails, connectors, slots, processors", url=_MANUAL),
        SourceLink(label="Dell — Pro Max Slim (FCS1250) US product page: processors, coolers, graphics, slots (read for the twin's spec on 2026-12-10, not reopened)", url="https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-slim-desktop/spd/dell-pro-max-fcs1250-slim-desktop/xcto_fcs1250_usx"),
        SourceLink(label="Intel — Core Ultra 200S desktop processors brief (base and maximum turbo power)", url="https://www.intel.com/content/www/us/en/products/docs/processors/core-ultra/core-ultra-desktop-processors-series-2-brief.html"),
        SourceLink(label="Intel — Core Ultra 200S datasheet, Package Power Control (PL1, PL2, Tau)", url="https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/package-power-control/"),
        SourceLink(label="NVIDIA — professional desktop GPUs (maximum power and card height)", url="https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/"),
        SourceLink(label="AMD — Radeon Pro W7400 (55 W, from a search summary; the page did not answer)", url="https://www.amd.com/en/products/graphics/workstations/radeon-pro/w7400.html"),
    ],
)


BUDGET_INTRO_TITLE = L(
    novice="Three limits you meet before the 360 watts",
    standard="Three ceilings that are not the supply's total: the slot, the cooler and the rail",
    expert="FCS1250 ceilings: slot, cooler, rail",
)

BUDGET_INTRO = L(
    novice=(
        "Follow a slim workstation from dark through hours of rendering. At every step the page adds up "
        "what the parts draw, out of the 360 watts the supply can give, and says what is holding the "
        "processor back. Change the cooler or the way the processor is fed and watch that answer change. "
        "Where Dell has not published something, the page says so instead of guessing."
    ),
    standard=(
        "The build is a Core Ultra 9 285K, an RTX PRO 4000 Blackwell SFF Edition and Dell's 360 W supply. "
        "Every step keeps one sum, processor plus card plus rest against 360 W, and names the ceiling on "
        "the processor. The two settings change it: the cooler decides the watts after hours, and the "
        "rail feed, which Dell does not publish, decides the burst. Card powers and rail currents are "
        "published; per-step watts, the 90 W rest and the regulator's efficiency are estimates."
    ),
    expert=(
        "285K + PRO 4000 SFF + 360 W. dc = cpu + gpu + rest; binding per step. Settings: cooler 65/125, "
        "CPU rail one/two."
    ),
)

# The same page with the manual's 260 W unit selected.
BUDGET_INTRO_TITLE_SMALL = L(
    novice="On the smaller supply, the 260 watts is the limit you meet first",
    standard="On the 260 W unit the label does bind: the supply's total is the first ceiling",
    expert="FCS1250 on 260 W: total binds first",
)

BUDGET_INTRO_SMALL = L(
    novice=(
        "The same computer with the smaller 260 watt supply. Take away 70 watts for the graphics card and "
        "a guessed 90 for everything else, and the processor is left with 100, less than its everyday "
        "rating. The sprint at the start of a job is what you lose. This supply was not on the US "
        "configurator."
    ),
    standard=(
        "The same build on the manual's 260 W Bronze unit, which is not on the US configurator. 260 less "
        "70 W for the card and 90 W for everything else leaves the processor 100 W, at the burst and "
        "hours later, on either rail feed. The 90 W is an estimate and sets that figure directly; the "
        "table below shows 70 and 110 W too."
    ),
    expert="260 - 70 - 90 = 100 W CPU. Turbo goes; 65 W base parts survive. 90 W is an estimate.",
)


# --- Flow paths -------------------------------------------------------------
_R = {r.id: r for r in ANATOMY.regions}
_POWER = dict(kind="power", unit="W")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(id="wall", label="AC from the wall", rate_field="wall_watts", **_POWER,
             points=[(_R["ac-inlet"].x + _R["ac-inlet"].w, 8.5), (_R["psu"].x, 8.5)]),
    FlowPath(id="to-cpu", label="Power to the processor", rate_field="cpu_watts", **_POWER,
             points=[(24, _R["rail-12va"].y + _R["rail-12va"].h), (24, 36), (_R["cpu"].x + _R["cpu"].w, 36)]),
    FlowPath(id="to-gpu", label="Power to the card, through the slot", rate_field="gpu_watts", **_POWER,
             points=[(5, _R["pcie-slot"].y), (5, _R["gpu"].y + _R["gpu"].h - 1.5)]),
    FlowPath(id="to-rest", label="Power to everything else", rate_field="rest_watts", **_POWER,
             points=[(50.5, _R["psu"].y + _R["psu"].h), (50.5, 40), (_R["board"].x, 40)]),
]})
