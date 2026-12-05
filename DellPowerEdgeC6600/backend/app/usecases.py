"""Use-case build sheets for the C6600 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three deployments are representative, not
reports of named customers; quantities and outcomes are illustrative
arithmetic."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hosting-four-tenants",
        title="Four customers in one box, none aware of the others",
        summary=(
            L(
                standard=(
                    "A hosting provider rents each sled to a different customer. "
                    "The isolation is hardware, so there is little to configure "
                    "and little to explain."
                ),
                novice=(
                    "A company that rents out servers gives each of the four sleds "
                    "in one box to a different customer. What keeps the customers "
                    "apart is the hardware itself, not settings in software. So "
                    "there is little to set up and little to explain."
                ),
                expert=(
                    "One sled per tenant; isolation is physical, so there is almost "
                    "nothing to configure."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A provider of dedicated servers sells whole machines, not "
                        "virtual ones. Its costs are rack space and power, and its "
                        "promise is that no customer can touch another's machine. "
                        "A 2U enclosure with four single-socket sleds doubles the "
                        "servers per rack unit against 1U servers and keeps the "
                        "promise without any software: each sled has its own "
                        "processor, memory, drives, network ports and management "
                        "controller, and the shared parts, power and air, carry no "
                        "data."
                    ),
                    novice=(
                        "Some hosting companies rent out whole physical servers, called "
                        "dedicated servers, in place of virtual machines that share "
                        "one. Their main costs are space in the rack and electricity. "
                        "Their promise is that no customer can touch another customer's "
                        "machine. This box is two rack units tall (2U) and holds four "
                        "sleds, each with one processor socket. Compared with ordinary "
                        "one-unit servers, that is twice as many servers in the same "
                        "height. The promise is kept with no software at all. Each sled "
                        "has its own processor, memory, drives, network ports and "
                        "management controller. The only parts they share are "
                        "electrical power and moving air, and neither of those carries "
                        "any data."
                    ),
                    expert=(
                        "Dedicated hosting: costs are rack space and power, the promise "
                        "is tenant isolation. Four single-socket sleds in 2U double "
                        "density over 1U and isolate in hardware: per-sled CPU, memory, "
                        "drives, NICs and BMC; the shared power and air carry no data."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The trace's fault step is the provider's ordinary Tuesday. "
                        "One customer's sled halts. Its iDRAC raises the alert, a "
                        "technician pulls the sled from the rear and fits a "
                        "replacement, and three other customers see nothing in "
                        "their own graphs. Each customer can be handed the login "
                        "to their own sled's iDRAC and no other."
                    ),
                    novice=(
                        "The fault step in the playback is an ordinary day for this "
                        "provider. One customer's sled stops working. That sled's "
                        "iDRAC, its small always-on management computer, raises the "
                        "alarm. A technician slides the sled out of the back of the box "
                        "and fits a replacement. The other three customers see nothing "
                        "change in their own graphs. Each customer can be given the "
                        "login for their own sled's iDRAC, and for no other."
                    ),
                    expert=(
                        "The trace's fault step in production: one sled halts, its "
                        "iDRAC alerts, the sled is swapped from the rear, three tenants "
                        "see nothing. Each tenant gets their own iDRAC login only."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "What the provider gives up is per-server redundancy of "
                        "supplies. A power event that takes both supplies takes "
                        "four customers at once, so both supplies go on separate "
                        "feeds, and the supplies are sized so that one carries all "
                        "four sleds."
                    ),
                    novice=(
                        "There is one thing the provider gives up. Separate servers "
                        "would each have their own spare power supply, and here all "
                        "four sleds depend on the same two. An electrical problem that "
                        "knocks out both supplies takes four customers down at once. So "
                        "the two supplies are plugged into two separate electrical "
                        "feeds. And they are chosen large enough that either one alone "
                        "can run all four sleds."
                    ),
                    expert=(
                        "The cost is per-server PSU redundancy: losing both supplies "
                        "drops four tenants. Hence separate feeds and supplies sized so "
                        "one carries all four sleds."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="enclosure", option_id="c6600-16sff", qty=1,
                rationale="Four bays per customer, each wired to that customer's sled alone.",
            ),
            UseCaseItem(
                category_id="sled", option_id="c6615", qty=4,
                rationale="One socket per tenant keeps draw low and licensing simple.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-2400", qty=2,
                rationale="One supply carries all four sleds; the second is the spare, on another feed.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9", qty=4,
                rationale="Each tenant gets the login to one controller and no other.",
            ),
            UseCaseItem(
                category_id="software", option_id="standalone", qty=1,
                rationale="No cluster: four unrelated operating systems.",
            ),
        ],
        outcomes=[
            Stat(label="Servers per rack unit", value="2 (against 1 for 1U servers)"),
            Stat(label="Tenants affected by one sled fault", value="1"),
            Stat(label="Data paths between tenants in the enclosure", value="0"),
        ],
    ),
    UseCase(
        id="hpc-partition",
        title="A compute partition where losing a node loses one job",
        summary=(
            L(
                standard=(
                    "Twenty enclosures make an 80-node cluster partition. The "
                    "scheduler supplies the togetherness; the enclosure supplies "
                    "the density."
                ),
                novice=(
                    "Twenty of these boxes hold 80 servers, which together form one "
                    "section of a research computing cluster. The scheduler, the "
                    "software that hands out jobs, is what makes them work as a "
                    "group. The box only packs them into less space."
                ),
                expert=(
                    "Twenty enclosures, 80 nodes. The scheduler provides the "
                    "cluster; the enclosure provides density."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A research computing group adds a partition for jobs that "
                        "want many cores and modest memory. Eighty dual-socket "
                        "nodes fit in twenty enclosures, 40U, where 1U servers "
                        "would need two racks. The nodes are diskless: they boot "
                        "over the network and read data from a parallel file "
                        "system, so the enclosures are ordered with no backplane "
                        "and the whole front is air intake."
                    ),
                    novice=(
                        "A university research computing group wants a new section of "
                        "its cluster, called a partition, for jobs that need many "
                        "processor cores and only a modest amount of memory. Eighty "
                        "servers with two processors each fit into twenty of these "
                        "boxes. That is 40 rack units of height, where ordinary "
                        "one-unit servers would need two full racks. The servers have "
                        "no drives of their own. They start up over the network and "
                        "read their data from a shared storage system built for many "
                        "readers at once, called a parallel file system. So the boxes "
                        "are ordered without the drive board (the backplane), and the "
                        "whole front becomes an opening for cool air."
                    ),
                    expert=(
                        "A many-core, modest-memory partition: 80 dual-socket nodes in "
                        "twenty enclosures, 40U against two racks of 1U. Diskless, "
                        "network-booted, data on a parallel file system, so no "
                        "backplane and a full-intake front."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Nothing in an enclosure knows it is part of a cluster. "
                        "The scheduler sees eighty hosts. The interconnect is an "
                        "adapter in each sled's own slot, cabled to the rack's "
                        "switches. When a node faults mid-job, the scheduler "
                        "requeues that job, and the three sleds beside it finish "
                        "theirs. The repair is the trace's service step repeated "
                        "as often as needed."
                    ),
                    novice=(
                        "Nothing inside a box knows that it belongs to a cluster. The "
                        "scheduler, the software that hands out jobs, simply sees "
                        "eighty separate computers. The fast network that links them is "
                        "a card in each sled's own slot, cabled to the switches in the "
                        "rack. When a server fails in the middle of a job, the "
                        "scheduler puts that one job back in the queue to run again. "
                        "The three sleds next to it carry on and finish their own jobs. "
                        "The repair is the service step from the playback, done as many "
                        "times as it is needed."
                    ),
                    expert=(
                        "The enclosure is cluster-unaware: the scheduler sees eighty "
                        "hosts, the interconnect is a per-sled adapter cabled to rack "
                        "switches. A node fault requeues one job; the three neighbours "
                        "finish theirs. Repair is the trace's service step."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The supplies are where four dense sleds make themselves "
                        "felt. Eight high-wattage processors in 2U can exceed what "
                        "one supply delivers, so the group sizes supplies with "
                        "Dell's planning tool and chooses liquid-cooled sleds for "
                        "the hottest processors."
                    ),
                    novice=(
                        "The power supplies are where packing four powerful sleds into "
                        "one box starts to matter. Eight high-wattage processors in a "
                        "space two rack units tall can ask for more electricity than "
                        "one supply can give. So the group works out the right supply "
                        "size with Dell's planning tool. For the hottest processors it "
                        "chooses sleds cooled by liquid, where the heat is carried away "
                        "in tubes and not only by air."
                    ),
                    expert=(
                        "Eight high-wattage processors in 2U can exceed one supply, so "
                        "supplies are sized with Dell's planning tool and the hottest "
                        "processors get liquid-cooled sleds."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="enclosure", option_id="c6600-diskless", qty=20,
                rationale="Data lives on the parallel file system; no bays are needed.",
            ),
            UseCaseItem(
                category_id="sled", option_id="c6620", qty=80,
                rationale="Two sockets per node for core count.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="dlc", qty=80,
                rationale="Cold plates carry the hottest processors' heat in a dense rack.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-2800-3200", qty=40,
                rationale="Sized so one supply still carries four dual-socket sleds.",
            ),
            UseCaseItem(
                category_id="networking", option_id="pcie-riser", qty=80,
                rationale="One interconnect adapter per sled, cabled to the rack's switches.",
            ),
            UseCaseItem(
                category_id="software", option_id="hpc-cluster", qty=1,
                rationale="The scheduler makes eighty nodes one partition.",
            ),
        ],
        outcomes=[
            Stat(label="Nodes", value="80 in 40U"),
            Stat(label="Jobs lost to one node fault", value="Those on that node"),
            Stat(label="Enclosure features the cluster depends on", value="Power and air"),
        ],
    ),
    UseCase(
        id="scale-out-storage-software",
        title="Software-defined storage on sleds, with the enclosure as a fault set",
        summary=(
            L(
                standard=(
                    "A distributed store pools the sleds' drives over the network, "
                    "and is told that four sleds share two supplies."
                ),
                novice=(
                    "Storage software gathers the drives of many sleds into one "
                    "shared pool, talking over the network. The software has to be "
                    "told one fact about the hardware: the four sleds in a box "
                    "depend on the same two power supplies."
                ),
                expert=(
                    "Sled drives pooled over the network by a store told that four "
                    "sleds share two supplies."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A platform team runs a software-defined store on "
                        "single-socket sleds with E3.S NVMe drives. The software "
                        "pools every sled's drives into one volume service over "
                        "25 GbE. From the software's side the sleds are a cluster. "
                        "From the enclosure's side nothing has changed: each sled "
                        "still sees only the two bays cabled to it, and the "
                        "pooling is network traffic between sleds' own ports."
                    ),
                    novice=(
                        "A team runs storage that is built from software and ordinary "
                        "servers, known as software-defined storage. It uses sleds with "
                        "one processor each and fast solid-state drives in the slim "
                        "E3.S shape. The software gathers every sled's drives into a "
                        "single storage service, over network links that run at 25 "
                        "gigabits per second. To the software, the sleds are a cluster "
                        "working together. To the box, nothing has changed at all. Each "
                        "sled still sees only the two drive bays that are wired to it. "
                        "All the pooling is ordinary network traffic between the sleds' "
                        "own ports."
                    ),
                    expert=(
                        "Software-defined storage on single-socket sleds with E3.S "
                        "NVMe, pooled into one volume service over 25 GbE. A cluster to "
                        "the software; unchanged to the enclosure, where each sled sees "
                        "its two bays and pooling is traffic on the sleds' own ports."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The anatomy matters in one place. The store keeps copies "
                        "of data on different nodes so that one node can fail. "
                        "Four sleds in an enclosure fail independently for almost "
                        "every cause, as the trace shows, but they share two power "
                        "supplies and one power distribution board. So the team "
                        "tells the software to treat each enclosure as one fault "
                        "set, and copies of a block never land on two sleds in the "
                        "same box."
                    ),
                    novice=(
                        "The way the box is built matters in exactly one place. The "
                        "storage software keeps copies of every piece of data on "
                        "different servers, so that one server can fail without losing "
                        "anything. The four sleds in a box fail separately from each "
                        "other for almost every cause, as the playback shows. But they "
                        "do share two power supplies and one power distribution board. "
                        "So the team tells the software to treat each box as a single "
                        "group that could fail together, called a fault set. Then two "
                        "copies of the same block of data never end up on two sleds in "
                        "the same box."
                    ),
                    expert=(
                        "One anatomical fact matters: replicas go on different nodes, "
                        "and sleds fail independently for almost every cause, but an "
                        "enclosure shares two PSUs and one PDB. So each enclosure is "
                        "declared one fault set and no two copies of a block share a "
                        "box."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "A sled fault now has two stories. In the enclosure, "
                        "nothing happens to the neighbours. In the software, a "
                        "rebuild begins, because the software chose to share "
                        "state. The enclosure is why the first story is short."
                    ),
                    novice=(
                        "When a sled fails now, two different things happen. Inside the "
                        "box, nothing happens to the sleds next to it. Inside the "
                        "storage software, a rebuild starts, in which the software "
                        "makes fresh copies of the data that was on the failed sled. "
                        "That happens because the software chose to share data between "
                        "servers. The box is the reason the first of the two stories is "
                        "so short."
                    ),
                    expert=(
                        "A sled fault: nothing for the neighbours in the enclosure; a "
                        "rebuild in the software, which chose to share state."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="enclosure", option_id="c6600-e3s", qty=3,
                rationale="Two Gen5 NVMe bays per sled; three enclosures give three fault sets.",
            ),
            UseCaseItem(
                category_id="sled", option_id="c6615", qty=12,
                rationale="Storage nodes need drive bays and network more than sockets.",
            ),
            UseCaseItem(
                category_id="storage", option_id="front-nvme", qty=12,
                rationale="Drives presented raw to the storage software.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp3", qty=12,
                rationale="Four 25 GbE ports per sled carry the pool's traffic.",
            ),
            UseCaseItem(
                category_id="software", option_id="scale-out-software", qty=1,
                rationale="The pool exists in software; the enclosure is declared a fault set.",
            ),
        ],
        outcomes=[
            Stat(label="Storage nodes", value="12 in 6U"),
            Stat(label="Fault sets", value="3, one per enclosure"),
            Stat(label="Copies of a block per enclosure", value="At most 1"),
        ],
    ),
]
