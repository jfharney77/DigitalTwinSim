"""Map data: one PowerSwitch Z9432F-ON seen from above with the lid off.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom it reads as the path the air takes
through a switch with reverse airflow, and bottom to top as the path it
takes through one with normal airflow:

* the **air at the supply side** (the rear of the chassis);
* two **power supplies** at the outer edges with seven **fan modules**
  between them;
* the **control processor** and the **switch chip**;
* the 32 **QSFP56-DD cages** in two rows of sixteen (drawn by the frontend
  from the region and the trace) and the two **SFP+ ports**;
* the **air at the port side** (the front).

The plan view is a schematic. Where the supplies sit relative to the fans,
the cage numbering and the position of the SFP+ ports were not read from a
Dell drawing; the anatomy page says so.

Geometry lessons, pinned by tests: the air bands are the outermost rows and
the ports lie between them, so every optic is either first or last in the
airstream; there are seven equal fans and two equal supplies, mirrored.
"""

from __future__ import annotations

from .budget import (
    ALL_PORT_WATTS,
    BUFFER_MB,
    FANS,
    FORWARDING_BPPS,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    MAX_WATTS,
    MIN_FRAME_BYTES,
    NORMAL,
    PUBLISHED_CAPACITY_GBPS,
    QSFP_DD_GBPS,
    QSFP_DD_PORTS,
    SWITCH_CHIP,
    TYPICAL_WATTS,
    all_ports_at_15_watts,
    box_line_rate_bpps,
    buffer_per_port_mb,
    chassis_peak_estimate_watts,
    line_rate_floor_bytes,
    line_rate_mpps,
    optics_ceiling_watts,
    optics_share_of_max,
    port_sum_gbps,
    pps_per_port_mpps,
)
from .leveling import L
from .models import OpenQuestion, Photo, SourceLink, Stat, SwitchAnatomy, SwitchRegion

_C500 = optics_ceiling_watts(NORMAL)
_C480 = all_ports_at_15_watts()
_SHARE = 100 * optics_share_of_max(_C500)
_FLOOR = line_rate_floor_bytes(1)
_FLOOR2 = line_rate_floor_bytes(2)
_PER_PORT = pps_per_port_mpps(1)

FACEPLATE_ILLO = Photo(
    url="/z9432f-faceplate.svg",
    caption=(
        "One Z9432F-ON faceplate as a power budget: 32 cages at up to 15 W, "
        "four of them at up to 20 W when air enters at the ports, 500 W of "
        "optics at most."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/networking-z9432f-on"
COMPARISON_PAGE = "https://www.dell.com/en-us/shop/cty/sf/networking-data-center-switches"
SERIES_PAGE_US = "https://www.dell.com/en-us/shop/ipovw/networking-z-series"
SERIES_PAGE_CA = "https://www.dell.com/en-ca/shop/ipovw/networking-z-series"
SPEC_SHEET = "https://www.delltechnologies.com/resources/en-us/asset/data-sheets/products/networking/dell-emc-powerswitch-z9432f-spec-sheet.pdf"  # noqa: E501
SUPPORT_DOCS = "https://www.dell.com/support/product-details/en-us/product/networking-z9432f-on/overview"

_PSU_DESC = (
    "One of two hot-swap power supplies. Dell's sheet (quoted, not re-read) "
    "calls them 1+1 and says the 100 to 127 V arrangement is non-redundant. "
    "It does not give one supply's wattage, so the twin states the rule and "
    "adds nothing up. Dell's product page (read 2026-12-18) gives the input "
    "as 100 to 240 VAC, 50/60 Hz."
)

_FAN_DESC = L(
    novice=(
        "One of seven fans. They all push the same way, and which way was "
        "chosen when the switch was ordered: either from the ports toward "
        "the power supplies, or from the supplies toward the ports. Dell "
        "says six are enough and the seventh is a spare, and a fan can be "
        "swapped while the switch runs. This comes from notes on Dell's "
        "sheet, which could not be opened today."
    ),
    standard=(
        "One of seven hot-swap fan modules, 6+1 (Dell's sheet, quoted, not "
        "re-read). All seven move air the same way, I/O to PSU or PSU to "
        "I/O, fixed by the modules ordered. Their direction is what decides "
        "whether the optics sit at the intake or the exhaust."
    ),
    expert="1 of 7 hot-swap fan modules, 6+1 (quoted). Direction set by the module ordered.",
)


def _fan(i: int) -> SwitchRegion:
    return SwitchRegion(
        id=f"fan-{i}", kind="fan", label=f"Fan {i}",
        x=round(18.2 + (i - 1) * 9.2, 1), y=10, w=8.4, h=9,
        description=_FAN_DESC,
    )


ANATOMY = SwitchAnatomy(
    id="z9432f",
    name="PowerSwitch Z9432F-ON · one 1U spine, lid off",
    vendor="Dell Technologies",
    form_factor="1RU 400GbE spine and aggregation switch, fixed ports",
    generation="32 x 400 GbE QSFP56-DD + 2 x 10 GbE SFP+ · Z-series",
    year=2021,
    width=100,
    height=64,
    photo=FACEPLATE_ILLO,
    overview=L(
        novice=(
            "This is a spine switch: a box in the middle of a data centre "
            "that joins other switches together. It is one rack slot tall, "
            "about the height of two fingers, and its front holds 32 "
            "sockets. Each socket carries 400 gigabits every second, but "
            "only once you plug a module called an optic into it. The optic "
            "turns electrical signals into light for a fibre cable, and it "
            "runs hot. Dell allows an optic of up to 15 watts in any "
            "socket. Thirty-two of those is 480 watts, like having five "
            "bright old-fashioned light bulbs inside a box this thin. Some "
            "optics, the ones that reach furthest, want 20 watts. Dell "
            "allows four of those, and only if the switch's fans pull air "
            "in at the socket end, so those optics get the coolest air. "
            "Order the switch with its fans blowing the other way, as some "
            "rows of racks need, and it takes none of them. So with this "
            f"switch the direction of the air is not a detail. It is the "
            f"thing that decides which optics you may buy. Up to {_C500} "
            f"watts of the switch's {MAX_WATTS:,}-watt maximum can be "
            "optics alone."
        ),
        plain=(
            "The PowerSwitch Z9432F-ON is a 1U spine switch with 32 ports "
            "at 400 gigabits per second. Every port needs a plug-in optic, "
            "and every optic is a heat load. Dell allows up to 15 W in "
            "every port and 20 W in four ports, but the 20 W ports only "
            "when the fans pull air in at the port end. With the fans the "
            "other way round the switch takes no high-power optics. Fully "
            f"loaded, the optics draw {_C480} to {_C500} W, about a third "
            f"of the switch's {MAX_WATTS:,} W maximum. Which way the air "
            "goes is chosen at purchase, and it decides which optics fit."
        ),
        standard=(
            "The PowerSwitch Z9432F-ON is Dell's 1RU 400 GbE spine: 32 "
            f"QSFP56-DD ports and two 10 GbE SFP+ ports on a {SWITCH_CHIP}, "
            f"{PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps and "
            f"{FORWARDING_BPPS} Bpps (Dell). In 1U the optics are a power "
            "budget, and the fans' direction sets it. Dell's sheet (quoted, "
            f"not re-read) allows {ALL_PORT_WATTS} W optics in all "
            f"{QSFP_DD_PORTS} ports and up to {HIGH_POWER_PORTS} ports of "
            f"{HIGH_POWER_WATTS} W when airflow is I/O to PSU; the "
            "installation guide says reverse airflow switches support no "
            f"high-power optics. So the plugged optics alone reach "
            f"{QSFP_DD_PORTS} x {ALL_PORT_WATTS} = {_C480} W, or {_C500} W "
            f"with the four {HIGH_POWER_WATTS} W ports, of a "
            f"{MAX_WATTS:,} W maximum. The trace checks a full faceplate "
            "against that rule, then loses a fan and a supply. Open and "
            "shown as open: the reverse-airflow threshold, which four "
            "ports, one supply's wattage, and how the 5.2 Bpps is counted."
        ),
        technical=(
            f"Z9432F-ON: 32 x 400G QSFP56-DD + 2 x 10G SFP+, "
            f"{SWITCH_CHIP}, {BUFFER_MB} MB buffer, "
            f"{FORWARDING_BPPS} Bpps. Optics ceilings (quoted): "
            f"{ALL_PORT_WATTS} W all ports; {HIGH_POWER_PORTS} ports at "
            f"{HIGH_POWER_WATTS} W on I/O-to-PSU airflow only; no "
            f"high-power optics on PSU-to-I/O. Optics load {_C480} to "
            f"{_C500} W of {MAX_WATTS:,} W max ({TYPICAL_WATTS} W "
            f"typical). 2 PSUs, 1+1 on 200 to 240 V, non-redundant on 100 "
            f"to 127 V; 7 fans, 6+1. {FORWARDING_BPPS} Bpps / 32 = "
            f"{_PER_PORT:.1f} Mpps per port: line rate from ~{_FLOOR:.0f} B "
            "frames (estimate)."
        ),
        expert=(
            f"Z9432F-ON: 32 x 400G, {ALL_PORT_WATTS} W/port, "
            f"{HIGH_POWER_PORTS} x {HIGH_POWER_WATTS} W on I/O-to-PSU only; "
            f"optics {_C480} to {_C500} W of {MAX_WATTS:,} W. Low line "
            "non-redundant; fans 6+1."
        ),
    ),
    regions=[
        SwitchRegion(
            id="psu-side-air", kind="air", label="Air at the supply side",
            x=4, y=2, w=92, h=6,
            description=L(
                novice=(
                    "The air behind the switch, at the end with the power "
                    "supplies and fans. With normal airflow this is where "
                    "the air comes out, warm, after it has passed the "
                    "optics and the chips. With reverse airflow it is "
                    "where the air goes in, and the optics at the far end "
                    "get it last. Which of the two this switch has was "
                    "chosen when it was ordered, to suit the row of racks "
                    "it stands in."
                ),
                standard=(
                    "The aisle the supplies and fans face. On I/O-to-PSU "
                    "airflow this is the exhaust; on PSU-to-I/O it is the "
                    "intake, and the air reaches the optics after the "
                    "supplies and the switch chip have warmed it. No "
                    "temperature is shown: Dell's product page gives 0 to "
                    "45 °C operating and nothing per aisle."
                ),
                expert="PSU-side aisle: exhaust on I/O-to-PSU, intake on PSU-to-I/O.",
            ),
        ),
        SwitchRegion(
            id="psu-1", kind="supply", label="Supply 1",
            x=4, y=10, w=13, h=9, description=_PSU_DESC,
        ),
        *[_fan(i) for i in range(1, FANS + 1)],
        SwitchRegion(
            id="psu-2", kind="supply", label="Supply 2",
            x=83, y=10, w=13, h=9, description=_PSU_DESC,
        ),
        SwitchRegion(
            id="cpu", kind="cpu", label="Control processor",
            x=4, y=21, w=26, h=13,
            description=(
                "The small computer that runs the network operating system. "
                "Dell's Z-series page (read 2026-12-18) lists Enterprise "
                "SONiC Distribution by Dell Technologies and SmartFabric "
                "OS10 for this switch. The processor model and memory size "
                "are on Dell's specification sheet, which was not re-read, "
                "so the twin does not name them."
            ),
        ),
        SwitchRegion(
            id="asic", kind="asic", label="Switch chip",
            x=32, y=21, w=64, h=13,
            description=L(
                novice=(
                    "The main chip, the part that moves the data. Every "
                    "one of the 32 sockets is wired to it. Dell says it "
                    f"can look at {FORWARDING_BPPS} billion packets every "
                    "second and holds a small store of memory for packets "
                    "that have to wait a moment. It sits in the middle of "
                    "the box, so whichever way the air goes, it warms the "
                    "air before that air leaves."
                ),
                standard=(
                    f"A {SWITCH_CHIP} (Dell's comparison page, read "
                    f"2026-12-18): {PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps "
                    f"switch capacity, {FORWARDING_BPPS} Bpps forwarding, "
                    f"{BUFFER_MB} MB of buffer, which is "
                    f"{buffer_per_port_mb():.3f} MB a port if split evenly "
                    "(it is shared, not split). It sits between the cages "
                    "and the fans, so on reverse airflow its heat reaches "
                    "the optics."
                ),
                expert=(
                    f"{SWITCH_CHIP}: {PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps, "
                    f"{FORWARDING_BPPS} Bpps, {BUFFER_MB} MB (Dell)."
                ),
            ),
        ),
        SwitchRegion(
            id="ports", kind="optics", label="32 QSFP56-DD cages · 400 GbE",
            x=4, y=36, w=80, h=18,
            description=L(
                novice=(
                    "The 32 sockets on the front of the switch, in two rows "
                    "of sixteen. Each takes one optic. The picture tints a "
                    "socket by how many watts its optic draws against the "
                    "most that socket may hold. On a switch with normal "
                    f"airflow that is {ALL_PORT_WATTS} watts, or "
                    f"{HIGH_POWER_WATTS} in four sockets, which are "
                    "outlined. On a switch with reverse airflow no socket "
                    f"may hold more than {ALL_PORT_WATTS}, and Dell's "
                    "exact limit there may be lower still. A refused optic "
                    "is marked and its socket stays dark. Dell does not "
                    "say which four sockets may take the big optics, so "
                    "this twin lets the first four it meets."
                ),
                standard=(
                    f"32 QSFP56-DD cages at 400 GbE (Dell's comparison "
                    f"page), drawn in two rows of sixteen. Dell's sheet "
                    f"(quoted, not re-read): up to {ALL_PORT_WATTS} W "
                    f"optics in all QSFP56-DD ports, and up to "
                    f"{HIGH_POWER_PORTS} ports of {HIGH_POWER_WATTS} W "
                    f"when airflow is I/O to PSU. Each cage is tinted by "
                    f"its optic's watts against its ceiling; the "
                    f"{HIGH_POWER_PORTS} high-power ports are outlined on "
                    f"normal airflow. The sheet does not say which "
                    f"{HIGH_POWER_PORTS} ports, so the twin lets any four. "
                    f"The cage numbering is illustrative."
                ),
                expert=(
                    f"32 x QSFP56-DD: {ALL_PORT_WATTS} W all ports, "
                    f"{HIGH_POWER_PORTS} x {HIGH_POWER_WATTS} W on "
                    f"I/O-to-PSU only (quoted). Which four: unpublished."
                ),
            ),
        ),
        SwitchRegion(
            id="sfp-ports", kind="ports", label="2 SFP+",
            x=86, y=36, w=10, h=18,
            description=(
                "Two 10 GbE SFP+ ports (Dell's comparison page, read "
                "2026-12-18). They are outside the optics budget this twin "
                "adds up: Dell's two sentences are about the QSFP56-DD "
                "ports. Their position on the faceplate is illustrative."
            ),
        ),
        SwitchRegion(
            id="io-side-air", kind="air", label="Air at the port side",
            x=4, y=56, w=92, h=6,
            description=L(
                novice=(
                    "The air in front of the switch, at the end with the "
                    "sockets. With normal airflow this is where the air "
                    "goes in, so the optics get it first, before anything "
                    "has warmed it. That is why Dell allows the four "
                    "biggest optics only on a switch built this way. With "
                    "reverse airflow this is where the warm air comes out, "
                    "past the optics."
                ),
                standard=(
                    "The aisle the ports face. On I/O-to-PSU airflow this "
                    "is the intake and the optics get the coolest air in "
                    f"the chassis, which is the condition Dell attaches to "
                    f"its {HIGH_POWER_PORTS} ports of {HIGH_POWER_WATTS} W "
                    "(quoted). On PSU-to-I/O it is the exhaust."
                ),
                expert="Port-side aisle: intake on I/O-to-PSU, exhaust on PSU-to-I/O.",
            ),
        ),
    ],
    stats=[
        Stat(label="Ports", value="32 x 400 GbE QSFP56-DD, 2 x 10 GbE SFP+ (Dell)"),
        Stat(label="Switch chip", value=f"{SWITCH_CHIP} (Dell)"),
        Stat(label="Switch capacity", value=f"{PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps (Dell); port sum {port_sum_gbps():,} Gb/s"),
        Stat(label="Forwarding", value=f"{FORWARDING_BPPS} Bpps (Dell)"),
        Stat(label="Buffer", value=f"{BUFFER_MB} MB (Dell)"),
        Stat(label="Optics per port", value=f"{ALL_PORT_WATTS} W in all ports; {HIGH_POWER_PORTS} ports at {HIGH_POWER_WATTS} W on I/O-to-PSU airflow (quoted, not re-read)"),
        Stat(label="Optics, every port full", value=f"{_C480} to {_C500} W (twin's sum of Dell's ceilings)"),
        Stat(label="Power", value=f"{TYPICAL_WATTS} W typical, {MAX_WATTS:,} W maximum (quoted, not re-read)"),
        Stat(label="Supplies", value="2 hot-swap, 1+1; non-redundant on 100 to 127 V (quoted, not re-read)"),
        Stat(label="Fans", value="7 hot-swap fan modules, 6+1; I/O to PSU or PSU to I/O (quoted, not re-read)"),
        Stat(label="Input", value="100 to 240 VAC, 50/60 Hz (Dell)"),
        Stat(label="Operating range", value="0 to 45 °C, 5 to 90% RH non-condensing (Dell)"),
        Stat(label="Form", value="1RU fixed ports (Dell)"),
        Stat(label="Price", value="Contact Sales; Dell lists none"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: the reverse-airflow threshold",
            detail=(
                "Dell's installation guide, as quoted in DCI-387, says \"Reverse airflow "
                "switches do not support high-power cables or optics\" and that 400 GbE "
                "transceivers and active cables may exceed the supported threshold. "
                "Neither it nor the specification sheet, as quoted, gives the threshold "
                "in watts, and the guide that might (Dell's PowerSwitch high-power "
                "optics guide) is on Dell's support site, which refused this project's "
                f"request (HTTP 403, 2026-12-18). The twin refuses optics over "
                f"{ALL_PORT_WATTS} W on reverse airflow and marks every other optic "
                "there to confirm."
            ),
        ),
        OpenQuestion(
            title="Open question: which four ports take 20 W",
            detail=(
                f"The sheet, as quoted, allows \"up to four ports of {HIGH_POWER_WATTS}W "
                "optics\" on I/O-to-PSU airflow and does not say which. On a real "
                "switch it may be four particular cages. The twin lets any four, the "
                "first four in port order, and says so on the map."
            ),
        ),
        OpenQuestion(
            title="Open question: how 5.2 Bpps is counted",
            detail=(
                f"Dell's pages give a forwarding rate of {FORWARDING_BPPS} Bpps and do "
                f"not say whether it counts one direction or both. Shared evenly by "
                f"{QSFP_DD_PORTS} ports and read as one direction it is "
                f"{_PER_PORT:.1f} Mpps a port, which covers a {QSFP_DD_GBPS} GbE "
                f"port at line rate for frames of about {_FLOOR:.0f} bytes and up; "
                f"read as both directions the floor is about {_FLOOR2:.0f} bytes. At "
                f"{MIN_FRAME_BYTES}-byte frames a port needs "
                f"{line_rate_mpps(QSFP_DD_GBPS):.0f} Mpps and the box "
                f"{box_line_rate_bpps():.1f} Bpps. All of this but the "
                f"{FORWARDING_BPPS} is the twin's arithmetic, an estimate, and no test "
                "report was found that settles it."
            ),
        ),
        OpenQuestion(
            title="Open question: what the 1,404 W maximum assumes",
            detail=(
                f"If Dell's {MAX_WATTS:,} W maximum includes every port at "
                f"{ALL_PORT_WATTS} W, the chassis without optics peaks near "
                f"{MAX_WATTS:,} - {_C480} = "
                f"{chassis_peak_estimate_watts(_C480):,.0f} W; if it includes the four "
                f"{HIGH_POWER_WATTS} W ports as well, near "
                f"{chassis_peak_estimate_watts(_C500):,.0f} W. The sheet, as quoted, "
                "states neither, so both are estimates and each is shown with its "
                "assumption."
            ),
        ),
        OpenQuestion(
            title="Open question: one supply's wattage, and what low line costs",
            detail=(
                "Dell's sheet, as quoted, says the supplies are 1+1 and that \"the "
                "100-127V lowline solution is non-redundant\", and gives no wattage for "
                "one supply. The twin plays the stated rule at a full faceplate: on "
                "100 to 127 V a pulled supply powers the switch off. A lightly loaded "
                "switch might stay up on one supply; nothing read says where that "
                "line is."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch Z9432F-ON product page, US (read 2026-12-18): 1RU fixed ports, up to 5.2 Bpps, 100-240 VAC, 0-45 °C, Contact Sales",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — data-centre switches comparison page, US (read 2026-12-18): 32 x 400 GbE QSFP56-DD + 2 x 10 GbE SFP+, Trident4-X11, 12.8 Tbps, 5.2 Bpps, 132 MB",
            url=COMPARISON_PAGE,
        ),
        SourceLink(
            label="Dell — PowerSwitch Z-series page, US (read 2026-12-18): Z9432F-ON 1RU, up to 5.2 Bpps, Enterprise SONiC and SmartFabric OS10",
            url=SERIES_PAGE_US,
        ),
        SourceLink(
            label="Dell — PowerSwitch Z-series page, Canada (read 2026-12-18): the same figures as the US page",
            url=SERIES_PAGE_CA,
        ),
        SourceLink(
            label="Dell — PowerSwitch Z9432F-ON spec sheet (refused 403 on 2026-12-18; its optics ceilings, watts, supplies and fans are quoted from DCI-387, not re-read)",
            url=SPEC_SHEET,
        ),
        SourceLink(
            label="Dell — Z9432F-ON support documents, installation guide (refused 403 on 2026-12-18; the reverse-airflow sentence is quoted from DCI-387, not re-read)",
            url=SUPPORT_DOCS,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
OPTICS_INTRO_TITLE = L(
    novice="A thin switch where the direction of the air decides which plug-in parts it will take",
    plain="In a 1U switch, the fans' direction decides which optics fit",
    standard="In 1U the optics are a power budget, and the fans' direction sets it",
    technical="Z9432F-ON: 15 W per port, 4 x 20 W on I/O-to-PSU airflow only, up to 500 W of optics",
    expert="Z9432F-ON: 15 W/port, 4 x 20 W on I/O-to-PSU only",
)

OPTICS_INTRO = L(
    novice=(
        "Watch one switch start up with all 32 of its sockets full. Four of "
        "the plug-in optics want 20 watts each and the rest want 15. The "
        "switch checks each one against Dell's rule, and the rule depends "
        "on which way the fans blow. Here the air comes in at the sockets, "
        "so all 32 are accepted and together they draw "
        f"{_C500} watts. The counter to watch is optics refused. It stays "
        "at zero. Beside it is what the same optics would meet in a switch "
        "with its fans the other way round: four refused. Later a fan "
        "fails and a power supply is pulled, and nothing stops."
    ),
    plain=(
        "The trace starts one Z9432F-ON with every port full: four optics "
        f"at {HIGH_POWER_WATTS} W and 28 at {ALL_PORT_WATTS} W. With air "
        f"entering at the ports, Dell's rule accepts all of them: {_C500} W "
        "of optics, none refused. The same optics in a reverse-airflow "
        "switch would have four refused. Then one fan fails and one supply "
        "is pulled, and the switch keeps running. Other builds are under "
        "Other builds."
    ),
    standard=(
        "The trace brings up one Z9432F-ON with a full faceplate: four "
        f"optics at {HIGH_POWER_WATTS} W and 28 at {ALL_PORT_WATTS} W "
        "(illustrative classes). On I/O-to-PSU airflow Dell's two "
        f"sentences (quoted, not re-read) accept all 32: 4 x "
        f"{HIGH_POWER_WATTS} + 28 x {ALL_PORT_WATTS} = {_C500} W, "
        f"{_SHARE:.1f}% of the {MAX_WATTS:,} W maximum. Optics refused is 0 "
        "on every step; the same faceplate on reverse airflow reads 4. "
        "Then one fan of seven fails (6+1) and one supply is pulled on 200 "
        "to 240 V (1+1), and no link drops. Four other builds reverse the "
        "air, add a fifth 20 W optic, move to 100 to 127 V, or fail a "
        "second fan."
    ),
    technical=(
        f"Full faceplate, 4 x {HIGH_POWER_WATTS} W + 28 x "
        f"{ALL_PORT_WATTS} W on I/O-to-PSU: {_C500} W, 0 refused; same map "
        "on PSU-to-I/O: 4 refused. Fan fault within 6+1, PSU pull within "
        "1+1 at high line. Scenarios: reverse airflow, fifth 20 W optic, "
        "low line (non-redundant), second fan."
    ),
    expert=(
        f"4 x {HIGH_POWER_WATTS} + 28 x {ALL_PORT_WATTS} = {_C500} W on "
        "I/O-to-PSU, 0 refused; reverse: 4. 6+1 fans, 1+1 PSUs at high line."
    ),
)
