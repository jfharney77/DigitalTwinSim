"""The Dell Pro Tower drawn as a power map.

Data, not code. On the left, a side view with the cover off, stylised from
Dell's slot and bay list: the supply along the top (drawn in proportion to its
rating, so the 360 W block is twice the 180 W one), the processor under its
cooler, two DIMM slots, the M.2 drive, the 3.5-inch and optical bays, and the
three full-height Gen3 slots with a card in the x16. On the right, the tower
from the front, 154 mm by 324.3 mm, to scale. Positions on the left are
illustrative; the front view's proportions are not.

The map is drawn for the default order; ``engine.region_overrides`` renames
the supply, processor and card blocks for any other.
"""

from __future__ import annotations

from twinkit.flow import FlowPath

from . import budget as b
from .engine import PSU_UNITS_PER_WATT, region_overrides
from .leveling import L
from .models import SourceLink, Stat, TowerAnatomy, TowerRegion

HEIGHT_MM, WIDTH_MM, DEPTH_MM = 324.30, 154.00, 293.00
VOLUME_L = 14.6

#: Map units per millimetre of the front view.
_FRONT_SCALE = 0.17

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/desktop-computers/spd/dellprotowerqct1250"
UK_PAGE = "https://www.dell.com/en-uk/shop/desktop-computers/dell-pro-tower-desktop/spd/dell-pro-qct1250-desktop"
BROCHURE = "https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-tower-product-brochure-intel.pdf"
BROCHURE_MIRROR = "https://www.cbismb.com/topic/2025/0422/pdf/dell-pro-tower.pdf"
NVIDIA_A400 = "https://www.nvidia.com/en-us/products/workstations/rtx-a400/"
NVIDIA_5060 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/"
AMD_7400 = "https://www.amd.com/en/products/graphics/desktops/radeon/7000-series/amd-radeon-rx-7400.html"
EIGHTY_PLUS = "https://www.clearesult.com/80plus/80plus-psu-ratings-explained"

_O = {o.id: o for o in region_overrides(b.DEFAULT_CPU, b.DEFAULT_CARD, b.DEFAULT_SUPPLY)}
_ALLOW = b.card_allowance_w(b.DEFAULT_CPU, b.DEFAULT_SUPPLY)
_ALLOW_BIG = b.card_allowance_w(b.DEFAULT_CPU, b.LARGE)
_BIG = b.CARDS["rtx-5060"]


def _r(id, kind, label, x, y, w, h, description) -> TowerRegion:
    return TowerRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


ANATOMY = TowerAnatomy(
    id="pro-tower",
    name="Dell Pro Tower · business tower desktop",
    vendor="Dell Technologies",
    form_factor=f"Tower, {HEIGHT_MM:g} × {WIDTH_MM:g} × {DEPTH_MM:g} mm, {VOLUME_L} L, 5.44 to 6.78 kg",
    generation="Intel Core (14th Gen) or Core Ultra (Series 2), 65 W class",
    year=2025,
    width=100,
    height=62,
    overview=L(
        novice=(
            "This is Dell's ordinary business tower, the kind of computer that sits under an office desk. "
            "When you order one you pick a power supply, the box inside that turns mains electricity into "
            "the low voltages the parts use. Dell sells two: one rated for 180 watts and one for 360. The "
            "processor is a 65 watt part either way. So the supply you pick does two other jobs. First, it "
            "decides which graphics card the computer can carry: after the processor and everything else, "
            f"the smaller supply has about {_ALLOW:g} watts left for a card, and one of the cards needs "
            f"{_BIG.dc_watts:g}. Second, the two supplies waste different amounts of power as heat while "
            "doing the same work, which is what the words Bronze and Platinum on them describe. This page "
            "adds up an order, lets the supply accept or refuse it, and then shows the heat."
        ),
        plain=(
            "The Dell Pro Tower (QCT1250) is Dell's mainstream business tower. It is sold with a 180 W "
            "Bronze or a 360 W Platinum internal supply, 65 W processors either way, and a short list of "
            "graphics cards. The supply decides two things: which card fits, because the 180 W supply "
            f"leaves about {_ALLOW:g} W for a card and the 360 W one about {_ALLOW_BIG:g} W, and how much "
            "of the wall's power is lost as heat inside the supply. The twin adds up an order from its "
            "parts, refuses one the supply cannot carry, and shows wall watts and supply heat at each "
            "stage of use."
        ),
        standard=(
            "The Dell Pro Tower (model QCT1250) is a 14.6-litre business tower with two DIMM slots, one "
            "full-height Gen3 x16 slot, two Gen3 x1 slots and a choice of two internal supplies: 180 W "
            "80 PLUS Bronze or 360 W 80 PLUS Platinum. The one idea is that the supply is the option that "
            "decides the rest. With the processor at its 65 W base power and an estimated 35 W for board, "
            f"memory, drive and fans, the 180 W supply leaves {_ALLOW:g} W for a card. The three cards on "
            "Dell's US configurator on 2026-12-19 are 32 (an estimate), 50 and 55 W and fit; a 145 W "
            "GeForce RTX 5060, named in Dell's brochure as read on 2026-12-13 and not on that "
            "configurator, fits only on 360 W. The second lesson is the supply's own heat: at the same DC load the Platinum unit "
            "takes less from the wall. Dell publishes no card wattage, no efficiency curve and no rule "
            "for which card needs which supply; those are makers' figures, 80 PLUS minimums and this "
            "twin's sum, and each is labelled."
        ),
        technical=(
            "QCT1250: 324.3 × 154 × 293 mm, 14.6 L, Q670/Q870, 65 W Core or Core Ultra, 2 UDIMM (64 GB), "
            "FH Gen3 x16 + 2 × FH Gen3 x1, M.2 2230/2280, 3.5-inch SATA bay, slim ODD bay, 180 W Bronze or "
            "360 W Platinum. Rule: planned DC = cpu (base power) + card (board power) + 35 W (estimate) <= "
            f"rating. Card allowance {_ALLOW:g} W on 180, {_ALLOW_BIG:g} W on 360. Wall = DC / eta on the "
            "80 PLUS 115 V minimums, linear between points; below 20% load eta is an estimate."
        ),
        expert=(
            f"QCT1250. 180 W Bronze: {_ALLOW:g} W for a card. 360 W Platinum: {_ALLOW_BIG:g} W. Heat = "
            "DC (1/eta - 1), 80 PLUS minimums."
        ),
    ),
    regions=[
        _r("ac-inlet", "wall", "AC inlet", 2, 2, 9, 8, L(
            standard=(
                "Mains in through a C13 power cord; Dell's US cord is rated 125 V, 13 A. The wall watts on "
                "this page are computed on the 80 PLUS 115 V row."
            ),
            novice="Where the mains lead plugs in. Everything the computer uses comes through here.",
        )),
        _r("psu", "supply", _O["psu"].label, 13, 2, round(180 * PSU_UNITS_PER_WATT, 2), 8, L(
            standard=_O["psu"].description,
            novice=(
                "The power supply. It turns mains electricity into the low voltages the parts use, and "
                "loses some as heat while doing it. Dell sells this tower with a 180 watt or a 360 watt "
                "one; the block is drawn wider for the bigger one."
            ),
        )),
        _r("sys-fan", "cooling", "Chassis fan", 56, 2, 12, 8, L(
            standard=(
                "The chassis fan. Its power is inside the 25 W estimated for board, ports and fans. All "
                "the supply's heat and the parts' heat leaves the box as warm air."
            ),
            novice="A fan that pushes warm air out of the case.",
        )),
        _r("cpu-cooler", "cooling", "CPU cooler", 3, 14, 19, 7, L(
            standard=(
                "The processor's air cooler. The processors this twin offers are 60 or 65 W parts, so the "
                "heat it has to move hardly changes with the order."
            ),
            novice="The metal heatsink and fan that sit on the processor and carry its heat away.",
        )),
        _r("cpu", "cpu", _O["cpu"].label, 3, 21.5, 19, 9, L(
            standard=_O["cpu"].description,
            novice=(
                "The processor, the chip that does the computing. Dell rates it at 65 watts, and this page "
                "counts it at that figure."
            ),
        )),
        _r("ddr5", "memory", "DDR5 × 2", 26, 14, 10, 16.5, L(
            standard=(
                "Two DDR5 UDIMM slots, up to 64 GB. Counted at 6 W for two modules under load, an estimate."
            ),
            novice="The memory, in two slots. This page guesses 6 watts for both.",
        )),
        _r("m2", "storage", "M.2 SSD", 40, 14, 13, 7, L(
            standard="One M.2 2230/2280 slot for an NVMe SSD. Counted at 4 W while writing, an estimate.",
            novice="The solid-state drive that holds Windows and your files.",
        )),
        _r("board", "board", "Board and ports", 40, 23.5, 13, 7, L(
            standard=(
                "System board, chipset, USB ports and the regulator that feeds the processor. With the fans "
                "it is counted at 25 W at full load, an estimate; Dell publishes no figure."
            ),
            novice="The main circuit board and its sockets. This page guesses 25 watts for it and the fans.",
        )),
        _r("hdd-bay", "storage", "3.5-inch bay", 56, 14, 12, 7, L(
            standard="One SATA 3.5-inch hard-drive bay. Empty in the orders this twin adds up.",
            novice="A space for a large hard drive. Left empty here.",
        )),
        _r("odd-bay", "storage", "Optical bay", 56, 23.5, 12, 7, L(
            standard="One slim optical-drive bay (SATA). Empty in the orders this twin adds up.",
            novice="A space for a DVD drive. Left empty here.",
        )),
        _r("gpu", "gpu", _O["gpu"].label, 3, 35, 50, 8, L(
            standard=_O["gpu"].description,
            novice=(
                "The graphics card, if one is ordered. A card that needs up to 75 watts takes all of it "
                "through the slot below; a bigger one also needs a cable from the supply."
            ),
        )),
        _r("pcie-x16", "slot", "x16 slot · Gen3", 3, 44, 50, 3.5, L(
            standard=(
                f"The full-height Gen3 PCIe x16 slot, where the graphics card goes. A slot delivers at most "
                f"{b.SLOT_LIMIT_W} W on its own; a card above that takes the rest through a cable."
            ),
            novice=f"The long socket the graphics card plugs into. It can deliver up to {b.SLOT_LIMIT_W} watts.",
        )),
        _r("pcie-x1-a", "slot", "x1 slot · Gen3", 3, 49.5, 30, 3.5, L(
            standard="A full-height Gen3 PCIe x1 slot, for a network, serial or USB card.",
            novice="A short socket for a small add-in card, such as a network card.",
        )),
        _r("pcie-x1-b", "slot", "x1 slot · Gen3", 3, 55, 30, 3.5, L(
            standard="The second full-height Gen3 PCIe x1 slot.",
            novice="A second short socket for a small add-in card.",
        )),
        _r("chassis-front", "chassis", "Front: 154 × 324 mm", 72, 3,
           round(WIDTH_MM * _FRONT_SCALE, 2), round(HEIGHT_MM * _FRONT_SCALE, 2), L(
               standard=(
                   f"The tower from the front, to scale: {WIDTH_MM:g} mm wide, {HEIGHT_MM:g} mm tall and "
                   f"{DEPTH_MM:g} mm deep, {VOLUME_L} litres. Both supplies go in the same box."
               ),
               novice=(
                   "The whole computer seen from the front, drawn to scale. It is about 15 centimetres wide "
                   "and 32 tall."
               ),
           )),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Tower (QCT1250)"),
        Stat(label="Size", value=f"{HEIGHT_MM:g} × {WIDTH_MM:g} × {DEPTH_MM:g} mm, {VOLUME_L} L, 5.44 to 6.78 kg"),
        Stat(label="Supplies", value="180 W Bronze or 360 W Platinum, internal"),
        Stat(label="Processors", value="Intel Core i3-14100 (60 W) to Core i7-14700 and Core Ultra 7 265 (65 W)"),
        Stat(label="Memory", value="2 DDR5 UDIMM slots, up to 64 GB"),
        Stat(label="Slots", value="1 full-height Gen3 PCIe x16; 2 full-height Gen3 PCIe x1"),
        Stat(label="Storage", value="1 M.2 2230/2280 SSD slot; 1 SATA 3.5-inch bay; 1 optical bay"),
        Stat(label="Cards on Dell's US configurator, 2026-12-19",
             value="Radeon RX 6300 2 GB, RTX A400 4 GB, Radeon RX 7400 8 GB"),
        Stat(label="Card in Dell's brochure, not on that configurator", value="GeForce RTX 5060 8 GB"),
        Stat(label="Not published by Dell",
             value="Card wattages; which card needs which supply; processor turbo limits; supply efficiency"),
    ],
    sources=[
        SourceLink(label="Dell — Pro Tower Desktop (QCT1250) US product page and configurator: processors, cards, the two supply options, ports, size and weight (read 2026-12-19)", url=PRODUCT_PAGE),
        SourceLink(label="Dell — Pro Tower Desktop (QCT1250) UK product page: the slot and bay list (read 2026-12-19)", url=UK_PAGE),
        SourceLink(label="Dell — Pro Tower product brochure (Intel): refused the request on 2026-12-19; its four-card list is quoted from a reading on 2026-12-13, not re-read", url=BROCHURE),
        SourceLink(label="Dell — Pro Tower brochure (Intel), v1 January 2025, reseller mirror: 180 W Bronze and 360 W Platinum, 14.6 L, processor wattages, Gen3 slots; this early edition lists only the RX 6300 for the Tower", url=BROCHURE_MIRROR),
        SourceLink(label="NVIDIA — RTX A400: maximum power 50 W", url=NVIDIA_A400),
        SourceLink(label="NVIDIA — GeForce RTX 5060: total graphics power 145 W, one PCIe 8-pin, required system power 550 W", url=NVIDIA_5060),
        SourceLink(label="AMD — Radeon RX 7400: typical board power 55 W, minimum PSU recommendation 450 W", url=AMD_7400),
        SourceLink(label="CLEAResult — 80 PLUS ratings: the Bronze and Platinum minimums at 115 V", url=EIGHTY_PLUS),
    ],
)


def intro(cpu: str = b.DEFAULT_CPU, card: str = b.DEFAULT_CARD,
          supply: str = b.DEFAULT_SUPPLY) -> tuple[str, str]:
    """The landing prose for one order: title and paragraph."""
    s, c, k = b.SUPPLIES[supply], b.CPUS[cpu], b.CARDS[card]
    planned = b.planned_dc_w(cpu, card)
    allow = b.card_allowance_w(cpu, supply)
    if b.fits(cpu, card, supply):
        title = L(
            novice=f"The {s.rated_w} watt supply decides which graphics card fits, and how much power turns to heat",
            standard=f"The supply picks the card: {allow:g} W for it on the {s.name} unit, and the supply's own heat",
            expert=f"QCT1250 on {s.rated_w} W: card allowance {allow:g} W",
        )
        body = L(
            novice=(
                f"This order is an {c.name}, {k.name if card == 'integrated' else 'the ' + k.name.split(',')[0]} "
                f"and the {s.name} supply. Step through it: first the parts are added up, then the supply "
                "accepts or refuses the total, then the computer is switched on and worked harder at each "
                "step. At every step you see what the parts use, what comes from the wall socket, and what "
                "the supply keeps as heat, beside the same numbers for the other supply. Change the card or "
                "the supply above to try another order."
            ),
            standard=(
                f"The order is {c.name}, {k.name.split(',')[0]} and the {s.name} supply: {planned:g} W at full load. Each "
                "step keeps one ledger, processor plus card plus board, memory and drive, against the "
                "rating, and shows wall watts and the heat left in the supply beside the other supply's. "
                "Supply ratings, grades and processor watts are Dell's; card watts are their makers' (the RX 6300's is an estimate); the "
                "35 W rest, the per-step shares and efficiency below 20% load are estimates."
            ),
            expert=(
                f"{cpu} + {card} on {s.rated_w} W: {planned:g} W planned. Ledger per step; wall and heat vs "
                "the other unit."
            ),
        )
    else:
        short = b.verdict(cpu, card, supply).short_by_w
        title = L(
            novice=f"This order asks the {s.rated_w} watt supply for more than it can give",
            standard=f"Refused: {planned:g} W asked of the {s.name} supply, {short:g} W short",
            expert=f"QCT1250 on {s.rated_w} W: {planned:g} W refused",
        )
        body = L(
            novice=(
                f"This order is an {c.name}, the {k.name.split(',')[0]} and the {s.name} supply. Added up, the parts need "
                f"{planned:g} watts and the supply is rated for {s.rated_w}. So the order is refused before "
                "anything is switched on, and the story stops after three steps. Pick the 360 watt supply "
                "or a smaller card above and it runs."
            ),
            standard=(
                f"{c.name} with the {k.name} is {planned:g} W at full load. The {s.name} supply leaves "
                f"{allow:g} W for a card and this one is {k.dc_watts:g} W, so the twin refuses the order and "
                "powers nothing on. The rule is the plain sum; Dell's own card-to-supply rule was not found. "
                "Choose the 360 W supply to see it run."
            ),
            expert=f"{cpu} + {card}: {planned:g} W > {s.rated_w} W. Refused; nothing powered.",
        )
    return title, body


# --- Flow paths -------------------------------------------------------------
_R = {r.id: r for r in ANATOMY.regions}
_POWER = dict(kind="power", unit="W")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(id="wall", label="AC from the wall", rate_field="wall_watts", **_POWER,
             points=[(_R["ac-inlet"].x + _R["ac-inlet"].w, 6), (_R["psu"].x, 6)]),
    FlowPath(id="to-cpu", label="Power to the processor", rate_field="cpu_watts", **_POWER,
             points=[(23.5, _R["psu"].y + _R["psu"].h), (23.5, 26), (_R["cpu"].x + _R["cpu"].w, 26)]),
    FlowPath(id="to-card", label="Power to the card", rate_field="card_watts", **_POWER,
             points=[(31, _R["psu"].y + _R["psu"].h), (31, 12.4), (38, 12.4), (38, _R["gpu"].y)]),
    FlowPath(id="to-rest", label="Power to board, memory and drive", rate_field="rest_watts", **_POWER,
             points=[(32.5, _R["psu"].y + _R["psu"].h), (32.5, 11.2), (54.5, 11.2), (54.5, 27),
                     (_R["board"].x + _R["board"].w, 27)]),
]})
