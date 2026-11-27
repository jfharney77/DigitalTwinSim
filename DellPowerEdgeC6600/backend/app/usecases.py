"""Use-case build sheets for the C6600 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three deployments are representative, not
reports of named customers; quantities and outcomes are illustrative
arithmetic."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hosting-four-tenants",
        title="Four customers in one box, none aware of the others",
        summary=(
            "A hosting provider rents each sled to a different customer. "
            "The isolation is hardware, so there is little to configure "
            "and little to explain."
        ),
        narrative=[
            (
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
            (
                "The trace's fault step is the provider's ordinary Tuesday. "
                "One customer's sled halts. Its iDRAC raises the alert, a "
                "technician pulls the sled from the rear and fits a "
                "replacement, and three other customers see nothing in "
                "their own graphs. Each customer can be handed the login "
                "to their own sled's iDRAC and no other."
            ),
            (
                "What the provider gives up is per-server redundancy of "
                "supplies. A power event that takes both supplies takes "
                "four customers at once, so both supplies go on separate "
                "feeds, and the supplies are sized so that one carries all "
                "four sleds."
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
            "Twenty enclosures make an 80-node cluster partition. The "
            "scheduler supplies the togetherness; the enclosure supplies "
            "the density."
        ),
        narrative=[
            (
                "A research computing group adds a partition for jobs that "
                "want many cores and modest memory. Eighty dual-socket "
                "nodes fit in twenty enclosures, 40U, where 1U servers "
                "would need two racks. The nodes are diskless: they boot "
                "over the network and read data from a parallel file "
                "system, so the enclosures are ordered with no backplane "
                "and the whole front is air intake."
            ),
            (
                "Nothing in an enclosure knows it is part of a cluster. "
                "The scheduler sees eighty hosts. The interconnect is an "
                "adapter in each sled's own slot, cabled to the rack's "
                "switches. When a node faults mid-job, the scheduler "
                "requeues that job, and the three sleds beside it finish "
                "theirs. The repair is the trace's service step repeated "
                "as often as needed."
            ),
            (
                "The supplies are where four dense sleds make themselves "
                "felt. Eight high-wattage processors in 2U can exceed what "
                "one supply delivers, so the group sizes supplies with "
                "Dell's planning tool and chooses liquid-cooled sleds for "
                "the hottest processors."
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
            "A distributed store pools the sleds' drives over the network, "
            "and is told that four sleds share two supplies."
        ),
        narrative=[
            (
                "A platform team runs a software-defined store on "
                "single-socket sleds with E3.S NVMe drives. The software "
                "pools every sled's drives into one volume service over "
                "25 GbE. From the software's side the sleds are a cluster. "
                "From the enclosure's side nothing has changed: each sled "
                "still sees only the two bays cabled to it, and the "
                "pooling is network traffic between sleds' own ports."
            ),
            (
                "The anatomy matters in one place. The store keeps copies "
                "of data on different nodes so that one node can fail. "
                "Four sleds in an enclosure fail independently for almost "
                "every cause, as the trace shows, but they share two power "
                "supplies and one power distribution board. So the team "
                "tells the software to treat each enclosure as one fault "
                "set, and copies of a block never land on two sleds in the "
                "same box."
            ),
            (
                "A sled fault now has two stories. In the enclosure, "
                "nothing happens to the neighbours. In the software, a "
                "rebuild begins, because the software chose to share "
                "state. The enclosure is why the first story is short."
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
