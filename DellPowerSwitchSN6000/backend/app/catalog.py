"""Component catalog: what an SN6000 AI fabric is built from, as data.

Same pattern as the other twins: categories map onto fabric regions via
``region_ids`` (ids from anatomy.py; an empty list means the item is not a
drawn part of the topology — validated designs, services). Written for a
technically skilled reader new to AI networking; jargon (leaf/spine,
incast, RoCE, ECN/PFC, adaptive routing, CPO, SHARP, ...) is spelled out on
first use. Figures come from Dell's SN6000 material and the 2026 AI Factory
announcements, not benchmarks.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_LEAF_REGIONS = [f"leaf-l{i}" for i in (1, 2, 3, 4)]
_SPINE_REGIONS = [f"spine-s{i}" for i in (1, 2)]
_ENDPOINT_REGIONS = [f"endpoint-e{i}" for i in (1, 2, 3, 4)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="switch",
        name="Switch platform",
        blurb=(
            L(
                standard=(
                    "The box itself. In a leaf/spine fabric the same model often "
                    "serves both roles — what differs is which ports face down to "
                    "endpoints and which face up to spines."
                ),
                novice=(
                    "The switch itself. In a network built as two rows, leaves "
                    "below and spines above, the same model of switch often does "
                    "both jobs. The only difference is which of its ports point "
                    "down to the racks and which point up to the spines."
                ),
                expert=(
                    "The switch; often one model in both leaf and spine roles, "
                    "differing only in port direction."
                ),
            )
        ),
        limits="Up to 409.6 Tb/s switching capacity; 800 Gb/s ports (spec sheet)",
        region_ids=_SPINE_REGIONS + _LEAF_REGIONS,
        options=[
            CatalogOption(
                id="sw-sn6000",
                name="Dell PowerSwitch SN6000",
                summary="Spectrum-6 silicon: 800 Gb/s ports, up to 2,048 breakout connections.",
                details=(
                    L(
                        standard=(
                            "The SN6000 series is Dell's Spectrum-6-based Ethernet "
                            "switch for AI, announced with the March 2026 AI "
                            "Factory expansion and globally available from July. Per "
                            "Dell's spec sheet the series has four models, all with "
                            "800 Gb/s ports on 102.4 Tb/s Spectrum-6 chips: the "
                            "air-cooled SN6600 and liquid-cooled SN6600-LD (128 "
                            "ports on pluggable optics), the SN6810-LD (128 ports, "
                            "co-packaged optics), and the four-chip SN6800-LD, "
                            "which reaches 409.6 Tb/s across 512 ports and up to "
                            "2,048 breakout connections at 200 Gb/s. Dell's "
                            "announcement calls the series 1.6 Tb/s; that is the "
                            "pair of 800 Gb/s ports in each connector cage, not a "
                            "single port's speed."
                        ),
                        novice=(
                            "The SN6000 series is Dell's Ethernet switch for AI, built "
                            "around NVIDIA's Spectrum-6 switch chip. Dell announced it in "
                            "March 2026 as part of an expansion of its AI Factory, with "
                            "worldwide availability from July. According to Dell's spec "
                            "sheet there are four models. All have ports that run at 800 "
                            "gigabits per second, on chips that each move 102.4 terabits "
                            "per second in total. The SN6600 is cooled by air and the "
                            "SN6600-LD by liquid, and each has 128 ports that take plug-in "
                            "optical modules. The SN6810-LD has 128 ports with the optics "
                            "built onto the chip package. The SN6800-LD uses four chips to "
                            "reach 409.6 terabits per second across 512 ports. Its ports "
                            "can also be split into as many as 2,048 slower connections of "
                            "200 gigabits per second each, which is called breakout. Dell's "
                            "announcement calls the series 1.6 terabits per second. That "
                            "number is the pair of 800-gigabit ports in each socket added "
                            "together, not the speed of one port."
                        ),
                        expert=(
                            "Dell's Spectrum-6 Ethernet switch for AI: announced March "
                            "2026, globally available from July. Four models, all 800 Gb/s "
                            "ports on 102.4 Tb/s chips: SN6600 (air) and SN6600-LD "
                            "(liquid), 128 ports pluggable; SN6810-LD, 128 ports CPO; "
                            "four-chip SN6800-LD, 409.6 Tb/s, 512 ports, up to 2,048 x 200 "
                            "Gb/s breakouts. The 1.6 Tb/s in Dell's announcement is two 800 "
                            "Gb/s ports per cage."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sw-quantum",
                name="NVIDIA Quantum-X800 InfiniBand",
                summary="The InfiniBand alternative for sites with HPC heritage.",
                details=(
                    L(
                        standard=(
                            "Dell also offers Quantum-X800 InfiniBand switches for "
                            "clusters that prefer InfiniBand's lossless-by-"
                            "construction fabric and in-network reduction. The "
                            "practical choice is usually cultural as much as "
                            "technical: HPC centres have run InfiniBand for "
                            "decades, while enterprises would rather not staff a "
                            "second network technology alongside the Ethernet they "
                            "already operate everywhere else."
                        ),
                        novice=(
                            "Dell also sells Quantum-X800 switches, which use a different "
                            "kind of network called InfiniBand. Some clusters prefer "
                            "InfiniBand for two reasons. It cannot lose data, because of "
                            "the way it is designed. And its switches can do part of the "
                            "combining arithmetic themselves. In practice the choice is "
                            "usually as much about habit as about technology. Centres for "
                            "high-performance computing (HPC) have run InfiniBand for "
                            "decades. Businesses already run Ethernet everywhere else, and "
                            "would prefer not to hire people to look after a second kind of "
                            "network."
                        ),
                        expert=(
                            "Quantum-X800 InfiniBand for sites wanting a "
                            "lossless-by-construction fabric and in-network reduction. The "
                            "choice is as much cultural as technical: HPC centres have "
                            "decades of InfiniBand; enterprises would rather not staff a "
                            "second network technology."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Fabric topology",
        blurb=(
            L(
                standard=(
                    "The shape of the network — which matters more than any single "
                    "link, because a collective finishes only when its slowest "
                    "participant does."
                ),
                novice=(
                    "The shape of the network, meaning which switch connects to "
                    "which. The shape matters more than the speed of any single "
                    "link. When all the GPUs combine their results, the step is "
                    "finished only when the slowest one has finished."
                ),
                expert=(
                    "Topology, which outweighs any single link: a collective ends "
                    "with its slowest participant."
                ),
            )
        ),
        limits="Leaf/spine at or near 1:1 oversubscription for AI",
        region_ids=_SPINE_REGIONS + _LEAF_REGIONS,
        options=[
            CatalogOption(
                id="topo-leafspine",
                name="Leaf/spine (two-tier)",
                summary="Every leaf to every spine: uniform two-hop distance, many equal paths.",
                details=(
                    L(
                        standard=(
                            "The standard AI cluster shape. Leaves hold the "
                            "endpoint ports, spines connect only to leaves, and "
                            "every leaf uplinks to every spine — so any endpoint "
                            "reaches any other in two hops and no pair of ranks is "
                            "structurally disadvantaged. The redundant paths this "
                            "creates are not just failover; they are what adaptive "
                            "routing spreads congested flows onto. Adding a spine "
                            "adds both bandwidth and another path."
                        ),
                        novice=(
                            "This is the usual shape for an AI cluster. The switches are in "
                            "two rows. The leaves, in the bottom row, are where the racks "
                            "plug in. The spines, in the top row, connect only to leaves, "
                            "and every leaf has a link up to every spine. So any rack "
                            "reaches any other rack in two steps, and no pair of GPUs "
                            "working together is worse off because of where they sit. This "
                            "shape gives many routes between any two racks. Those spare "
                            "routes are not there only for when something breaks. They are "
                            "what adaptive routing moves traffic onto when one route gets "
                            "busy. Adding a spine adds both capacity and one more route."
                        ),
                        expert=(
                            "The standard shape: leaves hold endpoint ports, spines connect "
                            "only to leaves, full mesh between tiers. Two hops between any "
                            "endpoints, no rank pair disadvantaged. The redundant paths are "
                            "what adaptive routing spreads onto, not just failover. A spine "
                            "adds bandwidth and a path."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="topo-nonblocking",
                name="Non-blocking (1:1) uplink ratio",
                summary="As much uplink bandwidth as endpoint bandwidth — no built-in choke point.",
                details=(
                    L(
                        standard=(
                            (
                                "Oversubscription is "
                                + term("oversubscription", "the ratio of endpoint bandwidth to uplink bandwidth on a leaf")
                                + ". Enterprise networks happily run 3:1 or worse because "
                                "ordinary traffic is bursty and uncorrelated. AI traffic is the "
                                "opposite — synchronized, with every GPU taking part — so the "
                                "design target is at or near 1:1. Getting this wrong is "
                                "expensive and quiet: the cluster works, and simply never "
                                "reaches the scaling efficiency it was bought for."
                            )
                        ),
                        novice=(
                            "Oversubscription compares two amounts of capacity on a leaf "
                            "switch: how much comes in from the racks, and how much goes up "
                            "to the spines. Ordinary business networks are content with "
                            "three times as much coming in as going up, written 3:1, or "
                            "even worse. That works because ordinary traffic comes in short "
                            "bursts that do not happen together. AI traffic is the "
                            "opposite. Every GPU takes part, and they all send at the same "
                            "moment. So the target for an AI network is equal capacity both "
                            "ways, or close to it, written 1:1. Getting this wrong is "
                            "expensive, and it gives no warning. The cluster works. It just "
                            "never reaches the efficiency it was bought for as it grows."
                        ),
                        expert=(
                            "Oversubscription: endpoint bandwidth over uplink bandwidth per "
                            "leaf. Enterprise runs 3:1 or worse on bursty, uncorrelated "
                            "traffic; AI traffic is synchronized across every GPU, so the "
                            "target is at or near 1:1. Missing it fails quietly as lost "
                            "scaling efficiency."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="congestion",
        name="Lossless & congestion control",
        blurb=(
            L(
                standard=(
                    "The fabric's defining property: it does not drop. Everything "
                    "in this category exists to make a full buffer someone's "
                    "problem other than the training job's."
                ),
                novice=(
                    "The one thing that defines this network is that it never "
                    "throws data away. A switch keeps waiting data in a small store "
                    "called a buffer. Everything in this section is there so that "
                    "when a buffer fills up, the AI training job is not the one "
                    "that suffers."
                ),
                expert=(
                    "The defining property: no drops. Everything here keeps a full "
                    "buffer from reaching the job."
                ),
            )
        ),
        limits="ECN + PFC + adaptive routing; zero packet loss under incast",
        region_ids=["telemetry"],
        options=[
            CatalogOption(
                id="cong-roce",
                name="RoCE (RDMA over Converged Ethernet)",
                summary="Remote direct memory access on Ethernet — and why loss is intolerable.",
                details=(
                    L(
                        standard=(
                            (
                                "RoCE "
                                + term("RoCE", "lets one machine read and write another's memory directly over Ethernet, bypassing both operating systems")
                                + ". It is what makes Ethernet viable for AI — and also what "
                                "makes packet loss so costly, because RDMA's recovery from a "
                                "dropped packet is far more disruptive than TCP's. A fabric "
                                "carrying RoCE must be engineered lossless; that requirement "
                                "drives everything else in this category."
                            )
                        ),
                        novice=(
                            "RoCE stands for RDMA over Converged Ethernet, and RDMA stands "
                            "for remote direct memory access. It lets one computer read and "
                            "write the memory of another directly across an Ethernet "
                            "network, without going through either computer's operating "
                            "system. That is what makes Ethernet good enough for AI. It is "
                            "also what makes lost data so costly. When RDMA loses a piece "
                            "of data, recovering is far more disruptive than it is for "
                            "ordinary internet traffic (TCP). So a network that carries "
                            "RoCE has to be designed never to lose anything. That one "
                            "requirement is the reason for everything else in this section."
                        ),
                        expert=(
                            "RDMA over Ethernet, bypassing both operating systems. It makes "
                            "Ethernet viable for AI and makes loss costly, since RDMA "
                            "recovery is far more disruptive than TCP's. A RoCE fabric must "
                            "be engineered lossless, which drives the rest of this "
                            "category."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cong-ecnpfc",
                name="ECN + priority flow control",
                summary="Signal congestion before buffers overflow; pause a class, never drop.",
                details=(
                    L(
                        standard=(
                            (
                                "Explicit congestion notification (ECN) "
                                + term("ECN", "marks packets as buffers begin to fill so senders slow down")
                                + (
                                    " *before* anything is lost. Priority flow control (PFC) is the "
                                    "harder backstop: "
                                    + term("PFC", "it pauses one traffic class on a link rather than discarding its frames")
                                    + ". Tuned together they hold the fabric at high utilization "
                                    "without loss — the state this twin's congestion step shows at "
                                    "98% on the hot link with the drop counter still reading zero."
                                )
                            )
                        ),
                        novice=(
                            "Data crosses a network in small pieces called packets, and a "
                            "switch keeps waiting packets in a store called a buffer. "
                            "Explicit congestion notification, or ECN, puts a mark on "
                            "packets as a buffer starts to fill. The mark tells senders to "
                            "slow down before anything has been lost. Priority flow "
                            "control, or PFC, is the firmer safety net behind it. It tells "
                            "one kind of traffic on a link to pause, where an ordinary "
                            "switch would throw its packets away. Tuned to work together, "
                            "the two keep the network very busy and still lose nothing. "
                            "This twin's congestion step shows exactly that state: the "
                            "busiest link is 98% full, and the count of dropped packets "
                            "still reads zero."
                        ),
                        expert=(
                            "ECN marks as buffers begin to fill so senders back off before "
                            "loss; PFC is the backstop, pausing one traffic class on a link "
                            "and never discarding its frames. Together: high utilization, "
                            "no loss. The congestion step shows 98% on the hot link with "
                            "zero drops."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cong-adaptive",
                name="Adaptive routing",
                summary="Spread flows across equal-cost paths using live load, not a static hash.",
                details=(
                    L(
                        standard=(
                            (
                                "Conventional Ethernet picks a path per flow by hashing header "
                                "fields, so two heavy flows that hash to the same uplink "
                                "collide for their entire lifetime — and in training, a flow's "
                                "lifetime is the job's. Adaptive routing "
                                + term("adaptive routing", "uses live congestion telemetry to move traffic onto the alternate paths leaf/spine provides")
                                + ". In this twin's reroute step, the hot link falls from 98% to "
                                "71% while total throughput *rises*: the work did not shrink, "
                                "it spread."
                            )
                        ),
                        novice=(
                            "Ordinary Ethernet chooses a route for each stream of data by a "
                            "fixed calculation on the stream's addresses. The stream then "
                            "stays on that route. If two heavy streams happen to be given "
                            "the same link, they get in each other's way for as long as "
                            "they last. In AI training a stream lasts as long as the job "
                            "does. Adaptive routing works differently. It uses "
                            "up-to-the-moment readings of how busy each link is, and moves "
                            "traffic onto the other routes that the two-row layout "
                            "provides. In this twin's reroute step, the busiest link falls "
                            "from 98% full to 71%, and yet the total amount of data getting "
                            "through goes up. The work did not get smaller. It was spread "
                            "out."
                        ),
                        expert=(
                            "Per-flow ECMP hashes header fields, so two heavy flows on one "
                            "uplink collide for their lifetime, which in training is the "
                            "job's. Adaptive routing uses live congestion telemetry to move "
                            "traffic across the leaf/spine paths. In the reroute step the "
                            "hot link falls from 98% to 71% while total throughput rises."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Optics & cabling",
        blurb=(
            L(
                standard=(
                    "At 800 Gb/s per port, optics become a leading share of the "
                    "fabric's power draw and failure rate."
                ),
                novice=(
                    "The links between switches carry data as light, and the parts "
                    "that make and read that light are called optics. At 800 "
                    "gigabits per second for each port, optics become one of the "
                    "biggest users of the network's electricity and one of its "
                    "biggest causes of failures."
                ),
                expert=(
                    "At 800 Gb/s per port, optics lead the fabric's power draw and "
                    "failure rate."
                ),
            )
        ),
        limits="Pluggable transceivers or co-packaged optics",
        region_ids=["optics"],
        options=[
            CatalogOption(
                id="opt-cpo",
                name="Co-packaged optics (CPO)",
                summary="Optical engines on the switch package: less power, less signal loss.",
                details=(
                    L(
                        standard=(
                            "CPO moves the optical engine from a pluggable module "
                            "at the faceplate onto the switch package beside the "
                            "silicon, shortening the electrical path the signal "
                            "must survive. The payoff is power and signal-integrity "
                            "savings, plus thousands fewer pluggable modules to "
                            "fail across a large cluster; the spec sheet states "
                            "NVIDIA's claim of 5x higher power efficiency and 10x "
                            "greater reliability than pluggable-transceiver "
                            "switches. The trade is serviceability: an optical fault "
                            "is no longer a module swap."
                        ),
                        novice=(
                            "CPO stands for co-packaged optics. In the usual design the "
                            "part that makes the light, the optical engine, sits in a "
                            "module that plugs into the front of the switch. CPO moves it "
                            "onto the switch chip's own package, right beside the chip. The "
                            "electrical signal then has a much shorter distance to travel "
                            "before it becomes light. That saves power and keeps the signal "
                            "cleaner. Across a large cluster it also means thousands fewer "
                            "plug-in modules that could fail. The spec sheet repeats "
                            "NVIDIA's claim that such switches are 5 times more "
                            "power-efficient and 10 times more reliable than switches with "
                            "plug-in modules. What is given up is ease of repair. When the "
                            "optics fail, the fix is no longer a matter of swapping a "
                            "module."
                        ),
                        expert=(
                            "Optical engine moved from a faceplate pluggable onto the "
                            "switch package, shortening the electrical path: power and "
                            "signal-integrity savings and thousands fewer pluggables. "
                            "NVIDIA's claim on the spec sheet: 5x power efficiency, 10x "
                            "reliability against pluggable-transceiver switches. The trade "
                            "is serviceability; an optical fault is no longer a module "
                            "swap."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="opt-pluggable",
                name="Pluggable transceivers",
                summary="The familiar model: swap a module, keep the switch.",
                details=(
                    L(
                        standard=(
                            "Conventional pluggable optics remain the default where "
                            "operational familiarity matters more than the last "
                            "increment of power efficiency. Failures are repaired "
                            "by walking to the rack with a spare, and the estate is "
                            "not tied to one optical generation. For clusters that "
                            "are large but not enormous, this is still usually the "
                            "right answer."
                        ),
                        novice=(
                            "Ordinary plug-in optical modules are still the usual choice "
                            "wherever a familiar way of working matters more than the last "
                            "small saving in power. When one fails, someone walks to the "
                            "rack with a spare and swaps it. The data center is also not "
                            "tied to one generation of optics. For clusters that are large "
                            "but not enormous, this is still usually the right answer."
                        ),
                        expert=(
                            "Pluggables remain the default where operational familiarity "
                            "outweighs the last increment of power efficiency: repair is a "
                            "spare and a walk, and the estate is not tied to one optical "
                            "generation. Usually right for large-but-not-enormous clusters."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoint",
        name="Endpoints & adapters",
        blurb=(
            L(
                standard=(
                    "What the fabric actually serves — and the smart adapters that "
                    "make each rack a well-behaved participant."
                ),
                novice=(
                    "What the network is there to serve, which is the racks of "
                    "GPUs. This section also covers the smart network cards that "
                    "make each rack behave well on the network."
                ),
                expert=(
                    "The endpoints, and the adapters that make each one "
                    "well-behaved."
                ),
            )
        ),
        limits="400–800 Gb/s class per endpoint; SuperNIC or DPU",
        region_ids=_ENDPOINT_REGIONS,
        options=[
            CatalogOption(
                id="ep-gpurack",
                name="GPU rack (XE9712 / NVL72)",
                summary="Inside: NVLink at 1.8 TB/s per GPU. Outside: this fabric.",
                details=(
                    L(
                        standard=(
                            "The endpoints are the rack-scale systems from this "
                            "repo's XE9712 twin. The bandwidth cliff at the rack "
                            "wall is the fact that shapes every job placement "
                            "decision: NVLink gives each GPU 1.8 TB/s inside the "
                            "rack, while the scale-out fabric offers roughly an "
                            "order of magnitude less. So tensor-parallel slices "
                            "stay inside a rack and only the calmer data-parallel "
                            "traffic crosses this fabric."
                        ),
                        novice=(
                            "The things connected to this network are the rack-sized "
                            "machines from this repo's XE9712 twin. Inside a rack, a very "
                            "fast link called NVLink gives each GPU 1.8 terabytes per "
                            "second. The network between racks offers roughly ten times "
                            "less. That sudden drop at the wall of the rack is the fact "
                            "that shapes every decision about where to run each part of a "
                            "job. The slices of a single calculation, which exchange data "
                            "constantly, stay inside one rack. Only the calmer traffic "
                            "between separate copies of the model crosses this network."
                        ),
                        expert=(
                            "Endpoints are the XE9712 twin's rack-scale systems. The "
                            "bandwidth cliff at the rack wall shapes all placement: 1.8 "
                            "TB/s per GPU on NVLink inside, roughly an order of magnitude "
                            "less on the fabric. Tensor-parallel in-rack, data-parallel "
                            "across."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ep-supernic",
                name="BlueField / SuperNIC adapters",
                summary="Endpoint-side congestion control, RDMA offload, and telemetry.",
                details=(
                    L(
                        standard=(
                            "Spectrum-X is a system, not just switches: the "
                            "adapters participate. BlueField DPUs and SuperNICs "
                            "implement the endpoint half of congestion control, "
                            "terminate RDMA, and feed the telemetry adaptive "
                            "routing depends on. A fabric whose switches are "
                            "brilliant and whose endpoints ignore congestion "
                            "signals is not a lossless fabric."
                        ),
                        novice=(
                            "NVIDIA's Spectrum-X is a whole system and not only a set of "
                            "switches. The network cards in the racks take part as well. "
                            "Two kinds, BlueField DPUs and SuperNICs, do the sender's half "
                            "of congestion control, which means actually slowing down when "
                            "the network asks. They also handle RDMA, the direct reading of "
                            "one computer's memory by another, at each end. And they supply "
                            "the readings that adaptive routing relies on. A network with "
                            "brilliant switches is still not a loss-free network if the "
                            "computers attached to it ignore the signals to slow down."
                        ),
                        expert=(
                            "Spectrum-X includes the adapters: BlueField DPUs and SuperNICs "
                            "implement endpoint congestion control, terminate RDMA and feed "
                            "the telemetry adaptive routing needs. Switches alone do not "
                            "make a lossless fabric if endpoints ignore congestion signals."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="collective",
        name="Collective acceleration",
        blurb=(
            L(
                standard=(
                    "The traffic pattern that dominates training — and the trick of "
                    "doing some of the arithmetic inside the network."
                ),
                novice=(
                    "During training, most of the traffic comes from one pattern: "
                    "all the GPUs combining their results, called a collective. "
                    "This section is about that pattern, and about a trick in which "
                    "the network does some of the adding up itself."
                ),
                expert=(
                    "The collective pattern that dominates training, and in-network "
                    "reduction."
                ),
            )
        ),
        limits="Host-side collectives on Ethernet; in-network reduction is InfiniBand-only",
        region_ids=_SPINE_REGIONS,
        options=[
            CatalogOption(
                id="col-sharp",
                name="In-network reduction (SHARP) — InfiniBand only",
                summary="Switches sum gradients in flight. Not offered on this Ethernet fabric.",
                details=(
                    L(
                        standard=(
                            "SHARP performs part of a collective's arithmetic "
                            "inside the switch: rather than every rank sending its "
                            "gradients to every other, the switches sum "
                            "contributions as they pass and distribute the result. "
                            "That cuts both the traffic volume and the number of "
                            "synchronization rounds — an unusually direct case of a "
                            "network doing computation because moving the data is "
                            "more expensive than the arithmetic itself. NVIDIA "
                            "offers SHARP on Quantum InfiniBand and NVLink "
                            "switches, not on Spectrum-X Ethernet, so it is listed "
                            "here as the thing choosing the SN6000 gives up; the "
                            "Quantum-X800 twin shows it working."
                        ),
                        novice=(
                            "SHARP does part of the combining arithmetic inside the switch. "
                            "Normally every GPU process sends its results, called "
                            "gradients, to every other. With SHARP the switches add the "
                            "contributions together as they pass through and send on only "
                            "the total. That reduces both the amount of traffic and the "
                            "number of rounds of waiting for everyone to catch up. It is an "
                            "unusually clear case of a network doing calculation, because "
                            "here moving the data costs more than the arithmetic does. "
                            "NVIDIA offers SHARP on its Quantum InfiniBand switches and its "
                            "NVLink switches. It does not offer it on Spectrum-X Ethernet. "
                            "So it is listed here as the thing that choosing the SN6000 "
                            "gives up. The Quantum-X800 twin shows it working."
                        ),
                        expert=(
                            "In-switch aggregation: switches sum contributions in flight "
                            "and distribute the result, cutting traffic volume and "
                            "synchronization rounds. Offered on Quantum InfiniBand and "
                            "NVLink switches, not Spectrum-X Ethernet, so it is what "
                            "choosing the SN6000 gives up. See the Quantum-X800 twin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="col-libs",
                name="Collective libraries (NCCL) tuning",
                summary="Topology-aware collectives that keep chatty ranks inside a rack.",
                details=(
                    L(
                        standard=(
                            "The collective library decides which ranks talk to "
                            "which and over what path. Tuned against the actual "
                            "topology, it keeps the heaviest exchanges inside the "
                            "NVLink domain and shapes cross-rack traffic to suit "
                            "the leaf/spine fabric. Much of a cluster's real-world "
                            "scaling efficiency is won or lost here rather than in "
                            "the hardware."
                        ),
                        novice=(
                            "A piece of software called the collective library organises "
                            "the step in which GPUs combine their results. It decides which "
                            "GPU process talks to which, and by what route. When it is "
                            "tuned to the real layout of the network, it keeps the heaviest "
                            "exchanges inside one rack, on NVLink. It shapes the traffic "
                            "between racks to suit the two-row network. A great deal of how "
                            "well a real cluster keeps its efficiency as it grows is won or "
                            "lost here, and not in the hardware."
                        ),
                        expert=(
                            "The collective library sets which ranks talk and over what "
                            "path. Topology-tuned, it keeps the heaviest exchanges in the "
                            "NVLink domain and shapes cross-rack traffic for leaf/spine. "
                            "Much real scaling efficiency is decided here, not in hardware."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Switch cooling",
        blurb=(
            L(
                standard=(
                    "A reminder that at this capacity the network is another "
                    "kilowatt-class heat source, not a quiet accessory."
                ),
                novice=(
                    "A reminder that a network this powerful is not a quiet extra. "
                    "It is another source of heat, measured in kilowatts, that has "
                    "to be cooled."
                ),
                expert=(
                    "At this capacity the network is a kilowatt-class heat load."
                ),
            )
        ),
        limits="Air or liquid, matched to the row's cooling design",
        region_ids=["cooling"],
        options=[
            CatalogOption(
                id="cool-liquid",
                name="Liquid-cooled SN6000",
                summary="Cold plates on the switch silicon, served by the rack's loop.",
                details=(
                    L(
                        standard=(
                            "Three of the four SN6000 models (the -LD variants) are "
                            "liquid-cooled and take 48-54 V DC from the rack "
                            "busbar, per the spec sheet. Spectrum-6 is dense "
                            "enough to justify "
                            "the same cold-plate treatment the GPUs get, fed by the "
                            "facility loop this repo's IR7000 twin models. Beyond "
                            "the thermal argument, liquid cooling removes the "
                            "switch's fans from the row's acoustic and airflow "
                            "budget — in a fully liquid row, adding an air-cooled "
                            "switch means keeping air handling alive for one box."
                        ),
                        novice=(
                            "Three of the four SN6000 models are cooled by liquid. They are "
                            "the ones with -LD in their names. According to the spec sheet "
                            "they take their electricity as direct current at 48 to 54 "
                            "volts from a metal power rail in the rack, called a busbar. "
                            "The Spectrum-6 chip does enough work in a small space to "
                            "deserve the same cooling the GPUs get: a metal plate with "
                            "liquid running through it. The liquid comes from the building "
                            "loop that this repo's IR7000 twin models. There is a second "
                            "argument besides heat. A liquid-cooled switch has no fans to "
                            "add to the noise and the airflow of the row. In a row where "
                            "everything else is liquid-cooled, adding one air-cooled switch "
                            "means keeping the air-handling equipment running for a single "
                            "box."
                        ),
                        expert=(
                            "The three -LD models are liquid-cooled and take 48-54 V DC "
                            "from the rack busbar (spec sheet). Cold plates on Spectrum-6, "
                            "on the facility loop the IR7000 twin models. Also removes "
                            "switch fans from the row's acoustic and airflow budget; one "
                            "air-cooled switch in a liquid row keeps air handling alive for "
                            "one box."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cool-air",
                name="Air-cooled SN6000",
                summary="Conventional front-to-back airflow for rows that are not liquid-ready.",
                details=(
                    L(
                        standard=(
                            "The SN6600: a 3U, AC-powered, air-cooled switch with "
                            "128 ports of 800 Gb/s on pluggable optics. "
                            "Appropriate where the row is "
                            "air-cooled anyway or where the switch sits in a "
                            "networking rack outside the liquid-cooled compute "
                            "block. Middle-of-row and end-of-row designs often land "
                            "here, since the network racks may be the only "
                            "air-cooled positions left in an otherwise liquid "
                            "facility."
                        ),
                        novice=(
                            "This is the SN6600. It is three rack units tall, runs on "
                            "ordinary alternating-current mains power, and is cooled by "
                            "air. It has 128 ports of 800 gigabits per second that take "
                            "plug-in optical modules. It is the right choice where the row "
                            "is cooled by air anyway, or where the switch sits in a rack of "
                            "network equipment outside the block of liquid-cooled "
                            "computers. Designs that put the network racks in the middle or "
                            "at the end of a row often end up with this model. Those racks "
                            "may be the only air-cooled places left in a building that is "
                            "otherwise cooled by liquid."
                        ),
                        expert=(
                            "SN6600: 3U, AC, air-cooled, 128 x 800 Gb/s on pluggable "
                            "optics. For air-cooled rows or network racks outside the "
                            "liquid compute block; middle-of-row and end-of-row designs "
                            "often land here."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Fabric management",
        blurb=(
            L(
                standard=(
                    "At thousands of ports something is always degraded; the goal "
                    "is that the job never notices."
                ),
                novice=(
                    "In a network with thousands of ports, something is always "
                    "running below its best. The aim of management is that the AI "
                    "job never notices."
                ),
                expert=(
                    "Something is always degraded at this port count; the job must "
                    "not notice."
                ),
            )
        ),
        limits="NOS per switch + fabric-wide validation",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="mgmt-nos",
                name="Network OS (Enterprise SONiC / Cumulus Linux)",
                summary="Disaggregated network operating system on open hardware.",
                details=(
                    L(
                        standard=(
                            "As with the E3200 twin, the switch hardware and its "
                            "operating system are chosen separately. Dell's spec "
                            "sheet lists two for the SN6000: Enterprise SONiC "
                            "Distribution by Dell Technologies, built on the "
                            "open-source NOS that hyperscalers standardized on, "
                            "and NVIDIA Cumulus Linux. For AI fabrics "
                            "SONiC is common, partly because operators want the "
                            "same software across a fleet from multiple hardware "
                            "vendors."
                        ),
                        novice=(
                            "As in the E3200 twin, the switch hardware and the operating "
                            "system that runs on it are chosen separately. Dell's spec "
                            "sheet lists two operating systems for the SN6000. One is "
                            "Enterprise SONiC Distribution by Dell Technologies. It is "
                            "built on SONiC, freely available software that the very "
                            "largest cloud companies settled on for their own networks. The "
                            "other is NVIDIA Cumulus Linux. SONiC is a common choice for AI "
                            "networks. One reason is that operators want the same software "
                            "running on switches from several different makers."
                        ),
                        expert=(
                            "Disaggregated, as with the E3200 twin. Two NOS options per the "
                            "spec sheet: Enterprise SONiC Distribution by Dell Technologies "
                            "and NVIDIA Cumulus Linux. SONiC is common for AI fabrics, "
                            "partly for one stack across a multi-vendor fleet."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mgmt-validation",
                name="Fabric validation & telemetry",
                summary="Continuous topology checks and link health across the cluster.",
                details=(
                    L(
                        standard=(
                            "Fabric-wide management validates that the topology "
                            "matches the design — a miscabled uplink is invisible "
                            "until it silently halves someone's bandwidth — and "
                            "watches per-link error counters to catch a degrading "
                            "optic before it starts corrupting a job. This is where "
                            "'the fabric is fine' becomes a claim someone can "
                            "actually check."
                        ),
                        novice=(
                            "Management software for the whole network does two jobs. First "
                            "it checks that the cables are connected the way the design "
                            "says. A cable plugged into the wrong place gives no sign of "
                            "trouble until it quietly cuts someone's capacity in half. "
                            "Second it watches the error counts on every link. That lets it "
                            "catch an optical part that is wearing out before the part "
                            "starts to damage the data of a running job. This is where the "
                            "statement that the network is fine becomes something a person "
                            "can actually check."
                        ),
                        expert=(
                            "Validates topology against design (a miscabled uplink is "
                            "invisible until it silently halves bandwidth) and watches "
                            "per-link error counters to catch a degrading optic before it "
                            "corrupts a job. Makes fabric health a checkable claim."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Design & services",
        blurb=(
            "Fabric design for AI is sized against collective patterns, not "
            "user counts — an unfamiliar exercise for most network teams."
        ),
        limits="Validated designs; deployment and tuning services",
        region_ids=[],
        options=[
            CatalogOption(
                id="svc-validated",
                name="AI Factory validated network designs",
                summary="Pre-tested topology, cabling, and congestion tuning per cluster size.",
                details=(
                    "Dell's AI Factory designs specify the fabric alongside "
                    "the compute and storage: how many spines for a given "
                    "GPU count, cable plans, congestion-control settings, "
                    "and the tuning that keeps collectives efficient. "
                    "Because the components are tested together, the "
                    "cluster's first training run is a configuration "
                    "exercise rather than a networking research project."
                ),
            ),
            CatalogOption(
                id="svc-tuning",
                name="Fabric tuning & scaling services",
                summary="Wringing scaling efficiency out of a cluster that already works.",
                details=(
                    "The characteristic AI-cluster problem is not an outage "
                    "but disappointing scaling — doubling the GPUs yields "
                    "1.6× the throughput, and nobody can say why. Tuning "
                    "engagements profile the collectives, hunt the "
                    "congestion hot spots and rank-placement mistakes, and "
                    "recover the missing efficiency. On a fleet this "
                    "expensive, a few percent pays for the engagement many "
                    "times over."
                ),
            ),
        ],
    ),
]
