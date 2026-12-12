"""Server-anatomy data: the Dell PowerEdge R360, drawn as a block map.

A logical top view, not a photograph: the front (drive cage, where room air
comes in) is the bottom edge, the fan positions span the width behind it,
then the row that makes the heat (the one processor under its heat sink, the
four DIMM slots, the BOSS-N1 and PERC positions), and the rear at the top
(riser slots, the A2 GPU's slot, network, iDRAC, the two supplies).

Sources: Dell's US product page and the Installation and Service Manual
(dell.com, both read 2026-12-10, see ``rules.py``). Figures the twin's author
did not read are marked in the text: the spec sheet and the technical guide
refused automated reads (HTTP 403), and what DCI-102 quotes from them is
labelled as quoted, not re-read.
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import GUIDE_URL, ISM_AIR_URL, ISM_ENV_URL, ISM_MATRIX_URL, PRODUCT_URL

__all__ = ["ANATOMY", "CLOSET_INTRO", "CLOSET_INTRO_TITLE"]


def _r(id: str, kind: str, label: str, x: float, y: float, w: float, h: float, description: str) -> ServerRegion:
    return ServerRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


ANATOMY = ServerAnatomy(
    id="poweredge-r360",
    name="Dell PowerEdge R360",
    vendor="Dell Technologies",
    form_factor="1U rack server, one socket",
    generation="16th generation PowerEdge",
    year=2024,
    width=100,
    height=70,
    overview=L(
        novice=(
            "The PowerEdge R360 is Dell's smallest rack server with one processor: a flat "
            "box about four centimetres tall that slides into a rack. Most of them do not "
            "end up in a data center. They end up in the cupboard of a branch office or a "
            "shop, next to the internet router, with a wall air conditioner and an ordinary "
            "socket. Dell's manual knows that, and it turns the room into rules about what "
            "may go in the box. This map shows the server from above. The front, where room "
            "air comes in past the drives, is at the bottom. The back, where the power "
            "supplies and cards are, is at the top."
        ),
        standard=(
            "A one-socket 1U entry rack server: one Xeon 6300, Xeon E-2400 or Pentium "
            "processor (35 W to 95 W on Dell's US product page), four DDR5 UDIMM slots, a "
            "front drive cage, a butterfly riser or a BOSS-N1 boot module, an optional "
            "NVIDIA A2 GPU, and 600 W or 700 W hot-plug supplies. Its usual home is a comms "
            "closet, not a data hall, and its manual says exactly what that room costs: "
            "above A2 (35 °C) no processor over 80 W, no BOSS-N1, no A2 GPU, no card over "
            "25 W, and two supplies. Front at the bottom, rear at the top."
        ),
        expert=(
            "R360, 1U 1S: Xeon 6300 / E-2400 / Pentium, 35-95 W; 4 DDR5 UDIMM; riser or "
            "BOSS-N1; A2 GPU option; 600 W MM or 700 W HLAC PSUs. A3/A4 list: TDP ≤ 80 W, "
            "no BOSS-N1, no A2, cards ≤ 25 W, 2 PSUs."
        ),
    ),
    regions=[
        _r("riser", "riser", "Butterfly riser", 2, 4, 28, 16, L(
            novice=(
                "The riser is a small board that stands up at the back and holds expansion "
                "cards sideways, so they fit in a box this thin. Dell's US shop calls it the "
                "Butterfly Gen4 riser. It counts as one of the three ways to fill the back of "
                "the server in Dell's thermal table, and with it fitted the server runs four "
                "standard fans."
            ),
            standard=(
                "The butterfly riser carries the low-profile PCIe slots. Table 3 of the manual "
                "calls this Config 1 and gives it 4 x STD fans. A card in it must be Dell-"
                "qualified and 25 W or less for the build to keep A3 or A4."
            ),
            expert="Riser (Config 1): 4 x STD fans, Table 3. A3/A4: cards ≤ 25 W, Dell-qualified only.",
        )),
        _r("gpu", "gpu", "NVIDIA A2 slot", 32, 4, 14, 16, L(
            novice=(
                "This is where the NVIDIA A2 graphics card goes, if it is ordered: a small, "
                "low-profile card that draws 60 watts, used for things like video analysis. "
                "Dell's manual allows it in an ordinary room up to 35 °C, but not in the warmer "
                "A3 or A4 rooms, and only if the riser or the boot card is also fitted."
            ),
            standard=(
                "The NVIDIA A2 (60 W, single-wide, low profile, per the product page). Table 4 "
                "allows it with the riser or the BOSS-N1 but not with neither, and slot 2 must "
                "hold a card or a blank beside it. The A3/A4 list refuses it."
            ),
            expert="A2 GPU, 60 W LP. Table 4: not in Config 3; slot 2 filled or blanked. A3/A4: not supported.",
        )),
        _r("lom", "network", "LOM", 48, 4, 10, 16, (
            "The on-board network ports. The product page and spec sheet list a Broadcom 5720 "
            "dual-port 1 GbE LAN on motherboard (as quoted by DCI-102)."
        )),
        _r("idrac", "management", "iDRAC9", 60, 4, 10, 16, (
            "iDRAC9, the management controller, which lets someone outside the closet see the "
            "server's temperatures and switch it on and off. Basic is the default licence on "
            "the product page (as quoted by DCI-102)."
        )),
        _r("psus", "power", "Two supplies", 72, 4, 26, 16, L(
            novice=(
                "Two power supplies that can be swapped while the server runs. The order picks "
                "600 watt Platinum supplies, which work on any socket from 100 to 240 volts, or "
                "700 watt Titanium supplies, which Dell's shop says are for 200 to 240 volts only "
                "and not for a 100 to 120 volt outlet. In a warm A3 or A4 room the manual wants "
                "two of them, sharing the load."
            ),
            standard=(
                "Two hot-plug bays. Product page: 600 W MM (100-240 Vac) or 700 W MM HLAC "
                "Titanium (\"200-240V ONLY, not for 100-120V outlet\"), single or dual. The A3/A4 "
                "list: \"Two PSUs are required in redundant mode\"."
            ),
            expert="PSUs: 600 W MM 100-240 Vac; 700 W HLAC 200-240 V only. A3/A4: 2 PSUs, redundant.",
        )),
        _r("perc", "raid", "PERC slot", 4, 28, 16, 16, (
            "A dedicated slot for the internal PERC RAID controller, separate from the riser "
            "slots (spec sheet, as quoted by DCI-102)."
        )),
        _r("boss", "boot", "BOSS-N1", 22, 28, 14, 16, L(
            novice=(
                "BOSS-N1 is a small card with two tiny solid-state drives that mirror each "
                "other, so the server can still start if one dies. It is a popular choice. But "
                "Dell's manual says it is not supported in the warm A3 and A4 rooms, so picking "
                "it quietly means promising to keep the closet at 35 °C or below."
            ),
            standard=(
                "The BOSS-N1 M.2 boot module: mirrored boot SSDs. Table 3 calls a build with it "
                "Config 2 and asks for 1 x Silver + 3 x STD fans. The A3/A4 list: \"BOSS-N1 (M.2) "
                "module is not supported.\""
            ),
            expert="BOSS-N1 (Config 2): 1 Silver + 3 STD fans. A3/A4: not supported.",
        )),
        _r("heatsink", "heatsink", "Heat sink", 40, 24, 16, 8, L(
            novice=(
                "The block of metal fins on top of the processor. Dell fits a standard one for "
                "processors up to 80 watts and a bigger Performance one for the 95 watt parts. "
                "Either way the limit in Dell's table is 35 °C, and the 95 watt parts are not "
                "allowed in the warmer rooms at all."
            ),
            standard=(
                "Table 3: the 1U STD heat sink for TDP ≤ 80 W, the 1U Performance heat sink at "
                "95 W, both rated to a 35 °C ambient. The A3/A4 list refuses any processor over 80 W."
            ),
            expert="Table 3: STD HSK ≤ 80 W, Performance HSK at 95 W, 35 °C. A3/A4: ≤ 80 W.",
        )),
        _r("cpu", "cpu", "Processor", 40, 34, 16, 10, L(
            novice=(
                "The one processor. Dell sells eighteen for this server, from a 2-core Pentium "
                "at 35 watts to a 12-core Xeon 6 at 95 watts. The 95 watt ones are the ones "
                "people pick for headroom, and they are exactly the ones Dell's manual does not "
                "allow in a room warmer than 35 °C."
            ),
            standard=(
                "One socket: Xeon 6300 (6315P to 6377P), Xeon E-2400 (E-2414 to E-2486) or "
                "Pentium G7400/G7400T, 35 W to 95 W TDP on the product page. Four of the eighteen are "
                "95 W (6349P, 6369P, 6377P, E-2486), and the A3/A4 list refuses all four."
            ),
            expert="1S: 18 SKUs, 35-95 W. Four at 95 W (6349P, 6369P, 6377P, E-2486): A2 only.",
        )),
        _r("dimms", "dimm", "4 DDR5 UDIMM", 60, 24, 14, 20, (
            "Four DDR5 ECC UDIMM slots. The product page sells 16 GB and 32 GB modules; the spec "
            "sheet gives 128 GB maximum (as quoted by DCI-102). Memory speed is not this twin's "
            "lesson."
        )),
        _r("fans", "cooling", "Fan positions", 2, 48, 96, 7, L(
            novice=(
                "A row of fan positions across the whole width, between the drives and "
                "everything that makes heat. Dell's table says how many go in: four standard "
                "fans with the riser, three standard and one stronger Silver fan with the boot "
                "card, three standard fans with neither."
            ),
            standard=(
                "Up to four fan positions across the full width. Table 3: 4 x STD with the "
                "riser, 1 x Silver + 3 x STD with the BOSS-N1, 3 x STD with neither."
            ),
            expert="Fans per Table 3: 4 STD / 1 Silver + 3 STD / 3 STD.",
        )),
        _r("drives", "storage", "Front drive cage", 2, 58, 96, 10, L(
            novice=(
                "The drives at the front: up to four large 3.5-inch drives or up to eight small "
                "2.5-inch ones. Room air comes in here, so whatever temperature the closet is, "
                "this is where the server first feels it."
            ),
            standard=(
                "The inlet: up to 4 x 3.5-inch or 8 x 2.5-inch drives (or 6 plus 2 NVMe), per "
                "the product page as quoted by DCI-102. The ASHRAE class is a limit on the air "
                "entering here."
            ),
            expert="Inlet: 4 x 3.5 or 8 x 2.5 (6 + 2 NVMe). Class limits apply to this air.",
        )),
    ],
    stats=[
        Stat(label="Form factor", value="1U rack, one socket"),
        Stat(label="Processors", value="18 on the US product page (2026-12-10): Xeon 6300, Xeon E-2400, Pentium; 35 W to 95 W"),
        Stat(label="Thermal matrix", value="Manual Table 3: STD heat sink ≤ 80 W, Performance at 95 W; every configuration to 35 °C"),
        Stat(label="A3 and A4", value="No CPU over 80 W, no BOSS-N1, no A2 GPU, no card over 25 W, two PSUs in redundant mode"),
        Stat(label="Rooms", value="A2 10-35 °C, A3 5-40 °C, A4 5-45 °C; the manual derates each by 1 °C per 300 m above 900 m"),
        Stat(label="Altitude", value="Up to 3,048 m (manual Table 4)"),
        Stat(label="Power", value="600 W Platinum (100-240 Vac) or 700 W Titanium (200-240 V only), one or two"),
        Stat(label="The twin's closet", value="Illustrative: 247 kJ/K, 15 W/K, 500 W of IT, a 24 °C building"),
        Stat(label="Availability", value="On sale: Dell US, from $4,399.00 (2026-12-10)"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R360 (processors, supplies, ASHRAE options, A2 GPU), read 2026-12-10", url=PRODUCT_URL),
        SourceLink(label="R360 Installation and Service Manual: environmental specifications (Tables 1 to 4), read 2026-12-10", url=ISM_ENV_URL),
        SourceLink(label="R360 Installation and Service Manual: thermal restriction matrix (Tables 3 and 4), read 2026-12-10", url=ISM_MATRIX_URL),
        SourceLink(label="R360 Installation and Service Manual: thermal air restrictions (ASHRAE A3/A4 environment), read 2026-12-10", url=ISM_AIR_URL),
        SourceLink(label="R360 Technical Guide, Rev. A03 (refused the twin's reader, HTTP 403; quoted from DCI-102 only)", url=GUIDE_URL),
    ],
)

CLOSET_INTRO_TITLE = L(
    novice="Pick the parts, and find out which rooms the server may live in",
    standard="The room decides what goes in the box",
    expert="R360: build, A3/A4 list, outlet, altitude, closet ride-through",
)

CLOSET_INTRO = L(
    novice=(
        "Follow one order for a small server that will live in an office cupboard. Dell's "
        "manual checks every part against the room: a hot processor, a boot card or a "
        "graphics card each mean the room must stay at 35 °C or below. The wall socket is "
        "checked against the power supply. Then, at noon, the cupboard's air conditioner "
        "stops, and you can watch the room warm past each limit. The cupboard's numbers are "
        "made up and marked so; Dell's rules are not."
    ),
    standard=(
        "One build, from the order form to an afternoon without cooling. Dell's A3/A4 list "
        "names every part that holds the build to A2 (35 °C); the supply is checked against "
        "the outlet; each class's ceiling is derated for altitude; then the closet's air "
        "conditioner trips at noon and the room crosses the A2, A3 and A4 ceilings in turn. "
        "The default build, a 95 W Xeon 6377P with a BOSS-N1, keeps A2 only. Rules are "
        "Dell's; the closet's constants are illustrative."
    ),
    expert=(
        "Build, A3/A4 verdict, outlet, altitude derate, closet ODE after cooling loss. "
        "Default 6377P + BOSS-N1: A2 only, 1.83 h to 35 °C."
    ),
)
