"""Map data: four spine positions for PowerSwitch S5232F-ON switches, sixteen
leaf pairs under them, and the server ports under those.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom:

* four **spines** in a row (each drawn by the frontend with its 32 QSFP28
  cages);
* sixteen **leaf pairs** in two rows of eight (the frontend derives the
  leaf-to-spine links from the trace);
* one band for the **server ports**.

Geometry lessons, pinned by tests: the four spines are identical and evenly
spaced, because none is privileged; the leaf pairs are identical; every
spine is above every leaf pair.
"""

from __future__ import annotations

from .fabric import (
    BUFFER_MB,
    BUFFER_SHARE_ESTIMATE,
    CAPACITY_GBPS,
    FORWARDING_FIGURES,
    LATENCY_NS,
    LEAF_UPLINKS,
    MAX_WATTS,
    SPINE_PORTS,
    TYPICAL_WATTS,
    design,
    frame_bytes_at,
    incast_ms,
    leaf_down_gbps,
    line_rate_bpps,
    port_sum_gbps,
)
from .leveling import L
from .models import OpenQuestion, Photo, RowAnatomy, RowRegion, SourceLink, Stat

_TWO, _FOUR = design(2), design(4)
_F = {f.printed: f for f in FORWARDING_FIGURES}

FACEPLATE_ILLO = Photo(
    url="/s5232f-faceplate.svg",
    caption=(
        "One S5232F-ON faceplate and the sum on it: 32 ports, divided by the "
        "links each leaf lands on one spine, is the number of leaves. Two "
        "links each gives 16 leaves; one link each gives 32."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: The Dell pages this project read on 2026-12-19, and the spec sheet that
#: refused it. Labels say which.
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/networking-s5232f-on"
COMPARISON_PAGE = "https://www.dell.com/en-us/shop/cty/sf/networking-data-center-switches"
SERIES_PAGE_US = "https://www.dell.com/en-us/shop/ipovw/networking-s-series-25-100gbe"
SERIES_PAGE_CA = "https://www.dell.com/en-ca/shop/ipovw/networking-s-series-25-100gbe"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell_emc_networking-s5200_on_spec_sheet.pdf"  # noqa: E501

_SPINE_DESC = L(
    novice=(
        "A spine: a Dell PowerSwitch S5232F-ON. It is one flat box with 32 "
        "fast ports, each 100 gigabits per second, and its only job here is "
        "to join the racks' own switches to each other. The small squares "
        "are its ports; a filled one has a cable from a leaf. Every leaf "
        "connects to every spine, so traffic between two racks goes up to "
        "any one spine and back down. When all 32 squares are filled, no "
        "more leaves fit."
    ),
    plain=(
        "A spine switch, the S5232F-ON: 32 ports at 100 gigabits per "
        "second. Every leaf has the same number of links to each spine. "
        "The spine's port count divided by those links is the number of "
        "leaves the row can have."
    ),
    standard=(
        f"One PowerSwitch S5232F-ON used as a spine: 1RU, {SPINE_PORTS} x "
        "100 GbE QSFP28 and 2 x 10 GbE SFP+ (Dell). Each leaf lands 4 / "
        f"(number of spines) links on it, so it holds {_TWO.leaves} leaves "
        f"with two spines and {_FOUR.leaves} with four. Dell's comparison "
        f"page lists a Broadcom Trident3-X7, {CAPACITY_GBPS / 1000:g} Tbps, "
        f"a {BUFFER_MB} MB buffer and {LATENCY_NS} ns latency. Typical "
        f"draw {TYPICAL_WATTS} W, maximum {MAX_WATTS} W (S5200-ON sheet as "
        "quoted in DCI-232; not re-read)."
    ),
    technical=(
        f"S5232F-ON spine: {SPINE_PORTS} x 100G QSFP28, TD3-X7, "
        f"{CAPACITY_GBPS / 1000:g} Tbps, {BUFFER_MB} MB, {LATENCY_NS} ns. "
        f"Holds {SPINE_PORTS} / (links per leaf) leaves. {TYPICAL_WATTS} W "
        f"typ / {MAX_WATTS} W max (quoted, not re-read)."
    ),
    expert=f"S5232F-ON spine, {SPINE_PORTS} x 100G, TD3-X7, {BUFFER_MB} MB.",
)

_PAIR_DESC = L(
    novice=(
        "One rack's two switches, called leaves. The servers in the rack "
        "plug into both, so either can stop without cutting a server off. "
        "Each leaf has 48 ports for servers and four cables going up to the "
        "spines. The figure in the box is the leaf's sum: what its servers "
        "could send, against what can leave. The leaf used here is this "
        "twin's choice."
    ),
    plain=(
        "A pair of leaf switches for one rack. Each leaf has 48 server "
        "ports at 25 gigabits per second and four 100-gigabit uplinks, "
        "shared evenly between the spines. The ratio shown is one leaf's "
        "server capacity over its uplink."
    ),
    standard=(
        "A VLT pair of leaves; in this twin each is a PowerSwitch "
        "S5248F-ON with 48 x 25 GbE SFP28 server ports, 4 x 100 GbE QSFP28 "
        "uplinks and 2 x 200 GbE QSFP28-DD ports for the pair link (Dell "
        f"comparison page). {leaf_down_gbps():,} Gb/s down against "
        f"{LEAF_UPLINKS * 100} up is 3:1. Using all four QSFP28 ports as "
        "uplinks is the twin's illustration; the pair itself is the "
        "subject of the S5448F-ON and S5224F-ON twins."
    ),
    technical=(
        "VLT pair of S5248F-ON (illustrative): 48 x 25G down, 4 x 100G up "
        "per leaf, VLTi on 2 x 200G QSFP28-DD. 3:1 with all spines up."
    ),
    expert="S5248F-ON VLT pair, 4 x 100G up per leaf (illustrative).",
)


def _spine(letter: str, x: float) -> RowRegion:
    return RowRegion(
        id=f"spine-{letter}", kind="spine", label=f"Spine {letter.upper()}",
        x=x, y=4, w=20.5, h=14, description=_SPINE_DESC,
    )


def _pair(i: int) -> RowRegion:
    col, row = (i - 1) % 8, (i - 1) // 8
    return RowRegion(
        id=f"pair-{i:02d}", kind="leaf", label=f"Pair {i}",
        x=3 + col * 11.9, y=31 + row * 11.5, w=10.7, h=8.5, description=_PAIR_DESC,
    )


ANATOMY = RowAnatomy(
    id="s5232f-on-spines",
    name="PowerSwitch S5232F-ON · the spines of a row",
    vendor="Dell Technologies",
    form_factor="1RU switch, fixed ports",
    generation="32 x 100 GbE QSFP28, 2 x 10 GbE SFP+",
    year=2026,  # when Dell's pages were read; no page read gives a launch year
    width=100,
    height=66,
    photo=FACEPLATE_ILLO,
    overview=L(
        novice=(
            "This picture is a row of racks seen as a network. Along the "
            "top are up to four spines: Dell PowerSwitch S5232F-ON "
            "switches, each with 32 fast ports. Below are up to sixteen "
            "racks, each with a pair of its own switches called leaves, "
            "and at the bottom the servers. Every leaf has four cables "
            "going up and shares them evenly between the spines. Two "
            "things follow, and they are the whole twin. The number of "
            "ports on a spine sets how many leaves there can be. The "
            "number of spines sets how much each leaf loses when one "
            "spine stops."
        ),
        plain=(
            "Up to four S5232F-ON spines over up to sixteen pairs of "
            "leaves. Each leaf shares four 100-gigabit uplinks evenly "
            f"between the spines. With two spines, 32 ports hold "
            f"{_TWO.leaves} leaves; with four, {_FOUR.leaves}. A leaf is "
            "3:1 either way. Losing one spine takes half of a leaf's "
            "uplink with two spines and a quarter with four."
        ),
        standard=(
            "A leaf-spine row built on PowerSwitch S5232F-ON spines "
            f"({SPINE_PORTS} x 100 GbE, Dell). Each leaf, an S5248F-ON in "
            "this twin, spreads four 100 GbE uplinks evenly over the "
            f"spines. Two spines take two links per leaf and hold "
            f"{_TWO.leaves} leaves ({_TWO.server_ports} server ports); "
            f"four take one and hold {_FOUR.leaves} "
            f"({_FOUR.server_ports:,}). The leaf's ratio is 3:1 in both. "
            "With one spine away it is 6:1 on two spines and 4:1 on four. "
            "Dell prints three packet rates for this switch (4.8, 2.4 and "
            "1.5 Bpps); the twin shows all three. The leaf design is "
            "illustrative."
        ),
        technical=(
            f"S5232F-ON spines ({SPINE_PORTS} x 100G) over S5248F-ON VLT "
            f"pairs (4 x 100G up, illustrative). max_leaves = 32 / (4 / "
            f"spines): {_TWO.leaves} on 2, {_FOUR.leaves} on 4, 3:1 "
            "either way; N-1 gives 6:1 and 4:1. Three Dell packet rates "
            "carried unresolved."
        ),
        expert=(
            f"S5232F-ON spine: {_TWO.leaves} leaves on 2, "
            f"{_FOUR.leaves} on 4, 3:1; N-1 6:1 vs 4:1."
        ),
    ),
    regions=[
        _spine("a", 3),
        _spine("b", 27.5),
        _spine("c", 52),
        _spine("d", 76.5),
        *[_pair(i) for i in range(1, 17)],
        RowRegion(
            id="servers", kind="server", label="Server ports, 25 GbE",
            x=3, y=56, w=94, h=6,
            description=L(
                novice=(
                    "The servers. Each plugs into both leaves of its rack "
                    "at 25 gigabits per second. A leaf has 48 such ports, "
                    "so the count of server ports is 48 times the number "
                    "of leaves. The twin does not look inside a server."
                ),
                standard=(
                    "The 25 GbE server ports: 48 per leaf, so "
                    f"{_TWO.server_ports} on {_TWO.leaves} leaves and "
                    f"{_FOUR.server_ports:,} on {_FOUR.leaves}. A "
                    "dual-homed server uses one port on each leaf of its "
                    "pair. Not modelled beyond the count."
                ),
                expert="48 x 25G host ports per leaf; hosts dual-homed.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="1RU fixed ports (Dell product page)"),
        Stat(label="Ports", value=f"{SPINE_PORTS} x 100 GbE QSFP28, 2 x 10 GbE SFP+ (Dell comparison page)"),
        Stat(label="Role", value="'32-port 100GbE multi-rate spine/leaf switch' (Dell product page); a spine in this twin"),
        Stat(label="Switching chip", value="Broadcom Trident3-X7 (Dell comparison page)"),
        Stat(label="Switch capacity",
             value=(f"{CAPACITY_GBPS / 1000:g} Tbps (Dell comparison page); the ports add to "
                    f"{port_sum_gbps():,} Gb/s (computed)")),
        Stat(label="Packet rate",
             value=("4.8 Bpps (Dell product page, US); 2.4 Bpps (Dell comparison page); "
                    "1.5 Bpps (Dell S Series page, Canada)")),
        Stat(label="Buffer, latency", value=f"{BUFFER_MB} MB, {LATENCY_NS} ns (Dell comparison page)"),
        Stat(label="Leaves per spine layer",
             value=(f"{_TWO.leaves} on two spines, {_FOUR.leaves} on four "
                    "(computed; the leaf design is illustrative)")),
        Stat(label="Leaf ratio with one spine away",
             value="6:1 on two spines, 4:1 on four (computed)"),
        Stat(label="Incast before a drop",
             value=(f"{incast_ms():.2f} ms for four 100 GbE senders into one port to fill "
                    f"{BUFFER_SHARE_ESTIMATE:.0%} of the buffer (computed; the share is an estimate)")),
        Stat(label="Power draw",
             value=(f"{TYPICAL_WATTS} W typical, {MAX_WATTS} W maximum "
                    "(S5200-ON sheet as quoted in DCI-232; not re-read)")),
        Stat(label="Supplies and fans",
             value="2 AC supplies, 4 fan modules, either airflow (S5200-ON sheet as quoted; not re-read)"),
        Stat(label="Power input", value="100-240 VAC 50/60 Hz (Dell product page)"),
        Stat(label="Operating range", value="0 to 45 °C, 10 to 85% RH non-condensing (Dell product page)"),
        Stat(label="Price", value="Not listed: Contact Sales (Dell product page)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: three packet rates for one switch",
            detail=(
                f"Dell's US product page and US S Series page give the S5232F-ON "
                f"{_F['4.8 Bpps'].printed}. Dell's data-centre switch comparison page gives "
                f"{_F['2.4 Bpps'].printed} (and so does the S5200-ON spec sheet as quoted in "
                f"DCI-232; the sheet was not re-read). Dell's Canadian S Series page gives "
                f"{_F['1.5 Bpps'].printed}. The twin's arithmetic: "
                f"{CAPACITY_GBPS / 1000:g} Tb/s of 64-byte frames, 84 bytes on the wire with "
                f"preamble and gap, is {line_rate_bpps():.2f} billion frames a second, which "
                f"rounds to 4.8. 2.4 Bpps at {CAPACITY_GBPS / 1000:g} Tb/s is line rate only "
                f"for frames of about {frame_bytes_at(2.4):.0f} bytes or more, and 1.5 Bpps "
                f"only from about {frame_bytes_at(1.5):.0f} bytes. None of the pages says "
                f"what it counts, and the twin does not pick one."
            ),
        ),
        OpenQuestion(
            title="Open question: switch capacity against the port sum",
            detail=(
                f"32 x 100 + 2 x 10 = {port_sum_gbps():,} Gb/s with every port at full "
                f"rate one way. Dell's comparison page lists {CAPACITY_GBPS / 1000:g} Tbps, "
                f"which is the 32 QSFP28 ports alone, one direction. The twin uses "
                f"{CAPACITY_GBPS / 1000:g} Tb/s for the packet arithmetic because that is "
                f"Dell's figure."
            ),
        ),
        OpenQuestion(
            title="Estimate: how much of the buffer one port may take",
            detail=(
                f"Dell gives the buffer as {BUFFER_MB} MB in all. How much of it one "
                f"congested queue may hold depends on the switch's threshold settings, "
                f"which Dell's pages do not give. The twin assumes "
                f"{BUFFER_SHARE_ESTIMATE:.0%} as an estimate: four 100 GbE senders into "
                f"one 100 GbE port then fill that share in {incast_ms():.2f} ms, and the "
                f"whole buffer in {incast_ms(share=1.0):.2f} ms. The card on the main "
                f"page lets you change the share. Congestion control is not modelled; "
                f"the SN6000 twin and the PhysicsFabric app do that."
            ),
        ),
        OpenQuestion(
            title="Not re-read: power, supplies, fans, port groups",
            detail=(
                f"The {TYPICAL_WATTS} W typical and {MAX_WATTS} W maximum draw, the two "
                f"supplies, four fan modules and both airflow directions come from Dell's "
                f"S5200-ON spec sheet as quoted in DCI-232. The sheet refused this "
                f"project's request (HTTP 403, 2026-12-19), and the installation guide "
                f"with the port-group and breakout rules is on Dell's support site, "
                f"which does the same. Breakouts are not modelled."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch S5232F-ON product page, US (read 2026-12-19): 32-port 100GbE spine/leaf switch, 1RU fixed ports, 4.8 Bpps, 100-240 VAC, 0-45 °C, 10-85% RH, Contact Sales",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — data-centre switches comparison page, US (read 2026-12-19): S5232F-ON 32 x 100 GbE QSFP28 + 2 x 10 GbE SFP+, Trident3-X7, 3.2 Tbps, 2.4 Bpps, 32 MB, 877 ns; S5248F-ON 48 x 25 GbE + 4 x 100 GbE + 2 x 200 GbE",
            url=COMPARISON_PAGE,
        ),
        SourceLink(
            label="Dell — PowerSwitch S Series 25/100GbE overview, US (read 2026-12-19): S5296F-ON & S5232F-ON 4.8 Bpps",
            url=SERIES_PAGE_US,
        ),
        SourceLink(
            label="Dell — PowerSwitch S Series 25/100GbE overview, Canada (read 2026-12-19): S5296F-ON & S5232F-ON 1.5 Bpps",
            url=SERIES_PAGE_CA,
        ),
        SourceLink(
            label="Dell — PowerSwitch S5200-ON series spec sheet (refused 403 on 2026-12-19; its watts, supplies, fans and airflow are quoted from DCI-232, not re-read)",
            url=SPEC_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
ROW_INTRO_TITLE = L(
    novice="The ports on a spine decide how many racks fit, and the number of spines decides how bad a failure is",
    plain="A spine's 32 ports set the number of leaves; the number of spines sets what one failure costs",
    standard="A spine's port count is the size of the fabric, and the spine count is what survives one failure",
    technical="S5232F-ON spines: 16 leaves on two, 32 on four, 3:1 either way; N-1 is 6:1 or 4:1",
    expert="S5232F-ON: 16 leaves/2 spines, 32/4; N-1 6:1 vs 4:1",
)

ROW_INTRO = L(
    novice=(
        "Watch a row of racks get joined into one network. Two spines go "
        f"in, and eight racks fill every port they have. One spine "
        "restarts for an update, and every rack loses half its way out "
        "to the others. Then two more spines are added, which makes room "
        "for eight more racks. When one of the four spines fails, every "
        "rack loses a quarter, not half. The counter to watch is server "
        "ports cut off. It stays at zero. Beside it is what a row with a "
        "single spine would have lost."
    ),
    plain=(
        "The trace builds a row on S5232F-ON spines. Two spines hold "
        f"{_TWO.leaves} leaves at 3:1 and fill all 32 ports. A reload of "
        "one spine leaves every leaf at 6:1. Two more spines and a "
        f"re-cable make room for {_FOUR.leaves} leaves at the same 3:1, "
        "and a spine failure then leaves every leaf at 4:1. No server "
        "port is cut off on any step."
    ),
    standard=(
        "The trace builds a leaf-spine row on S5232F-ON spines. With two "
        f"spines each leaf lands two links on each, so 32 ports hold "
        f"{_TWO.leaves} leaves ({_TWO.server_ports} server ports) at "
        "3:1. Spine B reloads: 200 Gb/s up per leaf, 6:1. Spines C and D "
        "are added and every leaf is re-cabled to one link per spine, "
        f"which makes room for {_FOUR.leaves} leaves "
        f"({_FOUR.server_ports:,} server ports) at the same 3:1. Spine C "
        "fails: 300 Gb/s up, 4:1. Server ports cut off is 0 throughout. "
        "Port counts are Dell's; the leaf design, the events and the "
        "timings are illustrative, and the power figure is quoted, not "
        "re-read."
    ),
    technical=(
        f"2 spines: {_TWO.leaves} leaves x 2 links = 32/32 ports, 3:1; "
        f"reload one: 6:1. 4 spines: {_FOUR.leaves} leaves x 1 link = "
        "32/32, 3:1; fail one: 4:1. 0 host ports isolated throughout."
    ),
    expert=f"2 spines {_TWO.leaves} leaves, N-1 6:1; 4 spines {_FOUR.leaves} leaves, N-1 4:1.",
)
