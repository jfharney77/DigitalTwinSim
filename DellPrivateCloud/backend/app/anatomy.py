"""Stack anatomy data: Dell Private Cloud drawn as layers, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over rack accuracy (project scope
guardrail).

This map is drawn as a stack rather than a floorplan, because the subject
is what is decoupled from what. Two features of the drawing carry the
lesson and are pinned in ``tests/test_anatomy.py``:

* The hypervisor band is **four identical slots**. Not one platform with
  alternatives listed underneath it — four interchangeable choices, drawn
  the same size, because a diagram that made one bigger would be picking a
  winner on the customer's behalf.
* The resource pools are **three separate columns**, side by side and
  disjoint. On a hyperconverged diagram — this repo's VxRail twin — compute
  and storage are the same box, because in that architecture they are the
  same purchase. Here they are not, and the drawing has to say so.
"""

from __future__ import annotations

from .leveling import L
from .models import CloudAnatomy, CloudRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
STACK_ILLO = Photo(
    url="/privatecloud-stack.svg",
    caption=(
        "Compute, storage, and networking as three separate pools; four "
        "interchangeable hypervisor slots above them; one control plane "
        "over the lot. Every join in this picture is a decision you can "
        "revisit later."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

# Four slots with 3-unit gaps filling the same 2..98 span as every other
# row, so no slot overhangs the control plane that is drawn over them all.
HV_W = 21.75
HV_H = 11.0
HV_Y = 25.0

_HYPERVISORS = [
    (
        "hv-vmware", "VMware", 2.0,
        "The platform most of these estates are already running, and the "
        "reason many of them are now shopping. Nothing here is an argument "
        "against it — for a great many workloads it remains the most "
        "capable option, and staying is a perfectly good decision. The "
        "argument is against having no alternative: a platform you cannot "
        "leave prices itself accordingly, and the last few years made that "
        "abstract concern concrete for a lot of people at once.",
    ),
    (
        "hv-redhat", "Red Hat", 26.75,
        "OpenShift Virtualization, running virtual machines beside "
        "containers on the same platform. The appeal is for organizations "
        "whose direction of travel is containers anyway: rather than "
        "operating a virtualization stack and a container stack in "
        "parallel forever, the VMs become another workload type on the "
        "platform the new applications already target. The trade is that "
        "virtual-machine features which are decades mature elsewhere are "
        "younger here.",
    ),
    (
        "hv-nutanix", "Nutanix", 51.5,
        "Nutanix AHV, added to Dell Private Cloud on 10 February 2026 — on "
        "PowerFlex storage at launch, with PowerStore following in July "
        "2026 — and the most direct "
        "like-for-like alternative for an estate that wants to move "
        "without relearning how virtualization works. Worth noting the "
        "irony in this repo's context: Nutanix built its reputation on "
        "hyperconverged infrastructure, and here it appears as a hypervisor "
        "layered onto disaggregated pools — which is a fair indication of "
        "which way the architecture argument has gone.",
    ),
    (
        "hv-microsoft", "Microsoft", 76.25,
        "Microsoft Azure Local — the platform formerly named Azure Stack "
        "HCI, built on Hyper-V — which Dell announced for Dell Private "
        "Cloud with availability from June 2026. Most compelling where the estate is "
        "already deeply committed to Microsoft licensing and identity — at "
        "which point the marginal cost of the hypervisor is genuinely "
        "different from what it looks like on a price list. Licensing "
        "arithmetic drives more hypervisor decisions than technical merit "
        "does, and pretending otherwise does not help anyone choose.",
    ),
]


ANATOMY = CloudAnatomy(
    id="privatecloud",
    name="Dell Private Cloud — disaggregated infrastructure",
    vendor="Dell Technologies",
    form_factor="Pooled compute, storage, and networking under one control plane",
    generation=(
        "Multi-hypervisor: VMware, Red Hat, Nutanix (Feb 2026), "
        "Microsoft Azure Local (June 2026)"
    ),
    year=2026,
    width=100,
    height=66,
    overview=L(
        novice=(
            "This is about how you buy and arrange the equipment behind a "
            "company's applications. One popular approach puts computing power "
            "and storage together in identical boxes: simple to run, but you "
            "can only grow by adding another whole box, so if you need more "
            "space you also buy processors you did not want. You are also "
            "committed to one vendor's software for as long as you keep the "
            "equipment. Dell Private Cloud separates the three ingredients — "
            "computing, storage, and networking — so each can be bought and "
            "grown on its own, while a single management system keeps it as "
            "easy to run as the all-in-one version. The software layer that "
            "divides physical machines into virtual ones also becomes a choice "
            "you can change later, rather than something baked in. Watch the "
            "story: the storage doubles without a single server being added, "
            "and a second software platform appears without any service "
            "going down or anyone gaining a second set of tools to learn."
        ),
        plain=(
            "Dell Private Cloud separates compute, storage, and networking "
            "into "
            "pools that are bought and scaled on their own, joins them under "
            "one management system, and treats the hypervisor — the layer that "
            "turns physical servers into virtual ones — as a swappable choice: "
            "VMware, Red Hat, Nutanix, or Microsoft. It is best read against "
            "the VxRail model in this course, which is the opposite bargain. "
            "Hyperconverged systems fuse compute and storage into one node and "
            "buy real simplicity with that coupling: you grow by adding nodes, "
            "so both resources grow in a fixed ratio whether or not that ratio "
            "suits you, and you are committed to one software stack for the "
            "life of the estate. Separating them un-buys the coupling and "
            "keeps "
            "most of the simplicity, because the control plane now does what "
            "the fused node did. Dell cites a Gartner figure of 52% of IT "
            "leaders weighing "
            "multiple "
            "hypervisors to reduce lock-in. Watch the trace: storage doubles "
            "with no server added, and a second hypervisor arrives with no service going down."
        ),
        standard=(
            "Dell Private Cloud is Dell's disaggregated-infrastructure answer: "
            "compute, storage, and networking pooled and scaled separately, "
            "one "
            "control plane across all of them, and the hypervisor as a "
            "swappable layer on top — VMware, Red Hat, Nutanix, or Microsoft. "
            "It is best understood against this repo's VxRail twin, which "
            "models the opposite bargain. Hyperconverged infrastructure fused "
            "compute and storage into one node and bought real simplicity with "
            "that coupling: you grow by adding nodes, which means you grow "
            "both "
            "resources in a fixed ratio whether or not the ratio is what you "
            "need, and you are committed to one software stack for the life of "
            "the estate. Disaggregation un-buys the coupling and keeps most of "
            "the simplicity, because a single control plane now does what the "
            "fused node used to do. Dell cites Gartner research that 52% of IT leaders "
            "are considering multiple hypervisors to reduce lock-in, which is "
            "a "
            "fairly direct summary of what the last few years taught the "
            "market. Watch the trace: storage doubles without a single server "
            "being added, and a second hypervisor appears without a service "
            "going down or an operator gaining a second console."
        ),
        technical=(
            "Disaggregated infrastructure: compute, storage, and networking "
            "pooled and scaled independently under one control plane, with the "
            "hypervisor as a swappable layer — VMware, Red Hat, Nutanix, or "
            "Microsoft. Read against the VxRail twin, which models the "
            "opposite "
            "bargain. HCI fuses compute and storage into a node and buys "
            "operational simplicity with the coupling: growth is by node, so "
            "the compute-to-capacity ratio is fixed at the SKU, and the "
            "software stack is a commitment for the life of the estate. "
            "Disaggregation removes the coupling and retains the simplicity "
            "because the control plane now supplies what the fused node did. "
            "Dell cites Gartner: 52% of IT leaders weighing multi-hypervisor to reduce "
            "lock-in. The trace shows capacity doubling with compute flat and "
            "a "
            "second hypervisor arriving without workload or operational "
            "impact."
        ),
        expert=(
            "Disaggregated pools under a unified control plane; hypervisor as "
            "a "
            "swappable layer across VMware, Red Hat, Nutanix, Microsoft. The "
            "inverse of the VxRail twin's bargain: HCI trades fixed "
            "compute-to-capacity ratios and platform commitment for "
            "operational "
            "simplicity, and the control plane now supplies that simplicity "
            "without the trade. Trace demonstrates independent scaling and "
            "hypervisor addition at zero workload impact and constant "
            "control-plane count."
        ),
    ),
    regions=[
        CloudRegion(
            id="control", kind="controlplane", label="One control plane",
            x=2, y=2, w=96, h=8,
            description=(
                L(
                    standard=(
                        "The single management plane over everything below, and "
                        "the component that makes the rest of this architecture "
                        "worth having. Disaggregation on its own is just the old "
                        "three-tier world — separate compute, separate storage, "
                        "separate teams, separate consoles — which the industry "
                        "left for hyperconverged infrastructure precisely because "
                        "operating it was tedious. What changed is that the "
                        "control plane now provides the unified operational "
                        "experience the fused node used to provide, so you get "
                        "HCI's simplicity without HCI's coupling. Note what stays "
                        "constant in the trace: one control plane, even once two "
                        "hypervisors are running. Multi-hypervisor is not worth "
                        "having if it also means multi-management, and that is the "
                        "trap most 'we support everything' claims fall into."
                    ),
                    novice=(
                        "The one place from which everything below is managed, "
                        "called the control plane. It is the part that makes the "
                        "rest of this design worth having. Splitting computing, "
                        "storage and networking into separate pools is, by "
                        "itself, just the old way of doing things: separate "
                        "equipment, separate teams and a separate management "
                        "screen for each. The industry moved away from that to "
                        "hyperconverged infrastructure (HCI), which puts "
                        "everything in one kind of box, precisely because running "
                        "the old way was tedious. What has changed is that the "
                        "control plane now gives operators the single, joined-up "
                        "experience that the all-in-one box used to give. You get "
                        "the simplicity of HCI without having everything tied "
                        "together. Notice what stays the same through the "
                        "sequence: there is one control plane, even after a "
                        "second hypervisor is running. Being able to use several "
                        "hypervisors is not worth having if it also means several "
                        "sets of management tools. Most claims of \"we support "
                        "everything\" fall into that trap."
                    ),
                    expert=(
                        "The single management plane, and what makes the rest "
                        "worth having. Disaggregation alone is three-tier again; "
                        "the control plane supplies the unified operations the "
                        "fused node did: HCI's simplicity without its coupling. "
                        "One control plane holds in the trace even with two "
                        "hypervisors running; multi-hypervisor that means "
                        "multi-management is the trap."
                    ),
                )
            ),
        ),
        CloudRegion(
            id="workloads", kind="workload", label="Workloads",
            x=2, y=13, w=96, h=9,
            description=(
                L(
                    standard=(
                        "The virtual machines and containers — the only thing in "
                        "this diagram that anybody outside the infrastructure team "
                        "cares about. The test of every layer beneath is whether "
                        "changes down there are visible up here, and in this trace "
                        "they are not: storage doubles and a second hypervisor "
                        "arrives while the workload count and the downtime counter "
                        "both hold still. That invisibility is the product. An "
                        "architecture that offers flexibility the applications can "
                        "feel has not offered anything, because nobody will use it."
                    ),
                    novice=(
                        "The virtual machines and containers, which are the two "
                        "ways of packaging the software an organization actually "
                        "runs. This is the only part of the diagram that people "
                        "outside the infrastructure team care about. Every layer "
                        "underneath is judged by one test: when something changes "
                        "down there, can it be seen up here? In this sequence it "
                        "cannot. The storage doubles and a second hypervisor "
                        "arrives, and the count of workloads and the downtime "
                        "counter both stay still. Going unnoticed is exactly what "
                        "is being sold. If applications could feel the "
                        "flexibility, it would be worth nothing, because nobody "
                        "would use it."
                    ),
                    expert=(
                        "VMs and containers, the only thing anyone outside "
                        "infrastructure cares about. The test of every layer "
                        "beneath is invisibility here: storage doubles and a "
                        "second hypervisor arrives while workload count and "
                        "downtime hold still. That invisibility is the product."
                    ),
                )
            ),
        ),
        *[
            CloudRegion(
                id=hid, kind="hypervisor", label=label,
                x=x, y=HV_Y, w=HV_W, h=HV_H, description=desc,
            )
            for hid, label, x, desc in _HYPERVISORS
        ],
        CloudRegion(
            id="compute", kind="compute", label="Compute pool",
            x=2, y=39, w=30, h=12,
            description=(
                L(
                    standard=(
                        "Servers, pooled and scaled on their own. The contrast "
                        "with hyperconverged infrastructure is exact and worth "
                        "stating plainly: on a VxRail cluster, adding capacity "
                        "means adding a node, and a node brings processors, "
                        "memory, and drives together in whatever ratio the model "
                        "offers. Once the drive bays are full, if you need storage "
                        "you buy compute too, and estates commonly end up with a "
                        "surplus of one resource, paid for and racked and drawing "
                        "power. (VxRail Dynamic Nodes, which mount external "
                        "storage, are hyperconvergence's own partial answer.) "
                        "Here the pools are bought separately, and the trace shows "
                        "storage doubling with this number untouched."
                    ),
                    novice=(
                        "The servers, kept as a pool that grows separately from "
                        "everything else. The contrast with hyperconverged "
                        "infrastructure is exact, so it is worth spelling out. On "
                        "a VxRail cluster you add capacity by adding a node. A "
                        "node is a box that brings processors, memory and drives "
                        "together, in whatever proportions that model comes in. "
                        "Once the drive slots are full, anyone who needs more "
                        "storage has to buy more computing as well. Organizations "
                        "often end up with too much of one of them: paid for, "
                        "sitting in a rack and using electricity. (VxRail does "
                        "have a partial answer of its own, called Dynamic Nodes, "
                        "which use storage from outside the box.) Here the pools "
                        "are bought separately. The sequence shows the storage "
                        "doubling while this number stays exactly as it was."
                    ),
                    expert=(
                        "Servers, pooled and scaled alone. On VxRail capacity "
                        "arrives as nodes in a fixed ratio; with bays full, "
                        "storage means buying compute too, and a surplus of one "
                        "resource is common. (Dynamic Nodes are HCI's partial "
                        "answer.) Here the trace doubles storage with this number "
                        "untouched."
                    ),
                )
            ),
        ),
        CloudRegion(
            id="storage", kind="storage", label="Storage pool",
            x=35, y=39, w=30, h=12,
            description=(
                L(
                    standard=(
                        "Storage, pooled and scaled on its own — Dell names "
                        "PowerStore, PowerFlex, and PowerMax as the platforms "
                        "behind Dell Private Cloud, all twinned separately in "
                        "this repo, and which of them a given hypervisor can use "
                        "varies (Nutanix launched on PowerFlex alone). The "
                        "interesting consequence of disaggregating storage is not "
                        "the purchasing flexibility but the lifecycle one: storage "
                        "and servers have genuinely different useful lives, and "
                        "fusing them forces the shorter one on both. Replacing "
                        "servers on a four-year cycle while keeping storage for "
                        "seven is impossible when they arrive in the same box."
                    ),
                    novice=(
                        "The storage, kept as a pool that grows separately. Dell "
                        "names three of its products as the storage behind Dell "
                        "Private Cloud: PowerStore, PowerFlex and PowerMax. Each "
                        "has its own twin in this repo. Not every hypervisor can "
                        "use every one of them. Nutanix, for example, started "
                        "with PowerFlex alone. The most interesting result of "
                        "separating storage is not the freedom in what to buy. It "
                        "is the freedom in when to replace. Storage and servers "
                        "really do last for different lengths of time, and "
                        "putting them in one box means both are replaced when the "
                        "shorter-lived one is due. Replacing servers every four "
                        "years while keeping storage for seven cannot be done "
                        "when the two arrive in the same box."
                    ),
                    expert=(
                        "Storage, pooled and scaled alone: PowerStore, PowerFlex "
                        "and PowerMax, with hypervisor support varying (Nutanix "
                        "launched on PowerFlex alone). The real consequence is "
                        "lifecycle: different useful lives, and fusing forces the "
                        "shorter on both."
                    ),
                )
            ),
        ),
        CloudRegion(
            id="network", kind="network", label="Network pool",
            x=68, y=39, w=30, h=12,
            description=(
                L(
                    standard=(
                        "Networking, pooled and scaled on its own. It is the "
                        "resource most often treated as plumbing and it is the one "
                        "disaggregation leans on hardest — once compute and "
                        "storage are no longer in the same chassis, every access "
                        "between them crosses the network, so the fabric's "
                        "capability is now part of the storage system's "
                        "performance envelope. This repo's PowerFlex twin makes "
                        "the same point from the storage side and the SN6000 twin "
                        "from the network side."
                    ),
                    novice=(
                        "The networking, kept as a pool that grows separately. "
                        "People tend to treat the network as plumbing, something "
                        "that is simply there. Yet this design leans on it harder "
                        "than on anything else. Once servers and storage are no "
                        "longer in the same box, every single time a server reads "
                        "or writes data, the request crosses the network. How "
                        "good the network is has therefore become part of how "
                        "fast the storage can be. This repo's PowerFlex twin "
                        "makes the same point looking from the storage side, and "
                        "the SN6000 twin makes it looking from the network side."
                    ),
                    expert=(
                        "Networking, pooled and scaled alone, and the resource "
                        "disaggregation leans on hardest: every "
                        "compute-to-storage access crosses it, so the fabric is "
                        "part of the storage performance envelope. See the "
                        "PowerFlex and SN6000 twins."
                    ),
                )
            ),
        ),
        CloudRegion(
            id="fabric", kind="fabric", label="Fabric",
            x=2, y=54, w=96, h=8,
            description=(
                L(
                    standard=(
                        "What joins the pools, and the reason this architecture is "
                        "practical now rather than in 2012. Disaggregation was "
                        "always the obvious idea; what made hyperconvergence win "
                        "for a decade was that crossing a network to reach storage "
                        "cost more than keeping the drives local. At current "
                        "fabric speeds and latencies that penalty has shrunk to "
                        "the point where the coupling is no longer worth what it "
                        "costs. The architecture did not become smarter — the "
                        "interconnect became fast enough that the compromise "
                        "stopped being necessary."
                    ),
                    novice=(
                        "The connections that join the pools together. They are "
                        "also the reason this design is practical today when it "
                        "was not in 2012. Keeping servers, storage and networking "
                        "separate was always the obvious idea. The opposite "
                        "design, hyperconvergence, won for ten years because "
                        "reaching storage across a network was slower than "
                        "keeping the drives inside the server. Networks today are "
                        "so fast, and add so little delay, that the penalty has "
                        "shrunk until tying everything together is no longer "
                        "worth what it costs. The design did not get cleverer. "
                        "The connections got fast enough that the compromise was "
                        "no longer needed."
                    ),
                    expert=(
                        "What joins the pools, and why this is practical now and "
                        "not in 2012. HCI won a decade because networked storage "
                        "cost more than local drives; at current fabric speeds "
                        "and latencies the coupling no longer pays. The "
                        "interconnect got fast enough."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Architecture", value="Disaggregated — pools, not fused nodes"),
        Stat(label="Hypervisors", value="VMware · Red Hat · Nutanix · Microsoft"),
        Stat(label="Nutanix support", value="Added 10 February 2026 (AHV, on PowerFlex)"),
        Stat(label="Azure Local support", value="Announced for June 2026"),
        Stat(label="Control plane", value="One — Dell Automation Platform — at any hypervisor count"),
        Stat(label="Scaling", value="Compute, storage, network independently"),
        Stat(
            label="Market driver",
            value="52% of IT leaders weighing multi-hypervisor (Gartner, cited by Dell)",
        ),
        Stat(label="Compared with", value="HCI (see this repo's VxRail twin)"),
        Stat(label="Service downtime", value="0 s in this trace (illustrative; each VM takes a cutover restart)"),
    ],
    photo=STACK_ILLO,
    sources=[
        SourceLink(
            label="Dell — why Dell Private Cloud outperforms HCI",
            url="https://www.dell.com/en-us/blog/rethinking-infrastructure-why-dell-private-cloud-outperforms-hci/",
        ),
        SourceLink(
            label="Dell Private Cloud and HCI solutions",
            url="https://www.dell.com/en-us/shop/private-cloud-and-hci-solutions/sc/private-cloud-solutions",
        ),
        SourceLink(
            label="Dell unveils disaggregated infrastructure strategy (Computer Weekly)",
            url="https://www.computerweekly.com/news/366624041/Dell-unveils-disaggregated-infrastructure-strategy",
        ),
        SourceLink(
            label=(
                "Dell — Dell Private Cloud expands choice with Nutanix "
                "support (10 Feb 2026; the Gartner 52% figure)"
            ),
            url="https://www.dell.com/en-us/blog/dell-private-cloud-expands-choice-with-nutanix-support/",
        ),
        SourceLink(
            label=(
                "Dell — data center announcements, 19 May 2026 (Azure "
                "Local June 2026; Nutanix with PowerStore July 2026)"
            ),
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm",
        ),
        SourceLink(
            label=(
                "Dell — private cloud announcements, 24 Sep 2025 "
                "(PowerStore, PowerFlex, PowerMax; Dell Automation Platform)"
            ),
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~09~dell-technologies-data-center-breakthroughs-power-smarter-faster-and-more-secure-private-clouds.htm",
        ),
    ],
)
