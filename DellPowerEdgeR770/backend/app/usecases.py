"""Use cases for the PowerEdge R770 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="virtualization-refresh",
        title="Replacing a row of R760 virtualization hosts",
        summary=(
            "The ordinary job this server is bought for, and what changes "
            "for the people who run it."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Most R770s will replace an older two-socket server running "
                        "virtual machines. The arithmetic is consolidation: a "
                        "Xeon 6 processor has up to 86 P-cores where the R760's "
                        "generation topped out lower, so fewer hosts carry the same "
                        "load. Each host here gets two P-core processors, 16 memory "
                        "modules so every channel runs at full speed, and a small "
                        "set of NVMe drives, with the operating system on the BOSS "
                        "mirror."
                    ),
                    novice=(
                        "Most R770s will take the place of an older "
                        "server with two processors that runs virtual "
                        "machines. A virtual machine is a pretend "
                        "computer, and one real server runs many of them "
                        "at once. The sum that justifies the purchase is "
                        "consolidation, which means doing the same work "
                        "on fewer machines. A Xeon 6 processor has up to "
                        "86 P-cores, the large fast kind, and the "
                        "generation of processors in the older R760 had "
                        "fewer. So fewer servers can carry the same load. "
                        "In this example each server gets two P-core "
                        "processors. It gets 16 memory modules, one for "
                        "every memory channel, so that all the memory "
                        "runs at its top speed. It gets a small number of "
                        "NVMe drives, and the operating system sits on "
                        "the BOSS module's pair of mirrored drives."
                    ),
                    expert=(
                        "Most R770s replace an older two-socket "
                        "virtualization host. The case is consolidation: "
                        "up to 86 P-cores per Xeon 6, more than the R760 "
                        "generation, so fewer hosts. Per host: two P-core "
                        "processors, 16 DIMMs (one per channel, full "
                        "speed), a small NVMe set, OS on the BOSS mirror."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "What the operations team notices is iDRAC10. The "
                        "management controller is now a card, the DC-SCM, with a "
                        "new chip and software based on OpenBMC, though Dell says "
                        "it builds on iDRAC9 and keeps the Redfish API and RACADM "
                        "command line the team's scripts already use. One habit "
                        "carries over unchanged: after AC is applied, the host "
                        "cannot be powered on until iDRAC has booted. The trace "
                        "shows why that wait exists and what is checked during it."
                    ),
                    novice=(
                        "The people who run the servers will notice "
                        "iDRAC10 most. iDRAC is the small computer inside "
                        "the server that manages it. It is now on a card "
                        "of its own, the DC-SCM, with a new chip and "
                        "software based on the open-source OpenBMC "
                        "project. Dell says it builds on the earlier "
                        "iDRAC9 and keeps the two things the team's "
                        "scripts already depend on: the Redfish interface "
                        "for programs, and the RACADM command line. One "
                        "habit stays exactly as it was. After the server "
                        "is plugged in, it cannot be switched on until "
                        "iDRAC has finished starting up. The trace shows "
                        "why that wait is there and what gets checked "
                        "while it lasts."
                    ),
                    expert=(
                        "Operations will notice iDRAC10: the BMC is now "
                        "the DC-SCM card, new silicon, OpenBMC-based, "
                        "though Dell says it builds on iDRAC9 and keeps "
                        "Redfish and RACADM. Unchanged: after AC, no host "
                        "power-on until iDRAC has booted. The trace shows "
                        "what that wait checks."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Memory training is the other wait, and the build affects "
                        "it: sixteen modules train faster than thirty-two. Neither "
                        "wait matters to a host that reboots twice a year, but both "
                        "matter to anyone planning a maintenance window for a row "
                        "of them."
                    ),
                    novice=(
                        "There is a second wait, called memory training. "
                        "Each time the server starts, it tests and tunes "
                        "every memory module, and how long that takes "
                        "depends on how many are fitted. Sixteen modules "
                        "train faster than thirty-two. A server that "
                        "restarts twice a year will never miss those "
                        "minutes. A person planning a maintenance window, "
                        "the agreed time for restarting a whole row of "
                        "servers, has to count both waits."
                    ),
                    expert=(
                        "Memory training is the other wait, and it scales "
                        "with the build: sixteen modules train faster "
                        "than thirty-two. Irrelevant per host, material "
                        "when planning a maintenance window for a row."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="rear-io", qty=12,
                rationale="Twelve hosts; the hall is already cabled at the rear.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon6-p", qty=24,
                rationale="Two per host. Hypervisor licences count cores, so fast cores earn their cost.",
            ),
            UseCaseItem(
                category_id="memory", option_id="ddr5-rdimm", qty=192,
                rationale="Sixteen per host, one per channel, for full memory speed.",
            ),
            UseCaseItem(
                category_id="drives", option_id="e3s-partial", qty=12,
                rationale="Eight E3.S drives per host for a hyperconverged or cache tier.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1-dcmhs", qty=12,
                rationale="The hypervisor on its own mirrored pair.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp-nic-25g", qty=12,
                rationale="Four 25 GbE ports: two for workloads, two for storage and migration.",
            ),
            UseCaseItem(
                category_id="idrac-licence", option_id="idrac-enterprise", qty=12,
                rationale="Remote console and virtual media for lights-out operation.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-1500-titanium", qty=24,
                rationale="Two per host, redundant.",
            ),
        ],
        outcomes=[
            Stat(label="Cores per host", value="Up to 172 P-cores (2 x 86)"),
            Stat(label="Wait after AC before power-on", value="iDRAC10 boot, about a minute (illustrative)"),
            Stat(label="Scripts to rewrite", value="Few, if they use Redfish or RACADM (Dell's claim of continuity)"),
        ],
    ),
    UseCase(
        id="cold-aisle-service",
        title="A contained hot aisle nobody wants to work in",
        summary=(
            "Front I/O moves every cable and card to the cold side of the "
            "rack."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A colocation hall with hot-aisle containment keeps its "
                        "exhaust air sealed behind the racks. That is efficient, "
                        "and it makes the back of a rack an unpleasant place to "
                        "trace a network cable: it can be 40 °C or more. The "
                        "R770's front-I/O configuration puts the OCP network "
                        "cards, the management port and a serial port on the "
                        "front face, so a technician can do everything except "
                        "swap a power supply from the cold aisle."
                    ),
                    novice=(
                        "A colocation hall is a building where many "
                        "companies rent rack space. Many such halls use "
                        "hot-aisle containment: the hot air that servers "
                        "blow out is sealed in behind the racks so it "
                        "cannot mix with the cool air. That saves energy. "
                        "It also makes the back of a rack a miserable "
                        "place to follow a network cable by hand, because "
                        "it can be 40 °C or more there. The front-I/O "
                        "version of the R770 puts the OCP network cards, "
                        "the management port and a serial port on the "
                        "front of the server. A technician can then do "
                        "every job from the cold aisle, the cool side, "
                        "except replacing a power supply."
                    ),
                    expert=(
                        "Hot-aisle containment makes the rear of a rack "
                        "40 °C or more. The front-I/O R770 puts the OCP "
                        "NICs, the management port and a serial port on "
                        "the front, so everything except a PSU swap is "
                        "done from the cold aisle."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The cost is drive bays, since the front face now shares "
                        "its space, and about 13 mm of depth. For hosts that boot "
                        "from the BOSS mirror and keep their data on a storage "
                        "array, that is an easy trade."
                    ),
                    novice=(
                        "The price is paid in two ways. The front of the "
                        "server now has to share its space, so there are "
                        "fewer drive bays, and the server is about 13 mm "
                        "deeper. Some servers start from the BOSS "
                        "module's mirrored drives and keep their data on "
                        "a separate storage system. For those, giving up "
                        "drive bays costs little."
                    ),
                    expert=(
                        "Cost: fewer drive bays and about 13 mm of depth. "
                        "An easy trade for hosts that boot from BOSS and "
                        "keep data on an array."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "This is the use case that shows what the modular "
                        "construction is for. The management controller is a card "
                        "with a standard connector, the network cards are standard "
                        "OCP modules, and risers reach the board over M-XIO cables. "
                        "Moving them to the other end of the chassis is a matter "
                        "of arrangement. Dell does not publish how many parts the "
                        "front and rear builds share, so the twin claims the "
                        "principle and not a count."
                    ),
                    novice=(
                        "This example shows what building the server from "
                        "modules is good for. The management controller "
                        "is a card with a standard connector. The network "
                        "cards are standard OCP modules. The risers, the "
                        "carriers for add-in cards, reach the main board "
                        "over M-XIO cables. Moving all of these to the "
                        "other end of the case is then mostly a question "
                        "of where to put them, not of designing a new "
                        "server. Dell does not say how many parts the "
                        "front and rear versions share. So the twin "
                        "states the principle and does not give a count."
                    ),
                    expert=(
                        "What modularity buys: the BMC is a "
                        "standard-connector card, the NICs are OCP "
                        "modules, the risers reach the HPM over M-XIO, so "
                        "relocating them is arrangement. Dell publishes "
                        "no shared-parts count; the twin claims the "
                        "principle only."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="chassis", option_id="front-io", qty=20,
                rationale="Every cable and card serviceable from the cold aisle.",
            ),
            UseCaseItem(
                category_id="management-module", option_id="dc-scm-idrac10", qty=20,
                rationale="The management port moves to the front with the card that provides it.",
            ),
            UseCaseItem(
                category_id="processors", option_id="xeon6-e", qty=40,
                rationale="Dense, efficient cores for a web and microservice tier.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp-nic-25g", qty=20,
                rationale="On the front riser, cabled in the cold aisle.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boss-n1-dcmhs", qty=20,
                rationale="Boot locally; data lives on the array.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="fans-silver", qty=20,
                rationale="E-core processors and few drives do not need Gold fans.",
            ),
        ],
        outcomes=[
            Stat(label="Service tasks needing the hot aisle", value="Power supplies only"),
            Stat(label="Extra depth", value="About 13 mm (815 vs 802 mm)"),
            Stat(label="Cost", value="Fewer front drive bays"),
        ],
    ),
    UseCase(
        id="verified-supply-chain",
        title="A server that must prove what it is made of",
        summary=(
            "For a regulated buyer, the question is whether the machine "
            "that arrived is the machine that was built."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A bank or a government agency taking delivery of a server "
                        "has to assume that it could have been opened in transit. "
                        "Two features answer that. Secured Component Verification "
                        "compares the fitted parts against a certificate Dell "
                        "signed at the factory. The hardware root of trust checks, "
                        "at every start, that the management firmware and the "
                        "host's BIOS carry valid signatures."
                    ),
                    novice=(
                        "When a bank or a government agency takes "
                        "delivery of a server, it has to assume someone "
                        "could have opened the box on the way. Two "
                        "features deal with that. The first is Secured "
                        "Component Verification. At the factory Dell "
                        "signs a certificate listing every part in the "
                        "server, and on arrival the parts actually fitted "
                        "are compared with that list. The second is the "
                        "hardware root of trust, a key fixed in a chip. "
                        "Every time the server starts, it is used to "
                        "check that the management firmware and the BIOS, "
                        "the server's start-up firmware, carry valid "
                        "signatures and so have not been altered."
                    ),
                    expert=(
                        "A regulated buyer assumes transit tampering. "
                        "Secured Component Verification compares fitted "
                        "parts against Dell's factory-signed certificate; "
                        "the hardware root of trust checks the management "
                        "firmware and BIOS signatures at every start."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The modular construction changes where that checking "
                        "happens. The root of trust, the management controller "
                        "and, by Dell's account, the BIOS all live on the DC-SCM. "
                        "The host processor module holds processors and memory. So "
                        "the module that verifies is physically separate from the "
                        "module that runs the workload, and in this twin's trace "
                        "it finishes verifying before the host draws its first "
                        "watt. The hero counter, watts drawn by an unverified "
                        "host, is zero on every step."
                    ),
                    novice=(
                        "Building the server from modules changes where "
                        "that checking is done. The root of trust, the "
                        "management controller and, according to Dell, "
                        "the BIOS are all on one card, the DC-SCM. The "
                        "main board, called the host processor module, "
                        "holds the processors and the memory. So the part "
                        "that does the checking is a physically separate "
                        "piece from the part that does the customer's "
                        "work. In this twin's trace the checking is "
                        "finished before the main board draws its first "
                        "watt of power. The large counter on the page "
                        "shows the watts drawn by a server that has not "
                        "yet been checked. It reads zero at every step."
                    ),
                    expert=(
                        "Modularity moves the check. Root of trust, BMC "
                        "and (per Dell) BIOS sit on the DC-SCM; the HPM "
                        "holds processors and memory. The verifier is "
                        "physically separate from the workload module and "
                        "finishes before the host draws a watt. Hero "
                        "counter, watts drawn by an unverified host: zero "
                        "on every step."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Modularity also raises the stakes. A server made of "
                        "swappable modules is a server whose modules can be "
                        "swapped by the wrong person. That is why the inventory "
                        "step matters, and why Dell supports only validated parts "
                        "despite the standard connectors."
                    ),
                    novice=(
                        "Modules also make the risk bigger. If a server "
                        "is made of parts that are easy to swap, then the "
                        "wrong person can swap them easily too. That is "
                        "why the step where the management card lists "
                        "every module it finds matters. It is also why "
                        "Dell supports only parts it has tested, even "
                        "though the connectors are standard."
                    ),
                    expert=(
                        "Swappable modules can be swapped by the wrong "
                        "person. Hence the inventory step, and hence "
                        "validated parts only despite standard "
                        "connectors."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="security", option_id="root-of-trust", qty=1,
                rationale="Built in: every firmware stage is checked against a key in silicon.",
            ),
            UseCaseItem(
                category_id="security", option_id="scv", qty=1,
                rationale="Proves on arrival that the fitted parts match the factory record.",
            ),
            UseCaseItem(
                category_id="idrac-licence", option_id="idrac-datacenter", qty=1,
                rationale="Includes SCV and key management, and adds telemetry for audit.",
            ),
            UseCaseItem(
                category_id="management-module", option_id="dc-scm-idrac10", qty=1,
                rationale="Where the root of trust and the BIOS image live.",
            ),
            UseCaseItem(
                category_id="hpm", option_id="hpm-xeon6", qty=1,
                rationale="Processors and memory only; it starts when the DC-SCM allows it.",
            ),
            UseCaseItem(
                category_id="drives", option_id="e3s-40", qty=1,
                rationale="Self-encrypting NVMe, with keys held by an external key manager.",
            ),
        ],
        outcomes=[
            Stat(label="Watts drawn by an unverified host", value="0, on every step of the trace"),
            Stat(label="Modules identified before power-on", value="15 (this twin's illustration)"),
            Stat(label="Verifier and workload", value="On separate modules"),
        ],
    ),
]
