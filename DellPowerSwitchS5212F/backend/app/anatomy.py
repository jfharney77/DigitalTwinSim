"""Map data: two PowerSwitch S5212F-ON switches in one tandem tray, and the
small room they serve.

The layout is *data*, not code: regions in a normalized coordinate space the
frontend renders as SVG. Top to bottom it reads as the path a frame takes
out of the room:

* two **upstream** switches and the **uplink band** of routed 100 GbE links;
* the **tandem tray**: two half-width switches side by side in 1U, each a
  **switch** block (12 SFP28 and 3 QSFP28 cages, drawn by the frontend from
  the region) with its **fixed power supplies and fans** on the outer edge;
  the **pair link** and the **heartbeat** in the gap between them; the
  tray's own rail under both;
* twelve **servers**, each with one cable to each switch (the frontend
  derives the cables from region kinds).

Geometry lessons, pinned by tests: the two switches are identical and
mirrored, because neither is privileged; the pair link sits strictly between
them, above the heartbeat; the tray spans both switches and their power
blocks; there is one server per SFP28 port.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricAnatomy, FabricRegion, OpenQuestion, Photo, SourceLink, Stat

TRAY_ILLO = Photo(
    url="/s5212f-tray.svg",
    caption=(
        "Two half-width S5212F-ON switches in one tandem tray, with the "
        "port arithmetic each faceplate gives: 1:1 alone, 1.5:1 with one "
        "QSFP28 per switch on the pair link."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: The two Dell pages this project read on 2026-12-10, and the spec sheet
#: that refused it. Labels say which.
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/ipovw/networking-s5212f-on"
COMPARISON_PAGE = "https://www.dell.com/en-ie/shop/cty/sf/networking-data-center-switches"
SERIES_PAGE = "https://www.dell.com/en-us/shop/povw/networking-s-series-25-100gbe"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-in/products/networking/technical-support/dell_emc_networking-s5200_on_spec_sheet.pdf"  # noqa: E501

_UPSTREAM_DESC = L(
    novice=(
        "A bigger switch further up the network, which connects this small "
        "room to everything else: other rooms, the internet, storage. The "
        "two small switches each send their upward traffic here. Its make "
        "and model do not matter to this twin; it is drawn only so the "
        "upward cables have somewhere to go."
    ),
    standard=(
        "An upstream switch or router: the aggregation layer, a core, or "
        "the site's router. Each S5212F-ON's remaining QSFP28 uplinks land "
        "on both upstream boxes. Not modelled beyond being somewhere for "
        "the uplinks to go."
    ),
    expert="Upstream L3 (aggregation/core). Not modelled.",
)

_SERVER_DESC = L(
    novice=(
        "A server in the room. It has two network cables, one to each of "
        "the two switches above, each carrying 25 gigabits per second. "
        "Once the two switches are a pair, the server joins its two cables "
        "into one 50-gigabit connection, and if either switch is taken "
        "away it carries on with the other cable at half the speed."
    ),
    standard=(
        "A server with two 25 GbE ports, one cabled to each switch's SFP28 "
        "ports and bonded with LACP. Twelve servers use all twelve SFP28 "
        "ports on each switch (an illustrative room). With the pair formed "
        "each bond runs at 50 Gb/s; with one switch away, 25 Gb/s on the "
        "remaining member."
    ),
    expert="Host, 2 x 25G LACP, one member per peer.",
)

_POWER_DESC = L(
    novice=(
        "The switch's power supplies and fans. On this small switch they "
        "are built in: you cannot slide one out and replace it while the "
        "switch keeps running, the way you can on bigger switches. You can "
        "choose when you buy whether the supplies take normal mains power "
        "(AC) or the direct current (DC) used in some telecom rooms, and "
        "which way the air blows through the box. If a fan fails, the "
        "whole switch is replaced."
    ),
    standard=(
        "Two power supplies and the fans, fixed on the S5212F-ON according "
        "to Dell's S5200-ON spec sheet (as quoted in DCI-142; the sheet "
        "refused this project's request, so unverified here). AC or DC "
        "supplies and the airflow direction (I/O-to-PSU or PSU-to-I/O) are "
        "chosen at order time. Fixed means the field-replaceable unit is "
        "the whole switch."
    ),
    expert="2 PSUs + fans, fixed (unverified, S5200-ON sheet). FRU = switch.",
)


def _server(i: int) -> FabricRegion:
    return FabricRegion(
        id=f"server-{i:02d}", kind="server", label=f"S{i}",
        x=4 + 7.75 * (i - 1), y=50, w=6.5, h=10, description=_SERVER_DESC,
    )


def _switch(letter: str, x: float) -> FabricRegion:
    other = "B" if letter == "a" else "A"
    return FabricRegion(
        id=f"switch-{letter}", kind="switch", label=f"Switch {letter.upper()} · S5212F-ON",
        x=x, y=20, w=30, h=13,
        description=L(
            novice=(
                f"One half-width PowerSwitch S5212F-ON. On its front are "
                f"twelve small ports for servers, each 25 gigabits per "
                f"second, and three larger ports, each 100 gigabits per "
                f"second, that lead up and out of the room. Twelve times 25 "
                f"is 300; three times 100 is 300. So on its own this switch "
                f"can pass everything its servers send. Switch {other} "
                f"beside it is an identical twin."
            ),
            standard=(
                f"A PowerSwitch S5212F-ON: 1RU, half-width, 12 x SFP28 at "
                f"25 GbE and 3 x QSFP28 at 100 GbE (Dell). 300 Gb/s down "
                f"and 300 Gb/s up per switch, 1:1. Dell's comparison page "
                f"lists a Broadcom Trident3-X5, a 32 MB buffer and 906 ns "
                f"latency. Switch {other} is its identical peer in the "
                f"other half of the tandem tray."
            ),
            expert=(
                f"S5212F-ON: 12 x 25G SFP28 + 3 x 100G QSFP28, TD3-X5, "
                f"32 MB, 906 ns (Dell). Peer: switch {other}."
            ),
        ),
    )


def _power(letter: str, x: float) -> FabricRegion:
    return FabricRegion(
        id=f"power-{letter}", kind="power", label="PSU + fans",
        x=x, y=20, w=8, h=13, description=_POWER_DESC,
    )


ANATOMY = FabricAnatomy(
    id="s5212f",
    name="PowerSwitch S5212F-ON · two in a tandem tray",
    vendor="Dell Technologies",
    form_factor="1RU half-width 25GbE top-of-rack switch; two per 1U tandem tray",
    generation="12 x 25 GbE SFP28 + 3 x 100 GbE QSFP28 · S5200-ON family",
    year=2019,
    width=100,
    height=64,
    photo=TRAY_ILLO,
    overview=L(
        novice=(
            "This is the smallest switch in Dell's 25-gigabit family, built "
            "for a small room: a branch office, a two-server edge site, a "
            "lab. It is only half as wide as a normal switch, so two of "
            "them fit side by side in one slot of a rack on a shelf called "
            "a tandem tray. The front of each tells you the whole story. "
            "Twelve server ports at 25 gigabits per second add up to 300. "
            "Three upward ports at 100 add up to 300 as well. So on its "
            "own this switch can never be the bottleneck between its "
            "servers and the rest of the network. Most people buy two, so "
            "that a broken switch does not take the room down. The two "
            "need a cable between them to act as a pair, and that cable "
            "uses one of the three upward ports. Redundancy costs a third "
            "of the way out. And because the fans and power supplies are "
            "built in, a broken fan means replacing a whole switch, which "
            "is exactly when the pair earns its keep."
        ),
        standard=(
            "The PowerSwitch S5212F-ON is the smallest member of Dell's "
            "S5200-ON 25/100GbE family: half-width, 1RU, 12 SFP28 ports at "
            "25 GbE and 3 QSFP28 ports at 100 GbE (Dell). Its faceplate is "
            "an oversubscription ratio a reader can compute: 12 x 25 = 300 "
            "Gb/s down against 3 x 100 = 300 Gb/s up is 1:1, non-blocking. "
            "Two of them share one rack unit in a tandem tray and run as a "
            "VLT pair, every server cabled to both, and the pair link comes "
            "out of the uplinks: one QSFP28 per switch leaves 200 Gb/s up, "
            "1.5:1, and two leave 100, 3:1. The power supplies and fans are "
            "fixed (per Dell's S5200-ON sheet, unverified here), so a fan "
            "fault replaces the whole switch, and the pair is what keeps "
            "every server up while that happens. Two Dell figures disagree "
            "and the twin shows both: the packet rate, and the switching "
            "capacity against the port sum."
        ),
        expert=(
            "S5212F-ON: 12 x 25G + 3 x 100G, 1:1 standalone. VLTi on 1 or "
            "2 QSFP28 per peer: 1.5:1 or 3:1. Fixed PSU/fans (unverified): "
            "FRU = switch; VLT covers the swap. Two Dell figures disagree "
            "(Mpps; Tbps vs port sum)."
        ),
    ),
    regions=[
        FabricRegion(
            id="upstream-1", kind="spine", label="Upstream 1",
            x=14, y=2, w=30, h=7, description=_UPSTREAM_DESC,
        ),
        FabricRegion(
            id="upstream-2", kind="spine", label="Upstream 2",
            x=56, y=2, w=30, h=7, description=_UPSTREAM_DESC,
        ),
        FabricRegion(
            id="uplinks", kind="uplink", label="Routed 100 GbE uplinks",
            x=4, y=12, w=92, h=4,
            description=L(
                novice=(
                    "The upward cables, from each small switch to the "
                    "bigger switches above. Each switch has three ports "
                    "for these, at 100 gigabits per second each. With all "
                    "three used for the way out, 300 gigabits can leave "
                    "each switch, as much as its twelve servers can send. "
                    "Once the switches are a pair, one of the three is "
                    "used to connect the two switches instead, and only "
                    "two are left for the way out."
                ),
                standard=(
                    "The QSFP28 uplinks at 100 GbE, routed to both "
                    "upstream switches. uplink_after_vlt(link_ports) = "
                    "(3 - link_ports) x 100: 300 Gb/s per switch alone, "
                    "200 with a one-port pair link, 100 with two."
                ),
                expert="QSFP28 100G uplinks: (3 - VLTi ports) x 100 Gb/s per peer.",
            ),
        ),
        _power("a", 4),
        _switch("a", 12),
        FabricRegion(
            id="vlt-link", kind="interconnect", label="Pair link",
            x=44, y=20, w=12, h=6,
            description=L(
                novice=(
                    "The cable that ties the two switches into a pair. "
                    "They use it to keep their records the same, so that "
                    "every server can treat its two cables, one to each "
                    "switch, as a single connection. It needs a fast port, "
                    "and on this switch the fast ports are the three "
                    "upward ones. So the pair link takes one of them on "
                    "each switch, and that capacity no longer leads out of "
                    "the room."
                ),
                standard=(
                    "The VLT interconnect (VLTi) on QSFP28 ports, one per "
                    "switch by default (two is the twin's other option). "
                    "It synchronises MAC and ARP tables and carries "
                    "traffic for a server whose link to one switch is "
                    "down. How wide it is, and whether it could use 25 GbE "
                    "ports instead, is a configuration choice; the twin "
                    "presents it as a control with its arithmetic, not as "
                    "Dell guidance."
                ),
                expert="VLTi: 1 or 2 x 100G per peer (design choice, not Dell guidance).",
            ),
        ),
        FabricRegion(
            id="heartbeat", kind="backup", label="Heartbeat",
            x=45, y=28, w=10, h=4,
            description=L(
                novice=(
                    "A small check-in message the two switches send each "
                    "other over a separate management network. If the "
                    "pair link goes quiet, the heartbeat tells each switch "
                    "whether its partner is gone or only the cable is."
                ),
                standard=(
                    "The VLT backup link: a heartbeat over the out-of-band "
                    "management port that lets each peer tell a dead "
                    "partner from a dead pair link. It carries no traffic."
                ),
                expert="VLT backup destination over OOB mgmt; split-brain arbitration only.",
            ),
        ),
        _switch("b", 58),
        _power("b", 88),
        FabricRegion(
            id="tray", kind="tray", label="Tandem tray · 1U",
            x=4, y=35, w=92, h=3.6,
            description=L(
                novice=(
                    "The shelf both switches sit on. Each switch is half "
                    "the width of a rack, so this tray holds two of them "
                    "in the height of one, which is how a pair fits in a "
                    "single slot. Either switch can be slid out on its own "
                    "while the other keeps working."
                ),
                standard=(
                    "The tandem tray: two half-width S5212F-ON switches in "
                    "one rack unit. Dell's S5200-ON sheet says the "
                    "S5212F-ON uses a tandem tray for mounting (as quoted "
                    "in DCI-142; unverified here). Each half comes out on "
                    "its own, which is what makes a whole-switch swap "
                    "possible while the other half runs."
                ),
                expert="Tandem tray, 2 x half-width per 1U (unverified, S5200-ON sheet).",
            ),
        ),
        *[_server(i) for i in range(1, 13)],
    ],
    stats=[
        Stat(label="Form factor", value="1RU, half-width fixed ports (Dell product page)"),
        Stat(label="Server ports", value="12 x 25 GbE SFP28 (Dell comparison page)"),
        Stat(label="Uplink ports", value="3 x 100 GbE QSFP28 (Dell comparison page)"),
        Stat(label="Port arithmetic", value="300 Gb/s down, 300 Gb/s up: 1:1 (computed)"),
        Stat(label="Switching chip", value="Broadcom Trident3-X5 (Dell comparison page)"),
        Stat(label="Buffer, latency", value="32 MB, 906 ns (Dell comparison page)"),
        Stat(label="Power input", value="100-240 VAC 50/60 Hz (Dell product page)"),
        Stat(label="Power draw", value="140 W typical, 304 W max (S5200-ON sheet as quoted; unverified)"),
        Stat(label="Supplies and fans", value="Fixed, AC or DC, either airflow (S5200-ON sheet as quoted; unverified)"),
        Stat(label="Operating range", value="0 to 45 °C, 5 to 90% RH non-condensing (Dell product page)"),
        Stat(label="Network OS", value="Open Networking: OS10 in this twin (Dell product page)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: the packet rate",
            detail=(
                "Dell's S5212F-ON product page says 880 Mpps. Dell's data-centre "
                "switch comparison page gives a forwarding capacity of 440, "
                "printed as \"440 Bpps\". A factor of two usually means one figure "
                "counts both directions; neither page says which, and the twin "
                "does not pick one."
            ),
        ),
        OpenQuestion(
            title="Open question: switching capacity against the port sum",
            detail=(
                "Every port at full rate, both directions: 2 x (12 x 25 + 3 x "
                "100) = 1,200 Gb/s. Dell's comparison page lists 1.08 Tbps. The "
                "twin shows the arithmetic and quotes Dell's figure beside it; "
                "it does not say which is wrong."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch S5212F-ON product page (read 2026-12-10): 1RU half-width fixed ports, 880 Mpps, 100-240 VAC, 0-45 °C, 5-90% RH, Open Networking",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell — data-centre switches comparison page, Ireland store (read 2026-12-10): 12 x 25 GbE SFP28 + 3 x 100 GbE QSFP28, Trident3-X5, 1.08 Tbps, \"440 Bpps\", 32 MB, 906 ns",
            url=COMPARISON_PAGE,
        ),
        SourceLink(
            label="Dell — PowerSwitch S Series 25/100GbE overview (read 2026-12-10): S5212F-ON 1RU half-width, 880 Mpps",
            url=SERIES_PAGE,
        ),
        SourceLink(
            label="Dell — PowerSwitch S5200-ON series spec sheet (refused 403 on 2026-12-10; its watts, fixed PSU and fans, airflow and tandem tray are quoted from DCI-142 and labelled unverified)",
            url=SPEC_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
PAIR_INTRO_TITLE = L(
    novice="A small switch whose uplinks are never the bottleneck, and what it costs to have two of them",
    standard="A small switch can be non-blocking; two of them spend uplink to stay up",
    expert="S5212F-ON: 1:1 alone, 1.5:1 as a VLT pair",
)

PAIR_INTRO = L(
    novice=(
        "Watch two small switches start up side by side in one slot of a "
        "rack. First each works alone, and the sum on its front comes out "
        "even: as much can leave the room as the servers can send. Then "
        "the two join into a pair, and one of each switch's three upward "
        "ports becomes the cable between them. Then a burst of traffic, a "
        "broken fan, and a whole switch replaced. The counter to watch is "
        "servers down. It stays at zero all the way through. Beside it is "
        "what a room with one switch would have lost: all twelve servers."
    ),
    standard=(
        "The trace builds two S5212F-ON switches in a tandem tray. Alone, "
        "each is 12 x 25 = 300 Gb/s down and 3 x 100 = 300 Gb/s up, 1:1. "
        "Paired, one QSFP28 per switch becomes the VLT link and the ratio "
        "is 1.5:1 (change the pair-link width to see 3:1). Then an incast "
        "fills part of the 32 MB buffer, a fan fails on switch B, and "
        "because the fans are fixed the whole switch is swapped. Servers "
        "down is 0 on every step; the same fault on a single switch takes "
        "all twelve offline."
    ),
    expert=(
        "Standalone 1.0, VLT 1.5 (or 3.0), incast within 32 MB, fixed-fan "
        "fault -> switch swap. serversDown 0; single-switch 12."
    ),
)
