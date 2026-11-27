"""Use-case build sheets for the MX7000 narrative twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three deployments are representative, not
reports of named customers; quantities and outcomes are illustrative
arithmetic."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="swap-without-tickets",
        title="A failed host replaced without the network or storage teams",
        summary=(
            "A virtualization estate boots every sled from the SAN and "
            "attaches a profile to every slot. A hardware failure becomes "
            "one part swap and no change requests."
        ),
        narrative=[
            (
                "An operations team runs its hypervisor hosts in MX7000 "
                "chassis. Network switching belongs to one team, storage "
                "to another, and each keeps its own change process. In a "
                "rack of ordinary servers a replaced host arrives with new "
                "MAC addresses and new WWPNs, so the swap waits on two "
                "other teams: one to update port security or address "
                "reservations, one to rezone the fabric and edit the "
                "array's host entry."
            ),
            (
                "Here the addresses belong to the slots. Every slot has a "
                "profile with identities from a pool the other teams were "
                "given once, at installation. The trace is the whole "
                "procedure: the sled fails, the hypervisor cluster "
                "restarts its virtual machines on the surviving hosts, a "
                "technician swaps the sled, and the replacement boots the "
                "old host's volume and rejoins the cluster under the old "
                "host's addresses. The cluster's part, restarting the "
                "virtual machines, is software on the sleds and not "
                "something the chassis does."
            ),
            (
                "What the team gives up is flexibility of placement. A "
                "slot profile means a sled moved to another slot becomes "
                "that slot's server. They accept it, because their sleds "
                "are interchangeable and their slots are what the "
                "documentation names."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="mx7000", qty=1,
                rationale="Eight bays; the trace draws four.",
            ),
            UseCaseItem(
                category_id="compute-sled", option_id="mx760c", qty=8,
                rationale="Identical sleds, so any spare fits any slot's profile.",
            ),
            UseCaseItem(
                category_id="mezzanine", option_id="mezz-ethernet", qty=8,
                rationale="One dual-port card per sled on Fabric A.",
            ),
            UseCaseItem(
                category_id="mezzanine", option_id="mezz-fc", qty=8,
                rationale="One dual-port Fibre Channel card per sled for SAN boot.",
            ),
            UseCaseItem(
                category_id="ethernet-iom", option_id="mx9116n", qty=2,
                rationale="A redundant SmartFabric pair in A1 and A2.",
            ),
            UseCaseItem(
                category_id="storage-iom", option_id="mxg610s", qty=2,
                rationale="A redundant Fibre Channel pair in C1 and C2.",
            ),
            UseCaseItem(
                category_id="profiles", option_id="slot-profile", qty=8,
                rationale="One per slot: the slot owns the settings and the addresses.",
            ),
            UseCaseItem(
                category_id="profiles", option_id="identity-pool", qty=1,
                rationale="Ranges handed to the network and storage teams once.",
            ),
            UseCaseItem(
                category_id="profiles", option_id="quick-deploy", qty=1,
                rationale="The replacement's iDRAC answers at the slot's address.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-san", qty=8,
                rationale="No operating system on the sled, so nothing to move.",
            ),
        ],
        outcomes=[
            Stat(label="Change requests to other teams per sled swap", value="0"),
            Stat(label="Settings re-entered", value="0"),
            Stat(label="Hands-on actions", value="2 (pull, insert)"),
            Stat(label="Fault to service in the trace", value="About 34 minutes (illustrative)"),
        ],
    ),
    UseCase(
        id="growing-across-chassis",
        title="A private cloud that grows a chassis at a time",
        summary=(
            "Two switches serve several chassis through expander modules, "
            "and one console holds the templates and pools for all of "
            "them."
        ),
        narrative=[
            (
                "A platform team starts with two chassis and expects to "
                "reach six. Buying a pair of switches for every chassis "
                "would triple the number of devices the network team "
                "manages. The MX answer is a Scalable Fabric: the first "
                "two chassis each carry one MX9116n Fabric Switching "
                "Engine, and every other Fabric A slot, in those chassis "
                "and in each one added later, carries an MX7116n Fabric "
                "Expander Module cabled back to the engines. Dell "
                "documents the arrangement for up to ten chassis."
            ),
            (
                "The chassis are joined into one management group, so "
                "the template, the identity pool and the slot profiles "
                "are defined once. Adding a chassis is then mostly "
                "attaching profiles to eight more slots. The expander "
                "modules meet the sleds the same direct way a switch "
                "does, with no midplane, which is why the same sled and "
                "the same mezzanine card work in either kind of chassis."
            ),
            (
                "The honest limit is that the fabric's two engines are "
                "now shared by every chassis that depends on them. The "
                "team places them in different chassis, as Dell's guide "
                "recommends, so that losing a chassis does not take both."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="mx7000", qty=6,
                rationale="The planned end state.",
            ),
            UseCaseItem(
                category_id="compute-sled", option_id="mx760c", qty=48,
                rationale="Eight per chassis.",
            ),
            UseCaseItem(
                category_id="mezzanine", option_id="mezz-ethernet", qty=48,
                rationale="One per sled on Fabric A.",
            ),
            UseCaseItem(
                category_id="ethernet-iom", option_id="mx9116n", qty=2,
                rationale="One in chassis 1, one in chassis 2.",
            ),
            UseCaseItem(
                category_id="ethernet-iom", option_id="mx7116n", qty=10,
                rationale="Every other Fabric A slot: two per chassis less the two engines.",
            ),
            UseCaseItem(
                category_id="management", option_id="mcm-group", qty=1,
                rationale="One console, one set of templates and pools.",
            ),
            UseCaseItem(
                category_id="profiles", option_id="slot-profile", qty=48,
                rationale="Every slot in every chassis.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-local", qty=48,
                rationale="Hypervisor on local boot drives; the cluster rebuilds a replaced host.",
            ),
        ],
        outcomes=[
            Stat(label="Switches to manage for six chassis", value="2 (against 12 with a pair per chassis)"),
            Stat(label="Consoles", value="1"),
            Stat(label="Chassis documented per Scalable Fabric", value="Up to 10 (Dell)"),
        ],
    ),
    UseCase(
        id="database-with-local-state",
        title="A four-socket database sled, where the profile is not the whole server",
        summary=(
            "A large database runs on a double-width sled with drives in a "
            "storage sled. A swap restores its settings and addresses; the "
            "data never left the chassis."
        ),
        narrative=[
            (
                "A database team runs one large instance on an MX840c, "
                "the four-socket sled that takes two bays. Its data sits "
                "on SAS drives in an MX5016s storage sled in the next "
                "bay, mapped to the database sled through SAS switch "
                "modules in Fabric C. The operating system is on the "
                "sled's own boot drives."
            ),
            (
                "A slot profile still earns its place. If the sled fails, "
                "the replacement gets its BIOS settings, its boot order "
                "and its Ethernet addresses from the slot, so clients, "
                "firewall rules and monitoring find the database host "
                "where it was. The data drives were never in the failed "
                "sled: they are in the storage sled, and their assignment "
                "is a chassis setting. This twin has not found Dell's "
                "statement of whether that assignment follows the slot "
                "on a swap, so it claims only that the drives stay put."
            ),
            (
                "What does not come back by itself is the operating "
                "system on the dead sled's boot drives. The technician "
                "moves those drives to the new sled as part of the swap. "
                "That is a third hands-on action the trace's stateless "
                "build did not need, and it is the reason the trace's "
                "counters are stated for a boot-from-SAN build."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="mx7000", qty=1,
                rationale="Two bays for the database sled, one for its drives.",
            ),
            UseCaseItem(
                category_id="compute-sled", option_id="mx840c", qty=1,
                rationale="Four sockets and 48 memory slots for one large instance.",
            ),
            UseCaseItem(
                category_id="storage-sled", option_id="mx5016s", qty=1,
                rationale="Sixteen SAS drives that stay in the chassis when the compute sled is pulled.",
            ),
            UseCaseItem(
                category_id="mezzanine", option_id="mezz-sas", qty=2,
                rationale="The double-width sled has two storage mezzanine positions.",
            ),
            UseCaseItem(
                category_id="storage-iom", option_id="mx5000s", qty=2,
                rationale="A redundant SAS switch pair in Fabric C.",
            ),
            UseCaseItem(
                category_id="ethernet-iom", option_id="mx5108n", qty=2,
                rationale="A single-chassis switch pair is enough.",
            ),
            UseCaseItem(
                category_id="profiles", option_id="slot-profile", qty=1,
                rationale="Settings and Ethernet addresses return on a swap.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-local", qty=1,
                rationale="Boot drives on the sled: moved by hand on a swap.",
            ),
        ],
        outcomes=[
            Stat(label="Data drives moved on a sled swap", value="0"),
            Stat(label="Boot drives moved on a sled swap", value="The sled's own, by hand"),
            Stat(label="Addresses changed", value="0"),
        ],
    ),
]
