"""The SmartFabric Manager map, as data.

The subject is software, so this is an architecture map and not a floorplan.
It is drawn around one boundary. On the left is the manager, as a column
that reads top to bottom in the order a fabric is made: blueprints, the
intent an operator declares from one, the derivation of every switch's
configuration, the validation of the cabling, the deployment, and what
watches the fabric afterwards. On the right is the fabric the manager
builds: two spines over four leaves over four racks of GPU servers. Between
the two halves runs one narrow strip, the out-of-band management network,
which is the manager's only road to a switch.

The geometry carries three claims, each pinned in ``tests/test_anatomy.py``:

* every manager region lies strictly left of the management network and
  every switch and rack strictly right of it, and nothing of the manager
  sits between a spine and a leaf: it builds the fabric and no packet ever
  passes through it (the claim ``DellPowerSwitchZ9964F/`` draws as one
  small box, opened up here);
* validation sits above deployment: the check is drawn before the push;
* the management network spans every switch and stops above the racks: the
  manager configures switches, and learns about servers from the blueprint.

The blueprint's wiring plan rides on the anatomy as ``links``: one cable
from every leaf to every spine. The renderer draws the mesh from it, and
the engine validates the cabling against it.

Coordinates are a stylized 100 x 70 map. A real SFM instance manages up to
192 switches (Dell's spec sheet); six are drawn.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import BlueprintLink, FabricAnatomy, FabricRegion, SourceLink, Stat

SPINES = ("spine-1", "spine-2")
LEAVES = ("leaf-1", "leaf-2", "leaf-3", "leaf-4")
RACKS = ("rack-1", "rack-2", "rack-3", "rack-4")

_LEAF_X = (48.0, 60.5, 73.0, 85.5)
_LEAF_W = 11.5


def _blueprint_links() -> list[BlueprintLink]:
    """One cable from every leaf to every spine. Leaf N's port Eth1/1 goes
    to spine 1 and Eth1/2 to spine 2; on each spine, leaf N lands on port
    Eth1/N."""
    links = []
    for n, leaf in enumerate(LEAVES, start=1):
        for s, spine in enumerate(SPINES, start=1):
            links.append(
                BlueprintLink(
                    id=f"l{n}-s{s}",
                    leaf=leaf,
                    leaf_port=f"Eth1/{s}",
                    spine=spine,
                    spine_port=f"Eth1/{n}",
                )
            )
    return links


def _spine(n: int, x: float) -> FabricRegion:
    return FabricRegion(
        id=f"spine-{n}", kind="spine", label=f"Spine {n}",
        x=x, y=12, w=15, h=10,
        description=(
            f"Spine switch {n} of two. A spine connects only to leaves, one "
            "link to each, so any two racks are two hops apart through "
            "either spine. In this twin it is a Dell PowerSwitch running "
            "Enterprise SONiC; the manager gives it a hostname, a loopback "
            "address, a routing identity and one configured port per leaf, "
            "all computed from the intent. With both spines cabled as the "
            "blueprint says, losing one costs half the capacity and "
            "isolates nobody."
        ),
    )


def _leaf(n: int) -> FabricRegion:
    return FabricRegion(
        id=f"leaf-{n}", kind="leaf", label=f"Leaf {n}",
        x=_LEAF_X[n - 1], y=40, w=_LEAF_W, h=10,
        description=(
            f"Leaf switch {n} of four, at the top of rack {n}. Its two "
            "uplinks go one to each spine; its other ports go down to the "
            "GPU servers in its own rack. The blueprint fixes which port "
            "goes where, and the manager derives the leaf's configuration "
            "from that. For a GPU fabric Dell's spec sheet says SFM also "
            "sets up RoCEv2 (remote direct memory access over Ethernet), "
            "the PFC watchdog and dynamic load balancing without being "
            "asked."
        ),
    )


def _rack(n: int) -> FabricRegion:
    return FabricRegion(
        id=f"rack-{n}", kind="endpoint", label=f"GPU rack {n}",
        x=_LEAF_X[n - 1], y=56, w=_LEAF_W, h=8,
        description=(
            f"Rack {n}: GPU servers cabled to leaf {n}. The management "
            "network strip does not reach down here. SFM lists end devices "
            "by static onboarding, which means it takes them from what the "
            "blueprint says is plugged into each leaf port, and the "
            "servers' own lifecycle belongs to OpenManage Enterprise. "
            "Their traffic goes rack to leaf to spine to leaf to rack and "
            "never through the manager."
        ),
    )


ANATOMY = FabricAnatomy(
    id="smartfabric-manager-sonic",
    name="SmartFabric Manager for SONiC · a fabric declared, checked, then built",
    vendor="Dell Technologies",
    form_factor="Virtual appliance managing Dell PowerSwitch switches that run Enterprise SONiC",
    generation="SmartFabric Manager for SONiC (1.x; 1.4 shipped with Enterprise SONiC 4.5 in May 2025)",
    year=2025,
    width=100,
    height=70,
    regions=[
        FabricRegion(
            id="blueprint-builtin", kind="blueprint", label="Built-in blueprints",
            x=3, y=4, w=14, h=8,
            description=L(
                standard=(
                    "The blueprints Dell ships with the manager. Dell's guide "
                    "defines a blueprint as a set of predefined networking "
                    "elements and their corresponding network configurations. "
                    "There are three kinds: the out-of-band management network, "
                    "the front-end or converged fabric, and the back-end GPU "
                    "fabric. The guide lists GPU blueprints for a single "
                    "switch, for a pure-rail design, and six rail-optimized "
                    "leaf-and-spine designs from 512 to 8,192 GPUs. It warns "
                    "that a deleted original cannot be recovered."
                ),
                novice=(
                    "The ready-made designs that come with the manager. Dell's "
                    "guide defines a blueprint as a set of predefined networking "
                    "elements and their corresponding network configurations. In "
                    "plainer words, it is a network design with its settings "
                    "already worked out. There are three kinds, one for each "
                    "network in an AI installation: the separate network used for "
                    "managing equipment, the general-purpose network, and the "
                    "network that joins the GPU servers to each other. For that "
                    "last kind the guide lists a design with a single switch, a "
                    "design of the type called pure-rail, and six larger designs "
                    "built from leaf and spine switches, for 512 to 8,192 GPUs. "
                    "It warns that an original design, once deleted, cannot be "
                    "got back."
                ),
                expert=(
                    "Built-in blueprints: predefined networking elements and "
                    "their configurations, per Dell's guide. Three kinds: OOB "
                    "management, front-end or converged, back-end GPU. GPU "
                    "blueprints: standalone, pure-rail, and six rail-optimized "
                    "leaf-and-spine designs from 512 to 8,192 GPUs. Deleted "
                    "originals are unrecoverable."
                ),
            ),
        ),
        FabricRegion(
            id="blueprint-user", kind="blueprint", label="Your blueprint",
            x=19, y=4, w=14, h=8,
            description=L(
                standard=(
                    "A user-defined blueprint: a built-in one, edited. Dell's "
                    "guide says each modified blueprint becomes a user-defined "
                    "blueprint and the original is kept untouched. GPU "
                    "blueprints are edited by exporting a workbook, changing "
                    "its sheets (nodes, breakouts, fabrics, networks, "
                    "downlinks, the inventory of devices and their network "
                    "ports) and importing it again. The wiring plan lives "
                    "here: which port on which switch meets which port on "
                    "which other device."
                ),
                novice=(
                    "A design of your own, made by changing one of Dell's. Dell's "
                    "guide says each design that is changed is saved as a "
                    "user-defined blueprint, and the original is left untouched. "
                    "Designs for the GPU network are changed by saving them out "
                    "as a spreadsheet workbook, editing its sheets, and loading "
                    "it back in. The sheets list the switches, how their ports "
                    "are split, the networks, the connections down to the "
                    "servers, and the servers with their network ports. The "
                    "cabling plan is kept here. It says which port on which "
                    "switch connects to which port on which other device."
                ),
                expert=(
                    "A built-in blueprint, edited; the original is kept. GPU "
                    "blueprints round-trip through a workbook (nodes, breakouts, "
                    "fabrics, networks, downlinks, inventory). The wiring plan "
                    "lives here: which port meets which."
                ),
            ),
        ),
        FabricRegion(
            id="intent", kind="intent", label="Intent · the declared fabric",
            x=3, y=15, w=30, h=7,
            description=L(
                standard=(
                    "What Dell's interface calls creating an infrastructure: a "
                    "blueprint plus the handful of values it leaves open, such "
                    "as the fabric's name, its routing numbers, its address "
                    "pools and its time and name servers. This twin calls the "
                    "result the intent. It is the only thing an operator types "
                    "in the whole trace, and it says what the fabric should "
                    "be, not what any one switch should run."
                ),
                novice=(
                    "Dell's screens call this step creating an infrastructure. "
                    "You take a design and supply the few details it leaves open, "
                    "such as the network's name, the numbers its switches use to "
                    "identify themselves when exchanging routes, the ranges of "
                    "addresses it may use, and the servers that provide the time "
                    "and look up names. This twin calls the result the intent. It "
                    "is the only thing a person types in the whole trace. It says "
                    "what the network as a whole should be, not what any single "
                    "switch should run."
                ),
                expert=(
                    "Create Infrastructure: a blueprint plus the values it leaves "
                    "open (fabric name, routing numbers, address pools, NTP and "
                    "DNS). The twin's 'intent': the only thing typed in the "
                    "trace, stated per fabric and not per switch."
                ),
            ),
        ),
        FabricRegion(
            id="derive", kind="derive", label="Derived configuration",
            x=3, y=25, w=30, h=7,
            description=L(
                standard=(
                    "The step that makes the fabric declared and not typed. "
                    "From the intent and the blueprint's wiring plan the "
                    "manager computes each switch's configuration: hostname, "
                    "addresses, routing identity, one stanza per cabled port, "
                    "and for a GPU fabric the lossless-Ethernet settings. The "
                    "lines served by this twin are illustrative "
                    "pseudo-configuration; Dell does not publish what SFM "
                    "generates line by line."
                ),
                novice=(
                    "This is the step that means the network is described, not "
                    "typed out switch by switch. The manager takes the intent and "
                    "the cabling plan from the blueprint, and works out the "
                    "settings for each switch: its name, its addresses, the "
                    "number it identifies itself by when exchanging routes, a "
                    "block of settings for each port with a cable in it, and, for "
                    "a GPU network, the settings that stop data being dropped on "
                    "the way. The lines this twin shows are made up for "
                    "illustration. Dell does not publish, line by line, what the "
                    "manager really generates."
                ),
                expert=(
                    "From intent and wiring plan the manager computes each "
                    "switch's hostname, addresses, routing identity, a stanza per "
                    "cabled port and, for a GPU fabric, the lossless-Ethernet "
                    "settings. The twin's lines are illustrative "
                    "pseudo-configuration; Dell does not publish SFM's output."
                ),
            ),
        ),
        FabricRegion(
            id="validate", kind="validate", label="Discovery + cabling validation",
            x=3, y=35, w=30, h=8,
            description=L(
                standard=(
                    "Dell's spec sheet lists switch discovery, zero-touch "
                    "provisioning (a new switch fetching its software and "
                    "first settings from the network), fabric discovery and "
                    "connectivity validation based on blueprints, and network "
                    "cabling validation. This block finds the switches, reads "
                    "which neighbour each port actually sees, and compares "
                    "that with the blueprint link by link. Reading neighbours "
                    "over LLDP (Link Layer Discovery Protocol) and refusing "
                    "to deploy on a mismatch are this twin's reading of how "
                    "that works; Dell's public pages name the feature and not "
                    "its mechanism."
                ),
                novice=(
                    "This block finds the switches and checks the cables. Dell's "
                    "spec sheet lists four features here. The first is finding "
                    "switches. The second is zero-touch provisioning, in which a "
                    "new switch fetches its software and first settings from the "
                    "network on its own. The third is finding out how a network "
                    "is connected and checking it against the blueprint. The "
                    "fourth is checking the cabling. In this twin, the block "
                    "finds the switches, reads what each port is really connected "
                    "to, and compares that with the blueprint one cable at a "
                    "time. Two details here are this twin's own interpretation. "
                    "One is that the neighbours are read using LLDP, a method in "
                    "which each switch announces its name and port on every "
                    "cable. The other is that deployment is refused when "
                    "something does not match. Dell's public pages name the "
                    "feature and do not describe how it works."
                ),
                expert=(
                    "Per the spec sheet: switch discovery, ZTP, blueprint-based "
                    "fabric discovery and connectivity validation, cabling "
                    "validation. Here: find the switches, read each port's actual "
                    "neighbour, compare link by link. LLDP and the refusal to "
                    "deploy on mismatch are this twin's reading; Dell names the "
                    "feature, not the mechanism."
                ),
            ),
        ),
        FabricRegion(
            id="deploy", kind="deploy", label="Deployment",
            x=3, y=46, w=30, h=7,
            description=L(
                standard=(
                    "The push. Dell's guide puts a Validate button before "
                    "Edit & Deploy, and says the window then shows progress "
                    "and status. The manager sends each switch the "
                    "configuration derived for it, over the management "
                    "network. It is drawn below validation on purpose: in "
                    "this twin the gate opens only when every link has been "
                    "read, every link matches, and that reading is still "
                    "current."
                ),
                novice=(
                    "This is where the settings are sent out. Dell's guide puts a "
                    "Validate button before Edit & Deploy, and says the window "
                    "then shows progress and status. The manager sends each "
                    "switch the settings that were worked out for it, over the "
                    "management network. The block is drawn below the checking "
                    "block on purpose. In this twin the gate opens only when "
                    "three things are true: every cable has been read, every "
                    "cable matches the blueprint, and that reading is still up to "
                    "date."
                ),
                expert=(
                    "The push: each switch receives its derived configuration "
                    "over the management network, with progress shown in the same "
                    "window. Drawn below validation deliberately: the gate opens "
                    "only when every link is read, every link matches and the "
                    "reading is current."
                ),
            ),
        ),
        FabricRegion(
            id="monitor", kind="monitor", label="Lifecycle + watch",
            x=3, y=56, w=14, h=8,
            description=L(
                standard=(
                    "What the manager does for a running fabric. Dell's spec "
                    "sheet lists keeping one SONiC version across the fabric, "
                    "upgrades of one switch, a batch or the whole fabric with "
                    "automatic rollback on failure, a maintenance mode that "
                    "routes around a switch being worked on, replacing a "
                    "faulty switch by restoring its configuration onto the "
                    "new unit, and one-click backup and restore of a whole "
                    "fabric. It watches; it does not forward."
                ),
                novice=(
                    "What the manager does for a network once it is running. "
                    "Dell's spec sheet lists several jobs. It keeps one version "
                    "of the SONiC operating system on every switch. It updates "
                    "one switch, a group, or the whole network, and goes back to "
                    "the earlier version by itself if an update fails. It has a "
                    "maintenance mode that steers traffic around a switch being "
                    "worked on. It replaces a faulty switch by putting its "
                    "settings onto the new unit. And it saves and restores the "
                    "settings of a whole network with one click. It watches the "
                    "network. It does not carry any of the network's traffic."
                ),
                expert=(
                    "Day two, per the spec sheet: one SONiC version fabric-wide, "
                    "upgrades per switch, batch or fabric with automatic "
                    "rollback, maintenance mode, faulty-switch replacement by "
                    "configuration restore, one-click fabric backup and restore. "
                    "It watches; it does not forward."
                ),
            ),
        ),
        FabricRegion(
            id="integrations", kind="integration", label="REST API + OME link",
            x=19, y=56, w=14, h=8,
            description=L(
                standard=(
                    "The manager's outward face. Dell's spec sheet says every "
                    "function has a REST API, including blueprint management. "
                    "At SC25 in November 2025 Dell announced rack-scale "
                    "integration with OpenManage Enterprise, the server-fleet "
                    "console, for one view from GPU servers to fabric, and "
                    "automated deployment support for PowerScale storage. "
                    "Dell has not published how that integration is wired, "
                    "so this block is drawn and never lit as a mechanism."
                ),
                novice=(
                    "How the manager connects to other software. Dell's spec "
                    "sheet says every function it has can also be requested by "
                    "another program through a REST API, including managing "
                    "blueprints. At the SC25 conference in November 2025, Dell "
                    "announced two further connections. One is to OpenManage "
                    "Enterprise, its program for managing fleets of servers, to "
                    "give a single view from the GPU servers through to the "
                    "network. The other is automated help with deploying "
                    "PowerScale storage. Dell has not published how that "
                    "connection is made. So this block is drawn on the map and is "
                    "never lit to show a mechanism."
                ),
                expert=(
                    "Outward face: REST API for every function, blueprint "
                    "management included. SC25 (November 2025): rack-scale "
                    "OpenManage Enterprise integration and automated PowerScale "
                    "deployment support. Wiring unpublished, so drawn and never "
                    "lit as a mechanism."
                ),
            ),
        ),
        FabricRegion(
            id="oob", kind="mgmtnet", label="OOB",
            x=38, y=10, w=5, h=42,
            description=L(
                standard=(
                    "The out-of-band (OOB) management network: "
                    + term(
                        "out-of-band management network",
                        "a separate network that reaches each switch's management "
                        "port and carries no production traffic"
                    )
                    + ". Everything the manager does to a switch travels here: "
                    "discovery, reading neighbours, pushing configuration, "
                    "collecting telemetry. Dell's spec sheet requires OOB "
                    "connectivity for managing fabrics across sites. The strip "
                    "spans both switch tiers and stops above the racks."
                ),
                novice=(
                    "The out-of-band management network, OOB for short. It is a "
                    "separate network that connects to a dedicated management "
                    "socket on each switch. None of the traffic the switches "
                    "carry for their users travels on it. Everything the manager "
                    "does to a switch goes this way: finding it, reading what its "
                    "ports are connected to, sending its settings, and collecting "
                    "readings about its health. Dell's spec sheet says the "
                    "manager needs this kind of connection to manage networks at "
                    "more than one site. On the map, the strip runs alongside "
                    "both layers of switches and stops above the racks."
                ),
                expert=(
                    "OOB management network: reaches each switch's management "
                    "port and carries no production traffic. Discovery, neighbour "
                    "reads, configuration push and telemetry all travel here. "
                    "Required for cross-site management per the spec sheet. Spans "
                    "both switch tiers, stops above the racks."
                ),
            ),
        ),
        _spine(1, 55),
        _spine(2, 77),
        *[_leaf(n) for n in range(1, 5)],
        *[_rack(n) for n in range(1, 5)],
    ],
    links=_blueprint_links(),
    stats=[
        Stat(label="What it is", value="Virtual appliance that deploys and manages SONiC fabrics on Dell PowerSwitch"),
        Stat(label="Switches it discovers", value="PowerSwitch S and Z series and N3248TE on Enterprise SONiC 4.3 or later (Dell spec sheet, 2025)"),
        Stat(label="Scale", value="Up to 192 switches per SFM; multiple fabrics, one site or several (Dell)"),
        Stat(label="Fabric types", value="3-tier Clos for front end; BGP EVPN with VXLAN; Layer 3 BGP; Layer 2 with MC-LAG at the leaf"),
        Stat(label="GPU blueprints", value="Standalone, pure rail, and six rail-optimized 2-tier designs, 512 to 8,192 GPUs; no 3-tier GPU blueprint (Dell guide)"),
        Stat(label="GPU fabric defaults", value="RoCEv2, PFC watchdog and dynamic load balancing configured automatically (Dell)"),
        Stat(label="Announced at SC25", value="AI Factory integration, PowerScale deployment, OpenManage Enterprise link; Dell said globally available 1H 2026"),
        Stat(label="Fabric drawn", value="2 spines, 4 leaves, 8 links, 4 racks (illustrative)"),
    ],
    sources=[
        SourceLink(
            label="Dell: SmartFabric Manager for SONiC spec sheet (2025)",
            url="https://www.delltechnologies.com/asset/en-au/products/networking/technical-support/dell-smartfabric-manager-for-sonic-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell Info Hub: SmartFabric Manager (SFM) for SONiC AI blueprints guide",
            url="https://www.dell.com/en-us/infohub/articles/dell-smartfabric-manager-sfm-for-sonic-ai-blueprints-guide",
        ),
        SourceLink(
            label="Dell blog, May 2025: Redefining AI connectivity (SFM 1.4 with Enterprise SONiC 4.5)",
            url="https://www.dell.com/en-us/blog/redefining-ai-connectivity-with-dells-optimized-infrastructure/",
        ),
        SourceLink(
            label="Dell blog, SC25: Accelerating enterprise AI with the Dell AI Factory",
            url="https://www.dell.com/en-us/blog/sc25-accelerating-enterprise-ai-with-the-dell-ai-factory",
        ),
        SourceLink(
            label="Dell press release, November 17, 2025 (as carried by HPCwire)",
            url="https://www.hpcwire.com/off-the-wire/dell-technologies-accelerates-enterprise-ai-with-powerful-automated-solutions/",
        ),
    ],
    overview=L(
        novice=(
            "A data-center network is built from boxes called switches, "
            "joined by cables, and each switch needs hundreds of settings "
            "before it will pass traffic. The usual way is for a person to "
            "type those settings into each switch, and to trust that every "
            "cable was plugged into the right socket. SmartFabric Manager "
            "is a program from Dell that does it differently. You pick a "
            "ready-made design, called a blueprint, and answer a few "
            "questions. The program works out every switch's settings "
            "itself. Then, before it sends anything, it asks each switch "
            "what it is really plugged into and compares the answers with "
            "the blueprint. On this map the program is the column on the "
            "left and the network it builds is on the right: two switches "
            "on top called spines, four below called leaves, and four "
            "racks of servers. The thin strip in the middle is a separate "
            "network used only for managing the switches. Notice that the "
            "program is beside the network and not inside it. No data "
            "from the servers ever goes through it."
        ),
        plain=(
            "SmartFabric Manager for SONiC is Dell's program for building "
            "and running networks of Dell switches that use the SONiC "
            "operating system. It runs as a virtual machine. You choose a "
            "blueprint, which is a ready-made network design, and state a "
            "few values. The manager computes each switch's configuration "
            "from that, finds the switches over a separate management "
            "network, checks that the cables match the blueprint, and "
            "then pushes the configuration. The map shows the manager on "
            "the left, top to bottom in the order it works, and the "
            "network on the right: two spine switches, four leaf "
            "switches, four racks. The manager sits beside the network. "
            "Traffic between the racks never passes through it."
        ),
        standard=(
            "SmartFabric Manager for SONiC (SFM) is Dell's fabric "
            "controller for PowerSwitch switches running Enterprise SONiC "
            "Distribution by Dell Technologies. It is a virtual appliance. "
            "An operator picks a blueprint, a predefined fabric design "
            "with its wiring plan, and states the few values it leaves "
            "open. The manager derives every switch's configuration from "
            "that, discovers the switches over the out-of-band management "
            "network, validates the cabling against the blueprint, and "
            "deploys. The map is drawn around one boundary: the manager "
            "as a column on the left, in the order a fabric is made, and "
            "the fabric on the right, two spines over four leaves over "
            "four GPU racks. The management network is the strip between "
            "them. Validation is drawn above deployment, and nothing of "
            "the manager sits between a spine and a leaf: it builds the "
            "fabric and is never in a packet's path. Dell announced AI "
            "Factory integration and an OpenManage Enterprise link at "
            "SC25, for global availability in the first half of 2026; "
            "this twin could not confirm the version that shipped."
        ),
        technical=(
            "SFM for SONiC: a virtual appliance managing up to 192 "
            "PowerSwitch S/Z-series switches on Enterprise SONiC 4.3 or "
            "later (Dell spec sheet). Blueprints carry topology, "
            "breakouts, networks and the device and port inventory; a "
            "modified blueprint becomes user-defined. Create "
            "Infrastructure binds a blueprint to fabric values (ASNs, "
            "address pools, NTP, DNS); Validate precedes Edit & Deploy. "
            "The spec sheet lists ZTP, fabric discovery, connectivity "
            "validation based on blueprints and network cabling "
            "validation; GPU fabrics get RoCEv2, PFC watchdog and DLB by "
            "default. Map: manager pipeline left, OOB strip, 2x4 "
            "leaf/spine and four racks right. Pinned: manager left of "
            "OOB, fabric right; validate above deploy; OOB spans both "
            "switch tiers and stops above the racks; the wiring plan is "
            "one link per leaf-spine pair. The LLDP mechanism and the "
            "deploy gate are the twin's reading."
        ),
        expert=(
            "SFM for SONiC: blueprint + fabric values -> derived per-switch "
            "config -> OOB discovery -> cabling validation vs blueprint -> "
            "deploy. Controller is off-path. 2x4 Clos drawn; limit 192 "
            "switches. SC25 additions announced for 1H26."
        ),
    ),
)


# The trace page's landing prose, leveled like everything else.
INTENT_INTRO_TITLE = L(
    novice="Say what the network should be, and let the program check the cables before it builds it",
    plain="A network declared, checked against its cables, then built",
    standard="A fabric declared, not typed",
    technical="SmartFabric Manager for SONiC: one intent from blueprint to validated deployment",
    expert="switchesConfiguredByHand = 0; miscabledLinksCarryingTraffic = 0",
)

INTENT_INTRO = L(
    novice=(
        "Six network switches have been bolted into racks and cabled "
        "together, and two of the eight cables between them are in the "
        "wrong sockets, though nobody knows that yet. Watch a management "
        "program build the network. A person picks a ready-made design and "
        "types nine values. The program works out the settings for all six "
        "switches from those nine values. It then finds the switches, asks "
        "each one what it is plugged into, and compares the answers with "
        "the design. It finds the two wrong cables and refuses to send any "
        "settings. A person moves the two cables, the program checks "
        "again, and only then does it configure the switches. Two counts "
        "matter and both stay at zero: switches set up by hand, and wrong "
        "cables carrying traffic. The longest step is the first cable "
        "check, because that is where the program reads every switch."
    ),
    plain=(
        "The trace follows one network from racked switches to carrying "
        "traffic. An operator picks a blueprint and states nine values. "
        "The manager derives the configuration for all six switches, "
        "discovers them, and validates the eight leaf-to-spine cables "
        "against the blueprint. Two cables are crossed, so nothing is "
        "pushed. A person moves them, validation runs again and passes, "
        "and the configuration goes out. Switches configured by hand "
        "stays at 0, and so does miscabled links carrying traffic. The "
        "tables under the map show every switch and every link at each "
        "step."
    ),
    standard=(
        "The trace is the life of one fabric intent on SmartFabric "
        "Manager for SONiC: two spines, four leaves, eight links. A "
        "blueprint is chosen and copied, nine values are stated, and the "
        "manager derives every switch's configuration from them. It "
        "discovers the six switches over the management network and "
        "validates the cabling against the blueprint. Two cables were "
        "swapped between racks 3 and 4, which leaves each of those leaves "
        "with both uplinks on one spine. Validation fails and the deploy "
        "gate stays shut. A technician moves the two cables, the one job "
        "software cannot do; the validation is re-run on a fresh reading "
        "and passes; the configuration is pushed. The hero counters are "
        "switchesConfiguredByHand and miscabledLinksCarryingTraffic. Both "
        "exist to be 0 and both are computed from the tables under the "
        "map. The first validation is the longest stage: it is the only "
        "one that reads every port on every switch from cold."
    ),
    technical=(
        "Steps 0-3: racked, blueprint, intent (9 values), derive (lines "
        "per switch computed, none pushed). 4: OOB discovery, 6/6. 5: "
        "cabling validation, 6 match / 2 mismatch (l3-s2, l4-s1 swapped at "
        "the leaf end); max dwell; gate shut. 6: 2 cable ends moved by "
        "hand; report stale. 7: re-validation 8/8; gate open. 8: push, "
        "lines pushed == lines derived, lines typed 0. 9: 8 sessions up, "
        "8 links carrying. 10: operate. Every counter is derived from the "
        "served switch and link tables."
    ),
    expert=(
        "Intent lifecycle, 2x4 Clos: 9 inputs -> derived config -> "
        "validation catches a crossed pair -> recable -> revalidate -> "
        "push. 0 hand-configured, 0 miscabled links in service."
    ),
)
