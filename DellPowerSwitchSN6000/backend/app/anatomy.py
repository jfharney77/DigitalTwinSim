"""Fabric anatomy data: an SN6000 leaf/spine AI fabric, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over rack accuracy (project scope
guardrail).

The view is a topology diagram drawn the way network engineers draw one:
spines across the top, leaves in a band beneath them, and the GPU racks
they serve at the bottom. Every leaf connects to every spine — that is the
whole point of the shape, and it is why any endpoint reaches any other in
two hops. The supporting subsystems (optics, telemetry and congestion
control, liquid cooling, management) sit in their own bands.

A real cluster has more of everything; two spines, four leaves, and four
endpoint racks are enough to show the pattern.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricAnatomy, FabricRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell or NVIDIA product image — with an honest credit line.
FABRIC_ILLO = Photo(
    url="/sn6000-fabric.svg",
    caption=(
        "A leaf/spine AI fabric: every leaf switch connects to every spine, "
        "so any GPU rack reaches any other in two hops — and every "
        "leaf-to-spine pair gives adaptive routing another path to spread a "
        "congested flow onto."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_SPINE_DESC = (
    L(
        standard=(
            "A spine switch. Spines connect only to leaves — never to endpoints and "
            "never to each other — and every leaf connects to every spine. That "
            "discipline is what makes path lengths uniform: any GPU rack reaches "
            "any other in exactly two hops, so no pair of ranks in a collective is "
            "structurally slower than another. Adding a spine adds bandwidth *and* "
            "another equal-cost path for adaptive routing to use."
        ),
        novice=(
            "This is a spine switch, one of the switches in the top row of "
            "the network. A spine connects only to the switches in the row "
            "below, called leaves. It never connects to a computer "
            "directly, and never to another spine. Every leaf connects to "
            "every spine. Keeping to that rule is what makes every route "
            "the same length. Any rack of GPUs can reach any other rack in "
            "exactly two steps, up to a spine and down again. So no pair of "
            "GPUs working together on a job is slower than another pair "
            "just because of where they sit. Adding one more spine adds "
            "more capacity. It also adds one more route of equal length "
            "that the network can move traffic onto when another route is "
            "busy."
        ),
        expert=(
            "Spine: connects to every leaf, never to endpoints or other "
            "spines. Uniform two-hop paths, so no pair of ranks is "
            "structurally slower. Each added spine adds bandwidth and "
            "another equal-cost path for adaptive routing."
        ),
    )
)

_LEAF_DESC = (
    L(
        standard=(
            "A leaf switch — top-of-rack, where the GPU racks actually attach. Each "
            "leaf carries endpoint ports downward and uplinks to every spine "
            "upward, and the ratio between those two (the oversubscription ratio) "
            "is the single most consequential number in the design: AI clusters are "
            "usually built at or near 1:1, because a collective that has to squeeze "
            "through a narrow uplink stalls the whole job."
        ),
        novice=(
            "This is a leaf switch, one of the switches in the bottom row "
            "of the network. It is where the racks of GPUs actually plug "
            "in. Each leaf has two kinds of connection. Some point down to "
            "the racks. The others, called uplinks, point up to every spine "
            "switch. How much capacity points down compared with how much "
            "points up is called the oversubscription ratio, and it is the "
            "most important single number in the whole design. Clusters for "
            "AI are usually built with the two equal or nearly equal, "
            "written 1:1. The reason is the way AI training works. All the "
            "GPUs exchange results together, in a step called a collective. "
            "If that exchange has to squeeze through a narrow uplink, the "
            "whole job waits."
        ),
        expert=(
            "Leaf (top-of-rack): endpoint ports down, uplinks to every "
            "spine. The oversubscription ratio between them is the design's "
            "key number; AI fabrics are built at or near 1:1 because a "
            "collective throttled at an uplink stalls the job."
        ),
    )
)

_ENDPOINT_DESC = (
    L(
        standard=(
            "A GPU rack as the fabric sees it — an XE9712 in this repo's AI "
            "factory. Inside the rack, NVLink fuses 72 GPUs into one domain at "
            "1.8 TB/s per GPU; the moment traffic leaves the rack it becomes this "
            "fabric's problem, at roughly an order of magnitude less bandwidth. "
            "That gap is why jobs are mapped to keep the chattiest communication "
            "inside a rack and let only the calmer data-parallel traffic cross."
        ),
        novice=(
            "This is a rack of GPUs as the network sees it: simply "
            "something that sends and receives data. In this repo's AI "
            "factory it is an XE9712. Inside the rack, a very fast link "
            "called NVLink joins 72 GPUs into a single group, at 1.8 "
            "terabytes per second for each GPU. The moment data leaves the "
            "rack, it becomes the job of this network, which has roughly "
            "ten times less capacity. That gap is why AI jobs are laid out "
            "with care. The parts of a job that talk to each other the most "
            "are kept inside one rack. Only the calmer traffic, the kind "
            "exchanged between separate copies of the model, is allowed to "
            "cross the network."
        ),
        expert=(
            "A GPU rack as an endpoint (XE9712 here). NVLink fuses 72 GPUs "
            "at 1.8 TB/s per GPU inside; past the rack wall this fabric "
            "carries the traffic at roughly an order of magnitude less. "
            "Hence placement: chattiest communication in-rack, "
            "data-parallel traffic across."
        ),
    )
)


def _spine(idx: int, x0: float) -> FabricRegion:
    return FabricRegion(
        id=f"spine-s{idx}", kind="spine", label=f"Spine {idx}",
        x=x0, y=1, w=40, h=9, description=_SPINE_DESC,
    )


def _leaf(idx: int, x0: float) -> FabricRegion:
    return FabricRegion(
        id=f"leaf-l{idx}", kind="leaf", label=f"Leaf {idx}",
        x=x0, y=22, w=22, h=10, description=_LEAF_DESC,
    )


def _endpoint(idx: int, x0: float) -> FabricRegion:
    return FabricRegion(
        id=f"endpoint-e{idx}", kind="endpoint", label=f"GPU rack {idx}",
        x=x0, y=36, w=22, h=12, description=_ENDPOINT_DESC,
    )


_LEAF_X = [2, 26, 50, 74]


ANATOMY = FabricAnatomy(
    id="sn6000",
    name="PowerSwitch SN6000 leaf/spine AI fabric",
    vendor="Dell Technologies + NVIDIA",
    form_factor="Leaf/spine Ethernet fabric — 800 Gb/s ports, Spectrum-6",
    generation="Dell AI Factory with NVIDIA (Spectrum-X)",
    year=2026,
    width=100,
    height=62,
    overview=L(
        novice=(
            "When thousands of graphics processors work on one problem "
            "together, they have to stop and exchange results constantly, and "
            "every one of them must finish that exchange before any of them can "
            "continue. That makes the network between them unusually "
            "unforgiving. An ordinary network, when it gets busy, simply throws "
            "away some traffic and lets the sender notice and try again — which "
            "is fine for a web page and disastrous here, because that one "
            "delayed message stalls every processor in the job, not just one. "
            "So this network is built never to discard anything. It warns "
            "senders early, pauses selectively, and shifts traffic onto "
            "alternative routes. Watch the dropped-message counter during the "
            "busiest moment: the hardest-worked link is at 98% and the counter "
            "still reads zero."
        ),
        plain=(
            "The SN6000 uses NVIDIA Spectrum-6 silicon — 800 Gb/s ports, up to "
            "409.6 Tb/s of switching capacity — and the subject here is not one "
            "switch but the leaf/spine fabric several of them form. Every leaf "
            "connects to every spine, so any two GPU racks are always the same "
            "two hops apart; uniform distance matters more than raw speed, "
            "because a collective operation finishes only when its slowest "
            "participant does. The defining property is what the fabric refuses "
            "to do. Ordinary Ethernet drops packets when buffers fill and lets "
            "senders retransmit, and in distributed training one retransmission "
            "stalls the entire fleet. Dropped packets stay at zero on every "
            "step, including at 98% link utilisation."
        ),
        standard=(
            "The Dell PowerSwitch SN6000 series is built on NVIDIA Spectrum-6 "
            "silicon: 800 Gb/s ports (two per 1.6 Tb/s cage on pluggable models), "
            "102.4 Tb/s per chip and up to 409.6 Tb/s of switching capacity "
            "and 2,048 breakout connections in the four-chip SN6800, with "
            "liquid cooling and co-packaged optics options, optimized for "
            "NVIDIA Spectrum-X Ethernet. This twin draws not one switch but the fabric they form. "
            "The topology is leaf/spine — every leaf connected to every spine — "
            "because a collective operation finishes only when its slowest "
            "participant does, so uniform path length between any two endpoints "
            "matters more than any single link's speed. The property that "
            "defines an AI fabric is what it refuses to do: ordinary Ethernet "
            "drops packets when buffers fill and lets senders retransmit, but "
            "in distributed training a retransmission stalls every GPU in the "
            "job, not just one flow. So this fabric signals congestion early, "
            "pauses selectively, and spreads flows across the alternate paths "
            "the topology holds in reserve — and never drops. The layout is a "
            "stylized mental model; a real cluster has far more of everything."
        ),
        technical=(
            "Spectrum-6: 800 Gb/s ports (8x 200G PAM4), 102.4 Tb/s per ASIC, "
            "up to 409.6 Tb/s and 2,048 breakouts in the 4-ASIC SN6800, liquid cooling and co-packaged optics "
            "options, Spectrum-X Ethernet. The subject is the leaf/spine "
            "fabric, not the switch — full leaf-to-spine mesh gives uniform "
            "two-hop reachability, which matters because a collective completes "
            "at the rate of its slowest participant. Pinned by this twin's "
            "tests: zero drops on "
            "every step; the congestion step drives the busiest link ≥95%, so "
            "losslessness is proven under stress rather than at idle; adaptive "
            "routing relieves without losing work — 98%@24 Tb/s → 71%@31 Tb/s; "
            "link training holds max dwell."
        ),
        expert=(
            "Spectrum-6 leaf/spine: 800G ports, up to 409.6 Tb/s capacity, "
            "uniform two-hop reachability. Zero drops on every step (test-pinned), "
            "with the congestion step forced ≥95% so losslessness is proven "
            "under stress. Adaptive routing: 98%@24 Tb/s → 71%@31 Tb/s — hot "
            "link cooler, aggregate not reduced. Link training holds max dwell."
        ),
    ),
    regions=[
        _spine(1, 6),
        _spine(2, 54),
        FabricRegion(
            id="optics", kind="optics", label="Optics — pluggable or co-packaged",
            x=6, y=12, w=88, h=7,
            description=(
                L(
                    standard=(
                        "The optics layer between leaves and spines. At 800 Gb/s "
                        "per port the transceivers become a serious share of the "
                        "fabric's power draw and failure rate, which is why the "
                        "SN6000 offers co-packaged optics (CPO): the optical engine "
                        "moves onto the switch package itself, shortening the "
                        "electrical path, cutting signal loss and power, and "
                        "removing thousands of pluggable modules from the estate. "
                        "The XE9712's NVLink cartridge makes the same trade "
                        "differently — it avoids optics entirely by keeping the "
                        "domain inside one rack, an option a cross-rack fabric does "
                        "not have."
                    ),
                    novice=(
                        "The links between leaf switches and spine switches carry data "
                        "as light through glass fibre. The parts that turn electrical "
                        "signals into light and back are called optics, or "
                        "transceivers. At 800 gigabits per second for each port, those "
                        "parts use a serious share of the network's electricity and "
                        "account for a serious share of its failures. That is why the "
                        "SN6000 offers co-packaged optics, or CPO. With CPO the part "
                        "that makes the light is moved right onto the switch chip's own "
                        "package. The electrical signal then has a much shorter "
                        "distance to travel, so less of it is lost and less power is "
                        "used. It also removes thousands of separate plug-in modules "
                        "from the data center. The XE9712's NVLink makes the same kind "
                        "of trade in a different way. It avoids optics completely by "
                        "keeping its group of GPUs inside one rack. A network that has "
                        "to cross between racks does not have that choice."
                    ),
                    expert=(
                        "Leaf-to-spine optics. At 800 Gb/s per port, transceivers are a "
                        "major share of fabric power and failures, so the SN6000 offers "
                        "CPO: the optical engine on the switch package, with a shorter "
                        "electrical path, less loss and power, and thousands fewer "
                        "pluggables. NVLink avoids optics by staying in-rack, which a "
                        "cross-rack fabric cannot."
                    ),
                )
            ),
        ),
        *[_leaf(i + 1, x) for i, x in enumerate(_LEAF_X)],
        *[_endpoint(i + 1, x) for i, x in enumerate(_LEAF_X)],
        FabricRegion(
            id="telemetry", kind="telemetry", label="Congestion control & telemetry",
            x=2, y=52, w=30, h=8,
            description=(
                L(
                    standard=(
                        "The fabric's reflexes. Spectrum-X pairs switch telemetry "
                        "with congestion control that acts before buffers overflow: "
                        "explicit congestion notification (ECN) marks packets so "
                        "senders slow down, priority flow control (PFC) pauses one "
                        "traffic class instead of dropping it, and adaptive routing "
                        "moves flows onto alternate equal-cost paths using live "
                        "load data rather than a static hash. Conventional Ethernet "
                        "pins a flow to one path for its lifetime, so an unlucky "
                        "collision stays unlucky for the whole job; this is the "
                        "machinery that fixes it."
                    ),
                    novice=(
                        "These are the network's reflexes. A switch holds data that is "
                        "waiting to be sent in a small store called a buffer. If the "
                        "buffer fills up, data gets thrown away. NVIDIA's Spectrum-X "
                        "system watches the switches closely and acts before that "
                        "happens, in three ways. Explicit congestion notification, or "
                        "ECN, puts a mark on data that passes through a filling buffer, "
                        "and the mark tells the sender to slow down. Priority flow "
                        "control, or PFC, tells one kind of traffic to pause for a "
                        "moment, so that none of it is thrown away. Adaptive routing "
                        "moves a stream of data onto another route of the same length, "
                        "choosing by how busy each route is at that moment. Ordinary "
                        "Ethernet ties each stream to one route for as long as the "
                        "stream lasts. If two heavy streams happen to land on the same "
                        "route, they stay in each other's way for the whole job. This "
                        "is the machinery that fixes that."
                    ),
                    expert=(
                        "Spectrum-X congestion control over switch telemetry, acting "
                        "before buffers overflow: ECN marks so senders back off, PFC "
                        "pauses a traffic class in place of dropping, adaptive routing "
                        "moves flows across equal-cost paths on live load, not a static "
                        "hash. Fixes the lifetime collisions of per-flow ECMP."
                    ),
                )
            ),
        ),
        FabricRegion(
            id="cooling", kind="cooling", label="Liquid cooling",
            x=34, y=52, w=30, h=8,
            description=(
                L(
                    standard=(
                        "Liquid cooling for the switch silicon. Spectrum-6 at up to "
                        "409.6 Tb/s per system is dense enough that the SN6000 offers the same "
                        "cold-plate treatment the GPUs get, served by the same "
                        "facility loop this repo's IR7000 twin models. It is a "
                        "useful reminder that in an AI factory the network is not a "
                        "quiet accessory in the corner — it is another kilowatt-"
                        "class heat source that the cooling design must account "
                        "for."
                    ),
                    novice=(
                        "The switch chips themselves are cooled by liquid. The "
                        "Spectrum-6 chips move up to 409.6 terabits per second in one "
                        "system. That is enough work in a small space for the SN6000 to "
                        "offer the same cooling the GPUs get: a metal plate with liquid "
                        "running through it, pressed onto the chip. The liquid comes "
                        "from the same building loop that this repo's IR7000 twin "
                        "models. It is a useful reminder. In an AI factory the network "
                        "is not a quiet extra in the corner. It is another source of "
                        "heat measured in kilowatts, and the cooling design has to "
                        "allow for it."
                    ),
                    expert=(
                        "Cold plates on the switch silicon: Spectrum-6 at up to 409.6 "
                        "Tb/s per system warrants the GPUs' treatment, on the same "
                        "facility loop the IR7000 twin models. The network is a "
                        "kilowatt-class heat source in the cooling budget."
                    ),
                )
            ),
        ),
        FabricRegion(
            id="mgmt", kind="management", label="Fabric management",
            x=66, y=52, w=32, h=8,
            description=(
                L(
                    standard=(
                        "The control plane: the network operating system on each "
                        "switch plus the fabric-wide management that validates "
                        "topology, watches link health, and reroutes around "
                        "failures. At this scale the fabric is expected to lose "
                        "links routinely — thousands of ports means something is "
                        "always degraded — so the operational goal is not a "
                        "perfect fabric but one whose failures never surface to the "
                        "job as a stall."
                    ),
                    novice=(
                        "This is the part of the network that makes decisions, as "
                        "opposed to the part that carries the data. It has two pieces. "
                        "One is the operating system that runs on each switch. The "
                        "other is management software for the whole network. That "
                        "software checks that the cables are connected the way the "
                        "design says, watches the health of every link, and steers "
                        "traffic around failures. A network this big is expected to "
                        "lose links as a matter of routine. With thousands of ports, "
                        "something is always running below its best. So the aim is not "
                        "a perfect network. The aim is a network whose failures never "
                        "show up in an AI job as a pause."
                    ),
                    expert=(
                        "Control plane: the NOS on each switch plus fabric-wide "
                        "management that validates topology, monitors link health and "
                        "reroutes around failures. At thousands of ports something is "
                        "always degraded; the goal is that no failure surfaces to the "
                        "job as a stall."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Silicon", value="NVIDIA Spectrum-6"),
        Stat(label="Port speed", value="800 Gb/s (1.6 Tb/s per twin-port cage)"),
        Stat(label="Switching capacity", value="102.4 Tb/s per ASIC; up to 409.6 Tb/s (SN6800-LD)"),
        Stat(label="Breakout connections", value="Up to 2,048 at 200 Gb/s (SN6800-LD)"),
        Stat(label="Topology", value="Leaf/spine — any endpoint pair, two hops"),
        Stat(label="Lossless", value="ECN + PFC + adaptive routing; zero drops"),
        Stat(label="Options", value="Liquid or air cooling · co-packaged or pluggable optics"),
        Stat(label="Availability", value="Globally available from July 2026"),
    ],
    photo=FABRIC_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerSwitch SN6000 series spec sheet",
            url="https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-sn6000-series-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell AI Factory with NVIDIA (March 2026 announcement)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-ai-factory-with-nvidia-delivers-proven-path-to-enterprise-ai-roi.htm",
        ),
        SourceLink(
            label="Dell — integrated compute and networking with NVIDIA",
            url="https://www.dell.com/en-us/blog/deploy-ai-faster-with-integrated-compute-and-networking-from-dell-and-nvidia/",
        ),
        SourceLink(
            label="Dell Technologies World 2026 announcements",
            url="https://www.dell.com/en-us/blog/dell-technologies-world-2026-enterprise-ai-announcements-this-week/",
        ),
    ],
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The fabric's traffic, for the moving markers on the fabric page: racks 1
# and 2 up through their leaves to both spines, and down to racks 3 and 4.
# The exchange is symmetric and only one direction is drawn. Eight
# leaf-to-spine lines, as the trace counts eight uplinks. All lines share one
# label and one field, ``fabric_tbps``: the legend gives the fabric's total
# once and no line claims a share of it.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_N = len(_LEAF_X)
_FAB = dict(
    kind="data", label="Fabric traffic (one direction drawn)",
    rate_field="fabric_tbps", unit="Tb/s",
)


def _flow_paths() -> list[FlowPath]:
    paths: list[FlowPath] = []
    spines = [r for r in ANATOMY.regions if r.kind == "spine"]
    for i in range(1, _N + 1):
        leaf, rack = _R[f"leaf-l{i}"], _R[f"endpoint-e{i}"]
        sending = i <= _N // 2
        cx = leaf.x + leaf.w / 2
        hop = [(cx, rack.y + 3), (cx, leaf.y + leaf.h - 2)]
        paths.append(FlowPath(
            id=f"rack-{i}", **_FAB, points=hop if sending else hop[::-1],
        ))
        for j, spine in enumerate(spines, start=1):
            lx = leaf.x + leaf.w * (j / (len(spines) + 1))
            sx = spine.x + spine.w * ((i - 0.5) / _N)
            up = [(lx, leaf.y), (sx, spine.y + spine.h)]
            paths.append(FlowPath(
                id=f"uplink-l{i}-s{j}", **_FAB, points=up if sending else up[::-1],
            ))
    return paths


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})
