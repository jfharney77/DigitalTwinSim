"""Map data (``SanView``): a small two-fabric SAN built on two Connectrix
DS-7710B switches.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom:

* seven **hosts**, each with one cable to each switch;
* the two **switches**, fabric A and fabric B, each drawn with 24 port cells
  (the frontend draws them from the region: the licensed ones bright, the
  rest dim), its single **power-and-fan unit** on the inner side, and the
  **gap between them**: a ghost region for the inter-switch link that is
  deliberately not there;
* each switch's **Ports on Demand** bar under it: ports 9-24, dark until a
  kit enables them;
* two **arrays**, each with one cable to each switch.

Geometry lessons, pinned by tests: the switches are identical and mirrored;
the gap sits strictly between them; nothing joins fabric A to fabric B.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricAnatomy, FabricRegion, OpenQuestion, Photo, SourceLink, Stat

SAN_ILLO = Photo(
    url="/ds7710b-two-fabrics.svg",
    caption=(
        "Two DS-7710B switches on two fabrics that never meet: every host "
        "and array has one port on each, so a switch that stops costs each "
        "host one path, not both."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/connectrix-ds-7710b"
FAMILY_SHEET = "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18424-connectrix-b-series-ds-7700b-ss.pdf"  # noqa: E501

_HOST_DESC = L(
    novice=(
        "A server that keeps its data on the storage arrays below. It has "
        "a two-port storage network card: one cable goes to switch A, the "
        "other to switch B. Software on the server, called multipathing, "
        "uses both routes and carries on with one if the other dies."
    ),
    standard=(
        "A host with a two-port Fibre Channel HBA: one port on fabric A, "
        "one on fabric B. Host multipathing (MPIO) sees its LUN on both "
        "paths and keeps I/O flowing while at least one is up. Seven hosts "
        "is an illustrative small site; the seventh arrives later."
    ),
    expert="Initiator, dual-port HBA, one port per fabric; MPIO across A and B.",
)

_ARRAY_DESC = L(
    novice=(
        "A storage array, the box that holds the disks. It has one cable to "
        "each switch, so the servers can reach it through either network."
    ),
    standard=(
        "An array with one front-end port on each fabric. Its two ports are "
        "the target end of every host's two paths. Two arrays, each serving "
        "some of the hosts' LUNs, are illustrative."
    ),
    expert="Target, one FE port per fabric.",
)

_UNIT_DESC = L(
    novice=(
        "The switch's power supply and fans, built as one unit. Dell's page "
        "says there is a single one, and that it can be swapped while "
        "installed. With only one, if it fails the switch stops. The page "
        "also has a heading that says three fans, which may be inside this "
        "one unit; it does not say whether there is a spare."
    ),
    standard=(
        "\"A single integrated power and fan unit with hot-swappable "
        "rear-to-front airflow cooling\", 100-240 VAC (Dell product page). "
        "The page's heading says \"Three integrated fans\" and states no "
        "redundancy, so the twin reads it as one unit whose failure stops "
        "the switch, and says so. If the hardware guide shows a second "
        "unit, the lesson stands: the SAN's redundancy is the second "
        "fabric either way."
    ),
    expert="One integrated PSU/fan unit, hot-swap, R-to-F (Dell page); redundancy unstated.",
)


def _host(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"host-{i}", kind="host", label=f"Host {i}",
        x=3 + 13.6 * (i - 1), y=2, w=11, h=8, description=_HOST_DESC,
    )


def _switch(letter: str, x: float) -> FabricRegion:
    fabric = letter.upper()
    other = "B" if fabric == "A" else "A"
    return FabricRegion(
        id=f"switch-{letter}", kind="switch", label=f"Switch {fabric} · fabric {fabric}",
        x=x, y=22, w=36, h=13,
        description=L(
            novice=(
                f"One Connectrix DS-7710B, a small storage-network switch. "
                f"It has 24 sockets for cables, each up to 64 gigabits per "
                f"second, but only eight are switched on when you buy it; "
                f"licence kits switch on eight more at a time. This switch "
                f"is the whole of network {fabric}. Switch {other} is a "
                f"second, separate network, and the two are never "
                f"connected."
            ),
            standard=(
                f"A DS-7710B: 1U, 8 to 24 ports, 8 enabled in the base "
                f"configuration and 8 more per Ports on Demand kit; "
                f"auto-sensing 8/16/32/64 Gb/s (Dell). Here it is fabric "
                f"{fabric} on its own, with its own name server and zone "
                f"set. Switch {other} is fabric {other}; no ISL joins them."
            ),
            expert=(
                f"DS-7710B, fabric {fabric}: 8-24 ports via POD, 64G, own "
                f"FOS services and zone DB. No ISL to {other}."
            ),
        ),
    )


def _unit(letter: str, x: float) -> FabricRegion:
    return FabricRegion(
        id=f"unit-{letter}", kind="power", label="PSU+fans",
        x=x, y=22, w=7.5, h=13, description=_UNIT_DESC,
    )


def _pod(letter: str, x: float) -> FabricRegion:
    return FabricRegion(
        id=f"pod-{letter}", kind="license", label="Ports on Demand · ports 9-24",
        x=x, y=37, w=36, h=4,
        description=L(
            novice=(
                "The switch's other sixteen sockets. They are there and you "
                "can plug cables into them, but they stay switched off "
                "until you buy a licence kit, which turns on eight at a "
                "time. The first kit turns on 9 to 16, the second 17 to "
                "24."
            ),
            standard=(
                "Ports 9-24: present, cabled if you like, and offline until "
                "a Ports on Demand kit enables them, 8 per kit at 32G or "
                "64G (Dell). pod_needed(devices) = ceil(max(0, devices - "
                "8) / 8), capped at 2. No kit price is on Dell's page."
            ),
            expert="POD: +8 per kit, max 2 kits (24). Price not published.",
        ),
    )


ANATOMY = FabricAnatomy(
    id="ds7710b",
    name="Connectrix DS-7710B · two switches, two fabrics",
    vendor="Dell Technologies",
    form_factor="1U Fibre Channel switch, 8 to 24 ports; deployed as one switch per fabric",
    generation="Gen 7, 64G Fibre Channel · Connectrix B-Series",
    year=2026,
    width=100,
    height=66,
    photo=SAN_ILLO,
    overview=L(
        novice=(
            "This is the smallest of Dell's newest storage-network "
            "switches, for a small site with a few servers and one or two "
            "storage arrays. Storage networks are built differently from "
            "ordinary ones. Instead of making each switch hard to break, "
            "you buy two switches and keep them completely apart, as two "
            "separate networks. Every server and every array plugs into "
            "both. If one switch dies, every server still reaches its "
            "storage through the other. That matters here, because Dell "
            "describes this switch as having a single combined power and "
            "fan unit: if it fails, the switch stops. The other thing to "
            "notice is the licence. The switch has 24 sockets but only "
            "eight work until you buy kits that switch on eight more at a "
            "time."
        ),
        standard=(
            "The Connectrix DS-7710B is the entry 64G (Gen 7) switch in "
            "Dell's Connectrix B-Series: 1U, sold with 8 ports enabled and "
            "grown to 24 in Ports on Demand kits of 8 (Dell). The repo's "
            "other Fibre Channel twin, the ED-DCX7 director, keeps its "
            "redundancy inside the chassis. This one teaches the opposite "
            "design: the switch is not redundant, the SAN is. Two "
            "switches, fabric A and fabric B, never talk to each other; "
            "every host and array has one port on each, and host "
            "multipathing chooses. Dell's page describes \"a single "
            "integrated power and fan unit\", so a unit failure stops a "
            "switch, and with two fabrics no host loses its last path. "
            "Two cables into one switch would have lost them all."
        ),
        expert=(
            "DS-7710B: 1U Gen 7, 8-24 ports via POD, 64G. One integrated "
            "PSU/fan unit (per Dell's page). Redundancy = dual fabric + "
            "MPIO, not the box. One-switch dual-cabling: full outage; ISL'd "
            "pair: one fabric's blast radius."
        ),
    ),
    regions=[
        *[_host(i) for i in range(1, 8)],
        _switch("a", 3),
        _unit("a", 39.5),
        FabricRegion(
            id="no-isl", kind="ghost", label="no ISL",
            x=48, y=24, w=4, h=9,
            description=L(
                novice=(
                    "There is deliberately nothing here. The two switches "
                    "could be joined by a cable, which would make them one "
                    "bigger network. That would also mean one mistake, or "
                    "one fault in the network's shared services, could "
                    "reach every server's both routes at once. Keeping them "
                    "apart is the protection."
                ),
                standard=(
                    "The inter-switch link that is not there. Cabling an "
                    "ISL would merge the two switches into one fabric: a "
                    "switch failure would still cost each host one path, "
                    "but one zoning mistake or fabric-wide event would now "
                    "reach both of every host's paths. The engine's "
                    "fabric_event_outage gives 0 hosts for two fabrics and "
                    "all 7 for the ISL build."
                ),
                expert="No ISL by design: fabric-event blast radius stays one fabric.",
            ),
        ),
        _unit("b", 53),
        _switch("b", 61),
        _pod("a", 3),
        _pod("b", 61),
        FabricRegion(
            id="array-1", kind="storage", label="Array 1",
            x=12, y=52, w=30, h=10, description=_ARRAY_DESC,
        ),
        FabricRegion(
            id="array-2", kind="storage", label="Array 2",
            x=58, y=52, w=30, h=10, description=_ARRAY_DESC,
        ),
    ],
    stats=[
        Stat(label="Ports", value="8 enabled, up to 24; Ports on Demand kits of 8 at 32G or 64G (Dell product page)"),
        Stat(label="Speeds", value="Auto-sensing 8, 16, 32, 64 Gb/s; line rates 8.5, 14.025, 28.05, 57.8 Gb/s (Dell)"),
        Stat(label="Form factor", value="1U, about 428.8 x 42.9 x 306.6 mm, 4.24 kg (Dell product page)"),
        Stat(label="Power and cooling", value="A single integrated power and fan unit, hot-swappable, rear-to-front airflow; 100-240 VAC (Dell)"),
        Stat(label="Maximum power", value="Not on Dell's page"),
        Stat(label="Operating range", value="0 to 40 °C; storage -40 to 70 °C (Dell product page)"),
        Stat(label="Management", value="SANnav; hardware zoning with ACLs; user-defined RBAC (Dell)"),
        Stat(label="Price", value="Not published: Contact Sales (Dell product page)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: one power-and-fan unit, or three fans?",
            detail=(
                "The body of Dell's page says \"a single integrated power and fan "
                "unit\"; the heading above it says \"Three integrated fans\". "
                "Redundancy is not stated. The twin reads one unit whose failure "
                "stops the switch. A DS-7710B hardware installation guide would "
                "settle it, and was not read."
            ),
        ),
        OpenQuestion(
            title="Open question: 24 ports or 32, 64G or 32G?",
            detail=(
                "The page body says 8 to 24 ports and up to 64 Gb/s. The page's "
                "metadata, as recorded in the DCI-147 spec, says \"8- to "
                "32-ports\" and \"32Gb/s\"; this project's read of the page did "
                "not show the metadata. The twin uses the body."
            ),
        ),
        OpenQuestion(
            title="Open question: family figures",
            detail=(
                "Dell's DS-7700B family spec sheet (H18424) covers the larger "
                "DS-7720B and DS-7730B, not the DS-7710B, and refused this "
                "project's request. Its latency and buffer figures are not used."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — Connectrix DS-7710B Fibre Channel Switch product page (read 2026-12-10): 8-24 ports, POD kits of 8, 8/16/32/64 Gb/s, line rates, one integrated power and fan unit, 0-40 °C, 1U, 4.24 kg, SANnav, Contact Sales",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — Connectrix B-Series DS-7700B switches spec sheet, H18424 (refused 403 on 2026-12-10; covers DS-7720B and DS-7730B; no figure from it is used)",
            url=FAMILY_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
FABRIC_INTRO_TITLE = L(
    novice="Why a storage network uses two switches that never touch",
    standard="The switch is not redundant; the SAN is",
    expert="DS-7710B: dual fabric, POD licensing, unit failure",
)

FABRIC_INTRO = L(
    novice=(
        "Watch a small storage network come up on two switches kept "
        "completely apart. Every server reaches its storage two ways, one "
        "through each. Then a new server is plugged in and nothing happens "
        "until a licence is bought, and later one switch's power unit "
        "fails. The counter to watch is servers with no route to their "
        "storage. It stays at zero. Beside it is the same failure with "
        "every cable in one switch: all seven servers cut off."
    ),
    standard=(
        "Two DS-7710B switches boot as fabric A and fabric B, devices log "
        "in, each fabric is zoned on its own, and six hosts run I/O on two "
        "paths. A seventh host, the ninth device on each switch, stays dark "
        "until a Ports on Demand kit enables ports 9-16. Then switch A's "
        "single power-and-fan unit fails. Hosts without a path is 0 on "
        "every step; one switch with every host dual-cabled to it would "
        "have left all seven without one."
    ),
    expert=(
        "Dual-fabric bring-up, POD at device 9, unit failure on A: 0 hosts "
        "pathless vs 7 on one switch."
    ),
)
