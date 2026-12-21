"""Component catalog for the PowerSwitch Z9432F-ON twin — backend data.
Categories map onto the map's regions via ``region_ids`` so the UI can light
where an option lives. Port counts and the operating systems come from
Dell's pages read 2026-12-18; the optics ceilings, supply, fan and airflow
statements come from Dell's specification sheet and installation guide as
quoted in DCI-387 (both refused this project's request) and say so; the
optic classes are illustrative and name no Dell part."""

from __future__ import annotations

from .budget import (
    ALL_PORT_WATTS,
    BUFFER_MB,
    FORWARDING_BPPS,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    MAX_WATTS,
    NORMAL,
    QSFP_DD_PORTS,
    SWITCH_CHIP,
    TYPICAL_WATTS,
    all_ports_at_15_watts,
    optics_ceiling_watts,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 8)]
_AIR = ["io-side-air", "psu-side-air"]
_PSUS = ["psu-1", "psu-2"]
_C500 = optics_ceiling_watts(NORMAL)
_C480 = all_ports_at_15_watts()

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One 1RU switch, the 32-port 400 GbE member of Dell's Z-series. "
            "Dell lists it as Contact Sales, with no price."
        ),
        limits="One model: 32 x 400 GbE QSFP56-DD + 2 x 10 GbE SFP+. Ports are fixed; nothing is added later",
        region_ids=["asic", "ports", "sfp-ports", "cpu"],
        options=[
            CatalogOption(
                id="z9432f-on",
                name="PowerSwitch Z9432F-ON",
                summary=(
                    f"A 400GbE spine in one rack unit: {QSFP_DD_PORTS} ports, "
                    f"{FORWARDING_BPPS} Bpps, up to {_C500} W of optics."
                ),
                details=L(
                    novice=(
                        "The switch itself. It has 32 sockets, each able "
                        "to carry 400 gigabits per second, and it joins "
                        "other switches together in the middle of a data "
                        "centre. It takes one slot in a rack. Every socket "
                        "needs a plug-in optic, and those optics can add "
                        f"up to {_C500} watts, about a third of the most "
                        f"the switch ever draws ({MAX_WATTS:,} watts)."
                    ),
                    standard=(
                        f"32 x QSFP56-DD at 400 GbE and 2 x SFP+ at 10 GbE, "
                        f"1RU, {SWITCH_CHIP}, {BUFFER_MB} MB buffer, "
                        f"{FORWARDING_BPPS} Bpps (Dell's comparison page, "
                        f"read 2026-12-18). {TYPICAL_WATTS} W typical and "
                        f"{MAX_WATTS:,} W maximum (spec sheet, quoted, not "
                        f"re-read). Fully populated, the optics are "
                        f"{_C480} to {_C500} W of that maximum by the "
                        f"twin's sum of Dell's per-port ceilings."
                    ),
                    expert=(
                        f"32 x 400G + 2 x 10G, 1RU, {SWITCH_CHIP}, "
                        f"{FORWARDING_BPPS} Bpps; {MAX_WATTS:,} W max (quoted)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="airflow",
        name="Airflow direction",
        blurb=(
            "Which way the seven fans push. It is chosen with the fan "
            "modules and supplies ordered, to match the aisle the ports "
            "face, and it decides which optics the switch accepts."
        ),
        limits="One direction per switch. Dell (quoted): four ports of 20 W only on I/O to PSU; no high-power optics on reverse airflow",
        region_ids=[*_FANS, *_AIR],
        options=[
            CatalogOption(
                id="airflow-io-to-psu",
                name="I/O to PSU (normal airflow)",
                summary=(
                    f"Air enters at the ports. {ALL_PORT_WATTS} W in every port and "
                    f"{HIGH_POWER_PORTS} ports at {HIGH_POWER_WATTS} W: up to {_C500} W of optics."
                ),
                details=L(
                    novice=(
                        "The fans pull air in at the socket end and push "
                        "it out past the power supplies. The optics get "
                        "the coolest air in the box, before the chips have "
                        "warmed it. This is the only way round on which "
                        f"Dell allows the four {HIGH_POWER_WATTS}-watt "
                        "optics. Choose it when the sockets face the cold "
                        "aisle."
                    ),
                    standard=(
                        f"Intake at the I/O panel, exhaust at the "
                        f"supplies. Dell's sheet (quoted, not re-read): up "
                        f"to {ALL_PORT_WATTS} W optics in all QSFP56-DD "
                        f"ports and up to {HIGH_POWER_PORTS} ports of "
                        f"{HIGH_POWER_WATTS} W in this direction. Ceiling: "
                        f"{HIGH_POWER_PORTS} x {HIGH_POWER_WATTS} + "
                        f"{QSFP_DD_PORTS - HIGH_POWER_PORTS} x "
                        f"{ALL_PORT_WATTS} = {_C500} W. The default trace."
                    ),
                    expert=(
                        f"I/O-to-PSU: {ALL_PORT_WATTS} W/port + "
                        f"{HIGH_POWER_PORTS} x {HIGH_POWER_WATTS} W; {_C500} W ceiling."
                    ),
                ),
            ),
            CatalogOption(
                id="airflow-psu-to-io",
                name="PSU to I/O (reverse airflow)",
                summary=(
                    "Air enters at the supplies and leaves past the optics. No "
                    "high-power optics; Dell's threshold in watts was not read."
                ),
                details=L(
                    novice=(
                        "The fans pull air in at the power-supply end and "
                        "push it out past the sockets. Some rows of racks "
                        "need this, because the sockets face the warm "
                        "aisle where the servers' cables are. The optics "
                        "now sit in air the rest of the switch has warmed, "
                        "and Dell says a switch built this way does not "
                        "take high-power optics. This project could not "
                        "read where exactly Dell draws the line."
                    ),
                    standard=(
                        "Intake at the supplies, exhaust at the I/O panel. "
                        "Dell's installation guide (quoted, not re-read): "
                        "reverse airflow switches do not support "
                        "high-power cables or optics. The twin refuses "
                        f"anything over {ALL_PORT_WATTS} W and marks the "
                        f"rest to confirm; {_C480} W is therefore an upper "
                        "bound here, not a ceiling Dell states. The "
                        "reverse-airflow build."
                    ),
                    expert=(
                        f"PSU-to-I/O: no high-power optics (quoted); threshold "
                        f"unread, <= {ALL_PORT_WATTS} W to confirm."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Optics, by power class",
        blurb=(
            "Every 400 GbE port needs a plug-in module, and each module is a "
            "load in watts. The two classes here are illustrative: no Dell "
            "part is named, because Dell's optics sheet was not read."
        ),
        limits=f"Dell (quoted): up to {ALL_PORT_WATTS} W in all 32 ports; up to {HIGH_POWER_PORTS} ports of {HIGH_POWER_WATTS} W on I/O-to-PSU airflow",
        region_ids=["ports"],
        options=[
            CatalogOption(
                id="optic-15w",
                name=f"An optic at {ALL_PORT_WATTS} W (illustrative class)",
                summary=f"Fits any port on normal airflow. Thirty-two of them are {_C480} W.",
                details=(
                    f"A module at Dell's all-port ceiling. On I/O-to-PSU airflow it fits "
                    f"every cage. On PSU-to-I/O airflow the twin marks it to confirm: "
                    f"the sheet's all-port line covers it, and the installation guide's "
                    f"high-power threshold for reverse airflow was not read. Real 400 GbE "
                    f"modules span a range of power classes; check the module's own "
                    f"datasheet and Dell's optics documents."
                ),
            ),
            CatalogOption(
                id="optic-20w",
                name=f"An optic at {HIGH_POWER_WATTS} W (illustrative class)",
                summary=f"Fits {HIGH_POWER_PORTS} ports, on normal airflow only.",
                details=(
                    f"A module above the all-port ceiling. Dell (quoted) allows up to "
                    f"{HIGH_POWER_PORTS} ports of {HIGH_POWER_WATTS} W when airflow is I/O "
                    f"to PSU. A fifth is refused, and on reverse airflow all are. The "
                    f"sheet does not say which {HIGH_POWER_PORTS} ports; the twin lets any "
                    f"four."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-feed",
        name="Power feed",
        blurb=(
            "Two hot-swap supplies are fitted either way. Whether they are a "
            "spare for each other depends on the voltage of the room."
        ),
        limits="Dell: 100 to 240 VAC, 50/60 Hz. Quoted: 1+1; the 100 to 127 V arrangement is non-redundant. One supply's wattage is not published",
        region_ids=_PSUS,
        options=[
            CatalogOption(
                id="feed-high-line",
                name="200 to 240 V",
                summary="The two supplies are 1+1: one can be pulled and the switch runs on.",
                details=(
                    "Dell's sheet (quoted, not re-read) calls the supplies 1+1. On this "
                    "feed the trace pulls one supply and no link drops. The default trace."
                ),
            ),
            CatalogOption(
                id="feed-low-line",
                name="100 to 127 V",
                summary="Non-redundant, by Dell's own statement: one supply pulled is a power-off.",
                details=(
                    "Dell's sheet (quoted, not re-read): \"the 100-127V lowline solution is "
                    "non-redundant\". The twin plays that at a full faceplate as a "
                    "power-off when one supply is pulled. Dell does not publish one "
                    "supply's wattage, so the twin cannot say at what lighter load one "
                    "supply would be enough. The low-line build."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb="The switch is sold as open networking: the operating system is a choice.",
        limits="Dell's Z-series page (read 2026-12-18) lists two for the Z9432F-ON",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="sonic",
                name="Enterprise SONiC Distribution by Dell Technologies",
                summary="Dell's supported SONiC distribution.",
                details="Listed for the Z-series on Dell's Z-series page. The twin's trace does not depend on the choice.",
            ),
            CatalogOption(
                id="os10",
                name="Dell SmartFabric OS10",
                summary="Dell's own network OS, with SmartFabric Services.",
                details=(
                    "Dell's Z-series page lists OS10 with SmartFabric Services for the "
                    "Z9664F-ON and Z9432F-ON only. The twin's trace does not depend on "
                    "the choice."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="role",
        name="Where it lives",
        blurb="A 32-port 400 GbE switch is a spine or an aggregation layer: other switches plug into it, not servers.",
        limits="32 x 400 GbE one way is 12,800 Gb/s, Dell's 12.8 Tbps",
        region_ids=["ports"],
        options=[
            CatalogOption(
                id="spine-over-leaves",
                name="Spine over 25/100 GbE leaves",
                summary="The role the DellDataLakehouse twin gives it: Z9432F-ON spines over S5248F-ON leaves.",
                details=L(
                    novice=(
                        "Racks of servers each have their own switch at "
                        "the top. Those rack switches all plug into a few "
                        "bigger switches that tie the racks together. "
                        "This is one of the bigger ones. Another twin in "
                        "this project, the data lakehouse, names this "
                        "model in exactly that job."
                    ),
                    standard=(
                        "Leaf switches in each rack uplink to a small "
                        "number of spines. The DellDataLakehouse twin's "
                        "anatomy names PowerSwitch S5248F-ON leaves under "
                        "Z9432F-ON spines; this twin is that spine. How "
                        "many leaves and which optics reach them is a "
                        "design choice the twin does not fix."
                    ),
                    expert="Spine over S5248F-ON leaves (as in DellDataLakehouse).",
                ),
            ),
            CatalogOption(
                id="aggregation",
                name="Aggregation between halls",
                summary="A few long links to another room: the case for the four 20 W ports.",
                details=(
                    "Illustrative. Longer-reach 400 GbE modules tend to sit in higher power "
                    "classes than short-reach ones, so a spine with a few links leaving the "
                    "hall is where the four 20 W ports get used, and where the airflow "
                    "direction has to be right before the optics are bought."
                ),
            ),
        ],
    ),
]
