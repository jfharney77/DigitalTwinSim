"""Component catalog for the NVIDIA co-packaged-optics switch twin — backend
data, not frontend code, exactly like the other twins. Categories map onto
the switch map's regions via ``region_ids`` so the UI can light up where an
option lives. Copy is written for a technically skilled reader new to
co-packaged optics: SerDes, DSP, MPO, ELS and micro-ring modulator are
spelled out on first use. Figures are NVIDIA's, Lambda's or the twin's own
arithmetic (engine.py), and each is labelled as whose it is."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_OSAS = [f"osa-{i}" for i in range(1, 7)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "Three liquid-cooled switches share one idea: optics on the "
            "switch package, lasers in the faceplate, no transceiver cages."
        ),
        limits="One InfiniBand model and two Ethernet models; all use 200 Gb/s lanes and none takes a pluggable transceiver on its 800 Gb/s ports (NVIDIA's manual lists one QSFP112 cage beside them on the SN6810 and four on the SN6800)",
        region_ids=["asic", "other-packages"],
        options=[
            CatalogOption(
                id="q3450-ld",
                name="Quantum-X Photonics Q3450-LD — InfiniBand, 144 × 800 Gb/s",
                summary=(
                    "The model this twin draws: four Quantum-X800 ASICs, "
                    "115.2 Tb/s, 4U, shipping since early 2026."
                ),
                details=(
                    "NVIDIA's first co-packaged-optics switch and the one "
                    "whose internals are published: four ASIC packages, six "
                    "optical sub-assemblies on each, 18 external laser "
                    "sources, 144 MPO connectors. It is the co-packaged "
                    "counterpart of the Quantum-X800 Q3400-RA, the pluggable "
                    "switch in this repo's DellQuantumX800/ twin: same ASIC, "
                    "same 144 ports, and 72 OSFP cages where this one has "
                    "fibre connectors. Lambda received engineering samples "
                    "and was running it in production beside GB300 NVL72 "
                    "racks by June 2026. In November 2026 Lambda and "
                    "NVIDIA announced it running across more than 10,000 "
                    "Blackwell Ultra GPUs at Lambda's Quebec campus (GCN's "
                    "report of the SC26 announcement)."
                ),
            ),
            CatalogOption(
                id="sn6810",
                name="Spectrum-X Photonics SN6810 — Ethernet, 128 × 800 Gb/s",
                summary=(
                    "One Spectrum-6 ASIC, 102.4 Tb/s, 128 ports of 800 Gb/s "
                    "or 512 of 200 Gb/s, liquid cooled."
                ),
                details=(
                    "The single-ASIC Ethernet model. Its multi-chip module "
                    "carries 32 optical engines of 3.2 Tb/s, 512 lanes of "
                    "200 Gb/s, fed by 16 external laser sources (NVIDIA). "
                    "The 512-port cut gives it the same radix as the "
                    "Tomahawk 6 switch in DellPowerSwitchZ9964F/, so the "
                    "two-tier arithmetic of that twin applies here too. "
                    "NVIDIA listed availability for the second half of "
                    "2026; StorageReview reported the platform in full "
                    "production in August 2026. By November 2026 NVIDIA's "
                    "hardware manual lists it as the 2U SN6810-LD with an "
                    "ordering number and 128 MMC-16 fibre connectors; no "
                    "deployment had been described in public by November "
                    "25, 2026."
                ),
            ),
            CatalogOption(
                id="sn6800",
                name="Spectrum-X Photonics SN6800 — Ethernet, 512 × 800 Gb/s",
                summary=(
                    "Four Spectrum-6 ASICs and an internal fibre shuffle: "
                    "409.6 Tb/s, 512 ports of 800 Gb/s or 2,048 of 200 Gb/s."
                ),
                details=(
                    "The quad-ASIC Ethernet model, a 5U chassis with 64 "
                    "external laser sources and 512 MMC-16 fibre "
                    "connectors (NVIDIA's hardware manual, which lists it "
                    "as the SN6800-LD with an ordering number). A fibre "
                    "shuffle inside the chassis "
                    "joins the four ASICs, so links that would be cables "
                    "and transceivers between separate switches are fibre "
                    "inside one box. This is the co-packaged option the "
                    "catalog in DellPowerSwitchSN6000/ refers to; that twin "
                    "is about losslessness under congestion and does not "
                    "follow the light. DellPowerSwitchSN6600/ follows "
                    "liquid-cooled Spectrum-6 switches onto the coolant "
                    "loop; this twin follows the light inside one switch."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optical-engine",
        name="Optical engine",
        blurb=(
            "The part that replaces the transceiver's insides: a silicon "
            "chip beside the ASIC that puts bits on light and takes them off."
        ),
        limits="Fixed by the switch model; not a field option",
        region_ids=_OSAS,
        options=[
            CatalogOption(
                id="osa-socketed",
                name="Quantum-X optical sub-assembly — three 1.6 Tb/s engines, socketed",
                summary=(
                    "Six per ASIC package, 4.8 Tb/s each way, eight lanes of "
                    "200 Gb/s per engine."
                ),
                details=(
                    "Each engine is built on TSMC's COUPE process, which "
                    "stacks the driver electronics on the photonic chip. It "
                    "modulates with micro-ring modulators: rings of silicon "
                    "waveguide a few micrometres across that a small voltage "
                    "tunes on or off the laser's wavelength. Rings are small "
                    "and use little power, and they drift with temperature, "
                    "which is one reason the switch is liquid cooled. An "
                    "engine has eight transmit fibres, eight receive fibres "
                    "and two laser inputs. NVIDIA says the sub-assembly "
                    "connects to the package through a socket."
                ),
            ),
            CatalogOption(
                id="engine-soldered",
                name="Spectrum-X optical engine — 3.2 Tb/s, soldered",
                summary=(
                    "Thirty-two per module, 16 lanes each way, reflowed "
                    "onto the substrate with a detachable fibre connector."
                ),
                details=(
                    "On the Ethernet switches NVIDIA solder-reflows the "
                    "engines directly onto the module substrate and gives "
                    "them a detachable optical connector, a choice it "
                    "describes as supporting automated mass manufacturing. "
                    "A soldered engine cannot be unplugged, so the fibre "
                    "comes off and the engine stays."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="laser-source",
        name="External laser source",
        blurb=(
            "The lasers live in the faceplate, not on the package: shared, "
            "cooler, and replaceable."
        ),
        limits="18 modules on the Q3450-LD, 16 on the SN6810, 64 on the SN6800 (NVIDIA); eight lasers each",
        region_ids=["els-bank", "laser-fiber"],
        options=[
            CatalogOption(
                id="els-module",
                name="ELS module — eight continuous-wave lasers",
                summary=(
                    "One module lights 32 lanes; 18 of them light the whole "
                    "Q3450-LD with 144 lasers."
                ),
                details=(
                    "An ELS (external laser source) holds eight lasers that "
                    "emit steady light with no data on it. Fibre carries "
                    "that light to the optical engines, where it is split "
                    "and modulated. One laser serves four lanes, so the "
                    "switch needs 144 lasers where a pluggable build needs "
                    "576 by the twin's count, the ratio NVIDIA quotes as "
                    "four times fewer. NVIDIA calls the module a "
                    "high-power, field-replaceable unit in its own "
                    "thermally controlled environment. Its hardware manual "
                    "rates all 144 lasers Class 4 and maps each one to a "
                    "single MPO connector, four lanes of 200 Gb/s."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="faceplate",
        name="Faceplate and fibre",
        blurb=(
            "With the conversion done on the package, the faceplate is "
            "passive: fibre connectors, and nothing that draws power."
        ),
        limits="144 MPO connectors on the Q3450-LD; one connector is one 800 Gb/s port",
        region_ids=["mpo", "data-fiber"],
        options=[
            CatalogOption(
                id="mpo-direct",
                name="Direct MPO ports",
                summary=(
                    "Four fibre pairs per connector, 576 lanes in 144 "
                    "connectors."
                ),
                details=(
                    "MPO (multi-fibre push-on) joins a ribbon of fibres in "
                    "one connector. Each port is four lanes of 200 Gb/s in "
                    "each direction on parallel single-mode fibre, with no "
                    "wavelength multiplexing. The cable is ordinary; what "
                    "changes is that it plugs into the switch and not into "
                    "a module."
                ),
            ),
            CatalogOption(
                id="internal-fibre",
                name="Internal fibre harness",
                summary=(
                    "324 fibres per ASIC package, routed from the engines to "
                    "the faceplate at the factory."
                ),
                details=(
                    "Each package has 18 engines with 18 fibres apiece: "
                    "288 for data and 36 for laser light. This harness is "
                    "the new thing a co-packaged switch contains, and it is "
                    "why NVIDIA talks about 1.3 times faster deployment: "
                    "the optical alignment is done once, at the factory, "
                    "and nobody inserts and cleans 72 modules on site. The "
                    "figure is NVIDIA's claim."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replaces",
        name="What it replaces",
        blurb=(
            "The counterfactual in the trace: the same 144 ports with the "
            "optics in pluggable modules at the faceplate."
        ),
        limits="Drawn dashed on the map; not part of this switch",
        region_ids=["ghost-trace", "ghost-cages"],
        options=[
            CatalogOption(
                id="pluggable-dsp",
                name="DSP-retimed pluggable modules (Quantum-X800 Q3400-RA)",
                summary=(
                    "72 OSFP cages, a twin-port 1.6 Tb/s module in each, "
                    "about 30 W apiece by NVIDIA's figure."
                ),
                details=(
                    "The conventional build. Each lane crosses 14 to 16 "
                    "inches of circuit board and a connector to reach the "
                    "module, losing up to 22 dB, so the module carries a "
                    "DSP (digital signal processor) to rebuild the signal "
                    "before it drives its own lasers. Its strengths are the "
                    "ones co-packaging gives up: any failed optic is a "
                    "two-port, two-minute swap, and modules come from "
                    "several vendors."
                ),
            ),
            CatalogOption(
                id="linear-pluggable",
                name="Linear pluggable optics (LPO)",
                summary=(
                    "A pluggable module with the DSP removed: a middle "
                    "path, not what this twin's trace compares against."
                ),
                details=(
                    "LPO keeps the cage and drops the module's DSP, relying "
                    "on the switch ASIC's own SerDes to drive the full "
                    "board trace. APNIC's review puts the saving at "
                    "typically 30 to 50 percent of a conventional module's "
                    "power. It keeps the faceplate swap and still pays the "
                    "long electrical path. The catalog names it so the "
                    "comparison is not presented as the only alternative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling-power",
        name="Cooling and power",
        blurb=(
            "All three switches are liquid cooled, and the Q3450-LD takes "
            "DC from the rack."
        ),
        limits="Liquid cooling is required, not optional; there is no air-cooled co-packaged model",
        region_ids=["cooling", "busbar"],
        options=[
            CatalogOption(
                id="liquid-loop",
                name="Direct liquid cooling",
                summary=(
                    "Four quick-disconnect connections and two internal "
                    "loops on the Q3450-LD (Lambda; NVIDIA's manual)."
                ),
                details=(
                    "The switch joins the same coolant loop as the GPU "
                    "racks around it, the arrangement the DellIR7000/ and "
                    "DellPowerSwitchSN6600/ twins describe from the loop's "
                    "side. Moving the optics onto the package concentrates "
                    "their heat beside the ASIC, which a cold plate handles "
                    "and a fan wall would struggle with. NVIDIA's hardware "
                    "manual specifies PG25 coolant at 4.3 litres a minute "
                    "through UQD04 connectors, and the Q3450-LD keeps two "
                    "fans besides."
                ),
            ),
            CatalogOption(
                id="busbar-48v",
                name="48 V DC busbar feed",
                summary=(
                    "Rack busbar power in place of AC supplies; 3.95 kW per "
                    "switch by Lambda's figure."
                ),
                details=(
                    "Lambda compares 3.95 kW with 7.0 kW for a standard "
                    "switch, 3.05 kW apart, and scales it up: 216 switches "
                    "for 10,368 GPUs free 658 kW. The twin's own optics "
                    "ledger, 72 interfaces at NVIDIA's 9 W and 30 W, "
                    "accounts for 1,512 W of the 3,050 W. No source "
                    "itemises the remaining 1,538 W. NVIDIA's hardware "
                    "manual lists maxima, not typical draw: 4.3 kW for the "
                    "Q3450-LD on a 40 to 60 V busbar, and 7,000 W for the "
                    "pluggable Q3400-RA with active cables, the same "
                    "number as Lambda's standard switch."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="service",
        name="Serviceability",
        blurb=(
            "The honest cost. What fails most often stays replaceable from "
            "the front; what replaces the transceiver's optics does not."
        ),
        limits="Eight ports per laser module follows NVIDIA's manual; six per sub-assembly is the twin's arithmetic; NVIDIA publishes no field procedure for the optical sub-assembly",
        region_ids=["els-bank", *_OSAS],
        options=[
            CatalogOption(
                id="els-swap",
                name="Laser module swap at the faceplate",
                summary=(
                    "A failed ELS takes eight ports and is replaced at the "
                    "faceplate with the switch powered, through NVIDIA "
                    "service."
                ),
                details=(
                    "NVIDIA's hardware manual maps each of an ELS's eight "
                    "lasers to one MPO connector, so its failure darkens "
                    "eight ports, four times the reach of a failed "
                    "twin-port module. In return there are 18 laser "
                    "modules to fail where the pluggable build has 72 "
                    "modules with lasers inside. The manual's replacement "
                    "procedure leaves the system powered: an extraction "
                    "tool, inspection and cleaning of the fibre connector "
                    "on the module and in its cage, and no more than 30 "
                    "minutes with the slot empty. The manual also tells "
                    "owners not to replace an ELS themselves and to go "
                    "through NVIDIA service. The Register reports that "
                    "external lasers in such designs can raise their "
                    "output to cover a failed neighbour; the manual "
                    "describes nothing of the kind for this switch."
                ),
            ),
            CatalogOption(
                id="osa-chassis-service",
                name="Optical sub-assembly fault — chassis service",
                summary=(
                    "A failed sub-assembly takes six ports and has no "
                    "documented faceplate repair."
                ),
                details=(
                    "The sub-assembly is socketed to the package and "
                    "APNIC's review says faulty ones are replaced during "
                    "manufacturing test. Nothing published describes "
                    "doing that in a data hall, on a liquid-cooled chassis "
                    "with a sealed fibre interface. NVIDIA's hardware "
                    "manual has replacement sections for this switch's "
                    "laser modules and fans only, and a procedure for "
                    "draining the coolant to ship the switch back. The "
                    "twin models the "
                    "fault as a repair that takes the switch out of "
                    "service, and labels that as its own reading. NVIDIA's "
                    "answer is statistical: with the lasers outside and "
                    "the modules gone, it claims ten times better "
                    "resiliency."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="far-end",
        name="The other end of the link",
        blurb=(
            "A link has two ends. Co-packaging removes the transceiver "
            "from the switch end only."
        ),
        limits="Switch-to-switch links lose both transceivers; switch-to-server links lose one",
        region_ids=["far-end"],
        options=[
            CatalogOption(
                id="switch-to-switch",
                name="Switch to switch — co-packaged at both ends",
                summary=(
                    "Leaf-to-spine links between two co-packaged switches "
                    "have no transceiver at all."
                ),
                details=(
                    "In a two-tier fabric half of every leaf's ports and "
                    "all of every spine's face other switches. Those links "
                    "are where the module count falls furthest. The "
                    "link-end arithmetic in DellPowerSwitchZ9964F/ counts "
                    "what a fabric of pluggable switches spends there."
                ),
            ),
            CatalogOption(
                id="host-pluggable",
                name="Switch to server — pluggable at the network card",
                summary=(
                    "The server end keeps a transceiver in its adapter."
                ),
                details=(
                    "NVIDIA's network adapters still take pluggable "
                    "transceivers; The Register notes this for ConnectX-9, "
                    "and NVIDIA's hardware manual lists an 800 Gb/s "
                    "single-port transceiver for the adapter end of a "
                    "Q3450-LD link. "
                    "A link from this switch to a server therefore still "
                    "has one module, at the far end. Within a rack many "
                    "such links are copper and have none either way."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="supply",
        name="Supply chain and delivery",
        blurb=(
            "A co-packaged switch is assembled once, by a chain of "
            "specialists, and arrives with its optics already aligned."
        ),
        limits="Vendors as NVIDIA and StorageReview name them; not a customer choice",
        region_ids=[],
        options=[
            CatalogOption(
                id="cpo-supply-chain",
                name="Five-stage co-packaged-optics supply chain",
                summary=(
                    "TSMC, SPIL, Lumentum, TFC Communication and Foxconn, "
                    "by stage (StorageReview, August 2026)."
                ),
                details=(
                    "TSMC fabricates the silicon photonics, SPIL packages "
                    "and tests, Lumentum makes laser chips, TFC "
                    "Communication builds laser module sub-assemblies and "
                    "Foxconn assembles the switch. NVIDIA's launch "
                    "announcement also names Coherent, Corning, Fabrinet, "
                    "SENKO, Browave and Sumitomo Electric. A pluggable "
                    "switch buys its optics separately, often from several "
                    "vendors; here the optics are part of the switch."
                ),
            ),
        ],
    ),
]
