"""Map data: one PowerSwitch S3248T-ON, the racks it manages, the site
management core above it, and the data fabric it does not depend on.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom:

* the site's **management core** and, apart from it, the **data fabric**;
* the two 100 GbE **uplinks**;
* the **switch** (48 RJ45, 4 SFP+ and 2 QSFP28 cages, drawn by the frontend
  from the region) with one **power supply** bay at each end;
* three **racks**, each a set of management endpoints the frontend draws
  from the trace.

Geometry lessons, pinned by tests: the two supplies are mirrored about the
switch, because either can carry it; the data fabric touches nothing on the
management path; the racks are identical.
"""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    COMPARISON_CAPACITY_GBPS,
    COMPARISON_MPPS,
    COPPER_PORTS,
    DEFAULT_RACK,
    FABRIC_GBPS,
    FORWARD_MPPS,
    LATENCY_US,
    MAX_BTU_PER_HOUR,
    MAX_WATTS,
    PSU_WATTS,
    btu_from_watts,
    downlink_gbps,
    endpoints,
    frame_bytes_at,
    min_frame_mpps,
    port_sum_gbps,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
    uplink_gbps,
    watts_from_btu,
)
from .leveling import L
from .models import OobAnatomy, OobRegion, OpenQuestion, Photo, SourceLink, Stat

_PER = endpoints()
_RACKS = racks_per_switch()
_USED = ports_used()
_FREE = ports_spare()
_LOAD1 = f"{100 * psu_load(1):.1f}"
_LOAD2 = f"{100 * psu_load(2):.1f}"

FACEPLATE_ILLO = Photo(
    url="/s3248t-faceplate.svg",
    caption=(
        "The S3248T-ON's ports and the sum on them: 48 x 1 + 4 x 10 + 2 x 100 "
        "= 288 Gb/s one way, 576 Gb/s counting both directions. The two "
        "100 GbE ports are on the rear of the real switch."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: The Dell pages this project read on 2026-12-19, and the spec sheet that
#: refused it. Labels say which.
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/networking-s3248t-on"
COMPARISON_PAGE = "https://www.dell.com/en-us/shop/cty/sf/networking-data-center-switches"
BLOG = "https://www.dell.com/en-us/blog/dell-powerswitch-s3248t-on-the-future-of-out-of-band-management/"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-s3248t-on-spec-sheet.pdf"  # noqa: E501

_RACK_DESC = L(
    novice=(
        "A rack of equipment. Each small square is one thing that can be "
        "looked after from a distance: the small always-on computer inside "
        "each server (Dell calls it iDRAC), the management socket of each "
        "of the rack's big data switches, the network card in each power "
        "strip, and the rack's controller. Each has one thin network cable "
        "to the management switch above. What is in the rack is this "
        "twin's example; change it on the main page."
    ),
    standard=(
        f"One rack's management endpoints, {_PER} in the default build: "
        f"{DEFAULT_RACK.servers} iDRAC dedicated ports, "
        f"{DEFAULT_RACK.fabric_switches} data-fabric switch management "
        f"ports, {DEFAULT_RACK.pdus} PDU network cards and "
        f"{DEFAULT_RACK.controllers} rack controller. Each is single-homed "
        "to one 1 GbE copper port on the S3248T-ON. The counts are "
        "illustrative, not Dell's."
    ),
    expert=f"{_PER} single-homed OOB endpoints per rack (illustrative).",
)

_PSU_DESC = L(
    novice=(
        "One of the switch's two power supplies. Each can deliver 550 "
        "watts, and Dell says the whole switch never draws more than "
        f"{MAX_WATTS}. So one supply could run the switch with plenty to "
        "spare, and the second is there in case the first fails or its "
        "power cord loses electricity. A supply can be pulled out and "
        "replaced while the switch keeps running."
    ),
    standard=(
        f"A {PSU_WATTS} W AC hot-swappable supply (Dell product page, "
        "which lists it under optional power supplies as one that 'adds "
        f"redundancy'). Dell's maximum draw for the switch is {MAX_WATTS} "
        f"W: {_LOAD1}% of one supply, {_LOAD2}% of each when two share. "
        "Dell sells it with either airflow direction. Dell's page says "
        "'80% or better' efficiency; Dell's blog says 80 PLUS Platinum."
    ),
    expert=f"{PSU_WATTS} W hot-swap PSU; {MAX_WATTS} W max = {_LOAD1}% single, {_LOAD2}% shared.",
)


def _rack(i: int, x: float) -> OobRegion:
    return OobRegion(
        id=f"rack-{i}", kind="rack", label=f"Rack {i}",
        x=x, y=40, w=30, h=27, description=_RACK_DESC,
    )


def _psu(i: int, x: float) -> OobRegion:
    return OobRegion(
        id=f"psu-{i}", kind="power", label=f"PSU {i}",
        x=x, y=19, w=9, h=15, description=_PSU_DESC,
    )


ANATOMY = OobAnatomy(
    id="s3248t-on-oob",
    name="PowerSwitch S3248T-ON · the management network for a row",
    vendor="Dell Technologies",
    form_factor="1U switch, 43.5 x 434 x 400 mm, 6.99 kg",
    generation="48 x 1 GbE copper, 4 x 10 GbE SFP+, 2 x 100 GbE QSFP28",
    year=2024,
    width=100,
    height=70,
    photo=FACEPLATE_ILLO,
    overview=L(
        novice=(
            "This is the network that looks after the other equipment. "
            "Every server has a small computer inside that stays on when "
            "the server is off, so staff can restart it or see what went "
            "wrong from a desk somewhere else. Data switches and power "
            "strips have a socket for the same purpose. All of those "
            "sockets are cabled to the switch in the middle of this "
            "picture, a Dell PowerSwitch S3248T-ON with 48 sockets. Above "
            "it is the site's management network. To the right, drawn "
            "apart, is the main data network, which this one never uses: "
            "that is the point of it. The traffic here is tiny, so the "
            f"switch does not run out of speed. It runs out of sockets: "
            f"{_RACKS} racks use {_USED} of the 48."
        ),
        plain=(
            "One S3248T-ON as the management switch for a row. Each "
            "server's iDRAC, each data switch's management port and each "
            f"PDU takes one of its 48 copper ports: {_RACKS} racks at "
            f"{_PER} ports use {_USED} and leave {_FREE}. Two "
            "100-gigabit uplinks reach the site's management core. The "
            "data fabric is drawn apart because this network does not "
            "pass through it. The rack contents are an example."
        ),
        standard=(
            "One PowerSwitch S3248T-ON as the out-of-band management "
            "switch for a row: 48 RJ45 ports at 1 GbE, 4 SFP+ at 10 GbE "
            "and 2 rear QSFP28 at 100 GbE (Dell). Dell's port speeds add "
            f"to {port_sum_gbps()} Gb/s, half its {FABRIC_GBPS} Gb/s "
            "full-duplex fabric figure, so every port can run at line "
            "rate at once; the copper side is 48 Gb/s against "
            f"{uplink_gbps()} of uplink. What binds is the port count: "
            f"{_RACKS} racks at {_PER} endpoints use {_USED} of 48. What "
            "matters next is survival: the management path shares "
            "nothing with the data fabric, and one 550 W supply carries "
            f"the {MAX_WATTS} W maximum at {_LOAD1}%. The rack contents "
            "are illustrative."
        ),
        technical=(
            "S3248T-ON as OOB ToR/EoR for a row: 48 x 1GBASE-T, 4 x "
            f"SFP+, 2 x QSFP28; port sum {port_sum_gbps()}G = half "
            f"Dell's {FABRIC_GBPS}G full duplex. Copper to uplink "
            f"{downlink_gbps()}G/{uplink_gbps()}G. Port-bound: "
            f"{_RACKS} x {_PER} = {_USED}/48. Disjoint from the data "
            f"fabric; 1+1 PSU at {_LOAD1}% single (max draw)."
        ),
        expert=(
            f"S3248T-ON OOB: {_USED}/48 ports for {_RACKS} racks, "
            f"{downlink_gbps()}G vs {uplink_gbps()}G up, PSU {_LOAD1}% single."
        ),
    ),
    regions=[
        OobRegion(
            id="mgmt-core", kind="core", label="Site management core",
            x=24, y=2, w=40, h=7,
            description=L(
                novice=(
                    "The middle of the site's management network: the "
                    "place staff connect to when they want to reach any "
                    "piece of equipment's management socket. This twin "
                    "does not look inside it; it is here so the two "
                    "upward links have somewhere to go."
                ),
                standard=(
                    "The site's management core: the routers or switches "
                    "the row's management switches uplink to, and where "
                    "operators and tools reach iDRACs from. Not modelled "
                    "beyond being the far end of the two uplinks."
                ),
                expert="Management core / aggregation. Not modelled.",
            ),
        ),
        OobRegion(
            id="data-fabric", kind="fabric", label="Data fabric",
            x=74, y=2, w=24, h=7,
            description=L(
                novice=(
                    "The main network that carries the servers' real "
                    "work, built from much bigger switches. It is drawn "
                    "off to one side with no line to anything else, "
                    "because the management network does not use it. "
                    "When it breaks, the management network is how it "
                    "gets fixed."
                ),
                standard=(
                    "The data fabric: the leaf and spine switches that "
                    "carry workload traffic. No management frame crosses "
                    "it in this design, and each of its switches has its "
                    "own management port on the S3248T-ON. Other twins "
                    "model it (the PowerSwitch S5448F-ON pair, the "
                    "SN6000 fabric); here it is only something that can "
                    "fail."
                ),
                expert="Data fabric: disjoint from OOB; its switches' mgmt ports land here.",
            ),
        ),
        OobRegion(
            id="uplinks", kind="uplink", label="2 x 100 GbE uplinks",
            x=34, y=11.5, w=20, h=4.5,
            description=L(
                novice=(
                    "The two fast links from the back of the switch up "
                    "to the management core. Each carries 100 gigabits "
                    "per second. All 48 front sockets together could "
                    "send 48 at most, so either link alone is more than "
                    "enough. There are two so that one can fail."
                ),
                standard=(
                    "The two integrated rear 100 GbE QSFP28 uplink ports "
                    f"(Dell). {uplink_gbps()} Gb/s against "
                    f"{downlink_gbps()} Gb/s of copper: the copper side "
                    "is undersubscribed about four to one, and one "
                    "uplink alone still exceeds it. The second is for "
                    "survival."
                ),
                expert=f"2 x QSFP28 100G rear: {downlink_gbps()}G/{uplink_gbps()}G, either suffices.",
            ),
        ),
        _psu(1, 2),
        OobRegion(
            id="switch", kind="switch", label="PowerSwitch S3248T-ON",
            x=13, y=19, w=74, h=15,
            description=L(
                novice=(
                    "The management switch: one flat box, about as wide "
                    "as the rack and 4.4 centimetres tall. The 48 small "
                    "squares are its ordinary network sockets, one for "
                    "each piece of equipment it looks after. The four "
                    "next to them are faster fibre sockets, and the two "
                    "large ones lead up to the rest of the management "
                    "network (on the real switch those two are on the "
                    "back). A square lights when something is linked to "
                    "it and turns red if the socket fails."
                ),
                standard=(
                    "The PowerSwitch S3248T-ON: 1U, 48 RJ45 ports "
                    "auto-sensing 10M/100M/1G, 4 SFP+ ports at 10G and 2 "
                    "integrated rear QSFP28 uplinks at 100GbE; fabric "
                    f"capacity {FABRIC_GBPS} Gb/s full duplex and "
                    f"forwarding rate {FORWARD_MPPS} Mpps on Dell's "
                    f"product page ({COMPARISON_CAPACITY_GBPS} Gb/s and "
                    f"{COMPARISON_MPPS} Mpps on Dell's comparison page). "
                    "It runs Enterprise SONiC or SmartFabric OS10. The "
                    "uplink cages are drawn on the front for the "
                    "arithmetic; on the real switch they are at the rear."
                ),
                expert=(
                    f"48 x 1GBASE-T + 4 x SFP+ + 2 x QSFP28 (rear), "
                    f"TD3-X3, {BUFFER_MB} MB, {LATENCY_US} us; SONiC or OS10."
                ),
            ),
        ),
        _psu(2, 89),
        _rack(1, 2),
        _rack(2, 35),
        _rack(3, 68),
    ],
    stats=[
        Stat(label="Form factor",
             value="1U, 43.5 x 434 x 400 mm, 6.99 kg (Dell product page)"),
        Stat(label="Copper ports",
             value=f"{COPPER_PORTS} x RJ45 10M/100M/1G auto-sensing (Dell product page)"),
        Stat(label="Fibre and uplink ports",
             value="4 x 10G SFP+, 2 x rear 100GbE QSFP28 (Dell product page)"),
        Stat(label="The switch's own management ports",
             value=("one 10/100/1000BASE-T management port, an RJ45 console, a MicroUSB "
                    "console and a USB Type A port (Dell product page); not drawn on the map")),
        Stat(label="Port sum",
             value=f"48 + 40 + 200 = {port_sum_gbps()} Gb/s one way (computed)"),
        Stat(label="Fabric capacity",
             value=(f"{FABRIC_GBPS} Gb/s full duplex (Dell product page); "
                    f"{COMPARISON_CAPACITY_GBPS} Gbps (Dell comparison page)")),
        Stat(label="Forwarding rate",
             value=(f"{FORWARD_MPPS} Mpps (Dell product page); {COMPARISON_MPPS} Mpps "
                    f"(Dell comparison page); {min_frame_mpps():.1f} Mpps is the port sum "
                    "in 64-byte frames (computed)")),
        Stat(label="Switching chip, buffer, latency",
             value=f"Broadcom Trident3-X3, {BUFFER_MB} MB, {LATENCY_US} µs (Dell comparison page)"),
        Stat(label="Power, maximum", value=f"{MAX_WATTS} W (Dell product page)"),
        Stat(label="Thermal output, maximum",
             value=(f"{MAX_BTU_PER_HOUR} BTU/hr (Dell product page), which is "
                    f"{watts_from_btu():.1f} W; {MAX_WATTS} W is {btu_from_watts():.1f} BTU/hr "
                    "(computed). The page's two figures do not agree")),
        Stat(label="Power supplies",
             value=(f"{PSU_WATTS} W AC hot-swappable, either airflow; the second is listed "
                    "as an option that adds redundancy (Dell product page)")),
        Stat(label="Supply load at maximum draw",
             value=f"{_LOAD1}% on one supply, {_LOAD2}% each on two (computed)"),
        Stat(label="Supply efficiency",
             value=("'80% or better in all operating modes' (Dell product page); "
                    "'80PLUS Platinum certified' (Dell blog)")),
        Stat(label="Power input", value="100-240 VAC 50/60 Hz (Dell product page)"),
        Stat(label="Operating range",
             value="0 to 45 °C, 8 to 90% RH non-condensing (Dell product page)"),
        Stat(label="Network OS",
             value="Enterprise SONiC Distribution by Dell Technologies, or SmartFabric OS10 (Dell product page)"),
        Stat(label="Racks per switch",
             value=(f"{_RACKS} at {_PER} endpoints a rack, {_FREE} ports spare "
                    "(illustrative rack, computed)")),
        Stat(label="Price", value="Not listed: Contact Sales (Dell product page)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: two capacities and two forwarding rates",
            detail=(
                f"Dell's product page gives a switch fabric capacity of {FABRIC_GBPS} Gb/s "
                f"(full duplex) and a forwarding rate of {FORWARD_MPPS} Mpps. Dell's "
                f"data-centre switch comparison page gives {COMPARISON_CAPACITY_GBPS} Gbps "
                f"and {COMPARISON_MPPS} Mpps for the same switch. Each pair differs by "
                f"exactly two. The capacity is explained by the port sum: 48 x 1 + 4 x 10 "
                f"+ 2 x 100 = {port_sum_gbps()} Gb/s one way, {2 * port_sum_gbps()} "
                f"counting both directions. The packet rates are not explained the same "
                f"way: {port_sum_gbps()} Gb/s of 64-byte frames (84 bytes on the wire) is "
                f"{min_frame_mpps():.1f} Mpps, which is above {COMPARISON_MPPS} and below "
                f"{FORWARD_MPPS}; {COMPARISON_MPPS} Mpps is line rate only for frames of "
                f"{frame_bytes_at(COMPARISON_MPPS):.0f} bytes or more. Neither page says "
                f"what it counts, and the twin does not pick one."
            ),
        ),
        OpenQuestion(
            title="Open question: thermal output against watts",
            detail=(
                f"Dell's product page lists a maximum power consumption of {MAX_WATTS} W "
                f"and a maximum thermal output of {MAX_BTU_PER_HOUR} BTU/hr. One watt is "
                f"3.412 BTU/hr, so {MAX_WATTS} W is {btu_from_watts():.1f} BTU/hr, and "
                f"{MAX_BTU_PER_HOUR} BTU/hr is {watts_from_btu():.1f} W. The two figures "
                f"on the one page differ by about two. The twin uses {MAX_WATTS} W for "
                f"the supply load, because it is the larger and so the safer for that "
                f"sum, and shows both."
            ),
        ),
        OpenQuestion(
            title="Open question: supply efficiency, and whether the second supply is fitted",
            detail=(
                "Dell's product page says 'Power supply efficiency: 80% or better in all "
                "operating modes' and lists both 550 W supplies under 'Optional Power "
                "Supplies', each as one that 'adds redundancy to S3248T-ON'. Dell's blog "
                "says the switch 'comes equipped with dual internal hot-swappable 80PLUS "
                "Platinum certified power supplies'. The twin quotes each with its source "
                "and fits two supplies in its trace."
            ),
        ),
        OpenQuestion(
            title="Not found: typical power, fan count, MAC table, stacking",
            detail=(
                "The pages read give no typical power draw, fan count, MAC table size or "
                "stacking statement. Dell's S3248T-ON spec sheet, which may, refused this "
                "project's request (HTTP 403, 2026-12-19). The twin puts no watts on a "
                "trace step and draws no fans."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch S3248T-ON product page, US (read 2026-12-19): ports, 576 Gbps full duplex, 800 Mpps, 212 W, 349.06 BTU/hr, 550 W supplies, 100-240 VAC, 0-45 °C, 6.99 kg, SONiC or OS10, Contact Sales",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — data-centre switches comparison page, US (read 2026-12-19): S3248T-ON Trident3-X3, 288 Gbps, 400 Mpps, 8 MB, 2.38 µs",
            url=COMPARISON_PAGE,
        ),
        SourceLink(
            label="Dell blog — PowerSwitch S3248T-ON: The Future of Out-of-Band Management (read 2026-12-19): out-of-band role in GenAI fabrics, either airflow, dual 80PLUS Platinum supplies, Enterprise SONiC 4.4",
            url=BLOG,
        ),
        SourceLink(
            label="Dell — PowerSwitch S3248T-ON spec sheet (refused 403 on 2026-12-19; nothing in this twin is taken from it)",
            url=SPEC_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
OOB_INTRO_TITLE = L(
    novice="The switch that still answers when the main network is down, and what it runs out of",
    plain="A management switch runs out of ports, not speed, and has to outlive the data network",
    standard="A management network is sized by ports and by what it survives, not by bandwidth",
    technical="S3248T-ON out-of-band: port-bound at 39 of 48, disjoint from the data fabric, 1+1 power",
    expert="S3248T-ON OOB: port-bound, fabric-disjoint, 1+1 PSU",
)

OOB_INTRO = L(
    novice=(
        "Watch one switch become the management network for a row of "
        "racks. It gets power, then a second power supply. Then the thin "
        "cables from every server's always-on helper computer, every data "
        f"switch and every power strip are plugged in: {_USED} of its 48 "
        "sockets. A day later the main data network breaks in one rack. "
        "The counter to watch is iDRACs cut off. It stays at zero, "
        "because this network is separate. Beside it is what would have "
        "happened if the helper computers had shared the main network: "
        "eight cut off. After that a power supply is pulled and a socket "
        "fails."
    ),
    plain=(
        "The trace brings up one S3248T-ON as the management switch for "
        f"{_RACKS} racks. {_USED} of its 48 copper ports fill and "
        f"{_FREE} are left, while its uplinks stay about four times "
        "wider than everything below them. Then three things go wrong: "
        "the data fabric fails in one rack, a supply is pulled and a "
        "copper port dies. No iDRAC is cut off by any of them. The rack "
        "contents are an example you can change under the map."
    ),
    standard=(
        "The trace brings up one S3248T-ON as the out-of-band switch for "
        f"{_RACKS} racks of {_PER} management endpoints: {_USED} of 48 "
        f"copper ports, {_FREE} spare, {downlink_gbps()} Gb/s of copper "
        f"under {uplink_gbps()} Gb/s of uplink. Then it survives three "
        "faults: the data fabric stops in one rack (iDRACs cut off 0, "
        "against 8 if they were reached in-band), one supply is pulled "
        f"(the other at {_LOAD1}% of its rating at Dell's maximum draw), "
        "and a copper port fails (one PDU dark until its cable moves to "
        "a spare). Port counts, watts and supply ratings are Dell's; the "
        "racks, the faults and the timings are illustrative."
    ),
    technical=(
        f"OOB bring-up: {_USED}/48 1G ports for {_RACKS} x {_PER} "
        f"endpoints, {downlink_gbps()}G/{uplink_gbps()}G. Faults: data "
        f"fabric down in one rack (0 iDRACs lost; 8 in-band), PSU pull "
        f"({_LOAD1}% on one at max draw), port failure (single-homed "
        "endpoint dark until re-patched)."
    ),
    expert=f"{_USED}/48 ports; fabric down: 0 lost (8 in-band); PSU pull {_LOAD1}%; port fail -> spare.",
)
