"""Use-case build sheets for the co-packaged-optics switch twin — backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The first use case is sourced from
Lambda's own post; the other two are representative, and say so."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="lambda-gb300",
        title="Lambda: Q3450-LD beside GB300 NVL72 racks",
        summary=(
            "Sourced. Lambda's own sizing: 216 co-packaged switches for "
            "10,368 GPUs free 658 kW of network power."
        ),
        narrative=[
            L(
                standard=(
                    "Lambda, a GPU cloud provider, published a teardown of an "
                    "early Q3450-LD in June 2026 and reported it installed in a "
                    "rack-scale deployment beside NVIDIA GB300 NVL72 racks. Its "
                    "post gives the whole-switch figures this twin quotes: "
                    "3.95 kW against 7.0 kW for a standard switch, 3.05 kW "
                    "saved per switch."
                ),
                novice=(
                    "Lambda is a company that rents out graphics processors "
                    "over the internet. In June 2026 it published a report of "
                    "taking apart an early Q3450-LD, and said the switch was "
                    "installed beside racks of NVIDIA's GB300 systems. "
                    "Lambda's report is where this twin gets its power figures "
                    "for the whole switch: 3.95 kilowatts, where an ordinary "
                    "switch uses 7.0. That is 3.05 kilowatts saved for each "
                    "switch."
                ),
                expert=(
                    "Lambda's June 2026 teardown of an early Q3450-LD, "
                    "deployed beside GB300 NVL72 racks, is the source of the "
                    "whole-switch figures: 3.95 kW against 7.0 kW, 3.05 kW "
                    "saved."
                ),
            ),
            L(
                standard=(
                    "Lambda scales that up in a table. At 10,368 GPUs the "
                    "fabric needs 216 switches and frees 658 kW, which Lambda "
                    "prices as power for 470 more GPUs. The transceiver count "
                    "is the twin's arithmetic on top: 72 modules per switch "
                    "that are never bought, 15,552 across 216 switches, "
                    "counting the switch ends only."
                ),
                novice=(
                    "Lambda then works out what that means for a large system. "
                    "For 10,368 graphics processors the network needs 216 "
                    "switches. Together they save 658 kilowatts, which Lambda "
                    "says is enough to power 470 more graphics processors. The "
                    "count of plug-in modules is this twin's own arithmetic on "
                    "top of Lambda's. Each switch avoids buying 72 modules, "
                    "which is 15,552 across 216 switches. That counts only the "
                    "switch end of each link."
                ),
                expert=(
                    "Lambda's table: 216 switches for 10,368 GPUs free 658 kW, "
                    "priced as 470 more GPUs. The twin's arithmetic on top: 72 "
                    "modules per switch never bought, 15,552 in all, switch "
                    "ends only."
                ),
            ),
            (
                "In November 2026 Lambda and NVIDIA announced the switches "
                "running production work across more than 10,000 Blackwell "
                "Ultra GPUs at Lambda's Quebec campus, as GCN reports the "
                "SC26 announcement; the reports give no switch count. "
                "Lambda's stated median optics temperature there is 36 °C "
                "against 51 °C for pluggables."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="q3450-ld", qty=216,
                rationale="Lambda's switch count for 10,368 GB300 NVL72 GPUs.",
            ),
            UseCaseItem(
                category_id="optical-engine", option_id="osa-socketed", qty=5184,
                rationale="24 sub-assemblies per switch (twin's multiplication).",
            ),
            UseCaseItem(
                category_id="laser-source", option_id="els-module", qty=3888,
                rationale="18 laser modules per switch; the replaceable laser units, swapped through NVIDIA service.",
            ),
            UseCaseItem(
                category_id="cooling-power", option_id="liquid-loop", qty=216,
                rationale="The switches share the liquid loop of the GPU racks.",
            ),
            UseCaseItem(
                category_id="cooling-power", option_id="busbar-48v", qty=216,
                rationale="48 V busbar feed, per Lambda's teardown.",
            ),
            UseCaseItem(
                category_id="far-end", option_id="host-pluggable", qty=1,
                rationale="Server-facing links keep a transceiver at the adapter.",
            ),
        ],
        outcomes=[
            Stat(label="Network power freed (Lambda)", value="658 kW at 216 switches"),
            Stat(label="Per switch (Lambda)", value="3.95 kW, against 7.0 kW"),
            Stat(label="Switch-end transceivers not bought (twin)", value="15,552"),
            Stat(label="Basis", value="Sourced: Lambda blog, June 1, 2026; November 2026 scale from GCN's report"),
        ],
    ),
    UseCase(
        id="spine-tier",
        title="A spine tier with no transceivers at either end",
        summary=(
            "Representative. Where both ends of a link are co-packaged "
            "switches, the link has no module at all."
        ),
        narrative=[
            L(
                standard=(
                    "Take an InfiniBand fabric of 100 switches, the second row "
                    "of Lambda's sizing table: 4,608 GPUs, 305 kW freed by "
                    "Lambda's figures. In a two-tier fabric every spine port "
                    "and half of every leaf port faces another switch. With "
                    "co-packaged switches on both sides those links are fibre "
                    "from package to package."
                ),
                novice=(
                    "Take a network of 100 of these switches, which is the "
                    "second row of Lambda's sizing table. Large networks are "
                    "usually built in two layers. Leaf switches connect to the "
                    "servers. Spine switches connect the leaves to one "
                    "another. Every port on a spine faces another switch, and "
                    "so does half the ports on every leaf. When the switches "
                    "at both ends have their optics beside the chip, those "
                    "links are plain fibre from one chip package to the other, "
                    "with no plug-in module anywhere."
                ),
                expert=(
                    "100 switches, the second row of Lambda's table: 4,608 "
                    "GPUs, 305 kW freed. In two tiers every spine port and "
                    "half of every leaf's faces a switch; CPO at both ends "
                    "makes those links fibre from package to package."
                ),
            ),
            L(
                standard=(
                    "The numbers below are the twin's arithmetic, not a "
                    "deployment: 100 switches at 72 modules each is 7,200 "
                    "modules a pluggable build would buy for the switch ends, "
                    "and 100 switches at 18 laser modules is 1,800 replaceable "
                    "laser units in their place. The spares shelf changes "
                    "shape: fewer part types and fewer parts, each one "
                    "covering eight ports."
                ),
                novice=(
                    "The numbers here are this twin's arithmetic and do not "
                    "describe a real installation. A hundred switches of the "
                    "usual kind would need 7,200 plug-in modules for the "
                    "switch ends. A hundred of these have 1,800 replaceable "
                    "laser modules in their place. The shelf of spare parts "
                    "looks different as a result. There are fewer kinds of "
                    "part and fewer parts, and each one covers eight ports."
                ),
                expert=(
                    "Twin's arithmetic, not a deployment: 100 x 72 = 7,200 "
                    "modules a pluggable build buys for the switch ends; 100 x "
                    "18 = 1,800 ELS in their place. Fewer spare types and "
                    "parts, each covering eight ports."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="q3450-ld", qty=100,
                rationale="Leaves and spines alike; the illustrative fabric.",
            ),
            UseCaseItem(
                category_id="far-end", option_id="switch-to-switch", qty=1,
                rationale="Leaf-to-spine links: co-packaged at both ends.",
            ),
            UseCaseItem(
                category_id="faceplate", option_id="mpo-direct", qty=14400,
                rationale="144 MPO ports per switch; cables plug into the switch.",
            ),
            UseCaseItem(
                category_id="service", option_id="els-swap", qty=1800,
                rationale="The laser modules are the faceplate repair that remains.",
            ),
        ],
        outcomes=[
            Stat(label="Switch-end modules not bought (twin)", value="7,200"),
            Stat(label="Laser modules in their place (twin)", value="1,800, eight ports each"),
            Stat(label="Network power freed (Lambda's table)", value="305 kW at 100 switches"),
            Stat(label="Basis", value="Representative; counts are the twin's arithmetic"),
        ],
    ),
    UseCase(
        id="keeps-pluggables",
        title="A site that keeps the faceplate swap",
        summary=(
            "Representative. The honest fork: an operator that chooses "
            "pluggable switches because every optical fault is a "
            "two-port repair."
        ),
        narrative=[
            L(
                standard=(
                    "Not every site should delete the transceiver. A research "
                    "cluster with one small operations team, air-cooled "
                    "network rows and optics bought from several vendors may "
                    "value repair over power. On a pluggable switch every "
                    "optical failure, laser or engine, is one module, two "
                    "ports and a walk to the rack. On a co-packaged switch "
                    "the laser failure is easier to find and reaches eight "
                    "ports, and the engine failure reaches six and takes the "
                    "switch out of service, as this twin models it."
                ),
                novice=(
                    "Not every site should give up the plug-in module. Picture "
                    "a research computing centre with a small team, air-cooled "
                    "network racks and optical parts bought from several "
                    "makers. It may care more about easy repair than about "
                    "saving power. With plug-in modules, any optical failure "
                    "means one module, two ports and a walk to the rack. With "
                    "the optics beside the chip, a failed laser is easier to "
                    "find and takes out eight ports. A failed optical unit "
                    "takes out six and puts the whole switch out of service, "
                    "as this twin models it."
                ),
                expert=(
                    "A small operations team, air-cooled network rows, "
                    "multi-vendor optics: repair may outrank power. Pluggable: "
                    "every optical fault is one module, two ports. CPO: a "
                    "laser fault reaches eight ports, an engine fault six and "
                    "the switch, as this twin models it."
                ),
            ),
            L(
                standard=(
                    "This site buys the Quantum-X800 Q3400-RA, the switch in "
                    "DellQuantumX800/, and pays for it in watts: 2,160 W of "
                    "optics per switch against 648 W by the twin's "
                    "arithmetic on NVIDIA's figures. The co-packaged switches "
                    "are also liquid cooled only, which settles the question "
                    "for a hall with no coolant loop."
                ),
                novice=(
                    "This site buys the switch with plug-in modules, the one "
                    "in this project's DellQuantumX800 twin, and pays for the "
                    "choice in electricity. By this twin's arithmetic on "
                    "NVIDIA's figures, the optics of each switch use 2,160 "
                    "watts, where the co-packaged switch's use 648. There is a "
                    "simpler reason too. The co-packaged switches come only "
                    "with liquid cooling. A building with no coolant loop "
                    "cannot use them."
                ),
                expert=(
                    "It buys the Q3400-RA (DellQuantumX800 twin) and pays in "
                    "watts: 2,160 W of optics per switch against 648 W by the "
                    "twin's arithmetic on NVIDIA's figures. CPO is liquid "
                    "cooled only, which settles it for a hall with no coolant "
                    "loop."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="replaces", option_id="pluggable-dsp", qty=72,
                rationale="72 twin-port modules per switch, each a faceplate spare.",
            ),
            UseCaseItem(
                category_id="far-end", option_id="host-pluggable", qty=1,
                rationale="Pluggable at both ends: one kind of spare everywhere.",
            ),
            UseCaseItem(
                category_id="service", option_id="osa-chassis-service", qty=1,
                rationale="The repair this site is choosing not to take on.",
            ),
        ],
        outcomes=[
            Stat(label="Ports lost per optical fault", value="2, always"),
            Stat(label="Optics power per switch (twin)", value="2,160 W, against 648 W"),
            Stat(label="Cooling", value="Air; the co-packaged models are liquid only"),
            Stat(label="Basis", value="Representative"),
        ],
    ),
]
