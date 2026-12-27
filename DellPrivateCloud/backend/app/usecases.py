"""Use cases: three private clouds, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. The narratives are
written for a reader who understands virtualization but has spent a decade
being told that fusing compute and storage was the modern answer.

All three turn on optionality from different angles. What differs is which
option the organization actually needs to keep open — the platform, the
purchase ratio, or the timing.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hypervisor-exit",
        title="An estate that wants the option to leave, without leaving yet",
        summary=(
            "Renewal is in eighteen months. The goal is not to migrate — "
            "it is to be able to."
        ),
        narrative=[
            L(
                standard=(
                    "The situation a great many infrastructure teams recognized "
                    "at once: a virtualization renewal arrives with a number "
                    "attached that nobody budgeted for, and the negotiating "
                    "position turns out to be nonexistent, because migrating the "
                    "estate is not a project anyone can complete before the "
                    "invoice is due. The problem is not the price. The problem is "
                    "that there was never an alternative, and a platform you "
                    "cannot leave will always eventually price like one."
                ),
                novice=(
                    "A great many infrastructure teams met this situation at "
                    "the same moment. The contract for their virtualization "
                    "software, the software that lets one server run many "
                    "virtual machines, comes up for renewal with a price "
                    "nobody planned for. They discover they have no way to "
                    "bargain, because moving everything to a different "
                    "product is not something anyone can finish before the "
                    "bill has to be paid. The price is not the real problem. "
                    "The real problem is that there was never another option. "
                    "A supplier you cannot leave will, sooner or later, "
                    "charge like one."
                ),
                expert=(
                    "A virtualization renewal arrives with an unbudgeted "
                    "number and no negotiating position, because the estate "
                    "cannot be migrated before the invoice is due. The "
                    "problem is not the price but the absence of an "
                    "alternative."
                ),
            ),
            L(
                standard=(
                    "The useful move is usually not a migration. It is building "
                    "the capacity to migrate, which is a much smaller and far less "
                    "disruptive undertaking: new capacity goes onto disaggregated "
                    "pools under a control plane that supports several "
                    "hypervisors, a modest tranche of non-critical workloads moves "
                    "to a second platform to prove the path works, and the "
                    "remainder stays exactly where it is. The estate has now "
                    "demonstrated it can move, which changes the conversation "
                    "entirely."
                ),
                novice=(
                    "The useful response is usually not to move everything. "
                    "It is to become able to move, which is a much smaller "
                    "job and upsets far less. New equipment is set up as "
                    "separate pools, under management software that can work "
                    "with several hypervisors. A modest batch of systems that "
                    "the business does not depend on is moved to a second "
                    "hypervisor, to prove that the route works. Everything "
                    "else stays exactly where it is. The organization has now "
                    "shown that it is able to leave. That changes the whole "
                    "conversation with its supplier."
                ),
                expert=(
                    "The move is building the capacity to migrate, not "
                    "migrating: new capacity on disaggregated pools under a "
                    "multi-hypervisor control plane, a modest tranche of "
                    "non-critical workloads on a second platform to prove the "
                    "path, the rest untouched. The estate has shown it can "
                    "move."
                ),
            ),
            L(
                standard=(
                    "Be honest internally about the cost. Cross-hypervisor "
                    "migration is real work — format conversion, testing, and "
                    "attention to guest tooling, snapshots, and network constructs "
                    "that do not translate cleanly. This twin's trace makes the "
                    "migration its longest stage for exactly that reason. The "
                    "claim is not that switching is easy; it is that switching is "
                    "possible without an outage, and in a coupled architecture the "
                    "alternative to a slow migration is a new estate."
                ),
                novice=(
                    "Be honest inside the organization about what this costs. "
                    "Moving virtual machines between different hypervisors is "
                    "real work. Their files have to be converted and tested. "
                    "Care is needed with the things that do not carry over "
                    "cleanly: the helper software inside each machine, saved "
                    "points in time (snapshots), and the way networks are "
                    "defined. This twin makes the migration the longest stage "
                    "of its sequence for exactly that reason. The claim is "
                    "not that changing is easy. The claim is that it can be "
                    "done without an outage. In a design where everything is "
                    "tied together, the alternative to a slow move is buying "
                    "a whole new set of equipment."
                ),
                expert=(
                    "Cross-hypervisor migration is real work: conversion, "
                    "testing, guest tooling, snapshots, network constructs. "
                    "The trace makes it the longest stage for that reason. "
                    "The claim is possible without an outage, not easy; "
                    "coupled, the alternative is a new estate."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="architecture", option_id="mixed-estate", qty=1,
                rationale=(
                    "Nobody replaces a working estate on architectural "
                    "grounds; new capacity goes disaggregated while the "
                    "old runs out its depreciation."
                ),
            ),
            UseCaseItem(
                category_id="hypervisor", option_id="vmware", qty=1,
                rationale=(
                    "Most workloads stay. Staying is a good decision; "
                    "having no alternative is not."
                ),
            ),
            UseCaseItem(
                category_id="hypervisor", option_id="nutanix", qty=1,
                rationale=(
                    "The closest like-for-like target, so proving the path "
                    "does not require relearning virtualization."
                ),
            ),
            UseCaseItem(
                category_id="control", option_id="unified", qty=1,
                rationale=(
                    "Two hypervisors and one console — otherwise this buys "
                    "two problems instead of an option."
                ),
            ),
            UseCaseItem(
                category_id="workloads", option_id="migration", qty=1,
                rationale=(
                    "A modest tranche moved for real, because a migration "
                    "path nobody has walked is a hypothesis."
                ),
            ),
            UseCaseItem(
                category_id="compute", option_id="general-compute", qty=1,
                rationale=(
                    "Sized for the workload mix rather than for a storage "
                    "ratio."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="powerstore", qty=1,
                rationale=(
                    "General-purpose block and file for a mixed estate."
                ),
            ),
            UseCaseItem(
                category_id="network", option_id="fabric-design", qty=1,
                rationale=(
                    "Once storage leaves the chassis the fabric is part of "
                    "the storage performance envelope."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Workloads migrated", value="A proving tranche, not the estate"),
            Stat(label="Downtime", value="None"),
            Stat(label="What was bought", value="A negotiating position"),
            Stat(label="Consoles", value="One"),
        ],
    ),
    UseCase(
        id="lopsided-growth",
        title="A business whose data grows and whose compute does not",
        summary=(
            "Capacity doubles every two years; processor demand is flat. "
            "Fixed-ratio scaling has been paying for the wrong resource "
            "for years."
        ),
        narrative=[
            L(
                standard=(
                    "Some workloads are simply lopsided. Video archives, imaging, "
                    "log retention, regulated records — the data grows relentlessly "
                    "and the processing required to serve it barely moves. On a "
                    "hyperconverged cluster this shape is expensive in a way that "
                    "is easy to miss, because the cost does not appear as waste. "
                    "It appears as nodes. Capacity is added by adding nodes, and "
                    "each node brings processors and memory that the workload will "
                    "never ask for — racked, licensed, powered, cooled, and "
                    "depreciating for years."
                ),
                novice=(
                    "Some kinds of work are simply lopsided. Think of "
                    "archives of video, medical or scientific images, logs "
                    "that have to be kept, and records the law requires. The "
                    "data keeps growing, and the computing power needed to "
                    "serve it hardly changes. On a hyperconverged cluster, "
                    "where every box holds computing and storage together, "
                    "this is expensive in a way that is easy to overlook. The "
                    "cost does not look like waste. It looks like more boxes. "
                    "You add storage by adding a box, and every box brings "
                    "processors and memory that this work will never use. "
                    "They still take up rack space, need software licences, "
                    "use electricity, need cooling, and lose value year after "
                    "year."
                ),
                expert=(
                    "Video archives, imaging, log retention, regulated "
                    "records: data grows, processing barely moves. On HCI the "
                    "cost appears as nodes, not waste: each capacity node "
                    "brings processors and memory the workload never uses, "
                    "racked, licensed, powered, cooled and depreciating."
                ),
            ),
            L(
                standard=(
                    "Independent scaling addresses this directly and "
                    "unglamorously: storage is added, and nothing else is. This "
                    "twin's trace shows the moment — capacity doubles from 200 to "
                    "400 TB and the compute figure does not move. It is not a "
                    "clever property, and that is rather the point. It is the "
                    "obvious behaviour that coupling made impossible."
                ),
                novice=(
                    "Growing each pool separately deals with this in the "
                    "plainest possible way. Storage is added, and nothing "
                    "else is. This twin's sequence shows the moment it "
                    "happens. The storage goes from 200 to 400 TB, and the "
                    "figure for computing does not move. There is nothing "
                    "clever about it, and that is the point. It is the "
                    "obvious way for things to behave, and tying everything "
                    "together had made it impossible."
                ),
                expert=(
                    "Independent scaling: storage is added and nothing else "
                    "is. The trace shows capacity doubling from 200 to 400 TB "
                    "with compute unchanged. Not clever; the obvious "
                    "behaviour that coupling made impossible."
                ),
            ),
            L(
                standard=(
                    "The lifecycle version of the same argument is the one that "
                    "compounds. Servers and storage have genuinely different "
                    "useful lives, and fusing them imposes the shorter one on "
                    "both. Refreshing servers on a four-year cycle while keeping "
                    "storage for seven is straightforward when they are separate "
                    "purchases and impossible when they arrive in the same box."
                ),
                novice=(
                    "The same argument applied to replacing equipment matters "
                    "even more, because its effect builds up over time. "
                    "Servers and storage really do last for different lengths "
                    "of time. Putting them in one box means both are replaced "
                    "when the shorter-lived one is due. It is easy to replace "
                    "servers every four years and keep storage for seven when "
                    "the two are bought separately. It cannot be done when "
                    "they arrive in the same box."
                ),
                expert=(
                    "The lifecycle version compounds. Servers and storage "
                    "have different useful lives, and fusing them imposes the "
                    "shorter on both: a four-year server cycle beside "
                    "seven-year storage only works as separate purchases."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="architecture", option_id="disaggregated", qty=1,
                rationale=(
                    "The whole reason for the build: capacity that grows "
                    "without dragging processors along."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="powerscale", qty=1,
                rationale=(
                    "Unstructured growth is the least predictable, so "
                    "independent scaling pays best here."
                ),
            ),
            UseCaseItem(
                category_id="compute", option_id="general-compute", qty=1,
                rationale=(
                    "Modest and flat, because that is what the workload "
                    "actually needs."
                ),
            ),
            UseCaseItem(
                category_id="hypervisor", option_id="microsoft", qty=1,
                rationale=(
                    "Chosen on licensing arithmetic, which drives more of "
                    "these decisions than technical merit does."
                ),
            ),
            UseCaseItem(
                category_id="control", option_id="unified", qty=1,
                rationale=(
                    "Disaggregation without a unified control plane is "
                    "just three-tier again."
                ),
            ),
            UseCaseItem(
                category_id="operations", option_id="observability", qty=1,
                rationale=(
                    "The useful question is which pool runs short and "
                    "when — now answerable as its own purchase."
                ),
            ),
            UseCaseItem(
                category_id="operations", option_id="consumption", qty=1,
                rationale=(
                    "If storage can be added without compute, it can be "
                    "billed without compute."
                ),
            ),
            UseCaseItem(
                category_id="network", option_id="switching", qty=1,
                rationale=(
                    "Traffic here is east-west between pools, not campus "
                    "traffic to users."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Storage growth", value="Doubled, independently"),
            Stat(label="Compute added", value="None"),
            Stat(label="Refresh cycles", value="Servers and storage, decoupled"),
            Stat(label="Stranded capacity", value="Not purchased in the first place"),
        ],
    ),
    UseCase(
        id="platform-team",
        title="A platform team running virtual machines and containers forever",
        summary=(
            "Containers are the direction of travel and the virtual "
            "machines are not going anywhere. One set of pools underneath "
            "both."
        ),
        narrative=[
            L(
                standard=(
                    "The honest position of most platform teams: new applications "
                    "are containerized, the existing estate is virtual machines, "
                    "and the virtual machines will still be running in ten years "
                    "because a great deal of them work and nobody is funded to "
                    "rewrite them. The failure mode is quietly building two "
                    "operating models — two provisioning paths, two monitoring "
                    "stacks, two on-call rotations — and then maintaining both "
                    "indefinitely."
                ),
                novice=(
                    "Here is the honest position of most teams that run an "
                    "organization's computing platform. New applications are "
                    "packaged as containers, the newer and lighter method. "
                    "Everything that already exists runs as virtual machines. "
                    "Those virtual machines will still be running in ten "
                    "years, because many of them work fine and nobody has the "
                    "money to rewrite them. The way this goes wrong is slow "
                    "and quiet. The team ends up with two separate ways of "
                    "running things: two ways to set systems up, two sets of "
                    "monitoring tools, two rotas of people on call. Then it "
                    "has to keep both going for good."
                ),
                expert=(
                    "New applications are containerized, the existing estate "
                    "is VMs, and the VMs will still be there in ten years. "
                    "The failure mode is two operating models built quietly: "
                    "two provisioning paths, two monitoring stacks, two "
                    "on-call rotations, maintained indefinitely."
                ),
            ),
            L(
                standard=(
                    "Decoupling the platform from the pools is what prevents that. "
                    "The compute, storage, and network underneath are indifferent "
                    "to whether a virtual machine or a container is running, so "
                    "the second operating model, if it appears at all, appears "
                    "only at the platform layer where it is at least visible and "
                    "bounded. A hypervisor that runs both workload types on one "
                    "platform narrows it further."
                ),
                novice=(
                    "Keeping the software platform separate from the pools "
                    "underneath is what prevents that. The servers, storage "
                    "and network do not care whether a virtual machine or a "
                    "container is running on them. So if a second way of "
                    "working appears at all, it appears only in the platform "
                    "layer on top, where at least it can be seen and kept "
                    "within limits. A hypervisor that can run both kinds of "
                    "work on one platform shrinks it further."
                ),
                expert=(
                    "Decoupling platform from pools prevents it: compute, "
                    "storage and network are indifferent to VM or container, "
                    "so any second model is confined to the platform layer, "
                    "visible and bounded. A hypervisor running both workload "
                    "types narrows it further."
                ),
            ),
            L(
                standard=(
                    "This configuration also pairs naturally with declarative "
                    "infrastructure. A disaggregated estate whose shape is "
                    "expected to change needs its intended shape written down "
                    "somewhere authoritative, or the flexibility becomes drift — "
                    "which is the subject of the automation spec elsewhere in this "
                    "repo. The infrastructure that can change shape and the "
                    "discipline of describing what shape it should be are two "
                    "halves of one idea."
                ),
                novice=(
                    "This setup also goes naturally with declarative "
                    "infrastructure, which means writing down the state you "
                    "want and letting software bring the equipment into that "
                    "state. An estate whose shape is expected to keep "
                    "changing needs its intended shape recorded in one place "
                    "that everyone treats as the authority. Without that, the "
                    "freedom to change turns into drift, where the real state "
                    "slowly wanders away from what anyone intended. That is "
                    "the subject of the automation spec elsewhere in this "
                    "repo. Equipment that can change its shape, and the "
                    "discipline of saying what shape it should be, are two "
                    "halves of one idea."
                ),
                expert=(
                    "Pairs with declarative infrastructure: an estate "
                    "expected to change shape needs its intended shape "
                    "written down authoritatively or flexibility becomes "
                    "drift; see the automation spec. Two halves of one idea."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="architecture", option_id="disaggregated", qty=1,
                rationale=(
                    "Pools indifferent to what runs on them keep the "
                    "second operating model from spreading downward."
                ),
            ),
            UseCaseItem(
                category_id="hypervisor", option_id="redhat", qty=1,
                rationale=(
                    "Virtual machines as a workload type on the platform "
                    "the new applications already target."
                ),
            ),
            UseCaseItem(
                category_id="workloads", option_id="containers", qty=1,
                rationale=(
                    "Both workload types for the foreseeable future; an "
                    "architecture that treats one as a special case "
                    "creates a second model by accident."
                ),
            ),
            UseCaseItem(
                category_id="control", option_id="automation", qty=1,
                rationale=(
                    "An estate expected to change shape needs its intended "
                    "shape written down, or flexibility becomes drift."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="powerflex", qty=1,
                rationale=(
                    "Disaggregated storage under a disaggregated cloud — "
                    "nothing in the stack forces a rebuild to change."
                ),
            ),
            UseCaseItem(
                category_id="compute", option_id="accelerated", qty=1,
                rationale=(
                    "GPU nodes join the pool without the estate becoming "
                    "an AI cluster."
                ),
            ),
            UseCaseItem(
                category_id="architecture", option_id="mixed-estate", qty=1,
                rationale=(
                    "Existing hyperconverged clusters run out their "
                    "depreciation alongside the new pools."
                ),
            ),
            UseCaseItem(
                category_id="operations", option_id="observability", qty=1,
                rationale=(
                    "Capacity trends matter more than utilization "
                    "snapshots when the inventory is no longer static."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Operating models", value="One below the platform layer"),
            Stat(label="Workload types", value="Virtual machines and containers"),
            Stat(label="Pools", value="Indifferent to both"),
            Stat(label="Intended shape", value="Written down, not implied"),
        ],
    ),
]
