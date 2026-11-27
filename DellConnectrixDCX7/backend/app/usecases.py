"""Use-case build sheets for the ED-DCX7 twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Deployments are representative, not named customers;
port counts and quantities are illustrative sizing, not Dell reference
designs."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="mainframe-and-open-systems",
        title="A mainframe and its open-systems neighbours on one pair of directors",
        summary=(
            "FICON channels and SCSI hosts share two directors in front of "
            "PowerMax, kept apart by zoning and by logical switches."
        ),
        narrative=[
            (
                "A bank runs its ledger on an IBM mainframe and several "
                "hundred open-systems servers beside it, and both keep "
                "their data on PowerMax arrays. The mainframe speaks FICON, "
                "its storage protocol on Fibre Channel, and its channel "
                "definitions name director ports directly, so a director is "
                "the switch it expects. The servers speak SCSI over the "
                "same kind of port."
            ),
            (
                "Two ED-DCX7-8B directors form fabric A and fabric B, which "
                "share nothing; every mainframe channel, server and array "
                "port attaches to both. Within each director, Virtual "
                "Fabrics split the chassis into a FICON logical switch and "
                "an open-systems one, so a zoning change for the servers "
                "cannot touch the mainframe's paths. Zoning inside each "
                "does the rest: a server sees the array ports it was zoned "
                "with and nothing else."
            ),
            (
                "The trace in this twin is the open-systems half at small "
                "scale: log in, register, be told only about your own "
                "target, log in to it, send under credits. The PowerMax "
                "twin shows what is behind the array port."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="ed-dcx7-8b", qty=2,
                rationale="One director per fabric, A and B, with no link between them.",
            ),
            UseCaseItem(
                category_id="port-blades", option_id="blade-64g-48", qty=12,
                rationale=(
                    "Six blades per director to start: 288 ports each, with "
                    "two slots free for growth. FICON is supported on this "
                    "blade."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="ficon", qty=1,
                rationale="Mainframe channels to PowerMax, with FICON CUP for in-band management.",
            ),
            UseCaseItem(
                category_id="protocols", option_id="fcp-scsi", qty=1,
                rationale="The open-systems servers, on a separate logical switch.",
            ),
            UseCaseItem(
                category_id="control", option_id="fabric-os", qty=2,
                rationale="Virtual Fabrics divide each chassis; firmware activates without interrupting I/O.",
            ),
            UseCaseItem(
                category_id="zoning", option_id="default-no-access", qty=2,
                rationale="A new server reaches nothing until someone zones it.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-redundant", qty=8,
                rationale="Four supplies per director for 2+2, each pair on its own feed.",
            ),
        ],
        outcomes=[
            Stat(label="Fabrics", value="2, sharing nothing"),
            Stat(label="Device ports at start", value="576 (2 x 6 x 48), illustrative"),
            Stat(label="Frames delivered outside a zone", value="0, by enforcement"),
        ],
    ),
    UseCase(
        id="all-flash-nvme",
        title="An all-flash estate moving to NVMe without a new network",
        summary=(
            "PowerStore appliances and their hosts change protocol from "
            "SCSI to NVMe over the same ports, cables and zones."
        ),
        narrative=[
            (
                "A software company has replaced its disk arrays with "
                "all-flash PowerStore appliances and found that the "
                "network, not the flash, now sets its latency. Its hosts "
                "still speak SCSI, a protocol designed around spinning "
                "disks. NVMe over Fibre Channel carries the flash-native "
                "command set on the same fabric."
            ),
            (
                "The change is made host by host. Both protocols use the "
                "same fabric login, the same name server and the same "
                "zoning, and both can run on one port at once, so nothing "
                "is recabled and no zone is rewritten. Dell claims a 50% "
                "latency reduction for this director over the previous "
                "generation and quotes 460 nanoseconds port to port on one "
                "blade; both are Dell's figures."
            ),
            (
                "Two 4-slot directors are enough. The second lesson of the "
                "trace matters more here than anywhere: fast flash makes "
                "slow hosts visible, and one host that drains slowly can "
                "stall every other host sharing its array port."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="ed-dcx7-4b", qty=2,
                rationale="Fabric A and fabric B; 192 ports each at 64 Gb/s is ample.",
            ),
            UseCaseItem(
                category_id="port-blades", option_id="blade-64g-48", qty=6,
                rationale="Three blades per director; hosts at 32 Gb/s and array ports at 64 Gb/s share them.",
            ),
            UseCaseItem(
                category_id="protocols", option_id="fc-nvme", qty=1,
                rationale="The target protocol, enabled per host as each is ready.",
            ),
            UseCaseItem(
                category_id="protocols", option_id="fcp-scsi", qty=1,
                rationale="Runs beside NVMe on the same ports during the change.",
            ),
            UseCaseItem(
                category_id="zoning", option_id="peer-zoning", qty=1,
                rationale="One peer zone per array port keeps the zone set small as hosts are added.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="fpi-monitoring", qty=2,
                rationale="Names the slow host instead of the hosts waiting behind it.",
            ),
            UseCaseItem(
                category_id="management", option_id="sannav", qty=1,
                rationale="One view of both fabrics.",
            ),
        ],
        outcomes=[
            Stat(label="Recabling for the protocol change", value="None"),
            Stat(label="Zones rewritten", value="None"),
            Stat(label="Port-to-port latency (Dell)", value="460 ns on one blade at 64 Gb/s"),
        ],
    ),
    UseCase(
        id="shared-san-slow-drain",
        title="A shared fabric where one bad adapter must not stall everyone",
        summary=(
            "Hundreds of tenants' hosts share a few array ports; "
            "monitoring and quarantine keep one slow device's waiting from "
            "spreading."
        ),
        narrative=[
            (
                "A hosting provider attaches several hundred customer "
                "servers to a small number of array ports. Zoning keeps "
                "the customers out of each other's storage. It does "
                "nothing about a shared port's credits: when one server's "
                "adapter starts taking frames slowly, the frames queued "
                "for it hold buffers that every other server on that array "
                "port needs, and their I/O stalls though nothing of theirs "
                "is broken."
            ),
            (
                "The provider's design assumes this will happen. Fabric "
                "Performance Impact monitoring watches every port for time "
                "spent without credit, and slow-drain device quarantine "
                "moves the offender's traffic onto a low-priority virtual "
                "channel. The slow server stays slow until its adapter or "
                "driver is repaired; its neighbours stop paying for it. "
                "Steps 9 and 10 of the trace are this sequence, with "
                "illustrative rates."
            ),
            (
                "Directors are joined to edge switches with trunked "
                "inter-switch links so that the congestion controls work "
                "across the whole fabric and not only inside one chassis."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="ed-dcx7-8b", qty=2,
                rationale="A core director per fabric.",
            ),
            UseCaseItem(
                category_id="port-blades", option_id="blade-64g-64", qty=8,
                rationale="Four 64-port blades per director for density at the core.",
            ),
            UseCaseItem(
                category_id="core-routing", option_id="isl-trunking", qty=16,
                rationale="Trunks of eight links from each core to its edge switches.",
            ),
            UseCaseItem(
                category_id="zoning", option_id="wwn-zoning", qty=1,
                rationale="One initiator per zone: tenants share array ports and no zone.",
            ),
            UseCaseItem(
                category_id="flow-control", option_id="bb-credit", qty=1,
                rationale="The rule that makes the fabric lossless and makes slow drain possible.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="fpi-monitoring", qty=2,
                rationale="Finds the port that is starving others of credit.",
            ),
            UseCaseItem(
                category_id="congestion", option_id="slow-drain-quarantine", qty=2,
                rationale="Contains the slow device automatically while a person is found to fix it.",
            ),
            UseCaseItem(
                category_id="management", option_id="fabric-security", qty=1,
                rationale="Binds each tenant's WWN to its port, since a WWN can be forged.",
            ),
        ],
        outcomes=[
            Stat(label="Tenant-to-tenant reachability", value="None: no shared zone"),
            Stat(label="Frames sent without a credit", value="0, by construction"),
            Stat(label="Victim stall after quarantine", value="0 in the trace (illustrative)"),
        ],
    ),
]
