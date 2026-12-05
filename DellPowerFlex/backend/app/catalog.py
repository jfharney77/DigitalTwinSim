"""Component catalog: what you actually choose when you build a PowerFlex
pool, as backend data.

Written for a technically skilled reader new to software-defined storage:
SDS, SDC, metadata manager, mesh mirroring, erasure coding, fault sets, and
two-layer versus hyperconverged are all spelled out on first use.
Categories map to the pool regions in ``anatomy.py`` via ``region_ids``, and
``tests/test_catalog.py`` enforces that every id resolves.

The ordering says something. There is no "controller" category, because
there is no controller — the second category is the *deployment topology*,
which is the decision a traditional array never lets you make: whether the
servers holding the storage are also the servers using it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="nodes",
        name="Storage nodes",
        blurb=(
            "The servers that make up the pool. Every one is identical in "
            "role, which is what makes the scaling arithmetic simple."
        ),
        limits=(
            "Dell-quoted for the mirrored generations: 3 to 2,000+ nodes, up "
            "to 240 million IOPS. PowerFlex 5.0 spec sheet: 5 to 128 storage nodes"
        ),
        region_ids=["node-1", "node-2", "node-3", "node-4", "node-5", "node-6"],
        options=[
            CatalogOption(
                id="pflex-appliance",
                name="PowerFlex appliance nodes",
                summary=(
                    "Dell-built, Dell-validated nodes with the lifecycle "
                    "managed as one system."
                ),
                details=L(
                    standard=(
                        "PowerEdge servers assembled and validated as pool "
                        "members, with firmware, drivers, and PowerFlex "
                        "software versioned together. The reason this matters "
                        "more here than in a normal server purchase is that "
                        "the storage system is now made of servers, so a "
                        "firmware mismatch on one node is a storage problem "
                        "rather than a server problem. Buying the validated "
                        "combination is buying somebody else's compatibility "
                        "matrix."
                    ),
                    novice=(
                        "These are Dell servers put together and tested at the "
                        "factory for this one job. The low-level software inside "
                        "each part, the drivers, and the PowerFlex software are "
                        "all released as one matched set. That matters more here "
                        "than when buying an ordinary server. In PowerFlex the "
                        "storage system is made out of servers, so one server "
                        "with a mismatched version is no longer a small server "
                        "fault. It is a fault in the storage everyone depends on. "
                        "Buying the tested set means someone else has already "
                        "done the work of checking that every version works with "
                        "every other."
                    ),
                    expert=(
                        "PowerEdge nodes validated as pool members, with "
                        "firmware, drivers and PowerFlex versioned together. With "
                        "storage built from servers, a firmware mismatch on one "
                        "node is a storage problem; the validated set is the "
                        "compatibility matrix, bought."
                    ),
                ),
            ),
            CatalogOption(
                id="pflex-rack",
                name="PowerFlex rack",
                summary=(
                    "The whole rack — nodes, switches, and cabling — "
                    "delivered integrated."
                ),
                details=(
                    "For deployments large enough that the network is a "
                    "serious design exercise in its own right. Because the "
                    "pool runs over IP, the switching is part of the "
                    "storage system's performance envelope, and having it "
                    "designed and cabled at the factory removes the most "
                    "common way a first PowerFlex deployment disappoints "
                    "people — an under-provisioned fabric being blamed on "
                    "the storage."
                ),
            ),
            CatalogOption(
                id="pflex-software",
                name="Software on your own servers",
                summary=(
                    "Bring your own hardware; the pool is software all the "
                    "way down."
                ),
                details=L(
                    standard=(
                        "The purest expression of the idea: the product is the "
                        "software, and any suitable x86 servers with local "
                        "NVMe can be pool members. This is the right choice "
                        "when there is an existing standard server platform "
                        "worth staying on, and the wrong one when nobody wants "
                        "to own the compatibility matrix. Mixed node sizes are "
                        "supported — the software balances chunks by capacity "
                        "— but wildly uneven nodes make the balancing less "
                        "even."
                    ),
                    novice=(
                        "Here you buy only the software. Any suitable standard "
                        "server with fast NVMe flash drives inside it can join "
                        "the pool. This is the right choice when an organisation "
                        "already has a standard server it wants to stay with. It "
                        "is the wrong choice when nobody wants the job of "
                        "checking that every version of every part works "
                        "together. Servers of different sizes can be mixed, and "
                        "the software shares the data out according to how much "
                        "each can hold. If the sizes are wildly different, "
                        "though, the sharing comes out less even."
                    ),
                    expert=(
                        "Software only, on any suitable x86 servers with local "
                        "NVMe. Right when a standard server platform exists; "
                        "wrong when nobody wants to own the compatibility matrix. "
                        "Mixed node sizes are balanced by capacity, less evenly "
                        "when very unequal."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Deployment topology",
        blurb=(
            "Whether the servers holding the storage are also the servers "
            "using it — a choice a traditional array cannot offer."
        ),
        limits="Two-layer, hyperconverged, or mixed within one pool",
        region_ids=["node-1", "clients"],
        options=[
            CatalogOption(
                id="two-layer",
                name="Two-layer",
                summary=(
                    "Storage nodes and compute nodes are separate, so each "
                    "scales on its own."
                ),
                details=L(
                    standard=(
                        "Storage servers do nothing but storage; application "
                        "servers run the client and consume volumes. The "
                        "advantage is independent scaling — add capacity "
                        "without buying application licences, add compute "
                        "without buying drives — and predictable performance, "
                        "since no application can steal cycles from the "
                        "storage path. This is the configuration most large "
                        "deployments settle on, and it is what this twin's "
                        "trace depicts."
                    ),
                    novice=(
                        "In this layout there are two kinds of server. Storage "
                        "servers only hold data. Application servers run the "
                        "programs and reach the storage through a small piece of "
                        "client software. The benefit is that each kind can grow "
                        "on its own. You can add storage without paying for more "
                        "application licences, and add computing power without "
                        "buying drives. Speed is also steadier, because no "
                        "application is running on the storage servers and taking "
                        "processor time away from them. Most large installations "
                        "end up here, and it is the layout this twin's trace "
                        "shows."
                    ),
                    expert=(
                        "Dedicated storage nodes; application servers run the "
                        "client. Independent scaling of capacity and compute, and "
                        "no application contending with the storage path. Where "
                        "most large deployments settle, and what the trace "
                        "depicts."
                    ),
                ),
            ),
            CatalogOption(
                id="hci",
                name="Hyperconverged",
                summary=(
                    "Every server both stores and computes — the densest "
                    "option."
                ),
                details=L(
                    standard=(
                        "Each node runs applications and contributes storage. "
                        "Fewer boxes, less rack space, lower entry cost. The "
                        "trade is contention: a noisy application affects the "
                        "storage its neighbours are reading. This repo's "
                        "VxRail twin is a full treatment of the "
                        "hyperconverged model with VMware's vSAN; PowerFlex "
                        "differs in that it can be hyperconverged *and* "
                        "two-layer in the same pool, which vSAN cannot."
                    ),
                    novice=(
                        "In this layout every server does both jobs: it runs "
                        "applications and it lends its drives to the shared pool. "
                        "That means fewer machines, less rack space and a lower "
                        "cost to get started. The drawback is that the two jobs "
                        "compete. A greedy application on one server slows down "
                        "the storage that its neighbours are reading from. This "
                        "repo's VxRail twin covers this all-in-one approach in "
                        "full, using VMware's vSAN. PowerFlex differs in one "
                        "respect: a single pool can contain some all-in-one "
                        "servers and some storage-only servers at once, which "
                        "vSAN cannot do."
                    ),
                    expert=(
                        "Each node both runs applications and contributes "
                        "storage: fewer boxes, lower entry cost, at the price of "
                        "contention. VxRail is this repo's full HCI treatment on "
                        "vSAN; PowerFlex can be HCI and two-layer in one pool, "
                        "which vSAN cannot."
                    ),
                ),
            ),
            CatalogOption(
                id="mixed",
                name="Mixed in one pool",
                summary=(
                    "Some nodes converged, some dedicated — one pool "
                    "either way."
                ),
                details=L(
                    standard=(
                        "The option that quietly justifies the architecture. "
                        "Because there is no controller defining the system's "
                        "shape, the shape is free to be inconsistent: a few "
                        "hyperconverged nodes for one workload, a block of "
                        "dedicated storage nodes for another, one namespace "
                        "across both. Estates arrive at this by evolution far "
                        "more often than by design, and an architecture that "
                        "tolerates it saves a migration."
                    ),
                    novice=(
                        "Most storage systems have one fixed shape, set by the "
                        "controller at their centre. PowerFlex has no controller, "
                        "so its shape does not have to be tidy. A few servers can "
                        "run applications and hold storage for one job, a group "
                        "of storage-only servers can serve another, and all of "
                        "them still form a single pool. Few organisations plan "
                        "such a mixture. They arrive at it over the years, as "
                        "equipment is bought for one project and then another. A "
                        "design that allows the mixture saves them from having to "
                        "move all their data onto something uniform."
                    ),
                    expert=(
                        "With no controller defining the system's shape, "
                        "hyperconverged and dedicated storage nodes can share one "
                        "namespace. Estates reach this by evolution more than "
                        "design, and tolerating it saves a migration."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Data protection",
        blurb=(
            "How the pool survives losing hardware, and what that costs in "
            "capacity."
        ),
        limits=(
            "Mesh mirroring (through 4.x) or erasure coding (5.0, greenfield "
            "only); fault sets for failure domains"
        ),
        region_ids=["protection"],
        options=[
            CatalogOption(
                id="mesh-mirror",
                name="Mesh mirroring",
                summary=(
                    "Two copies of every chunk, scattered so that every "
                    "node is a rebuild partner."
                ),
                details=L(
                    standard=(
                        "The classic PowerFlex protection scheme, used through the "
                        "4.x releases and the one this twin's trace models. "
                        + term(
                            "mesh mirror",
                            "Each chunk exists twice, on different nodes, and the "
                            "placement is deliberately spread rather than paired"
                        )
                        + " — node 1 is not the mirror of node 2. That distinction "
                        "is what produces the many-to-many rebuild: when a node "
                        "dies, its data is recoverable from *all* the survivors "
                        "rather than from one partner, so all of them rebuild "
                        "simultaneously. The cost is half the raw capacity, which "
                        "is the price of the fastest recovery."
                    ),
                    novice=(
                        "This is PowerFlex's original way of keeping data safe. "
                        "It was used up to and including the 4.x releases, and it "
                        "is the one this twin's trace shows. Every volume is cut "
                        "into pieces called chunks, and each chunk is stored "
                        "twice, on two different servers. The important detail is "
                        "where the second copies go. They are scattered on "
                        "purpose. Server 1 is not simply the twin of server 2. So "
                        "when a server fails, the copies of what it held are "
                        "spread across all the other servers, not sitting on one "
                        "partner. All of them can then work on replacing the lost "
                        "copies at the same time. The price is that half of the "
                        "raw drive space goes on second copies. That is what the "
                        "fastest recovery costs."
                    ),
                    expert=(
                        "The scheme through 4.x, and the one the trace models. "
                        "Two copies of each chunk on different nodes, placed "
                        "spread and not paired, so a dead node's data is "
                        "recoverable from all survivors at once: many-to-many "
                        "rebuild. Costs half the raw capacity."
                    ),
                ),
            ),
            CatalogOption(
                id="erasure-coding",
                name="Erasure coding",
                summary=(
                    "Parity instead of a second copy — far less capacity "
                    "overhead for comparable protection."
                ),
                details=L(
                    standard=(
                        "Rather than storing a whole duplicate, the software "
                        "stores mathematical parity from which a lost fragment "
                        "can be reconstructed. Capacity overhead falls "
                        "dramatically compared with mirroring. The trade is "
                        "computation: a rebuild has to calculate the missing "
                        "data rather than copy it, and writes incur parity "
                        "work. PowerFlex 5.0 (the Ultra release, available "
                        "October 2025) is built on this: its Scalable "
                        "Availability Engine is dual-parity erasure coding in "
                        "two schemes, 2+2 (five-node minimum, 50 percent "
                        "usable) and 8+2 (eleven-node minimum, 80 percent "
                        "usable), surviving two node failures. Dell describes "
                        "it as fully distributed, which is the part that keeps "
                        "the many-to-many rebuild rather than trading it away, "
                        "and claims up to ten nines of availability. It "
                        "replaces mirroring rather than joining it: 5.0 is a "
                        "fresh deployment with no in-place upgrade from 4.x, "
                        "and its spec sheet lists 128 storage nodes per system."
                    ),
                    novice=(
                        "Keeping a full second copy of everything is safe but "
                        "uses a lot of space. Erasure coding is a thriftier "
                        "method. The software stores a smaller amount of extra "
                        "data, called parity, worked out from the original. If a "
                        "piece is lost, it can be calculated again from the "
                        "pieces that remain. Much less space is used than with "
                        "full copies. The cost is effort: a lost piece has to be "
                        "worked out, not just copied, and every write means "
                        "working out new parity too. PowerFlex 5.0, called the "
                        "Ultra release and available from October 2025, is built "
                        "this way. It offers two schemes. One, called 2+2, needs "
                        "at least five servers and leaves 50 percent of the space "
                        "usable. The other, 8+2, needs at least eleven and leaves "
                        "80 percent. Both survive two servers failing. Dell says "
                        "the scheme is fully distributed, which is what lets "
                        "every server still take part in a rebuild, and it claims "
                        "up to ten nines of availability. This is a replacement "
                        "for mirroring, not an addition to it. Release 5.0 has to "
                        "be installed fresh, with no upgrade path from 4.x, and "
                        "its spec sheet lists 128 storage servers in one system."
                    ),
                    expert=(
                        "Parity in place of a second copy: far lower overhead, "
                        "paid for in computation on rebuild and write. PowerFlex "
                        "5.0 (Ultra, October 2025) is built on it: the Scalable "
                        "Availability Engine is dual-parity EC at 2+2 (five-node "
                        "minimum, 50 percent usable) or 8+2 (eleven-node minimum, "
                        "80 percent usable), surviving two node failures. Fully "
                        "distributed per Dell, so the many-to-many rebuild is "
                        "kept; Dell claims up to ten nines. Replaces mirroring: "
                        "fresh deployment only, 128 storage nodes per system on "
                        "the spec sheet."
                    ),
                ),
            ),
            CatalogOption(
                id="fault-sets",
                name="Fault sets",
                summary=(
                    "Telling the software which nodes share a rack, a "
                    "switch, or a power feed."
                ),
                details=L(
                    standard=(
                        "Scattering copies across nodes is only protection if the "
                        "nodes fail independently, and they often do not — a rack "
                        "loses power, a switch dies, a whole row goes down. A "
                        "fault set "
                        + term(
                            "fault set",
                            "declares that a group of nodes shares a fate, and the "
                            "software then refuses to place both copies of "
                            "anything inside one"
                        )
                        + ". This is the single most commonly skipped configuration "
                        "step, and the one whose absence is discovered at the "
                        "worst possible moment."
                    ),
                    novice=(
                        "Keeping two copies on two different servers only helps "
                        "if those two servers are unlikely to fail together. "
                        "Often they are not so independent. Servers in one rack "
                        "share its power. Servers on one network switch share "
                        "that switch. A whole row can go dark at once. A fault "
                        "set is a way of telling the software that a certain "
                        "group of servers would all go down together. The "
                        "software will then never put both copies of anything "
                        "inside one group. This is the setup step people skip "
                        "most often. They tend to find out that they skipped it "
                        "at the worst possible moment."
                    ),
                    expert=(
                        "Copies on separate nodes protect only if the nodes fail "
                        "independently. A fault set declares a shared fate (rack, "
                        "switch, power feed) and the software refuses to place "
                        "both copies inside one. The most commonly skipped step, "
                        "discovered missing at the worst moment."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Network fabric",
        blurb=(
            "The pool runs over ordinary IP — which makes the network part "
            "of the storage design."
        ),
        limits="25/100 GbE typical; no dedicated storage-area network required",
        region_ids=["fabric"],
        options=[
            CatalogOption(
                id="eth-25",
                name="25 GbE",
                summary=(
                    "The practical baseline for a general-purpose pool."
                ),
                details=L(
                    standard=(
                        "Every read that a client issues crosses the fabric, "
                        "and so does every fragment moved during a rebuild. "
                        "Undersize the network and the storage will be blamed "
                        "for it. Redundant links matter as much as raw speed: "
                        "a node that is alive but unreachable looks exactly "
                        "like a dead one to the metadata manager, and will be "
                        "treated as such."
                    ),
                    novice=(
                        "The servers in the pool are joined by an ordinary "
                        "computer network. Every piece of data a program reads "
                        "travels across it, and so does every piece moved while "
                        "the pool repairs itself after a failure. If the network "
                        "is too small, things will be slow, and the storage will "
                        "get the blame. Spare network links matter as much as "
                        "speed. The part of the system that keeps track of the "
                        "servers cannot tell a server that has died from one that "
                        "is running but cut off. It treats both the same way."
                    ),
                    expert=(
                        "Every client read and every rebuild fragment crosses the "
                        "fabric; undersize it and the storage is blamed. Link "
                        "redundancy matters as much as speed: to the MDM an "
                        "unreachable node is a dead one."
                    ),
                ),
            ),
            CatalogOption(
                id="eth-100",
                name="100 GbE and above",
                summary=(
                    "For dense all-NVMe nodes, where the drives can "
                    "outrun a smaller pipe."
                ),
                details=L(
                    standard=(
                        "Modern NVMe nodes are quite capable of saturating "
                        "25 GbE from a handful of drives, at which point the "
                        "network is the pool's ceiling rather than the media. "
                        "The other reason to go faster is rebuild: recovery "
                        "speed is bounded by how quickly survivors can shuttle "
                        "fragments to each other, so the fabric is a "
                        "resilience decision as much as a performance one."
                    ),
                    novice=(
                        "Today's flash drives are very fast. A handful of them in "
                        "one server can send data faster than a 25-gigabit "
                        "network link can carry it. When that happens, the "
                        "network is what limits the pool, not the drives. There "
                        "is a second reason to buy a faster network. After a "
                        "failure, the remaining servers repair the damage by "
                        "sending pieces of data to one another, and they can only "
                        "do that as fast as the network allows. So the choice of "
                        "network decides how quickly the pool recovers, as well "
                        "as how quickly it runs."
                    ),
                    expert=(
                        "A few NVMe drives can saturate 25 GbE, making the "
                        "network the pool's ceiling. Rebuild speed is bounded by "
                        "how fast survivors exchange fragments, so the fabric is "
                        "a resilience decision as well as a performance one."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="clients",
        name="Client access",
        blurb=(
            "How consuming servers see pool volumes — as ordinary block "
            "devices, addressed directly."
        ),
        limits="Block volumes; the client holds the chunk map",
        region_ids=["clients"],
        options=[
            CatalogOption(
                id="sdc",
                name="Storage data client",
                summary=(
                    "A lightweight driver that turns pool volumes into "
                    "local block devices."
                ),
                details=L(
                    standard=(
                        "The client holds the map of which nodes hold which "
                        "chunks, so it sends each request straight to a server "
                        "that can answer it. Nothing is forwarded, and there "
                        "is no target device whose queue everyone shares. This "
                        "is the mechanical reason the architecture has no "
                        "controller bottleneck — not that the controller is "
                        "fast, but that the client never talks to one."
                    ),
                    novice=(
                        "Each server that uses the storage runs a small piece of "
                        "client software. That software keeps a map showing which "
                        "storage servers hold which pieces of data. When a "
                        "program asks for something, the client sends the request "
                        "straight to a server that has it. Nothing is passed "
                        "along through a middleman, and there is no single device "
                        "where everyone's requests wait in one queue. This is the "
                        "real reason the design has no central point that slows "
                        "everything down. It is not that the central controller "
                        "is fast. It is that the client never talks to one."
                    ),
                    expert=(
                        "The SDC holds the chunk map and addresses the owning "
                        "node directly. Nothing is forwarded and no shared target "
                        "queue exists. No controller bottleneck because the "
                        "client never talks to a controller."
                    ),
                ),
            ),
            CatalogOption(
                id="nvme-tcp",
                name="Standards-based access (NVMe/TCP)",
                summary=(
                    "For hosts that cannot or should not run a vendor "
                    "driver."
                ),
                details=L(
                    standard=(
                        "Standard protocol access lets hosts consume volumes "
                        "without installing anything PowerFlex-specific, which "
                        "matters for appliances, locked-down platforms, and "
                        "anything whose support contract forbids third-party "
                        "kernel modules. The trade is that a standards-based "
                        "client does not hold the full chunk map, so it "
                        "reaches the pool through a gateway rather than "
                        "addressing every node directly — some of the "
                        "architecture's directness is given back in exchange "
                        "for compatibility."
                    ),
                    novice=(
                        "Some computers are not allowed to have PowerFlex's own "
                        "client software installed. Sealed appliances, tightly "
                        "controlled systems, and anything whose support contract "
                        "forbids outside add-ons to the operating system's core "
                        "all fall into this group. For them, PowerFlex also "
                        "speaks a standard storage language that such computers "
                        "already understand. There is a cost. A standard client "
                        "does not hold the full map of where every piece of data "
                        "is. It reaches the pool through a gateway, and does not "
                        "go straight to each server. A little of the design's "
                        "directness is given up in return for working with "
                        "anything."
                    ),
                    expert=(
                        "Standards-based access with nothing PowerFlex-specific "
                        "on the host, for appliances, locked-down platforms and "
                        "contracts that forbid third-party kernel modules. Such a "
                        "client lacks the full chunk map and goes through a "
                        "gateway, trading directness for compatibility."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="coordinator",
        name="Metadata management",
        blurb=(
            "The referee: chunk placement, cluster membership, and failure "
            "decisions. Not a data path."
        ),
        limits="Redundant metadata managers; no client data traverses them",
        region_ids=["mdm"],
        options=[
            CatalogOption(
                id="mdm-cluster",
                name="Redundant metadata managers",
                summary=(
                    "Several managers with a quorum, so the referee is "
                    "never a single point of failure."
                ),
                details=L(
                    standard=(
                        "The metadata manager decides where chunks live and "
                        "what to do when a node stops answering. It is "
                        "deployed redundantly with a voting quorum, for the "
                        "familiar reason that a referee who disappears leaves "
                        "the cluster unable to agree on who is alive. What it "
                        "is not is a controller: no read passes through it, no "
                        "write waits on it, and its throughput appears in "
                        "nobody's sizing calculation. Keeping those two roles "
                        "distinct in your head is most of understanding this "
                        "architecture."
                    ),
                    novice=(
                        "The metadata manager is the pool's referee. It decides "
                        "which servers hold which pieces of data, and what to do "
                        "when a server stops answering. Several copies of it run "
                        "at once and settle matters by vote. If there were only "
                        "one and it disappeared, the servers would have no way to "
                        "agree on which of them were still alive. What the "
                        "referee is not is a controller. No data being read "
                        "passes through it, and no data being written waits for "
                        "it. How fast it is does not enter into anyone's sums "
                        "about how fast the storage will be. Keeping those two "
                        "roles apart in your mind is most of what it takes to "
                        "understand this design."
                    ),
                    expert=(
                        "The MDM owns chunk placement and failure decisions, "
                        "deployed redundantly with a voting quorum. Not a "
                        "controller: no read passes through it, no write waits on "
                        "it, and its throughput is in nobody's sizing."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Data services",
        blurb=(
            "Snapshots, replication, and reduction — included rather than "
            "licensed separately."
        ),
        limits="All-inclusive licensing; 1,022 snapshots or clones per volume in 5.0",
        region_ids=["protection", "mgmt"],
        options=[
            CatalogOption(
                id="snapshots",
                name="Snapshots",
                summary=(
                    "Point-in-time copies, at a scale that makes them a "
                    "routine tool rather than a rationed one."
                ),
                details=L(
                    standard=(
                        "PowerFlex 5.0 allows 1,022 snapshots or clones per "
                        "source volume and 128,000 volumes and snapshots per "
                        "system (spec sheet), which is large "
                        "enough that snapshots stop being something to budget "
                        "for and become something to take casually — before "
                        "every deployment, on every test database, hourly on "
                        "anything that matters. The behavioural change that "
                        "unlocks is worth more than the feature: teams take "
                        "risks they would otherwise avoid when rolling back is "
                        "free and instant."
                    ),
                    novice=(
                        "A snapshot is a record of exactly how a volume looked at "
                        "one moment, which you can go back to later. PowerFlex "
                        "5.0 allows 1,022 snapshots or clones of each volume, and "
                        "128,000 volumes and snapshots in one system, according "
                        "to its spec sheet. Those limits are high enough that "
                        "nobody needs to ration snapshots. A team can take one "
                        "before every software release, on every test database, "
                        "and every hour on anything that matters. The change in "
                        "how people behave is worth more than the feature. When "
                        "going back is free and instant, teams are willing to "
                        "take risks they would otherwise avoid."
                    ),
                    expert=(
                        "5.0 spec sheet: 1,022 snapshots or clones per source "
                        "volume, 128,000 volumes and snapshots per system. Enough "
                        "that snapshots become routine (per deployment, per test "
                        "database, hourly), and free rollback changes what teams "
                        "will risk."
                    ),
                ),
            ),
            CatalogOption(
                id="replication",
                name="Native replication",
                summary=(
                    "Asynchronous replication between pools for disaster "
                    "recovery."
                ),
                details=L(
                    standard=(
                        "Volume-level replication to a second pool, typically "
                        "at another site. Pair it with this repo's "
                        "PowerProtect twin for the distinction that matters: "
                        "replication protects against a site being destroyed, "
                        "and an immutable vault protects against a site being "
                        "*corrupted*. Replication faithfully copies ransomware "
                        "to your disaster-recovery site, which is why it is "
                        "not a backup."
                    ),
                    novice=(
                        "Replication keeps a second copy of a volume in another "
                        "pool, usually in a different building. It is worth "
                        "reading alongside this repo's PowerProtect twin, because "
                        "the two guard against different things. Replication "
                        "saves you if a whole site is destroyed. A sealed vault "
                        "whose contents cannot be changed saves you if a site's "
                        "data is damaged or scrambled. Replication copies "
                        "whatever is on the first site, faithfully, and that "
                        "includes ransomware. This is why replication is not a "
                        "backup."
                    ),
                    expert=(
                        "Per-volume replication to a second pool, typically off "
                        "site. Protects against site loss; an immutable vault "
                        "(see PowerProtect) protects against corruption. "
                        "Replication copies ransomware too, so it is not a "
                        "backup."
                    ),
                ),
            ),
            CatalogOption(
                id="reduction",
                name="Data reduction and encryption",
                summary=(
                    "Inline reduction and hardware-based encryption at "
                    "rest."
                ),
                details=(
                    "Compression reduces what is stored; hardware-based "
                    "encryption protects it at rest without a measurable "
                    "performance cost, since the work happens in the drive "
                    "controller. Both are included in the licensing rather "
                    "than sold as tiers, which removes the usual awkward "
                    "conversation about whether encryption is worth paying "
                    "extra for."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Lifecycle and operations",
        blurb=(
            "Growing, shrinking, and refreshing a pool without an outage — "
            "the operation this architecture is unusually good at."
        ),
        limits="Non-disruptive add, rebalance, and remove",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="rebalance",
                name="Non-disruptive expansion and refresh",
                summary=(
                    "Add nodes, let the pool rebalance, remove the old "
                    "ones — hosts never notice."
                ),
                details=L(
                    standard=(
                        "Because capacity is chunks distributed over "
                        "interchangeable servers, growing the pool is adding "
                        "servers and letting the software redistribute onto "
                        "them. The same mechanism runs in reverse, which makes "
                        "a hardware refresh into a background task rather than "
                        "a migration project: add the new generation, "
                        "rebalance, retire the old, without hosts seeing so "
                        "much as a dropped path. On a controller array the "
                        "equivalent is a data migration with a maintenance "
                        "window."
                    ),
                    novice=(
                        "The pool's data is a great many small pieces spread over "
                        "servers that are all alike. To make the pool bigger, you "
                        "add servers and the software moves some pieces onto "
                        "them. The same thing works in reverse, and that makes "
                        "replacing old hardware easy. Add the new servers, let "
                        "the software spread the data onto them, and then take "
                        "the old ones away. The computers using the storage never "
                        "lose their connection. On a storage system built around "
                        "a controller, the same job means moving all the data to "
                        "a new system during a planned shutdown."
                    ),
                    expert=(
                        "Growth is adding servers and letting chunks "
                        "redistribute; the reverse drains them. A hardware "
                        "refresh is add, rebalance, retire with no dropped path, "
                        "where a controller array needs a migration and a "
                        "maintenance window."
                    ),
                ),
            ),
            CatalogOption(
                id="observability",
                name="Telemetry and AIOps",
                summary=(
                    "Watching a system made of two thousand "
                    "interchangeable parts."
                ),
                details=L(
                    standard=(
                        "The flip side of uniformity is that no single node's "
                        "health is dramatic enough to notice by hand. A "
                        "slowly-failing drive in one node of two thousand "
                        "shows up as a faint statistical anomaly, which is "
                        "exactly the shape of problem this repo's CloudIQ twin "
                        "exists to catch. Fleet-scale observability is not an "
                        "add-on to this architecture; it is how you have any "
                        "idea what is happening in it."
                    ),
                    novice=(
                        "When every server is the same and there are a great many "
                        "of them, no single one stands out. A drive that is "
                        "slowly failing in one server out of two thousand shows "
                        "up only as a faint oddity in the numbers. No person "
                        "watching by hand would notice it. That is exactly the "
                        "kind of problem this repo's CloudIQ twin is built to "
                        "catch. Monitoring every server at once is not an "
                        "optional extra with this design. Without it you would "
                        "have no idea what was going on inside."
                    ),
                    expert=(
                        "At scale no single node's health is visible by hand: a "
                        "slowly failing drive in one of two thousand nodes is a "
                        "faint statistical anomaly, the case CloudIQ exists for. "
                        "Fleet observability is integral here."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="integration",
        name="Platform integration",
        blurb=(
            "What consumes the pool: hypervisors, container platforms, "
            "databases, and the AI rack."
        ),
        limits="Block storage for virtualized, containerized, and bare-metal hosts",
        region_ids=["clients"],
        options=[
            CatalogOption(
                id="virt",
                name="Virtualization and containers",
                summary=(
                    "Persistent volumes for hypervisors and Kubernetes."
                ),
                details=(
                    "The mainstream case: shared block storage for virtual "
                    "machines and container persistent volumes, with the "
                    "advantage over hyperconverged alternatives that "
                    "storage and compute scale separately. For platform "
                    "teams the practical draw is that adding storage does "
                    "not mean adding hypervisor licences."
                ),
            ),
            CatalogOption(
                id="databases",
                name="Databases and latency-sensitive workloads",
                summary=(
                    "Consistent low latency, including while the pool is "
                    "rebuilding."
                ),
                details=L(
                    standard=(
                        "Databases care less about peak throughput than about "
                        "the shape of the tail — the slowest one percent of "
                        "operations. The relevant property here is that "
                        "failure and rebuild produce a proportional dip rather "
                        "than a failover pause, so the worst case during a "
                        "hardware loss is a somewhat slower system rather than "
                        "a briefly frozen one."
                    ),
                    novice=(
                        "The people who run databases care less about top speed "
                        "than about the slowest moments: the one request in a "
                        "hundred that takes longest. What matters to them here is "
                        "how PowerFlex behaves when hardware fails. A storage "
                        "system built around a controller pauses while it "
                        "switches over to its spare. PowerFlex does not pause. It "
                        "loses a share of its speed in proportion to what failed "
                        "and keeps going while it repairs itself. The worst case "
                        "during a hardware failure is a system that is somewhat "
                        "slower, not one that freezes for a moment."
                    ),
                    expert=(
                        "Databases are judged on tail latency. Failure and "
                        "rebuild here produce a proportional dip, not a failover "
                        "pause: worst case is slower, not briefly frozen."
                    ),
                ),
            ),
            CatalogOption(
                id="ai-rack",
                name="Block tier of the Exascale rack",
                summary=(
                    "PowerFlex is the block layer in Dell's unified AI "
                    "storage rack."
                ),
                details=(
                    "Dell's Exascale rack architecture — twinned "
                    "separately in this repo — unifies block, file, and "
                    "object in one system: PowerFlex for block, "
                    "PowerScale with the Lightning file system for file, "
                    "ObjectScale for object. The reason a parallel file "
                    "system and a distributed block pool end up in the "
                    "same rack is that they are the same instinct applied "
                    "to different access patterns: refuse the controller, "
                    "spread the data, and let the client talk to "
                    "everything at once."
                ),
            ),
        ],
    ),
]
