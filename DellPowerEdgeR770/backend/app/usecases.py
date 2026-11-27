"""Use cases for the PowerEdge R770 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds."""

from __future__ import annotations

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
                "Most R770s will replace an older two-socket server running "
                "virtual machines. The arithmetic is consolidation: a "
                "Xeon 6 processor has up to 86 P-cores where the R760's "
                "generation topped out lower, so fewer hosts carry the same "
                "load. Each host here gets two P-core processors, 16 memory "
                "modules so every channel runs at full speed, and a small "
                "set of NVMe drives, with the operating system on the BOSS "
                "mirror."
            ),
            (
                "What the operations team notices is iDRAC10. The "
                "management controller is now a card, the DC-SCM, with a "
                "new chip and software based on OpenBMC, though Dell says "
                "it builds on iDRAC9 and keeps the Redfish API and RACADM "
                "command line the team's scripts already use. One habit "
                "carries over unchanged: after AC is applied, the host "
                "cannot be powered on until iDRAC has booted. The trace "
                "shows why that wait exists and what is checked during it."
            ),
            (
                "Memory training is the other wait, and the build affects "
                "it: sixteen modules train faster than thirty-two. Neither "
                "wait matters to a host that reboots twice a year, but both "
                "matter to anyone planning a maintenance window for a row "
                "of them."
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
                "A colocation hall with hot-aisle containment keeps its "
                "exhaust air sealed behind the racks. That is efficient, "
                "and it makes the back of a rack an unpleasant place to "
                "trace a network cable: it can be 40 °C or more. The "
                "R770's front-I/O configuration puts the OCP network "
                "cards, the management port and a serial port on the "
                "front face, so a technician can do everything except "
                "swap a power supply from the cold aisle."
            ),
            (
                "The cost is drive bays, since the front face now shares "
                "its space, and about 13 mm of depth. For hosts that boot "
                "from the BOSS mirror and keep their data on a storage "
                "array, that is an easy trade."
            ),
            (
                "This is the use case that shows what the modular "
                "construction is for. The management controller is a card "
                "with a standard connector, the network cards are standard "
                "OCP modules, and risers reach the board over M-XIO cables. "
                "Moving them to the other end of the chassis is a matter "
                "of arrangement. Dell does not publish how many parts the "
                "front and rear builds share, so the twin claims the "
                "principle and not a count."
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
                "A bank or a government agency taking delivery of a server "
                "has to assume that it could have been opened in transit. "
                "Two features answer that. Secured Component Verification "
                "compares the fitted parts against a certificate Dell "
                "signed at the factory. The hardware root of trust checks, "
                "at every start, that the management firmware and the "
                "host's BIOS carry valid signatures."
            ),
            (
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
            (
                "Modularity also raises the stakes. A server made of "
                "swappable modules is a server whose modules can be "
                "swapped by the wrong person. That is why the inventory "
                "step matters, and why Dell supports only validated parts "
                "despite the standard connectors."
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
