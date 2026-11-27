"""Use-case build sheets for the co-packaged-optics switch twin — backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The first use case is sourced from
Lambda's own post; the other two are representative, and say so."""

from __future__ import annotations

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
            (
                "Lambda, a GPU cloud provider, published a teardown of an "
                "early Q3450-LD in June 2026 and reported it installed in a "
                "rack-scale deployment beside NVIDIA GB300 NVL72 racks. Its "
                "post gives the whole-switch figures this twin quotes: "
                "3.95 kW against 7.0 kW for a standard switch, 3.05 kW "
                "saved per switch."
            ),
            (
                "Lambda scales that up in a table. At 10,368 GPUs the "
                "fabric needs 216 switches and frees 658 kW, which Lambda "
                "prices as power for 470 more GPUs. The transceiver count "
                "is the twin's arithmetic on top: 72 modules per switch "
                "that are never bought, 15,552 across 216 switches, "
                "counting the switch ends only."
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
            (
                "Take an InfiniBand fabric of 100 switches, the second row "
                "of Lambda's sizing table: 4,608 GPUs, 305 kW freed by "
                "Lambda's figures. In a two-tier fabric every spine port "
                "and half of every leaf port faces another switch. With "
                "co-packaged switches on both sides those links are fibre "
                "from package to package."
            ),
            (
                "The numbers below are the twin's arithmetic, not a "
                "deployment: 100 switches at 72 modules each is 7,200 "
                "modules a pluggable build would buy for the switch ends, "
                "and 100 switches at 18 laser modules is 1,800 replaceable "
                "laser units in their place. The spares shelf changes "
                "shape: fewer part types and fewer parts, each one "
                "covering eight ports."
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
            (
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
            (
                "This site buys the Quantum-X800 Q3400-RA, the switch in "
                "DellQuantumX800/, and pays for it in watts: 2,160 W of "
                "optics per switch against 648 W by the twin's "
                "arithmetic on NVIDIA's figures. The co-packaged switches "
                "are also liquid cooled only, which settles the question "
                "for a hall with no coolant loop."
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
