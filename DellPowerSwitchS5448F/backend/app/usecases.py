"""Use-case build sheets for the S5448F-ON twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Capacities come from the twin's own arithmetic
(engine.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hci-top-of-rack",
        title="The top-of-rack pair under a hyperconverged cluster",
        summary=(
            "A VxRail-style cluster whose storage is its network: the "
            "switches above it have to be upgradable without any node "
            "dropping out."
        ),
        narrative=[
            (
                "In a hyperconverged cluster the nodes' local drives are "
                "pooled over the network, so a node that loses its network "
                "has also left the storage pool. The VxRail twin draws a "
                "redundant top-of-rack pair above its four nodes and says "
                "little more about it. This is that pair. Each node bonds "
                "one port to each leaf, and the leaves run VLT so the bond "
                "is an ordinary LACP bond."
            ),
            (
                "When the switches need new firmware, the secondary leaf is "
                "reloaded first. Every node keeps its bond on one member, "
                "so no node leaves the cluster and the storage layer has "
                "nothing to rebuild. The cluster does run at half its "
                "network capacity for the few minutes of the reload and "
                "the delay-restore timer, so the work is scheduled for a "
                "quiet period, and the cluster is sized so that half is "
                "enough."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="s5448f-io-to-psu", qty=2,
                rationale="One pair per rack, ports facing the cold aisle.",
            ),
            UseCaseItem(
                category_id="nos", option_id="os10", qty=2,
                rationale="Same OS and version on both leaves outside the upgrade window.",
            ),
            UseCaseItem(
                category_id="pairing", option_id="vlt", qty=1,
                rationale="One VLT domain with a shared vlt-mac, so node bonds see one partner.",
            ),
            UseCaseItem(
                category_id="server-ports", option_id="ports-10-25", qty=32,
                rationale="Sixteen nodes with 25 GbE ports, one to each leaf, in the multi-rate cages.",
            ),
            UseCaseItem(
                category_id="host-attachment", option_id="lacp-dual-homed", qty=16,
                rationale="Every node dual-homed; an orphan port here would be a node that leaves the pool on every upgrade.",
            ),
            UseCaseItem(
                category_id="liveness", option_id="heartbeat-oob", qty=1,
                rationale="Heartbeat on the management network, away from the interconnect.",
            ),
            UseCaseItem(
                category_id="operations", option_id="upgrade-secondary-first", qty=1,
                rationale="The procedure the trace follows.",
            ),
        ],
        outcomes=[
            Stat(label="Nodes that leave the cluster during a switch upgrade", value="0"),
            Stat(label="Network capacity during the window", value="50%"),
            Stat(label="Server-side changes needed", value="None beyond a standard LACP bond"),
        ],
    ),
    UseCase(
        id="storage-rack",
        title="A storage rack that cannot afford a path flap",
        summary=(
            "Appliances and hosts on converged Ethernet, where a lost path "
            "means multipath failover and a lost switch should not mean "
            "more than that."
        ),
        narrative=[
            (
                "A PowerStore appliance already has two active/active "
                "nodes, each able to serve every volume. That protects "
                "against losing a node. It does nothing if both nodes' "
                "network ports land on one switch and that switch reloads. "
                "The leaf pair is the same redundancy idea one layer out: "
                "two active units, no standby, and a consumer that sees "
                "one."
            ),
            (
                "Each appliance port pair and each host bonds across both "
                "leaves at 100 GbE. Dell's spec sheet lists priority flow "
                "control, enhanced transmission selection and routable "
                "RoCE on this switch for converged storage traffic. "
                "Storage traffic is steady rather than bursty, so the "
                "sizing rule matters more here than anywhere: the rack is "
                "planned to carry its normal load on one leaf's 2,400 Gb/s "
                "of uplink."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="s5448f-io-to-psu", qty=2,
                rationale="One pair for the storage rack.",
            ),
            UseCaseItem(
                category_id="server-ports", option_id="ports-100g", qty=96,
                rationale="All 48 ports on each leaf at 100 GbE.",
            ),
            UseCaseItem(
                category_id="uplink-ports", option_id="uplink-400g", qty=12,
                rationale="Six 400 GbE uplinks per leaf: 2,400 Gb/s each.",
            ),
            UseCaseItem(
                category_id="interconnect", option_id="vlti-2x400", qty=1,
                rationale="A wide interconnect, because a host that loses one cable sends storage traffic across it.",
            ),
            UseCaseItem(
                category_id="pairing", option_id="vlt", qty=1,
                rationale="One domain; appliance and host bonds see a single partner.",
            ),
            UseCaseItem(
                category_id="liveness", option_id="delay-restore", qty=1,
                rationale="Left at the default so a returning leaf has its tables before storage flows return to it.",
            ),
            UseCaseItem(
                category_id="operations", option_id="size-for-half", qty=1,
                rationale="Normal load planned under 50% of the pair.",
            ),
            UseCaseItem(
                category_id="power-cooling", option_id="psu-ac", qty=4,
                rationale="Two supplies per leaf on separate feeds.",
            ),
        ],
        outcomes=[
            Stat(label="Bonds down during a leaf reload", value="0 of 48"),
            Stat(label="Uplink capacity on one leaf", value="2,400 Gb/s (of 4,800)"),
            Stat(label="Oversubscription, either state", value="2:1 (illustrative split)"),
        ],
    ),
    UseCase(
        id="small-fabric",
        title="A small leaf/spine fabric moving from 25 to 100 GbE",
        summary=(
            "Several racks, each with a leaf pair, joined by S5448F-ON "
            "spines: pairing at the edge, plain routing above it."
        ),
        narrative=[
            (
                "Dell's spec sheet names small-scale fabrics as a use for "
                "this switch, in the leaf role and the spine role. The "
                "arrangement is a pair of leaves in each rack and a few "
                "spines above. It is the enterprise counterpart of the AI "
                "fabrics in the Z9964F and SN6000 twins. Those spend "
                "their ingenuity on reach and on never dropping a packet "
                "under congestion. This one spends it on the server's two "
                "cables."
            ),
            (
                "The pairing stops at the leaves. Above them every link is "
                "routed, and the spines treat each leaf as a separate "
                "router, so a spine can be reloaded with no pairing at "
                "all: its neighbours route around it. The racks start with "
                "25 GbE servers in the multi-rate cages and move to "
                "100 GbE server by server, with the 400 GbE ports broken "
                "out where the spine count calls for more, slower uplinks."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="s5448f-io-to-psu", qty=10,
                rationale="Four racks with a pair each, and two as spines.",
            ),
            UseCaseItem(
                category_id="nos", option_id="enterprise-sonic", qty=10,
                rationale="One open OS across leaves and spines; the pairs run MC-LAG.",
            ),
            UseCaseItem(
                category_id="pairing", option_id="mclag", qty=4,
                rationale="One MC-LAG domain per rack.",
            ),
            UseCaseItem(
                category_id="server-ports", option_id="ports-10-25", qty=384,
                rationale="Existing 25 GbE servers first, in the same cages 100 GbE will use.",
            ),
            UseCaseItem(
                category_id="uplink-ports", option_id="uplink-breakout", qty=8,
                rationale="Breakouts where a leaf needs more uplinks than cages.",
            ),
            UseCaseItem(
                category_id="gateway", option_id="routed-uplinks", qty=8,
                rationale="BGP from every leaf to every spine.",
            ),
            UseCaseItem(
                category_id="gateway", option_id="vrrp-active-active", qty=4,
                rationale="Both leaves of each pair answer for the rack's gateway.",
            ),
        ],
        outcomes=[
            Stat(label="Servers per rack with two-leaf redundancy", value="Up to 48"),
            Stat(label="Bonds down when any one leaf reloads", value="0"),
            Stat(label="Server migrations to reach 100 GbE", value="One server at a time, same cages"),
        ],
    ),
]
