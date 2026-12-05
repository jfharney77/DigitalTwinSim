"""Component catalog: what you actually choose when building a Dell Private
Cloud, as backend data.

Written for a technically skilled reader new to private cloud:
hyperconverged, disaggregated, three-tier, hypervisor, control plane, live
migration, and lock-in are all spelled out on first use. Categories map to
the stack regions in ``anatomy.py`` via ``region_ids``, and
``tests/test_catalog.py`` enforces that every id resolves.

The ordering makes the argument. The first category is the *architecture*
— disaggregated or hyperconverged — because that decision determines
whether any of the later ones remain decisions at all. On a hyperconverged
cluster the hypervisor is not chosen from a catalog; it is what the thing
is made of.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="architecture",
        name="Architecture",
        blurb=(
            "The decision that determines whether the later decisions stay "
            "open."
        ),
        limits="Disaggregated pools, hyperconverged nodes, or both in one estate",
        region_ids=["control", "compute", "storage"],
        options=[
            CatalogOption(
                id="disaggregated",
                name="Disaggregated",
                summary=(
                    "Compute, storage, and networking pooled and scaled "
                    "separately, under one control plane."
                ),
                details=(
                    L(
                        standard=(
                            "The subject of this twin. Resources are bought and "
                            "grown independently, so needing capacity does not mean "
                            "buying processors, and the hypervisor becomes a "
                            "swappable layer rather than the substance of the "
                            "architecture. The historical objection was that "
                            "crossing a network to reach storage cost more than "
                            "keeping drives local — which was true, and is why "
                            "hyperconvergence won for a decade. Current fabric "
                            "speeds have shrunk that penalty to the point where "
                            "the coupling is no longer worth what it costs."
                        ),
                        novice=(
                            "This is what the twin is about. \"Disaggregated\" means the "
                            "three things a private cloud is made of, servers for "
                            "computing, storage, and networking, are kept as separate "
                            "pools. Each is bought and enlarged by itself. Needing "
                            "more storage no longer means buying more processors. It "
                            "also means the hypervisor, "
                            + term("hypervisor", "the software that lets one server run many virtual machines")
                            + ", becomes a layer that can be swapped, and stops being "
                            "the heart of the design. For years there was a sound "
                            "objection to this. Reaching storage across a network was "
                            "slower than keeping the drives inside the server. That "
                            "was true, and it is why the opposite design, "
                            "hyperconvergence, won for ten years. Networks are now "
                            "fast enough that the penalty has become small. Tying "
                            "everything together is no longer worth what it costs."
                        ),
                        expert=(
                            "Resources bought and grown independently; the hypervisor "
                            "becomes a swappable layer. The old objection, that "
                            "networked storage cost more than local drives, was true "
                            "and is why HCI won for a decade. Current fabric speeds "
                            "have shrunk the penalty below the cost of the coupling."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hci",
                name="Hyperconverged",
                summary=(
                    "Compute and storage fused into identical nodes; grow "
                    "by adding nodes."
                ),
                details=(
                    L(
                        standard=(
                            "Modelled in full by this repo's VxRail twin, and "
                            "genuinely excellent at what it does — the simplicity "
                            "is real and the operational model is hard to beat for "
                            "estates of predictable shape. The price is coupling. "
                            "Capacity arrives in fixed ratios whether or not the "
                            "ratio suits you, servers and storage are forced onto a "
                            "shared refresh cycle despite having different useful "
                            "lives, and the software stack is a commitment for the "
                            "life of the estate. For a small, stable, "
                            "single-platform environment none of that may ever "
                            "bite."
                        ),
                        novice=(
                            "Hyperconverged infrastructure, or HCI, builds a cloud "
                            "from identical boxes, each holding processors, memory "
                            "and storage together. This repo's VxRail twin models it "
                            "in full. It is very good at what it does. The simplicity "
                            "is real, and for a set of systems whose needs are "
                            "predictable the way of running it is hard to beat. What "
                            "you pay is that everything is tied together. More "
                            "capacity always arrives as a whole box, in the "
                            "proportions the box comes in, whether or not those "
                            "proportions suit you. Servers and storage have to be "
                            "replaced at the same time, although they wear out at "
                            "different rates. And the software that comes with it is "
                            "a commitment for as long as you keep the equipment. For "
                            "a small, steady environment that uses one platform, none "
                            "of this may ever cause a problem."
                        ),
                        expert=(
                            "Modelled by the VxRail twin and excellent for estates of "
                            "predictable shape. The price is coupling: capacity in "
                            "fixed ratios, a shared refresh cycle for parts with "
                            "different useful lives, and a software stack committed "
                            "for the life of the estate. A small, stable, "
                            "single-platform environment may never feel it."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mixed-estate",
                name="Both, in one estate",
                summary=(
                    "Existing hyperconverged clusters alongside new "
                    "disaggregated pools."
                ),
                details=(
                    L(
                        standard=(
                            "The realistic answer for most organizations, because "
                            "nobody replaces a working estate on architectural "
                            "grounds alone. New capacity is built disaggregated "
                            "while existing clusters run out their depreciation, "
                            "and the control plane's job is to make that "
                            "coexistence unremarkable rather than a second "
                            "operating model. Judge a private-cloud platform "
                            "substantially on how well it handles this, since it "
                            "is the state almost every estate is actually in."
                        ),
                        novice=(
                            "This is the realistic answer for most organizations. "
                            "Nobody throws out equipment that works just because a "
                            "better design exists. So new capacity is built the "
                            "disaggregated way, with separate pools, and the existing "
                            "clusters are kept until they have been fully paid off in "
                            "the accounts. The control plane, the software used to "
                            "manage everything, then has one important job. It has to "
                            "make running old and new side by side feel ordinary, and "
                            "not like having two different ways of working. When you "
                            "judge a private-cloud product, give this a lot of "
                            "weight. Almost every organization is in this in-between "
                            "state."
                        ),
                        expert=(
                            "The realistic answer: new capacity disaggregated while "
                            "existing clusters run out their depreciation. The "
                            "control plane's job is to make coexistence unremarkable, "
                            "not a second operating model. Judge a platform heavily "
                            "on this, since it is the state most estates are in."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hypervisor",
        name="Hypervisor",
        blurb=(
            "The layer that stopped being a foundation and became a choice."
        ),
        limits=(
            "VMware, Red Hat, Nutanix (February 2026), "
            "Microsoft Azure Local (June 2026)"
        ),
        region_ids=["hv-vmware", "hv-redhat", "hv-nutanix", "hv-microsoft"],
        options=[
            CatalogOption(
                id="vmware",
                name="VMware",
                summary=(
                    "What most of these estates already run, and for many "
                    "workloads still the most capable option."
                ),
                details=(
                    L(
                        standard=(
                            "Nothing in this twin is an argument against VMware; "
                            "staying is a perfectly good decision and the depth of "
                            "the platform is not in dispute. The argument is "
                            "against having no alternative. A platform you cannot "
                            "leave prices itself accordingly, and the last few "
                            "years turned that abstract concern into a budget line "
                            "for a great many organizations simultaneously — which "
                            "is why, in a Gartner figure Dell cites, 52% of IT "
                            "leaders are weighing multiple hypervisors."
                        ),
                        novice=(
                            "VMware makes a hypervisor, the "
                            "software that lets one server run many virtual machines. "
                            "Nothing in this twin argues against it. Staying with "
                            "VMware is a perfectly good decision, and nobody disputes "
                            "how capable it is. The argument is against having no "
                            "other choice. A supplier you cannot leave will set its "
                            "prices with that in mind. In the last few years this "
                            "stopped being a theoretical worry and became a line in "
                            "the budget for a great many organizations at once. That "
                            "is why, in a figure from the research firm Gartner that "
                            "Dell cites, 52% of IT leaders are considering using more "
                            "than one hypervisor."
                        ),
                        expert=(
                            "No argument against VMware; staying is a sound decision. "
                            "The argument is against having no alternative: a "
                            "platform you cannot leave prices accordingly, which "
                            "recently became a budget line for many at once. Hence "
                            "the Gartner figure Dell cites: 52% of IT leaders "
                            "weighing multiple hypervisors."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="redhat",
                name="Red Hat OpenShift Virtualization",
                summary=(
                    "Virtual machines and containers as workload types on "
                    "one platform."
                ),
                details=(
                    L(
                        standard=(
                            "Compelling where the direction of travel is "
                            "containers anyway: rather than operating a "
                            "virtualization stack and a container stack in "
                            "parallel indefinitely, virtual machines become "
                            "another workload type on the platform new "
                            "applications already target. The honest trade is "
                            "maturity — virtual-machine features that are decades "
                            "old elsewhere are younger here, and the gaps tend to "
                            "be in the unglamorous operational corners rather than "
                            "in the headline capabilities."
                        ),
                        novice=(
                            "This option makes most sense for an organization already "
                            "moving towards containers, a newer and lighter way of "
                            "packaging software than virtual machines. The "
                            "alternative is to run one set of software for virtual "
                            "machines and another for containers, side by side, for "
                            "ever. Here the virtual machines become one more kind of "
                            "work on the platform that new applications are already "
                            "written for. The honest drawback is that it is younger. "
                            "Features for virtual machines that other products have "
                            "had for decades are newer here. The gaps tend to be in "
                            "the dull, everyday parts of running a system, and not in "
                            "the headline abilities."
                        ),
                        expert=(
                            "Compelling where the direction is containers anyway: VMs "
                            "become another workload type on the platform new "
                            "applications target, avoiding two stacks in parallel. "
                            "The trade is maturity; the gaps are in operational "
                            "corners, not headline capabilities."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nutanix",
                name="Nutanix",
                summary=(
                    "Nutanix AHV, added to Dell Private Cloud in February "
                    "2026 — the closest like-for-like alternative."
                ),
                details=(
                    L(
                        standard=(
                            "Available on PowerFlex storage from 10 February 2026, "
                            "with PowerStore following in July 2026 by Dell's "
                            "schedule. "
                            "The option for an estate that wants to move without "
                            "relearning how virtualization works, since the "
                            "operational concepts map closely. There is an irony "
                            "worth noticing in this repo's context: Nutanix built "
                            "its reputation on hyperconverged infrastructure, and "
                            "here it appears as a hypervisor layered onto "
                            "disaggregated pools — a fair indication of which way "
                            "the architecture argument has gone."
                        ),
                        novice=(
                            "Nutanix makes another hypervisor, the software that lets "
                            "one server run many virtual machines. By Dell's schedule "
                            "it became available with PowerFlex storage on 10 "
                            "February 2026, and with PowerStore storage in July 2026. "
                            "It suits an organization that wants to change supplier "
                            "without having to learn a new way of thinking, because "
                            "the ideas used to run it are very close to the ones "
                            "people already know. There is an irony here that fits "
                            "this repo. Nutanix made its name with hyperconverged "
                            "infrastructure, where computing and storage are fused in "
                            "one box. Here it shows up as a hypervisor placed on top "
                            "of separate pools. That says a good deal about which "
                            "side of the design argument has won."
                        ),
                        expert=(
                            "On PowerFlex from 10 February 2026, PowerStore in July "
                            "2026 by Dell's schedule. For estates that want to move "
                            "without relearning virtualization; the concepts map "
                            "closely. The irony: the HCI pioneer appears here as a "
                            "hypervisor on disaggregated pools."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="microsoft",
                name="Microsoft Azure Local",
                summary=(
                    "Azure Local (formerly Azure Stack HCI, built on "
                    "Hyper-V), where the licensing arithmetic already "
                    "favours it."
                ),
                details=(
                    L(
                        standard=(
                            "Dell announced Azure Local on Dell Private Cloud with "
                            "PowerStore as external storage, available from June "
                            "2026. Most compelling in estates already deeply committed "
                            "to Microsoft licensing and identity, at which point "
                            "the marginal cost of the hypervisor is genuinely "
                            "different from what a price list suggests. Licensing "
                            "arithmetic drives more hypervisor decisions than "
                            "technical merit does, and pretending otherwise does "
                            "not help anyone choose."
                        ),
                        novice=(
                            "Dell announced that Azure Local, Microsoft's software "
                            "for running virtual machines on your own equipment, "
                            "would be offered on Dell Private Cloud from June 2026, "
                            "with PowerStore as the storage alongside it. It is most "
                            "attractive to organizations that already depend heavily "
                            "on Microsoft, both for software licences and for "
                            "managing who their users are. For them, the extra cost "
                            "of the hypervisor is quite different from what a price "
                            "list would suggest. More choices of hypervisor are "
                            "settled by working out the licence costs than by "
                            "comparing the technology. Pretending otherwise helps "
                            "nobody choose."
                        ),
                        expert=(
                            "Azure Local on Dell Private Cloud with PowerStore as "
                            "external storage, from June 2026. Strongest where "
                            "Microsoft licensing and identity are already entrenched "
                            "and the marginal hypervisor cost differs from list. "
                            "Licensing arithmetic drives more hypervisor decisions "
                            "than technical merit."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="control",
        name="Control plane",
        blurb=(
            "What makes disaggregation worth doing rather than merely "
            "possible."
        ),
        limits="One management plane across all pools and all hypervisors",
        region_ids=["control"],
        options=[
            CatalogOption(
                id="unified",
                name="Unified management",
                summary=(
                    "One place to provision, monitor, and patch — whatever "
                    "runs below."
                ),
                details=(
                    L(
                        standard=(
                            "Without this, disaggregation is the old three-tier "
                            "world with better hardware, and the industry already "
                            "decided how it feels about operating that. The "
                            "control plane provides what the fused node used to "
                            "provide, which is why the simplicity survives the "
                            "decoupling. The number to interrogate in any vendor "
                            "conversation is how many consoles an operator "
                            "actually touches once two hypervisors are running: if "
                            "the answer is two, 'multi-hypervisor support' means "
                            "'we will sell you both problems'. In the shipping "
                            "product the single plane is Dell Automation Platform, "
                            "which owns infrastructure deployment and lifecycle; "
                            "each hypervisor keeps its own workload console "
                            "(vCenter, Nutanix Prism) above it, so the twin's count "
                            "of one describes the infrastructure plane."
                        ),
                        novice=(
                            "A control plane is the software that operators use to "
                            "manage everything. Without a single one, separate pools "
                            "are just the old arrangement of separate servers, "
                            "separate storage and separate teams, on better "
                            "equipment. The industry has already decided what it "
                            "thinks of running that. A single control plane supplies "
                            "what the all-in-one box used to supply, and that is why "
                            "things stay simple after the pieces are separated. When "
                            "talking to any supplier, press on one number: how many "
                            "management screens (consoles) does an operator really "
                            "use once two hypervisors are running? If the answer is "
                            "two, then \"support for several hypervisors\" means \"we "
                            "will sell you both problems\". In the product as sold, "
                            "the single plane is called Dell Automation Platform. It "
                            "sets up the equipment and looks after it over its life. "
                            "Each hypervisor keeps its own screen for managing the "
                            "work that runs on it (vCenter for VMware, Prism for "
                            "Nutanix). So when this twin counts one control plane, it "
                            "means the one for the equipment."
                        ),
                        expert=(
                            "Without it, disaggregation is three-tier with better "
                            "hardware. The control plane supplies what the fused node "
                            "did. The number to interrogate is consoles touched with "
                            "two hypervisors running. Shipping product: Dell "
                            "Automation Platform owns infrastructure deployment and "
                            "lifecycle; vCenter and Prism remain as workload consoles "
                            "above it, so the twin's count of one is the "
                            "infrastructure plane."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="automation",
                name="Automation and infrastructure as code",
                summary=(
                    "Declarative provisioning across pools, with Dell "
                    "Automation Platform blueprints."
                ),
                details=(
                    L(
                        standard=(
                            "A control plane that only offers a console has automated "
                            "nothing. Declarative provisioning — "
                            + term("declarative provisioning", "describing the intended state and letting the platform converge on it")
                            + " — is what makes a disaggregated estate operable at "
                            "scale, and it is the subject of the DellAutomationStudio "
                            "spec in this repo. The two pair naturally: this twin is "
                            "the infrastructure that can change shape, that one is the "
                            "discipline of describing what shape it should be."
                        ),
                        novice=(
                            "A control plane that gives you only a screen to click on "
                            "has not automated anything. What makes an estate of "
                            "separate pools manageable at a large size is declarative "
                            "provisioning. That means you write down the state you "
                            "want things to be in, and the platform works out the "
                            "steps and gets there by itself. This is the subject of "
                            "the DellAutomationStudio spec in this repo. The two "
                            "belong together. This twin is the equipment that is able "
                            "to change its shape. That spec is the discipline of "
                            "writing down what shape it ought to be."
                        ),
                        expert=(
                            "A console alone automates nothing. Declarative "
                            "provisioning, intended state converged by the platform, "
                            "is what makes a disaggregated estate operable at scale; "
                            "see the DellAutomationStudio spec. This twin is the "
                            "infrastructure that can change shape, that one the "
                            "discipline of describing it."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="Compute pool",
        blurb=("Servers, bought and grown on their own schedule."),
        limits="PowerEdge servers, scaled independently of storage",
        region_ids=["compute"],
        options=[
            CatalogOption(
                id="general-compute",
                name="General-purpose compute",
                summary=(
                    "PowerEdge servers sized for the workload mix, not for "
                    "a storage ratio."
                ),
                details=(
                    L(
                        standard=(
                            "This repo's R760 twin covers a general-purpose server "
                            "in detail. The relevant property in a disaggregated "
                            "estate is that its specification is answerable to the "
                            "workloads alone. On a hyperconverged cluster the node "
                            "specification is a compromise between compute needs "
                            "and capacity needs, and the compromise is struck once, "
                            "at purchase, for years."
                        ),
                        novice=(
                            "This repo's R760 twin describes a general-purpose server "
                            "in detail. What matters about it here is that, when "
                            "storage is a separate pool, the server can be specified "
                            "purely for the work it will run. In a hyperconverged "
                            "cluster, where each box holds both computing and "
                            "storage, the specification of a box is a compromise "
                            "between the two needs. That compromise is made once, on "
                            "the day of purchase, and you live with it for years."
                        ),
                        expert=(
                            "See the R760 twin. In a disaggregated estate the server "
                            "spec answers to the workloads alone; on HCI it is a "
                            "compute-versus-capacity compromise struck once at "
                            "purchase."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="accelerated",
                name="Accelerated compute",
                summary=(
                    "GPU-equipped nodes in the same pool, for AI "
                    "workloads."
                ),
                details=(
                    "Accelerated nodes can join the pool without the whole "
                    "estate becoming an AI cluster — which matters, "
                    "because GPU servers are expensive and the demand for "
                    "them is lumpy. This repo's XE7745 spec covers the "
                    "air-cooled AI server that typically fills this role, "
                    "and the XE9712 twin covers what happens when the "
                    "requirement outgrows anything that fits in a shared "
                    "pool."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage pool",
        blurb=(
            "Capacity on its own lifecycle, which is a different lifecycle "
            "from servers."
        ),
        limits="PowerStore, PowerFlex, PowerMax (Dell's named platforms); PowerScale for file",
        region_ids=["storage"],
        options=[
            CatalogOption(
                id="powerstore",
                name="PowerStore",
                summary=(
                    "All-NVMe block and file for the general workload "
                    "mix."
                ),
                details=(
                    "Twinned separately in this repo. The dual-controller "
                    "architecture it uses is a useful contrast to what "
                    "disaggregation is doing here: PowerStore centralizes "
                    "deliberately and engineers around the centrality, "
                    "while this architecture decentralizes. Both are "
                    "coherent; they answer different questions about where "
                    "you want your complexity."
                ),
            ),
            CatalogOption(
                id="powerflex",
                name="PowerFlex",
                summary=(
                    "Software-defined block that is itself disaggregated "
                    "all the way down."
                ),
                details=(
                    L(
                        standard=(
                            "The natural fit, and twinned separately here. "
                            "PowerFlex applies the same instinct one layer lower: "
                            "no controller, capacity spread across interchangeable "
                            "servers, and the pool's shape changeable while "
                            "running. A disaggregated private cloud on a "
                            "disaggregated storage pool means nothing in the stack "
                            "forces a rebuild to change."
                        ),
                        novice=(
                            "The natural partner for this design, with its own twin "
                            "in this repo. PowerFlex follows the same thinking one "
                            "level down, inside the storage. It has no central "
                            "controller. The storage space is spread across ordinary "
                            "servers that can stand in for one another, and the pool "
                            "can be reshaped while it is running. Put a private cloud "
                            "made of separate pools on top of storage built the same "
                            "way, and nothing anywhere in the stack has to be rebuilt "
                            "in order to change."
                        ),
                        expert=(
                            "The natural fit, twinned separately: no controller, "
                            "capacity across interchangeable servers, reshaped while "
                            "running. Disaggregated cloud on disaggregated storage "
                            "means nothing in the stack forces a rebuild."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="powerscale",
                name="PowerScale",
                summary=(
                    "Scale-out file storage with one namespace across all "
                    "nodes."
                ),
                details=(
                    L(
                        standard=(
                            "Not one of the three block platforms Dell names for "
                            "Dell Private Cloud (PowerStore, PowerFlex, PowerMax) — "
                            "it sits beside the pools as the file tier. "
                            "For unstructured data, where capacity growth is least "
                            "predictable and therefore where independent scaling "
                            "pays best. The DellPowerScale spec in this repo "
                            "covers the namespace idea underneath it — one file "
                            "system spanning every node, so capacity is added by "
                            "adding hardware rather than by planning volumes."
                        ),
                        novice=(
                            "PowerScale stores files. Dell names three products as "
                            "the storage behind Dell Private Cloud, PowerStore, "
                            "PowerFlex and PowerMax, and all three provide block "
                            "storage, the raw kind that virtual machines use as their "
                            "disks. PowerScale is not one of them. It sits beside the "
                            "pools as the place for files. It is meant for "
                            "unstructured data such as documents, images and video. "
                            "That kind of data grows in the least predictable way, so "
                            "being able to add storage without adding anything else "
                            "pays off most there. The DellPowerScale spec in this "
                            "repo explains the idea underneath: one file system that "
                            "spans every node, so you add space by adding hardware "
                            "and never have to plan how to divide it up."
                        ),
                        expert=(
                            "Not one of Dell Private Cloud's three block platforms "
                            "(PowerStore, PowerFlex, PowerMax); it sits beside the "
                            "pools as the file tier, where unpredictable unstructured "
                            "growth makes independent scaling pay best. One namespace "
                            "across every node; see the DellPowerScale spec."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network pool and fabric",
        blurb=(
            "The resource disaggregation leans on hardest, and the reason "
            "it works now."
        ),
        limits="PowerSwitch; fabric performance is part of the storage envelope",
        region_ids=["network", "fabric"],
        options=[
            CatalogOption(
                id="fabric-design",
                name="Fabric design",
                summary=(
                    "Once storage is not in the chassis, every access "
                    "crosses the network."
                ),
                details=(
                    L(
                        standard=(
                            "This is the trade disaggregation actually makes, and "
                            "it should be made deliberately. Hyperconvergence kept "
                            "drives local precisely to avoid it; current fabric "
                            "speeds have made the penalty small enough to accept, "
                            "but small is not zero and an under-provisioned fabric "
                            "will present as a storage problem. This repo's "
                            "SN6000 twin covers the network side and the PowerFlex "
                            "twin makes the same point from the storage side."
                        ),
                        novice=(
                            "This is the real price of separating the pools, and it "
                            "should be paid with open eyes. Once storage is no longer "
                            "inside the server, every read and write crosses the "
                            "network that joins them, called the fabric. "
                            "Hyperconverged designs kept the drives inside the server "
                            "precisely to avoid that. Today's networks are fast "
                            "enough that the cost is small and worth accepting. But "
                            "small is not zero. If the network is built with too "
                            "little capacity, the symptom will look like slow "
                            "storage, and people will look for the fault in the wrong "
                            "place. This repo's SN6000 twin covers the network side "
                            "of this, and the PowerFlex twin makes the same point "
                            "from the storage side."
                        ),
                        expert=(
                            "The trade disaggregation makes. HCI kept drives local to "
                            "avoid it; current fabrics make the penalty acceptable, "
                            "but an under-provisioned fabric presents as a storage "
                            "problem. See the SN6000 and PowerFlex twins."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="switching",
                name="Switching",
                summary=(
                    "PowerSwitch platforms, sized for east-west traffic "
                    "rather than for users."
                ),
                details=(
                    L(
                        standard=(
                            "A disaggregated estate's traffic is overwhelmingly "
                            "east-west — "
                            + term("east-west", "between pools rather than to users")
                            + " — which is a different design problem from campus "
                            "networking. This repo's E3200 twin covers a campus switch "
                            "in detail, and the difference between it and the SN6000 "
                            "twin's fabric is a useful illustration of how far apart "
                            "those two problems are."
                        ),
                        novice=(
                            "In a cloud built from separate pools, almost all the "
                            "network traffic flows between the pools, for example "
                            "from servers to storage. Engineers call that east-west "
                            "traffic. Very little of it flows out to the people using "
                            "the systems. Designing for that is a different problem "
                            "from designing an office network. This repo's E3200 twin "
                            "describes an office (campus) switch in detail. Comparing "
                            "it with the network in the SN6000 twin is a good way to "
                            "see how far apart the two problems are."
                        ),
                        expert=(
                            "Traffic is overwhelmingly east-west, between pools, a "
                            "different problem from campus networking. Compare the "
                            "E3200 twin's campus switch with the SN6000 twin's "
                            "fabric."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="workloads",
        name="Workloads and migration",
        blurb=(
            "Moving between platforms is possible, real work, and the "
            "whole point."
        ),
        limits="Live migration within a hypervisor; conversion between them",
        region_ids=["workloads"],
        options=[
            CatalogOption(
                id="migration",
                name="Cross-hypervisor migration",
                summary=(
                    "Slow, careful, and survivable — which is the claim, "
                    "not that it is quick."
                ),
                details=(
                    L(
                        standard=(
                            "Moving virtual machines between virtualization "
                            "platforms means format conversion, testing, and "
                            "attention to the things that do not translate "
                            "cleanly — guest tooling, snapshots, network "
                            "constructs, licensing. Anyone selling this as "
                            "effortless is selling something. There is no live "
                            "migration across hypervisors: each virtual machine is "
                            "replicated, then takes a short scheduled cutover "
                            "restart, rolled through redundant instances so the "
                            "service stays up. What matters is that it is possible "
                            "at all without an estate-wide outage; "
                            "in a coupled architecture the alternative is not a "
                            "slow migration but a new estate."
                        ),
                        novice=(
                            "Moving virtual machines from one maker's hypervisor to "
                            "another's is real work. Each machine's files have to be "
                            "converted to the new format and then tested. Some things "
                            "do not carry over cleanly: the helper software installed "
                            "inside each virtual machine, the saved points in time "
                            "called snapshots, the way networks are defined, and the "
                            "licences. Anyone who tells you this is effortless is "
                            "selling something. A running virtual machine cannot be "
                            "moved between different hypervisors without stopping. So "
                            "each one is copied across first. Then it is restarted "
                            "once, briefly, at a planned time. Where a service runs "
                            "on several machines for safety, they are moved one after "
                            "another, so the service itself never goes down. The "
                            "point is that this can be done at all without switching "
                            "everything off at once. In a design where everything is "
                            "tied together, the alternative is not a slow move. It is "
                            "buying a whole new set of equipment."
                        ),
                        expert=(
                            "Format conversion, testing, and the things that do not "
                            "translate: guest tooling, snapshots, network constructs, "
                            "licensing. No cross-hypervisor live migration: "
                            "replicate, then a short scheduled cutover restart, "
                            "rolled through redundant instances. The point is that it "
                            "is possible without an estate-wide outage; coupled, the "
                            "alternative is a new estate."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="containers",
                name="Containers alongside virtual machines",
                summary=(
                    "Two workload types, one set of pools."
                ),
                details=(
                    L(
                        standard=(
                            "Most estates will run both for a very long time, and "
                            "an architecture that treats containers as a special "
                            "case creates a second operating model by accident. "
                            "The pools underneath are indifferent to which is "
                            "running, which is the strongest practical argument "
                            "for decoupling them from the platform above."
                        ),
                        novice=(
                            "Containers are a newer and lighter way of packaging "
                            "software than virtual machines. Most organizations will "
                            "be running both for a very long time. If a design treats "
                            "containers as an exception, the organization ends up, "
                            "without meaning to, with a second and separate way of "
                            "running things. The pools of servers, storage and "
                            "networking underneath do not care which of the two is "
                            "running on them. That is the strongest practical reason "
                            "for keeping the pools separate from the software "
                            "platform above."
                        ),
                        expert=(
                            "Most estates will run both for a long time; treating "
                            "containers as a special case creates a second operating "
                            "model by accident. The pools are indifferent to which "
                            "runs, the strongest practical argument for decoupling "
                            "them from the platform."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operations",
        name="Operations and consumption",
        blurb=(
            "How the estate is run, watched, and paid for."
        ),
        limits="Owned, subscription, or consumption-based",
        region_ids=["control"],
        options=[
            CatalogOption(
                id="observability",
                name="Observability",
                summary=(
                    "Watching an estate whose shape is expected to change."
                ),
                details=(
                    L(
                        standard=(
                            "Disaggregation means the inventory is no longer "
                            "static, so capacity trends matter more than snapshots "
                            "of utilization: the useful question is which pool "
                            "will run short and when, since that is now a purchase "
                            "you can make on its own. This repo's CloudIQ twin "
                            "covers the telemetry-to-insight path that answers it."
                        ),
                        novice=(
                            "When the pools can each grow separately, the list of "
                            "equipment keeps changing. A reading of how full things "
                            "are today is then less useful than the direction they "
                            "are heading in. The question worth asking is which pool "
                            "will run out first, and when. That pool can now be "
                            "bought by itself, so the answer is something you can act "
                            "on. This repo's CloudIQ twin shows how raw measurements "
                            "from the equipment are turned into that kind of answer."
                        ),
                        expert=(
                            "With a non-static inventory, capacity trends beat "
                            "utilization snapshots: which pool runs short and when is "
                            "now a standalone purchase. See the CloudIQ twin for the "
                            "telemetry-to-insight path."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="consumption",
                name="Subscription and consumption models",
                summary=(
                    "Paying for the pools as they are used rather than up "
                    "front."
                ),
                details=(
                    L(
                        standard=(
                            "Independent scaling has a financial counterpart: if "
                            "storage can be added without compute, it can also be "
                            "*billed* without compute. Consumption models install "
                            "buffer capacity that is racked and ready, meter what "
                            "is used, and cap billing below the installed total — "
                            "the subject of the DellAPEX spec in this repo. The "
                            "architecture and the commercial model reinforce each "
                            "other; neither is much use with the other absent."
                        ),
                        novice=(
                            "Being able to grow each pool separately has a matching "
                            "idea on the money side. If storage can be added without "
                            "adding servers, it can also be charged for without them. "
                            "In a consumption model the supplier installs more "
                            "equipment than you need today, already in the rack and "
                            "ready to use. It measures what you actually use and "
                            "charges for that, up to a limit set below the total that "
                            "is installed. The DellAPEX spec in this repo is about "
                            "this. The technical design and the way of paying support "
                            "each other. Neither is much use without the other."
                        ),
                        expert=(
                            "Independent scaling has a billing counterpart: storage "
                            "metered without compute. Consumption models install "
                            "buffer capacity, meter usage and cap billing below the "
                            "installed total; see the DellAPEX spec. Architecture and "
                            "commercial model reinforce each other."
                        ),
                    )
                ),
            ),
        ],
    ),
]
