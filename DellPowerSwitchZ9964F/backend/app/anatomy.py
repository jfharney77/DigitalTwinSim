"""Fabric-map data: a two-tier Clos built from PowerSwitch Z9964F-ON, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — eight leaves stand for 512, four spines for 256, eight pods for
131,072 endpoint ports (project scope guardrail: a correct mental model over
real counts).

Top to bottom, the map reads as the path a packet climbs and descends:

* the **ghost tier** — the super-spine row a 51.2 Tb/s chip would need past
  32,768 endpoints. It is drawn, dashed, and never built; it lights only when
  the counterfactual fabric in the trace needs it;
* the **spine tier**, with **SmartFabric Manager** small and beside it (it
  builds the fabric and is not in any packet's path);
* the **optics band** of leaf-to-spine links;
* the **leaf tier** and, under it, the **GPU pods** each leaf serves;
* and along the bottom, **one Z9964F-ON opened up**: power and cooling, the
  Tomahawk 6, the 64 cages broken out to 512 ports, and SONiC.

The geometry lessons, all pinned by tests: tiers are vertically ordered; the
ghost tier sits above the spines and spans them, so the eye sees exactly
where the missing tier would go; the manager is smaller than any switch; and
the leaf/spine mesh is derived from region data by the frontend.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricAnatomy, FabricRegion, Photo, SourceLink, Stat

FABRIC_ILLO = Photo(
    url="/z9964f-fabric.svg",
    caption=(
        "Two tiers, not three, schematically: a radix-512 leaf/spine with the "
        "absent third tier drawn dashed above it, beside the three-tier "
        "fabric a radix-256 switch needs for the same endpoints."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_SPINE_DESC = (
    "One spine switch, standing for 256 of them at full build. A spine has no "
    "endpoints of its own: all 512 of its 200 Gb/s ports face down, one to "
    "each leaf, which is why the fabric can have up to 512 leaves. That is "
    "the radix doing its work. With a 256-port chip, a spine reaches only "
    "256 leaves, and a fabric that needs more leaves than that needs "
    "another tier above the spines."
)

_LEAF_DESC = (
    "One leaf switch, standing for 512 of them at full build. A leaf in a "
    "non-blocking fabric spends half its ports on endpoints and half on "
    "spines: 256 GPU NIC ports down at 200 Gb/s, 256 uplinks, one to every "
    "spine. Any two endpoints on different leaves are three switch hops "
    "apart (leaf, spine, leaf), at every scale this fabric reaches."
)

_POD_DESC = (
    "A pod of GPU servers under one leaf: 256 endpoint ports at 200 Gb/s. An "
    "endpoint here is a NIC port, not a GPU. An 800 Gb/s NIC can run as four "
    "200 Gb/s ports, one into each of four separate fabric planes, which is "
    "how Dell and Broadcom describe two-tier fabrics past 100,000 "
    "accelerators: each plane is a fabric like this one."
)


def _spine(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"spine-s{i}", kind="spine", label=f"Spine {i}",
        x=4 + 19.5 * (i - 1), y=11, w=17, h=8, description=_SPINE_DESC,
    )


def _leaf(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"leaf-l{i}", kind="leaf", label=f"Leaf {i}",
        x=4 + 9.5 * (i - 1), y=28, w=8.5, h=8, description=_LEAF_DESC,
    )


def _pod(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"pod-p{i}", kind="endpoint", label=f"GPU pod {i}",
        x=4 + 9.5 * (i - 1), y=40, w=8.5, h=10, description=_POD_DESC,
    )


ANATOMY = FabricAnatomy(
    id="z9964f",
    name="PowerSwitch Z9964F-ON · two-tier AI fabric",
    vendor="Dell Technologies (Broadcom Tomahawk 6)",
    form_factor="3U air-cooled switch (Z9964FL-ON: 2U ORv3, direct liquid cooled)",
    generation="Tomahawk 6, 102.4 Tb/s · announced SC25, availability 2H26",
    year=2025,
    width=100,
    height=74,
    overview=L(
        novice=(
            "This is a network switch, the box that passes data between "
            "computers, built for data centers full of GPUs, the chips that "
            "train AI. Its chip moves 102.4 terabits a second, and it can split "
            "that into 512 separate connections. The number of connections a "
            "switch has is called its radix, and it matters more than its "
            "speed. A big AI network is built in layers: switches that the "
            "GPUs plug into, and switches above those that join them "
            "together. The more connections each switch has, the more GPUs "
            "two layers can join. With 512 connections, two layers reach "
            "131,072 GPU network ports. A switch with half as many "
            "connections tops out at 32,768 in two layers and needs a third "
            "layer beyond that, which means more switches, more cables, more "
            "power, and a longer trip for every message. The map draws that "
            "missing third layer as a dashed ghost at the top: the layer "
            "this switch lets you leave out."
        ),
        plain=(
            "The Z9964F-ON is a Dell data-center switch on Broadcom's "
            "Tomahawk 6 chip: 102.4 Tb/s, split as 512 ports of 200 Gb/s. "
            "That port count, the radix, sets how many endpoints a two-tier "
            "leaf/spine network can join without bottlenecks: radix squared "
            "over two, so 131,072. A 51.2 Tb/s switch at the same speed has "
            "256 ports and a two-tier ceiling of 32,768, so a larger network "
            "built from it needs a third tier. The map shows the two tiers "
            "this switch builds, the absent third tier as a dashed ghost, "
            "and one switch opened up along the bottom. It runs Enterprise "
            "SONiC and is set up by SmartFabric Manager; Dell announced it "
            "at SC25 for availability in the second half of 2026."
        ),
        standard=(
            "The PowerSwitch Z9964F-ON (3U, air-cooled) and Z9964FL-ON (2U "
            "ORv3, direct liquid cooled) carry one Broadcom Tomahawk 6 at "
            "102.4 Tb/s, cut as 64 x 1.6 Tb/s, 128 x 800 Gb/s, 256 x "
            "400 Gb/s or 512 x 200 Gb/s. The last cut is the lesson. A "
            "switch's radix, its port count, sets how far a non-blocking "
            "leaf/spine reaches: k squared over 2 endpoints in two tiers. At "
            "k = 512 that is 131,072; a 51.2 Tb/s chip at 200 Gb/s has "
            "k = 256 and stops at 32,768, then needs a third tier. The map "
            "draws the two-tier fabric this switch builds, spines above "
            "leaves above GPU pods, with the missing third tier as a dashed "
            "ghost above the spines and SmartFabric Manager small beside "
            "them, and one switch opened along the bottom. Dell announced "
            "both models at SC25 (November 2025) with Enterprise SONiC and "
            "SmartFabric Manager for SONiC, for global availability in the "
            "second half of 2026."
        ),
        technical=(
            "Z9964F-ON / Z9964FL-ON: Broadcom Tomahawk 6 (BCM78910 series), "
            "102.4 Tb/s, 512 x 212.5G PAM4 SerDes, 64 OSFP224 cages; modes "
            "64 x 1.6TbE to 512 x 200GbE; 267 MB buffer, 850 ns latency "
            "(Dell). Non-blocking folded Clos: ceiling k^t / 2^(t-1), so "
            "k^2/2 = 131,072 at k = 512 vs 32,768 at k = 256. Switches "
            "(2t-1)N/k, links tN, worst-case hops 2t-1. Asserted: tiers = 2 "
            "at N = 131,072; the radix-256 counterfactual goes to three "
            "tiers exactly past 32,768; link training holds max dwell; the "
            "manager is off the data path. Geometry pinned: tiers ordered, "
            "ghost tier above and spanning the spines."
        ),
        expert=(
            "TH6 102.4T, k = 512 at 200G. 2-tier ceiling k²/2 = 131,072 vs "
            "32,768 at k = 256. 768 vs 2,560 switches, 3 vs 5 hops at "
            "ceiling. SONiC + SFM. SC25; GA 2H26."
        ),
    ),
    regions=[
        FabricRegion(
            id="ghost-tier", kind="ghost",
            label="Third tier a 51.2T chip needs past 32,768 — never built here",
            x=4, y=1, w=75.5, h=7,
            description=(
                "The tier that is not there. A radix-256 switch (51.2 Tb/s "
                "at 200 Gb/s) reaches 32,768 endpoints in two tiers; past "
                "that, the spines run out of ports for new leaves and the "
                "fabric needs a super-spine row here, with 512 more switches "
                "below it turned into aggregation. The Z9964F-ON fabric never "
                "populates this row up to 131,072 endpoints. It lights during "
                "playback only when the counterfactual fabric in the trace "
                "would need it."
            ),
        ),
        *[_spine(i) for i in range(1, 5)],
        FabricRegion(
            id="manager", kind="manager", label="Fabric Mgr",
            x=85, y=12, w=10, h=6,
            description=(
                "SmartFabric Manager for SONiC, Dell's fabric controller. At "
                "SC25 Dell added AI factory blueprints to it: it assigns "
                "leaf and spine roles, pushes the configuration, validates "
                "cabling, and handles lifecycle and monitoring, with "
                "OpenManage Enterprise integration for the servers. It is "
                "drawn small and beside the fabric on purpose: it builds the "
                "fabric and watches it, and no packet ever passes through it."
            ),
        ),
        FabricRegion(
            id="optics-band", kind="optics", label="Leaf-to-spine links · 200 Gb/s",
            x=4, y=21, w=75.5, h=4,
            description=(
                "The leaf-to-spine links: in a non-blocking fabric, one "
                "200 Gb/s link from every leaf to every spine, as many links "
                "as there are endpoints. Most run on optics, eight links "
                "sharing one 1.6T OSFP module. Every tier boundary costs "
                "another full set of these, which is why a third tier adds "
                "50% to the fabric's links, not a rounding error."
            ),
        ),
        *[_leaf(i) for i in range(1, 9)],
        *[_pod(i) for i in range(1, 9)],
        FabricRegion(
            id="chassis", kind="chassis", label="Power + cooling",
            x=4, y=57, w=16, h=14,
            description=(
                "Power and cooling for one switch. The Z9964F-ON is 3U, "
                "air-cooled, with 1+1 redundant supplies on AC or DC, and a "
                "listed maximum of 4,987 W. The Z9964FL-ON is 2U for ORv3 "
                "racks, fed from a DC busbar, with 100% direct liquid "
                "cooling and a 4,207 W maximum (Dell quick reference guide)."
            ),
        ),
        FabricRegion(
            id="asic", kind="asic", label="Tomahawk 6",
            x=22, y=57, w=20, h=14,
            description=(
                "Broadcom Tomahawk 6: 102.4 Tb/s of switching on one chip, "
                "twice the Tomahawk 5 it succeeds. Broadcom offers it with "
                "512 SerDes lanes at 200G-class (212.5G PAM4) or 1,024 at "
                "100G-class. Dell lists 267 MB of packet buffer and 850 ns "
                "latency for the switch, and its blog calls the chip Ultra "
                "Ethernet compliant. Broadcom says it supports 100,000+ XPUs in a two-tier "
                "network at 200 Gb/s per link."
            ),
        ),
        FabricRegion(
            id="ports", kind="ports", label="64 × OSFP224 → 512 × 200G",
            x=44, y=57, w=36, h=14,
            description=(
                "The front panel: 64 OSFP224 cages, each 1.6 Tb/s over eight "
                "200G-class lanes. Breakout turns each cage into two 800 Gb/s, "
                "four 400 Gb/s or eight 200 Gb/s ports. At 512 x 200 Gb/s the "
                "switch's radix doubles that of a 51.2 Tb/s switch at the "
                "same link speed, and the fabric's reach in two tiers "
                "quadruples, because the ceiling goes with the square of the "
                "radix."
            ),
        ),
        FabricRegion(
            id="nos", kind="nos", label="SONiC",
            x=84, y=57, w=12, h=14,
            description=(
                "Enterprise SONiC Distribution by Dell Technologies, the "
                "switch's network operating system. SONiC is open source "
                "and began in Microsoft's Azure; it drives the ASIC through "
                "the Switch Abstraction Interface, so the same NOS runs on "
                "silicon from several vendors. It is the only operating "
                "system Dell lists for the Z9964 series."
            ),
        ),
    ],
    stats=[
        Stat(label="Switching capacity", value="102.4 Tb/s, one Broadcom Tomahawk 6"),
        Stat(label="Ports", value="64 × 1.6TbE (OSFP224) · 128 × 800GbE · 256 × 400GbE · 512 × 200GbE"),
        Stat(label="SerDes", value="512 lanes, 200G-class (212.5G PAM4)"),
        Stat(label="Two-tier ceiling (non-blocking)", value="512² / 2 = 131,072 endpoints at 200 Gb/s (51.2T chip: 256² / 2 = 32,768)"),
        Stat(label="Buffer / latency", value="267 MB / 850 ns (Dell)"),
        Stat(label="Form factor", value="Z9964F-ON 3U air; Z9964FL-ON 2U ORv3, 100% DLC"),
        Stat(label="Max power (Dell)", value="4,987 W (F) · 4,207 W (FL)"),
        Stat(label="Software", value="Enterprise SONiC Distribution by Dell Technologies + SmartFabric Manager for SONiC"),
        Stat(label="Status", value="Announced SC25 (Nov 2025); Dell states global availability 2H26"),
    ],
    photo=FABRIC_ILLO,
    sources=[
        SourceLink(
            label="Dell press release, Nov 17, 2025 — Dell Technologies Accelerates Enterprise AI with Powerful, Automated Solutions",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~11~dell-technologies-accelerates-enterprise-ai-with-powerful-automated-solutions.htm",
        ),
        SourceLink(
            label="Dell Networking Quick Reference Guide (Aug 2026) — Z9964F-ON / Z9964FL-ON / Z9864F-ON port, power and form-factor rows",
            url="https://www.delltechnologies.com/asset/en-us/products/networking/selling-competitive/dell-networking-quick-reference-guide.pdf",
        ),
        SourceLink(
            label="Dell blog — How Dell PowerSwitch unlocks next-generation AI network performance and scale (radix 512, two-tier, 66.7% / 40% claims)",
            url="https://www.dell.com/en-us/blog/power-your-ai-future-how-dell-powerswitch-unlocks-next-generation-ai-network-performance-and-scale/",
        ),
        SourceLink(
            label="Network World — Dell targets enterprise AI with switches, servers, reinforced Nvidia partnership (Nov 18, 2025)",
            url="https://www.networkworld.com/article/4092476/dell-targets-enterprise-ai-with-switches-servers-reinforced-nvidia-partnership.html",
        ),
        SourceLink(
            label="Broadcom — Broadcom Ships Tomahawk 6: World's First 102.4 Tbps Switch (June 3, 2025)",
            url="https://www.broadcom.com/company/news/product-releases/63146",
        ),
        SourceLink(
            label="Broadcom — Tomahawk 6 / BCM78910 series product page",
            url="https://www.broadcom.com/products/ethernet-connectivity/switching/strataxgs/bcm78910-series",
        ),
        SourceLink(
            label="ServeTheHome — Broadcom Tomahawk 6 launched for the 1.6TbE generation (SerDes options)",
            url="https://www.servethehome.com/broadcom-tomahawk-6-launched-for-1-6tbe-generation/",
        ),
        SourceLink(
            label="Network World — Broadcom's 102.4 Tbps Tomahawk 6 targets million-XPU AI clusters",
            url="https://www.networkworld.com/article/4001239/broadcoms-102-4-tbps-tomahawk-6-targets-million-xpu-ai-clusters.html",
        ),
        SourceLink(
            label="NAND Research — Dell adds 20+ features to its AI Factory (multi-plane two-tier, 67% / 40%)",
            url="https://nand-research.com/research-note-dell-adds-20-features-to-its-ai-factory/",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
FABRIC_INTRO_TITLE = L(
    novice="How one faster switch removes a whole layer of the network",
    plain="How a 512-port switch builds a network one layer shallower",
    standard="Radix removes a tier",
    technical="Z9964F-ON: radix 512 and the two-tier ceiling",
    expert="k = 512: two tiers to 131,072",
)

FABRIC_INTRO = L(
    novice=(
        "Watch one switch start up and split its capacity into 512 "
        "connections, and then watch a network of these switches grow. The "
        "counters on the right follow two networks at once: the real one, "
        "built from this switch, and an imaginary one built from a switch "
        "with half as many connections. Up to 32,768 GPU network ports, both "
        "need two layers. Past that, only the imaginary one needs a third, "
        "and the dashed ghost row at the top of the map lights up to show "
        "where it would go. At 131,072 ports the real network is still two "
        "layers, using 768 switches where the other needs 2,560."
    ),
    plain=(
        "The first half of the trace brings one Z9964F-ON up: power, SONiC, "
        "the breakout to 512 x 200 Gb/s ports, link training. The second "
        "half builds a leaf/spine fabric from it and grows it to 131,072 "
        "endpoints. The counters track this fabric beside a counterfactual "
        "one built from 256-port switches. They match up to 32,768 "
        "endpoints; past that the counterfactual needs a third tier (the "
        "ghost row lights) and the gap in switches, links and hops opens."
    ),
    standard=(
        "The trace has two halves. First, one Z9964F-ON comes up: power, "
        "Enterprise SONiC, the breakout that turns 64 cages into 512 ports "
        "of 200 Gb/s, and link training. Then SmartFabric Manager builds a "
        "two-tier leaf/spine fabric from it and the endpoint count grows to "
        "131,072, the radix-512 ceiling. Every step carries two fabrics: "
        "this one, and the one a 51.2 Tb/s switch (radix 256) would need for "
        "the same endpoints. Both are two tiers up to 32,768; past that the "
        "counterfactual needs a third, lit as the dashed ghost row, and the "
        "switch, link and hop counts pull apart."
    ),
    technical=(
        "Steps 0-4: single-switch bring-up to k = 512 (breakout 64 x 1.6T to "
        "512 x 200G; link training holds max dwell). Steps 5-9: SFM builds a "
        "non-blocking two-tier Clos, N = 16,384 to 131,072, with a k = 256 "
        "counterfactual computed per step. Divergence at N > 32,768 = 256²/2; "
        "at N = 512²/2: 768 vs 2,560 switches, 3 vs 5 hops."
    ),
    expert=(
        "Bring-up to k = 512, then 2-tier Clos to 131,072 vs k = 256 CF "
        "(3 tiers past 32,768)."
    ),
)
