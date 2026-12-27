"""Use-case build sheets for the MX7000 narrative twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three deployments are representative, not
reports of named customers; quantities and outcomes are illustrative
arithmetic."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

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
                L(
                    standard=(
                        "An operations team runs its hypervisor hosts in MX7000 "
                        "chassis. Network switching belongs to one team, storage "
                        "to another, and each keeps its own change process. In a "
                        "rack of ordinary servers a replaced host arrives with new "
                        "MAC addresses and new WWPNs, so the swap waits on two "
                        "other teams: one to update port security or address "
                        "reservations, one to rezone the fabric and edit the "
                        "array's host entry."
                    ),
                    novice=(
                        "An operations team runs its hypervisor hosts, the servers that "
                        "carry virtual machines, in MX7000 chassis. The network "
                        "switches belong to one team and the storage to another, and "
                        "each team has its own process for approving changes. In a rack "
                        "of ordinary servers, a replacement server arrives with new "
                        "addresses: new MAC addresses, which the network knows it by, "
                        "and new WWPNs, which the storage knows it by. So the swap has "
                        "to wait for two other teams. One must update the network's "
                        "list of permitted or reserved addresses. The other must change "
                        "the storage network's grouping of devices (its zoning) and "
                        "edit the storage array's entry for that server."
                    ),
                    expert=(
                        "Hypervisor hosts in MX7000 chassis; network and storage belong "
                        "to other teams with their own change processes. With ordinary "
                        "servers a replacement brings new MACs and WWPNs, so the swap "
                        "waits on port security or reservations and on rezoning and the "
                        "array's host entry."
                    ),
                )
            ),
            (
                L(
                    standard=(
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
                    novice=(
                        "Here the addresses belong to the slots, the positions in the "
                        "chassis, and not to the servers. Every slot has a profile, a "
                        "saved configuration, whose addresses come from a pool. The "
                        "other teams were given that pool once, when the system was "
                        "installed. The trace shows the whole procedure. The sled "
                        "fails. The software that groups the hosts together, the "
                        "hypervisor cluster, restarts the virtual machines on the hosts "
                        "that are still running. A technician swaps the sled. The "
                        "replacement starts up from the old host's disk volume and "
                        "rejoins the group under the old host's addresses. Restarting "
                        "the virtual machines is the cluster's job. That is software "
                        "running on the sleds, and the chassis does not do it."
                    ),
                    expert=(
                        "Addresses belong to the slots: each has a profile with "
                        "identities from a pool the other teams received once. The "
                        "trace is the procedure: failure, cluster restart of the VMs on "
                        "survivors, sled swap, and the replacement boots the old "
                        "volume under the old addresses. The VM restart is cluster "
                        "software, not the chassis."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "What the team gives up is flexibility of placement. A "
                        "slot profile means a sled moved to another slot becomes "
                        "that slot's server. They accept it, because their sleds "
                        "are interchangeable and their slots are what the "
                        "documentation names."
                    ),
                    novice=(
                        "The price the team pays is freedom to move sleds around. With "
                        "a profile attached to the slot, a sled moved to another slot "
                        "becomes that slot's server, with that slot's settings and "
                        "addresses. The team accepts this. Their sleds are all alike "
                        "and can stand in for one another, and their documentation "
                        "refers to servers by slot."
                    ),
                    expert=(
                        "The cost is placement flexibility: a moved sled becomes the "
                        "new slot's server. Acceptable here, since sleds are "
                        "interchangeable and the documentation names slots."
                    ),
                )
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
                L(
                    standard=(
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
                    novice=(
                        "A platform team starts with two chassis and expects to grow to "
                        "six. If every chassis had its own pair of network switches, "
                        "the network team would have three times as many devices to "
                        "manage. The MX design avoids this with what Dell calls a "
                        "Scalable Fabric. Each of the first two chassis holds one real "
                        "switch, the MX9116n Fabric Switching Engine. Every other "
                        "Fabric A position, in those two chassis and in each one added "
                        "later, holds an MX7116n Fabric Expander Module. An expander is "
                        "not a switch. It is cabled back to the two engines and passes "
                        "its chassis's connections to them. Dell documents this "
                        "arrangement for up to ten chassis."
                    ),
                    expert=(
                        "Two chassis growing to six. A switch pair per chassis would "
                        "triple the device count, so the team builds a Scalable Fabric: "
                        "one MX9116n FSE in each of the first two chassis and MX7116n "
                        "FEMs in every other Fabric A slot, cabled back to the engines. "
                        "Documented to ten chassis."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The chassis are joined into one management group, so "
                        "the template, the identity pool and the slot profiles "
                        "are defined once. Adding a chassis is then mostly "
                        "attaching profiles to eight more slots. The expander "
                        "modules meet the sleds the same direct way a switch "
                        "does, with no midplane, which is why the same sled and "
                        "the same mezzanine card work in either kind of chassis."
                    ),
                    novice=(
                        "The chassis are linked into one management group, so the "
                        "template (the saved server configuration), the identity pool "
                        "(the stock of addresses) and the slot profiles are defined a "
                        "single time. Adding a chassis then mostly means attaching "
                        "profiles to eight more slots. The expander modules connect to "
                        "the sleds in the same direct way a switch does, with no "
                        "circuit board (midplane) in between. That is why the same "
                        "sled, with the same adapter card at the back, works in a "
                        "chassis with a switch and in a chassis with an expander."
                    ),
                    expert=(
                        "One management group, so template, identity pool and slot "
                        "profiles are defined once; adding a chassis is mostly "
                        "attaching profiles to eight slots. FEMs mate with sleds as "
                        "directly as a switch does, so the same sled and mezzanine card "
                        "work in either chassis."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The honest limit is that the fabric's two engines are "
                        "now shared by every chassis that depends on them. The "
                        "team places them in different chassis, as Dell's guide "
                        "recommends, so that losing a chassis does not take both."
                    ),
                    novice=(
                        "There is a real limit to this design. The two switching "
                        "engines are now shared by every chassis that depends on them, "
                        "so losing both would cut all of those chassis off. The team "
                        "puts the two engines in different chassis, as Dell's guide "
                        "recommends. Then the loss of one whole chassis cannot take "
                        "both engines with it."
                    ),
                    expert=(
                        "The limit: every dependent chassis shares the two engines. "
                        "They go in different chassis, per Dell's guide, so one chassis "
                        "loss does not take both."
                    ),
                )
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
                L(
                    standard=(
                        "A database team runs one large instance on an MX840c, "
                        "the four-socket sled that takes two bays. Its data sits "
                        "on SAS drives in an MX5016s storage sled in the next "
                        "bay, mapped to the database sled through SAS switch "
                        "modules in Fabric C. The operating system is on the "
                        "sled's own boot drives."
                    ),
                    novice=(
                        "A database team runs one large database on an MX840c. That is "
                        "the sled with four processors, and it is wide enough to take "
                        "two bays. The database's data is on SAS drives, a common kind "
                        "of server drive, in an MX5016s storage sled in the next bay. A "
                        "storage sled is a tray that holds only drives. Those drives "
                        "are connected to the database sled through SAS switch modules "
                        "in Fabric C, the chassis's storage connections. The operating "
                        "system is on the database sled's own boot drives."
                    ),
                    expert=(
                        "One large instance on an MX840c (four-socket, double-width). "
                        "Data is on SAS drives in an adjacent MX5016s, mapped through "
                        "Fabric C SAS switches. The OS is on the sled's own boot "
                        "drives."
                    ),
                )
            ),
            (
                L(
                    standard=(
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
                    novice=(
                        "Attaching a profile to the slot is still worth doing here. If "
                        "the sled fails, the replacement gets its BIOS settings (the "
                        "basic hardware settings), the order of devices it tries to "
                        "start from, and its Ethernet addresses from the slot. So the "
                        "programs that use the database, the firewall rules and the "
                        "monitoring all find the database server where it was before. "
                        "The data drives were never inside the failed sled. They are in "
                        "the storage sled, and which server they are assigned to is a "
                        "setting kept by the chassis. This twin has not found a "
                        "statement from Dell on whether that assignment follows the "
                        "slot when a sled is swapped. So it claims only that the drives "
                        "stay where they are."
                    ),
                    expert=(
                        "The slot profile still pays: a replacement gets BIOS settings, "
                        "boot order and Ethernet addresses from the slot, so clients, "
                        "firewall rules and monitoring find the host. Data drives sit "
                        "in the storage sled, assigned by a chassis setting. Whether "
                        "that assignment follows the slot on a swap is not something "
                        "this twin found stated by Dell; it claims only that the drives "
                        "stay put."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "What does not come back by itself is the operating "
                        "system on the dead sled's boot drives. The technician "
                        "moves those drives to the new sled as part of the swap. "
                        "That is a third hands-on action the trace's stateless "
                        "build did not need, and it is the reason the trace's "
                        "counters are stated for a boot-from-SAN build."
                    ),
                    novice=(
                        "One thing does not come back by itself: the operating system, "
                        "which is on the boot drives of the dead sled. The technician "
                        "moves those drives into the new sled as part of the swap. That "
                        "is a third thing done by hand, and the build in the trace, "
                        "which keeps nothing on the sled, did not need it. It is also "
                        "why the trace's counters are stated for a build that starts up "
                        "from the storage network (boot from SAN)."
                    ),
                    expert=(
                        "The OS on the dead sled's boot drives does not return by "
                        "itself; the technician moves the drives. That third hands-on "
                        "action is why the trace's counters are stated for boot from "
                        "SAN."
                    ),
                )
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
