"""Server-anatomy data: the Dell PowerEdge R470, drawn as a block map.

A logical top view, rear at the top: the two power supplies, the risers, the
OCP card and iDRAC; the one processor with its heat sink and eight DIMM slots
either side; the fan wall; the front drive cage. Air enters at the front,
passes the cage, the fans and the heat sink, and leaves at the rear, which is
the order that matters: the cage is the first thing the air must get through.
"""

from __future__ import annotations

from .matrix import EXTENDED_HSK_MAX_W, MANUAL_AIR_URL, MANUAL_MATRIX_URL, STORE_URL
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = ["ANATOMY", "RULE_INTRO", "RULE_INTRO_TITLE"]

WIDTH = 112.0
HEIGHT = 62.0
STORE_IN = "https://www.dell.com/en-in/shop/ipovw/poweredge-r470"


def _r(rid, kind, label, x, y, w, h, novice, standard, expert) -> ServerRegion:
    return ServerRegion(id=rid, kind=kind, label=label, x=x, y=y, w=w, h=h,
                        description=L(novice=novice, standard=standard, expert=expert))


ANATOMY = ServerAnatomy(
    id="poweredge-r470",
    name="Dell PowerEdge R470 · 1U one-socket server",
    vendor="Dell Technologies + Intel",
    form_factor="1U rack server, one socket",
    generation="17th-generation PowerEdge, Intel Xeon 6",
    year=2025,
    width=WIDTH,
    height=HEIGHT,
    overview=L(
        novice=(
            "This is a server one rack unit tall, about 4.3 centimetres, "
            "with one Intel Xeon 6 processor. A box that thin has very "
            "little room for air. Air comes in at the front, squeezes past "
            "the drives, is pushed on by a row of fans, flows over the "
            "processor's heat sink and leaves at the back. A front packed "
            "with more drives gets in the air's way, so less of it reaches "
            "the processor, and less air carries away less heat. Dell's own "
            "tables turn that into rules a buyer has to follow: which "
            "processor you may fit depends on the drives in front of it, "
            "the fans, the heat sink and how warm the room is. This twin "
            "checks a series of builds against those tables and says which "
            "rule decides each one. Where Dell's tables say nothing, or "
            "disagree with each other, it says so instead of guessing."
        ),
        standard=(
            "The Dell PowerEdge R470 is a 1U one-socket Xeon 6 server: "
            "E-core parts to 144 cores and P-core parts to 86, 16 DDR5 slots, "
            "and front cages of 8 E3.S, 16 E3.S, 8 or 10 x 2.5-inch, or "
            "4 x 3.5-inch drives. The one idea: in 1U the front chooses the "
            "back. Dell's manual (Table 3) runs a 250 W processor on "
            "standard fans behind 8 x E3.S and asks for high-performance "
            "silver fans behind 10 x 2.5-inch; Table 2 sends anything over "
            "250 W to the remote heat sink; 350 W needs the remote heat sink "
            "and silver fans; at A3 and A4 each cage has a lower processor "
            "limit. The twin checks builds against those tables and names "
            "the rule that decides. Honest limits: where Table 3 and a note "
            "disagree (the 245 W 6731P behind 10 x 2.5-inch) or a processor "
            "has no row (6503P) the answer is unknown; the airflow drawing "
            "is fitted to Dell's two notes, not measured; the A3/A4 limits "
            "were read through a summary."
        ),
        expert=(
            "R470: 1U 1S Xeon 6. Table 3 fan per CPU x cage at 35 °C; Table "
            "2 extended HSK <= 250 W, remote > 250 W; 350 W needs remote + "
            "HPR SLVR; A3/A4 CPU caps per cage. 250 W: STD behind 8 x E3.S, "
            "HPR behind 10 x 2.5-inch."
        ),
    ),
    regions=[
        _r("psu-1", "power", "PSU 1", 2, 2, 12, 9,
           "One of two power supplies at the back.",
           "Power supply. Not part of this twin's rules except that Dell's A3 and A4 restrictions require two in redundant mode.",
           "PSU."),
        _r("risers", "riser", "PCIe risers", 16, 2, 30, 9,
           "Places at the back for plug-in cards such as network or graphics cards. Dell does not allow graphics cards in warm rooms.",
           "PCIe Gen5 risers at the rear. Not part of the thermal lesson here; Dell's A3/A4 page refuses GPUs and cards above 25 W in warm rooms.",
           "Gen5 risers. A3/A4: no GPU, no card > 25 W."),
        _r("ocp", "network", "OCP", 48, 2, 14, 9,
           "A slot at the back for a network card, which connects the server to the network.",
           "OCP network card position. At A3 and A4 Dell asks for DAC or 85 °C active optics on 25 Gb and faster cards.",
           "OCP."),
        _r("idrac", "management", "iDRAC", 64, 2, 12, 9,
           "The small management computer that lets an operator look after the server over the network, even when it is off.",
           "iDRAC, the baseboard management controller.",
           "iDRAC BMC."),
        _r("psu-2", "power", "PSU 2", 98, 2, 12, 9,
           "The second power supply. Dell's warm-room rules ask for both to be fitted.",
           "Second power supply; Dell's A3 and A4 restrictions require two PSUs in redundant mode.",
           "PSU 2 (required at A3/A4)."),
        _r("dimms-left", "dimm", "8 DIMMs", 6, 14, 26, 20,
           "Eight of the sixteen memory slots. In warm rooms Dell does not allow the largest memory sticks.",
           "Eight of sixteen DDR5 slots: 6,400 MT/s at one per channel, 5,200 MT/s at two. At A3 and A4 Dell refuses RDIMMs of 128 GB or more.",
           "8/16 DDR5 slots."),
        _r("heatsink", "cooling", "Heat sink", 36, 13, 40, 6,
           "The heat sink that takes the processor's heat into the air. Dell offers a standard one and a bigger remote one; anything over 250 watts needs the remote one.",
           f"Extended or remote heat sink. Table 2: extended up to {EXTENDED_HSK_MAX_W} W, remote above. \"Extended heatsink and shroud can support CPU TDP up to 250 W.\"",
           "Extended <= 250 W; remote > 250 W (Table 2)."),
        _r("cpu", "cpu", "Xeon 6", 40, 20, 32, 14,
           "The one processor. Dell sells parts from 135 to 350 watts; the bigger ones need more air.",
           "One Intel Xeon 6: P-core to 86 cores, E-core to 144; 135 W to 350 W on Dell's configurator. Table 3 names the fan each needs behind each cage.",
           "1S Xeon 6, 135-350 W."),
        _r("dimms-right", "dimm", "8 DIMMs", 80, 14, 26, 20,
           "The other eight memory slots, on the other side of the processor.",
           "The other eight DDR5 slots.",
           "8/16 DDR5 slots."),
        _r("fans", "fan", "Fans", 2, 37, 108, 7,
           "A row of fans that pull air in through the drives and push it over the processor. Dell sells standard fans and stronger high-performance silver ones.",
           "Up to four dual-fan modules: standard (STD, no label) or high-performance silver (HPR SLVR, silver label). Table 3 decides which a build needs.",
           "4 x dual-fan modules, STD or HPR SLVR."),
        _r("front-cage", "storage", "Front drive cage", 2, 47, 108, 13,
           "The drives at the front. The air has to get through them first, so a denser front means less air for the processor.",
           "The front cage: 8 or 16 E3.S, 8 or 10 x 2.5-inch, or 4 x 3.5-inch with 2 rear E3.S. Table 3 has one column per cage, so the cage chooses the fan.",
           "Front cage; one Table 3 column each."),
    ],
    stats=[
        Stat(label="Height", value="1U, 42.8 mm"),
        Stat(label="Processor", value="1 x Intel Xeon 6, 135 W to 350 W"),
        Stat(label="Memory", value="16 DDR5 slots; 1 TB (E-core) or 4 TB (P-core)"),
        Stat(label="Fans", value="standard or high-performance silver"),
        Stat(label="Heat sink", value="extended (<= 250 W) or remote"),
    ],
    sources=[
        SourceLink(label="Dell: R470 Installation and Service Manual, thermal restriction matrix", url=MANUAL_MATRIX_URL),
        SourceLink(label="Dell: R470 Installation and Service Manual, thermal air restrictions (summarised read)", url=MANUAL_AIR_URL),
        SourceLink(label="Dell: PowerEdge R470 product page (US configurator)", url=STORE_URL),
        SourceLink(label="Dell: PowerEdge R470 product page (India), memory limits", url=STORE_IN),
    ],
)

RULE_INTRO_TITLE = "The front chooses the back"
RULE_INTRO = L(
    novice=(
        "Step through eleven builds of this server and watch Dell's answer "
        "for each: supported, not supported, or unknown, and the rule that "
        "decided. Change the drives at the front and the fans at the back "
        "have to change too."
    ),
    standard=(
        "Eleven configurations checked against Dell's R470 thermal tables. "
        "Each step shows the verdict, the rule that decided it, the table "
        "it was read from and the watts to spare or over."
    ),
    expert="11 configs vs Table 2/3, notes and A3/A4 limits; verdict, binding rule, headroom.",
)
