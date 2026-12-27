"""Map data: two PowerSwitch S5224F-ON switches at the top of a rack, and
the 24 servers under them.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom it reads as the path a frame takes
out of the rack:

* two **spine** switches and the **uplink band** of routed 100 GbE links;
* two **switch** blocks (24 SFP28 and 4 QSFP28 cages each, drawn by the
  frontend from the region) with their **power supplies and fans** on the
  outer edge; the **pair link** and the **heartbeat** in the gap between;
* 24 **servers**, each with one cable to each switch (the frontend derives
  the cables from region kinds).

The two switches are drawn side by side so the two faceplates can be read
against each other. In a rack each is a full-width 1U unit and one sits
above the other; the caption says so.

Geometry lessons, pinned by tests: the two switches are identical and
mirrored, because neither is privileged; the pair link sits strictly between
them, above the heartbeat; there is one server per SFP28 port.
"""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    FORWARDING_FIGURES,
    LATENCY_NS,
    MAX_WATTS,
    PUBLISHED_CAPACITY_GBPS,
    QSFP28_PORTS,
    SFP28_PORTS,
    TYPICAL_WATTS,
    buffer_per_port_mb,
    buffer_per_port_ms,
    build_budget,
    BUILD_BY_ID,
    line_rate_mpps,
    oversub,
    port_sum_gbps,
    power_band,
)
from .leveling import L
from .models import FabricAnatomy, FabricRegion, OpenQuestion, Photo, SourceLink, Stat

_ALONE = oversub()
_PAIR = build_budget(BUILD_BY_ID["vlt-pair-100g"])
_ONE = build_budget(BUILD_BY_ID["vlt-pair-100g-one-link"])
_BAND = power_band()

RACK_ILLO = Photo(
    url="/s5224f-faceplate.svg",
    caption=(
        "One S5224F-ON faceplate and its port arithmetic: 24 x 25 = 600 Gb/s "
        "down, 4 x 100 = 400 Gb/s up, 1.5:1 alone and 3:1 with two of the "
        "four uplink ports on the pair link."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: The Dell pages this project read on 2026-12-18, and the spec sheet that
#: refused it. Labels say which.
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/networking-s5224f-on"
COMPARISON_PAGE = "https://www.dell.com/en-us/shop/cty/sf/networking-data-center-switches"
SERIES_PAGE_CA = "https://www.dell.com/en-ca/shop/ipovw/networking-s-series-25-100gbe"
SERIES_PAGE_US = "https://www.dell.com/en-us/shop/povw/networking-s-series-25-100gbe"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell_emc_networking-s5200_on_spec_sheet.pdf"  # noqa: E501

_SPINE_DESC = L(
    novice=(
        "A bigger switch further up the network, which connects this rack "
        "to everything else: other racks, storage, the internet. The two "
        "switches in this rack each send their upward traffic here. Its "
        "make and model do not matter to this twin; it is drawn only so the "
        "upward cables have somewhere to go."
    ),
    plain=(
        "A spine switch: the next layer up, joining this rack to the rest "
        "of the network. Each top-of-rack switch runs its uplinks to both "
        "spines. The twin does not model it."
    ),
    standard=(
        "A spine switch or aggregation router. Each S5224F-ON's spine-facing "
        "QSFP28 ports land on both spines. Not modelled beyond being "
        "somewhere for the uplinks to go."
    ),
    technical=(
        "Spine or aggregation layer, L3 to each leaf. Each leaf splits its "
        "spine-facing QSFP28 ports across both. Not modelled."
    ),
    expert="Spine (L3). Not modelled.",
)

_SERVER_DESC = L(
    novice=(
        "A server in the rack. It has two network cables, one to each of "
        "the two switches above, each carrying 25 gigabits per second. Once "
        "the two switches are a pair, the server joins its two cables into "
        "one 50-gigabit connection. If either switch restarts, the server "
        "carries on with the other cable at half the speed."
    ),
    plain=(
        "A server with two 25-gigabit ports, one cabled to each switch. As "
        "a pair the switches let it use both as one 50-gigabit link; with "
        "one switch away it has 25."
    ),
    standard=(
        "A server with two 25 GbE ports, one cabled to each switch's SFP28 "
        "ports and bonded with LACP. 24 servers use all 24 SFP28 ports on "
        "each switch (an illustrative rack). With the pair formed each bond "
        "runs at 50 Gb/s; with one switch away, 25 Gb/s on the remaining "
        "member."
    ),
    technical=(
        "Host with a 2 x 25G LACP bond, one member per VLT peer. 50G with "
        "both peers forwarding, 25G on one."
    ),
    expert="Host, 2 x 25G LACP, one member per peer.",
)

_POWER_DESC = L(
    novice=(
        "The switch's power supplies and fans, at the back of the box. "
        "There are two power supplies and four fan units. Dell's sheet "
        f"gives two power figures: about {TYPICAL_WATTS} watts in typical "
        f"use and {MAX_WATTS} watts at most. The gap between them is the "
        "plug-in optical parts, the fans at full speed and the heaviest "
        "traffic, and the sheet does not say how much each takes. These "
        "figures were copied from notes on the sheet, which could not be "
        "opened today."
    ),
    plain=(
        "Two power supplies and four fan modules. Dell's sheet lists "
        f"{TYPICAL_WATTS} W typical and {MAX_WATTS} W maximum, and does not "
        "split the difference between optics, fans and traffic. Quoted from "
        "notes on the sheet; it was not re-read."
    ),
    standard=(
        "Two AC power supplies and four fan modules, with the airflow "
        "direction (I/O panel to PSU, or PSU to I/O panel) chosen at order "
        f"time. {TYPICAL_WATTS} W typical and {MAX_WATTS} W maximum, "
        f"{_BAND.amps_110v} A at 110 VAC and {_BAND.amps_220v} A at 220 VAC, "
        f"{_BAND.btu_per_hour:,} BTU/h. All from Dell's S5200-ON spec sheet "
        "as quoted in DCI-392; the sheet refused this project's request, so "
        "quoted, not re-read. The sheet does not split the "
        f"{_BAND.headroom_watts} W between typical and maximum."
    ),
    technical=(
        f"2 AC PSUs, 4 fan modules, either airflow. {TYPICAL_WATTS} W typ / "
        f"{MAX_WATTS} W max, {_BAND.amps_110v} A at 110 V, "
        f"{_BAND.amps_220v} A at 220 V, {_BAND.btu_per_hour:,} BTU/h (sheet, "
        "quoted in DCI-392, not re-read). No per-optic figure published."
    ),
    expert=(
        f"2 PSU + 4 fans. {TYPICAL_WATTS}/{MAX_WATTS} W typ/max (sheet, "
        "quoted, not re-read)."
    ),
)


def _server(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"server-{i:02d}", kind="server", label=f"{i}",
        x=4 + 3.85 * (i - 1), y=50, w=3.45, h=10, description=_SERVER_DESC,
    )


def _switch(letter: str, x: float) -> FabricRegion:
    other = "B" if letter == "a" else "A"
    return FabricRegion(
        id=f"switch-{letter}", kind="switch", label=f"Switch {letter.upper()} · S5224F-ON",
        x=x, y=20, w=34, h=15,
        description=L(
            novice=(
                f"One PowerSwitch S5224F-ON. On its front are 24 small "
                f"ports for servers, each 25 gigabits per second, and four "
                f"larger ports, each 100 gigabits per second, that lead up "
                f"and out of the rack. 24 times 25 is {_ALONE.down_gbps}; "
                f"four times 100 is {_ALONE.up_gbps}. So even with every "
                f"upward port used for the way out, the servers can send "
                f"one and a half times what can leave. Each of the four "
                f"ports is drawn in the colour of what it is doing. Switch "
                f"{other} beside it is identical."
            ),
            plain=(
                f"A PowerSwitch S5224F-ON: 24 server ports at 25 gigabits "
                f"per second and four uplink ports at 100. That is "
                f"{_ALONE.down_gbps} Gb/s in and at most {_ALONE.up_gbps} "
                f"Gb/s out, 1.5:1. The four uplink ports are coloured by "
                f"what each is used for. Switch {other} is the same."
            ),
            standard=(
                f"A PowerSwitch S5224F-ON: 1RU, 24 x SFP28 at 25 GbE and 4 "
                f"x QSFP28 at 100 GbE (Dell). {_ALONE.down_gbps} Gb/s down "
                f"and {_ALONE.up_gbps} Gb/s up, 1.5:1 with every QSFP28 on "
                f"the spines. Dell's comparison page lists a Broadcom "
                f"Trident3-X5, a {BUFFER_MB} MB buffer and {LATENCY_NS} ns "
                f"latency. The four QSFP28 cages are drawn by role: spine, "
                f"pair link, or pair link with no peer. Switch {other} is "
                f"its identical peer."
            ),
            technical=(
                f"S5224F-ON: 24 x 25G SFP28 + 4 x 100G QSFP28, Trident3-X5, "
                f"{BUFFER_MB} MB shared buffer, {LATENCY_NS} ns (Dell "
                f"comparison page). {_ALONE.down_gbps}G/{_ALONE.up_gbps}G = "
                f"1.5 before any VLTi. Peer: switch {other}."
            ),
            expert=(
                f"S5224F-ON: 24 x 25G + 4 x 100G, TD3-X5, {BUFFER_MB} MB, "
                f"{LATENCY_NS} ns. Peer: switch {other}."
            ),
        ),
    )


def _power(letter: str, x: float) -> FabricRegion:
    return FabricRegion(
        id=f"power-{letter}", kind="power", label="Power",
        x=x, y=20, w=6.5, h=15, description=_POWER_DESC,
    )


_F = {f.mpps: f for f in FORWARDING_FIGURES}

ANATOMY = FabricAnatomy(
    id="s5224f",
    name="PowerSwitch S5224F-ON · a pair at the top of a rack",
    vendor="Dell Technologies",
    form_factor="1RU 25GbE top-of-rack switch, fixed ports",
    generation="24 x 25 GbE SFP28 + 4 x 100 GbE QSFP28 · S5200-ON family",
    year=2019,
    width=100,
    height=64,
    photo=RACK_ILLO,
    overview=L(
        novice=(
            "This is a small top-of-rack switch: the box at the top of a "
            "rack that every server in the rack plugs into. It has 24 ports "
            "for servers and only four ports that lead out to the rest of "
            "the network. Those four are fast, 100 gigabits per second "
            "each against 25 for a server port, but four is not many. Add "
            f"it up: the servers can send {_ALONE.down_gbps} gigabits per "
            f"second and {_ALONE.up_gbps} can leave. Most people buy two "
            "switches, so that restarting one does not cut the rack off. "
            "The two need cables between them to act as a pair, and the "
            "obvious ports for those cables are the same four. Give two of "
            f"them to the pair and only {_PAIR.up_gbps} gigabits per second "
            "per switch is left for the way out, three times less than the "
            "servers can send. So on this switch the question is not how "
            "fast the upward ports are. It is how many there are, and what "
            "each one is used for."
        ),
        plain=(
            "The PowerSwitch S5224F-ON is a 1U top-of-rack switch with 24 "
            "server ports at 25 gigabits per second and four uplink ports "
            f"at 100. One switch alone is {_ALONE.down_gbps} Gb/s in "
            f"against {_ALONE.up_gbps} out, 1.5:1. Two switches run as a "
            "pair so that one can restart without cutting servers off, and "
            "the link between them has to use ports from somewhere. Take "
            f"two of the four uplinks and each switch is 3:1; take one and "
            f"it is 2:1 on a single cable. The number of uplink ports, not "
            "their speed, decides how much can leave the rack."
        ),
        standard=(
            "The PowerSwitch S5224F-ON is the 24-port member of Dell's "
            "S5200-ON 25/100GbE family: 1RU, 24 SFP28 ports at 25 GbE and 4 "
            "QSFP28 ports at 100 GbE (Dell). Its faceplate is an "
            f"oversubscription ratio a reader can compute: 24 x 25 = "
            f"{_ALONE.down_gbps} Gb/s down against 4 x 100 = "
            f"{_ALONE.up_gbps} Gb/s up is 1.5:1. A rack usually takes two, "
            "run as a VLT pair with every server cabled to both, and the "
            "pair link comes out of those four ports: two per switch leave "
            f"{_PAIR.up_gbps} Gb/s up, 3:1, and one leaves {_ONE.up_gbps}, "
            "2:1 on a single link. The uplink count, not the speed, sets "
            "the rack's oversubscription, and redundancy is paid for out of "
            "it. Dell's pages give three different forwarding rates for "
            "this switch and a switching capacity that is not the port "
            "sum; the twin shows all of them and resolves none."
        ),
        technical=(
            "S5224F-ON: 24 x 25G SFP28 + 4 x 100G QSFP28, Trident3-X5, "
            f"{BUFFER_MB} MB buffer. {_ALONE.down_gbps}G/{_ALONE.up_gbps}G "
            "= 1.5 standalone. As a VLT pair the VLTi takes QSFP28 ports: 2 "
            f"per peer gives {_PAIR.up_gbps}G up and 3.0, 1 gives "
            f"{_ONE.up_gbps}G and 2.0 on a single VLTi member. With four "
            "uplink ports each VLTi port is a quarter of the spine-facing "
            "capacity. Dell publishes three forwarding rates (720, 954, "
            "1,420 Mpps) and 1.08 Tbps against a 1,000 Gb/s port sum."
        ),
        expert=(
            "S5224F-ON: 24 x 25G + 4 x 100G, 1.5 standalone. VLTi on 2 or "
            "1 QSFP28 per peer: 3.0 or 2.0. Uplink count sets the ratio. "
            "Dell's Mpps figures disagree (720 / 954 / 1,420)."
        ),
    ),
    regions=[
        FabricRegion(
            id="spine-1", kind="spine", label="Spine 1",
            x=14, y=2, w=30, h=7, description=_SPINE_DESC,
        ),
        FabricRegion(
            id="spine-2", kind="spine", label="Spine 2",
            x=56, y=2, w=30, h=7, description=_SPINE_DESC,
        ),
        FabricRegion(
            id="uplinks", kind="uplink", label="Routed 100 GbE uplinks",
            x=4, y=12, w=92, h=4,
            description=L(
                novice=(
                    "The upward cables, from each switch to the bigger "
                    "switches above. Each switch has four ports for these, "
                    "at 100 gigabits per second each. With all four used "
                    f"for the way out, {_ALONE.up_gbps} gigabits can leave "
                    "each switch. Every port given to the cable between "
                    "the two switches is one fewer here."
                ),
                plain=(
                    "The 100-gigabit uplinks to the spines. Four ports per "
                    f"switch at most: {_ALONE.up_gbps} Gb/s with all four, "
                    f"{_ONE.up_gbps} with three, {_PAIR.up_gbps} with two."
                ),
                standard=(
                    "The QSFP28 uplinks at 100 GbE, routed to both spines. "
                    f"(4 - pair-link ports) x 100: {_ALONE.up_gbps} Gb/s "
                    f"per switch alone, {_ONE.up_gbps} with a one-port pair "
                    f"link, {_PAIR.up_gbps} with two."
                ),
                technical=(
                    "Routed 100G uplinks, ECMP to both spines. Capacity per "
                    f"leaf is (4 - VLTi ports) x 100G: {_ALONE.up_gbps}, "
                    f"{_ONE.up_gbps} or {_PAIR.up_gbps}."
                ),
                expert="QSFP28 100G uplinks: (4 - VLTi ports) x 100 Gb/s per peer.",
            ),
        ),
        _power("a", 4),
        _switch("a", 11),
        FabricRegion(
            id="vlt-link", kind="interconnect", label="Pair link",
            x=45.5, y=20, w=9, h=7,
            description=L(
                novice=(
                    "The cables that tie the two switches into a pair. The "
                    "switches use them to keep their records the same, so "
                    "that every server can treat its two cables, one to "
                    "each switch, as a single connection. The pair link "
                    "needs ports, and whichever ports it takes are no "
                    "longer available for anything else. In the main story "
                    "it takes two of each switch's four upward ports, which "
                    "is half of them."
                ),
                plain=(
                    "The link between the two switches that makes them a "
                    "pair. It uses ports on each switch: two of the four "
                    "100-gigabit ports in the main story, one in another "
                    "build, or two 25-gigabit server ports in a third."
                ),
                standard=(
                    "The VLT interconnect (VLTi). It synchronises MAC and "
                    "ARP tables and carries traffic for a server whose "
                    "link to one switch is down. The default trace puts it "
                    "on two QSFP28 ports per switch; the other builds use "
                    "one QSFP28 port, or two SFP28 ports. Which ports the "
                    "OS10 VLT guide allows was not read for this twin, so "
                    "the SFP28 build is marked to confirm. The width is a "
                    "design choice, not Dell guidance."
                ),
                technical=(
                    "VLTi: 2 x 100G per peer by default; alternatives 1 x "
                    "100G or 2 x 25G (unconfirmed against the OS10 VLT "
                    "guide). Carries state sync and traffic for "
                    "single-homed or orphaned members."
                ),
                expert="VLTi: 2 or 1 x 100G, or 2 x 25G (unconfirmed). Design choice.",
            ),
        ),
        FabricRegion(
            id="heartbeat", kind="backup", label="Heartbeat",
            x=45.5, y=29, w=9, h=5,
            description=L(
                novice=(
                    "A small check-in message the two switches send each "
                    "other over a separate management network. If the pair "
                    "link goes quiet, the heartbeat tells each switch "
                    "whether its partner is gone or only the cable is."
                ),
                plain=(
                    "A keep-alive between the switches over the management "
                    "network. It lets each tell a dead partner from a dead "
                    "pair link. No server traffic uses it."
                ),
                standard=(
                    "The VLT backup link: a heartbeat over the out-of-band "
                    "management port that lets each peer tell a dead "
                    "partner from a dead pair link. It carries no traffic."
                ),
                technical=(
                    "VLT backup destination over the OOB management port. "
                    "Used only to arbitrate when the VLTi is down."
                ),
                expert="VLT backup destination over OOB mgmt; split-brain arbitration only.",
            ),
        ),
        _switch("b", 55),
        _power("b", 89.5),
        *[_server(i) for i in range(1, SFP28_PORTS + 1)],
    ],
    stats=[
        Stat(label="Form factor", value="1RU fixed ports (Dell product page)"),
        Stat(label="Server ports", value=f"{SFP28_PORTS} x 25 GbE SFP28 (Dell comparison page)"),
        Stat(label="Uplink ports", value=f"{QSFP28_PORTS} x 100 GbE QSFP28 (Dell comparison page)"),
        Stat(label="Port arithmetic",
             value=f"{_ALONE.down_gbps} Gb/s down, {_ALONE.up_gbps} Gb/s up: 1.5:1 (computed)"),
        Stat(label="Switching chip", value="Broadcom Trident3-X5 (Dell comparison page)"),
        Stat(label="Buffer, latency", value=f"{BUFFER_MB} MB, {LATENCY_NS} ns (Dell comparison page)"),
        Stat(label="Buffer per server port",
             value=(f"{buffer_per_port_mb():.2f} MB, {buffer_per_port_ms():.2f} ms at 25 GbE "
                    "(computed: an even share of a shared buffer)")),
        Stat(label="Power input", value="100-240 VAC 50/60 Hz (Dell product page)"),
        Stat(label="Power draw",
             value=(f"{TYPICAL_WATTS} W typical, {MAX_WATTS} W maximum "
                    "(S5200-ON sheet as quoted in DCI-392; not re-read)")),
        Stat(label="Supplies and fans",
             value="2 AC supplies, 4 fan modules, either airflow (S5200-ON sheet as quoted; not re-read)"),
        Stat(label="Operating range", value="0 to 45 °C (Dell product page)"),
        Stat(label="Network OS", value="Open Networking: OS10 in this twin (Dell product page)"),
        Stat(label="Price", value="Not listed: Contact Sales (Dell product page)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: three forwarding rates",
            detail=(
                f"Dell's data-centre switch comparison page prints a forwarding "
                f"capacity of \"{_F[720].printed}\" for the S5224F-ON (the S5200-ON "
                f"spec sheet gives 720 Mpps as quoted in DCI-392; the sheet was not "
                f"re-read). Dell's Canadian S Series overview page says "
                f"{_F[954].printed}. Dell's US product page says {_F[1420].printed}. "
                f"For scale, by the twin's own arithmetic, "
                f"{port_sum_gbps():,} Gb/s of minimum-size frames is "
                f"{line_rate_mpps(port_sum_gbps()):,.0f} Mpps. None of the pages says "
                f"what it counts, and the twin does not pick one."
            ),
        ),
        OpenQuestion(
            title="Open question: switching capacity against the port sum",
            detail=(
                f"Every port at full rate, one direction: 24 x 25 + 4 x 100 = "
                f"{port_sum_gbps():,} Gb/s, or {2 * port_sum_gbps():,} Gb/s counting "
                f"both directions. Dell's comparison page lists "
                f"{PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps, which is neither. The twin "
                f"shows the arithmetic and quotes Dell's figure beside it."
            ),
        ),
        OpenQuestion(
            title="Open question: the maximum current against the maximum watts",
            detail=(
                f"The sheet's maximum draw is {MAX_WATTS} W, and {MAX_WATTS} W x 3.412 "
                f"= {_BAND.computed_btu_per_hour:,.1f} BTU/h, within one of the sheet's "
                f"own {_BAND.btu_per_hour:,} BTU/h. Its currents are {_BAND.amps_110v} A at 110 VAC and "
                f"{_BAND.amps_220v} A at 220 VAC; {MAX_WATTS} W over those voltages is "
                f"{_BAND.computed_amps_110v:.2f} A and {_BAND.computed_amps_220v:.2f} A. "
                f"The small gap is what a power factor just under 1 would give, but "
                f"the sheet was not re-read and the twin does not assume one."
            ),
        ),
        OpenQuestion(
            title="To confirm: a pair link on 25 GbE server ports",
            detail=(
                "One build puts the pair link on two SFP28 ports per switch so that "
                "all four QSFP28 ports stay on the spines. Whether OS10's VLT allows "
                "that, and the minimum number of pair-link members it asks for, is in "
                "the OS10 VLT configuration guide on Dell's support site, which refused "
                "this project's request (HTTP 403, 2026-12-18). The build is shown with its "
                "arithmetic and marked to confirm."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch S5224F-ON product page, US (read 2026-12-18): 1RU fixed ports, 1.42 Bpps, 100-240 VAC, 0-45 °C, Open Networking, Contact Sales",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — data-centre switches comparison page, US (read 2026-12-18): 24 x 25 GbE SFP28 + 4 x 100 GbE QSFP28, Trident3-X5, 1.08 Tbps, \"720 Bpps\", 32 MB, 881 ns",
            url=COMPARISON_PAGE,
        ),
        SourceLink(
            label="Dell — PowerSwitch S Series 25/100GbE overview, Canada (read 2026-12-18): S5224F-ON 1RU fixed ports, 954 Mpps",
            url=SERIES_PAGE_CA,
        ),
        SourceLink(
            label="Dell — PowerSwitch S Series overview, US (read 2026-12-18): S5224F-ON 1.42 Bpps",
            url=SERIES_PAGE_US,
        ),
        SourceLink(
            label="Dell — PowerSwitch S5200-ON series spec sheet (refused 403 on 2026-12-18; its watts, currents, BTU/h, supplies, fans, airflow and 720 Mpps are quoted from DCI-392, not re-read)",
            url=SPEC_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
PAIR_INTRO_TITLE = L(
    novice="A switch with only four ports leading out, and what a second switch costs it",
    plain="Four uplink ports, and two of them spent on having a second switch",
    standard="Four uplink ports set the ratio, and redundancy is paid for out of them",
    technical="S5224F-ON: 1.5:1 standalone, 3:1 as a VLT pair with a 2 x 100G VLTi",
    expert="S5224F-ON: 1.5 alone, 3.0 as a VLT pair (2 x 100G VLTi)",
)

PAIR_INTRO = L(
    novice=(
        "Watch two switches at the top of a rack start up. First each works "
        f"alone, and the sum on its front is {_ALONE.down_gbps} coming in "
        f"from the servers against {_ALONE.up_gbps} going out. Then the two "
        "join into a pair, and two of each switch's four upward ports "
        "become the cables between them. The way out halves. A day later "
        "one switch restarts for a software update. The counter to watch is "
        "servers down. It stays at zero. Beside it is what a rack with one "
        "switch would have lost: all 24 servers."
    ),
    plain=(
        "The trace builds a pair of S5224F-ON switches. Alone, each is "
        f"{_ALONE.down_gbps} Gb/s in and {_ALONE.up_gbps} out, 1.5:1. As a "
        "pair, two of the four uplink ports on each become the pair link "
        "and the ratio is 3:1. Then one switch reloads for an upgrade: no "
        "server loses its link, each has half its bandwidth, and the rack "
        "has half its uplink. Other builds are under Other builds."
    ),
    standard=(
        "The trace builds two S5224F-ON switches into a VLT pair. Alone, "
        f"each is 24 x 25 = {_ALONE.down_gbps} Gb/s down and 4 x 100 = "
        f"{_ALONE.up_gbps} Gb/s up, 1.5:1. Paired, two QSFP28 ports per "
        f"switch become the pair link and the ratio is 3:1. Then switch B "
        "reloads for an upgrade: servers down is 0 on every step, every "
        f"server runs at half bandwidth, and the rack leaves through "
        f"{_PAIR.up_gbps} Gb/s. The same reload on one switch takes all 24 "
        "servers offline. Three other builds play the same story with the "
        "pair link somewhere else, or with no pair."
    ),
    technical=(
        f"Standalone {_ALONE.down_gbps}G/{_ALONE.up_gbps}G = 1.5; VLT with "
        f"a 2 x 100G VLTi = 3.0. Rolling upgrade of B: 0 hosts down, 25G "
        f"per host, {_PAIR.up_gbps}G rack uplink on the survivor. "
        "Scenarios move the VLTi (1 x 100G, 2 x 25G) or remove the peer."
    ),
    expert="Standalone 1.5, VLT 3.0, reload B: 0 down, half BW. Single switch: 24 down.",
)
