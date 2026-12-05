"""Component catalog for the NVIDIA co-packaged-optics switch twin — backend
data, not frontend code, exactly like the other twins. Categories map onto
the switch map's regions via ``region_ids`` so the UI can light up where an
option lives. Copy is written for a technically skilled reader new to
co-packaged optics: SerDes, DSP, MPO, ELS and micro-ring modulator are
spelled out on first use. Figures are NVIDIA's, Lambda's or the twin's own
arithmetic (engine.py), and each is labelled as whose it is."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_OSAS = [f"osa-{i}" for i in range(1, 7)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=L(
            standard=(
                "Three liquid-cooled switches share one idea: optics on the "
                "switch package, lasers in the faceplate, no transceiver cages."
            ),
            novice=(
                "A network switch normally sends data as electricity inside "
                "the box and turns it into light, for fibre cables, in small "
                "plug-in modules at the front. These three switches share a "
                "different idea. The parts that make the light signals sit "
                "right beside the main chip. The lasers sit in the front "
                "panel. There are no sockets for plug-in modules on the main "
                "ports. All three are cooled with liquid."
            ),
            expert=(
                "Three liquid-cooled switches, one idea: optics on the switch "
                "package, lasers in the faceplate, no transceiver cages."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the switch the twin draws. It is NVIDIA's "
                        "first with co-packaged optics, meaning the parts that "
                        "turn electrical signals into light are built onto the "
                        "same package as the main switching chip. It is also "
                        "the one whose insides NVIDIA has published. It has "
                        "four main chips, each with six optical units beside "
                        "it, 18 laser modules in the front panel and 144 fibre "
                        "sockets. It is the counterpart of the Quantum-X800 "
                        "switch in this project's DellQuantumX800 twin. That "
                        "switch has the same main chip and the same 144 ports, "
                        "with 72 sockets for plug-in modules where this one "
                        "has fibre connectors. A cloud company called Lambda "
                        "received early units and was running the switch for "
                        "real work by June 2026."
                    ),
                    expert=(
                        "NVIDIA's first CPO switch and the one with published "
                        "internals: 4 ASIC packages, 6 OSAs each, 18 ELS, 144 "
                        "MPO. Counterpart of the Q3400-RA (DellQuantumX800 "
                        "twin): same ASIC and ports, 72 OSFP cages against "
                        "fibre connectors. In production at Lambda beside "
                        "GB300 NVL72 by June 2026; announced across more than "
                        "10,000 Blackwell Ultra GPUs at Lambda's Quebec campus "
                        "in November 2026 (GCN on SC26)."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The largest of the three, for Ethernet networks. It "
                        "has four main chips in one chassis. A bundle of "
                        "fibres inside the box, called a fibre shuffle, joins "
                        "the four chips to one another. In a network made of "
                        "separate switches those connections would be cables "
                        "with a plug-in module at each end. Here they are "
                        "fibre inside one box. Other twins in this project "
                        "look at related switches from other angles: one is "
                        "about never dropping data when the network is busy, "
                        "and one follows liquid-cooled switches onto the "
                        "coolant loop. This twin follows the light inside a "
                        "single switch."
                    ),
                    expert=(
                        "Quad-ASIC Ethernet, 5U: 64 ELS, 512 MMC-16 connectors "
                        "(NVIDIA's manual, SN6800-LD). An internal fibre "
                        "shuffle joins the four ASICs, replacing inter-switch "
                        "cables and transceivers. The CPO option "
                        "DellPowerSwitchSN6000 refers to; "
                        "DellPowerSwitchSN6600 follows the coolant, this twin "
                        "the light."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optical-engine",
        name="Optical engine",
        blurb=L(
            standard=(
                "The part that replaces the transceiver's insides: a silicon "
                "chip beside the ASIC that puts bits on light and takes them off."
            ),
            novice=(
                "The optical engine does what the insides of a plug-in module "
                "used to do. It is a chip made of silicon that sits beside the "
                "main switching chip. It puts data onto light going out and "
                "takes data off light coming in."
            ),
            expert=(
                "Replaces the transceiver's insides: a silicon photonics chip "
                "beside the ASIC that modulates and detects."
            ),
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
                details=L(
                    standard=(
                        "Each engine is built on TSMC's COUPE process, which "
                        "stacks the driver electronics on the photonic chip. "
                        "It modulates with micro-ring modulators: "
                        + term("micro-ring modulator", "rings of silicon waveguide a few micrometres across that a small voltage tunes on or off the laser's wavelength")
                        + ". Rings are small and use little power, and they "
                          "drift with temperature, which is one reason the "
                          "switch is liquid cooled. An engine has eight "
                          "transmit fibres, eight receive fibres and two laser "
                          "inputs. NVIDIA says the sub-assembly connects to "
                          "the package through a socket."
                    ),
                    novice=(
                        "The optical unit used in this twin's switch. Each one "
                        "holds three optical engines. An engine puts data onto "
                        "light with micro-ring modulators. These are rings of "
                        "silicon a few thousandths of a millimetre across that "
                        "guide light around them. A small voltage shifts a "
                        "ring so that it either passes the laser's light or "
                        "blocks it, and that on-and-off pattern is the data. "
                        "The rings are tiny and use little power. They also "
                        "change their behaviour as they warm up or cool down, "
                        "which is one reason the switch is cooled with liquid. "
                        "NVIDIA says the unit fits into the chip package "
                        "through a socket."
                    ),
                    expert=(
                        "Six per ASIC package, three 1.6 Tb/s engines each. "
                        "TSMC COUPE (driver electronics stacked on the "
                        "photonic chip), micro-ring modulators: small, low "
                        "power, temperature-sensitive, hence liquid cooling. "
                        "Per engine: 8 transmit fibres, 8 receive, 2 laser "
                        "inputs. Socketed to the package (NVIDIA)."
                    ),
                ),
            ),
            CatalogOption(
                id="engine-soldered",
                name="Spectrum-X optical engine — 3.2 Tb/s, soldered",
                summary=(
                    "Thirty-two per module, 16 lanes each way, reflowed "
                    "onto the substrate with a detachable fibre connector."
                ),
                details=L(
                    standard=(
                        "On the Ethernet switches NVIDIA solder-reflows the "
                        "engines directly onto the module substrate and gives "
                        "them a detachable optical connector, a choice it "
                        "describes as supporting automated mass manufacturing. "
                        "A soldered engine cannot be unplugged, so the fibre "
                        "comes off and the engine stays."
                    ),
                    novice=(
                        "On the Ethernet switches, NVIDIA solders the optical "
                        "engines straight onto the board that carries the main "
                        "chip, and gives each one a fibre connector that can "
                        "be taken off. NVIDIA says this suits building them in "
                        "large numbers by machine. An engine that is soldered "
                        "down cannot be unplugged. If something has to be "
                        "separated, the fibre comes off and the engine stays "
                        "where it is."
                    ),
                    expert=(
                        "Solder-reflowed onto the module substrate with a "
                        "detachable optical connector, for automated mass "
                        "manufacturing (NVIDIA). The fibre comes off; the "
                        "engine stays."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="laser-source",
        name="External laser source",
        blurb=L(
            standard=(
                "The lasers live in the faceplate, not on the package: shared, "
                "cooler, and replaceable."
            ),
            novice=(
                "The lasers that make the light are not on the chip package. "
                "They are in modules in the front panel. There they are shared "
                "between many ports, they run cooler, and they can be "
                "replaced."
            ),
            expert=(
                "Lasers in the faceplate, off the package: shared, cooler, "
                "replaceable."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "An external laser source, or ELS, is a module holding "
                        "eight lasers. Each laser gives out steady light with "
                        "no data on it. Fibres carry that light to the optical "
                        "engines, which split it and put the data on. One "
                        "laser supplies four lanes of data. So the whole "
                        "switch needs 144 lasers, where a switch with plug-in "
                        "modules needs 576 by this twin's count. NVIDIA "
                        "describes that as four times fewer lasers. NVIDIA "
                        "says the module can be replaced on site and keeps its "
                        "own temperature under control."
                    ),
                    expert=(
                        "Eight CW lasers per ELS, one laser per four lanes: "
                        "144 lasers against 576 for the pluggable build by the "
                        "twin's count (NVIDIA: four times fewer). High-power "
                        "FRU in its own thermal environment (NVIDIA). The "
                        "manual rates all 144 Class 4 and maps each to one MPO "
                        "connector."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="faceplate",
        name="Faceplate and fibre",
        blurb=L(
            standard=(
                "With the conversion done on the package, the faceplate is "
                "passive: fibre connectors, and nothing that draws power."
            ),
            novice=(
                "The electrical signals have already been turned into light "
                "beside the chip. So the front panel has nothing left to do "
                "but hold fibre connectors. Nothing in those connectors uses "
                "any power."
            ),
            expert=(
                "Conversion happens on the package, so the faceplate is "
                "passive fibre connectors."
            ),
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
                details=L(
                    standard=(
                        "MPO (multi-fibre push-on) joins a ribbon of fibres in "
                        "one connector. Each port is four lanes of 200 Gb/s in "
                        "each direction on parallel single-mode fibre, with no "
                        "wavelength multiplexing. The cable is ordinary; what "
                        "changes is that it plugs into the switch and not into "
                        "a module."
                    ),
                    novice=(
                        "An MPO connector joins a flat ribbon of several "
                        "fibres in one plug. Each port on this switch is four "
                        "lanes of data in each direction, and every lane has a "
                        "fibre to itself. Nothing clever is done to share a "
                        "fibre between lanes. The cable is an ordinary one. "
                        "What is new is that it plugs straight into the switch "
                        "and not into a module."
                    ),
                    expert=(
                        "MPO: four lanes of 200 Gb/s each way on parallel "
                        "single-mode fibre, no wavelength multiplexing. An "
                        "ordinary cable, plugged into the switch instead of a "
                        "module."
                    ),
                ),
            ),
            CatalogOption(
                id="internal-fibre",
                name="Internal fibre harness",
                summary=(
                    "324 fibres per ASIC package, routed from the engines to "
                    "the faceplate at the factory."
                ),
                details=L(
                    standard=(
                        "Each package has 18 engines with 18 fibres apiece: "
                        "288 for data and 36 for laser light. This harness is "
                        "the new thing a co-packaged switch contains, and it is "
                        "why NVIDIA talks about 1.3 times faster deployment: "
                        "the optical alignment is done once, at the factory, "
                        "and nobody inserts and cleans 72 modules on site. The "
                        "figure is NVIDIA's claim."
                    ),
                    novice=(
                        "Inside the switch, bundles of fibre run from the "
                        "optical engines to the front panel. They are fitted "
                        "and lined up at the factory. This bundle is the new "
                        "thing that a switch of this kind contains. It is also "
                        "behind NVIDIA's claim that these switches can be "
                        "installed 1.3 times faster. The delicate work of "
                        "lining up the optics is done once at the factory, and "
                        "nobody has to insert and clean 72 plug-in modules on "
                        "site. The figure is NVIDIA's claim."
                    ),
                    expert=(
                        "324 fibres per ASIC package: 18 engines x 18 fibres, "
                        "288 data and 36 laser. Factory-aligned, so no 72 "
                        "modules to insert and clean on site: the basis of "
                        "NVIDIA's 1.3x faster deployment claim."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replaces",
        name="What it replaces",
        blurb=L(
            standard=(
                "The counterfactual in the trace: the same 144 ports with the "
                "optics in pluggable modules at the faceplate."
            ),
            novice=(
                "The trace compares this switch with the usual design, for the "
                "same 144 ports: one where the optics are in plug-in modules "
                "at the front panel. That usual design is what this section "
                "describes."
            ),
            expert=(
                "The trace's counterfactual: the same 144 ports with pluggable "
                "optics at the faceplate."
            ),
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
                details=L(
                    standard=(
                        "The conventional build. Each lane crosses 14 to 16 "
                        "inches of circuit board and a connector to reach the "
                        "module, losing up to 22 dB, so the module carries a "
                        "DSP (digital signal processor) to rebuild the signal "
                        "before it drives its own lasers. Its strengths are the "
                        "ones co-packaging gives up: any failed optic is a "
                        "two-port, two-minute swap, and modules come from "
                        "several vendors."
                    ),
                    novice=(
                        "The usual way to build a switch. Every lane of data "
                        "has to travel 14 to 16 inches across the circuit "
                        "board, and through a connector, to reach a plug-in "
                        "module at the front. It loses most of its strength on "
                        "the way. So the module contains a chip called a DSP, "
                        "a digital signal processor, to rebuild the signal "
                        "before the module's own lasers send it out. This "
                        "design has the strengths that co-packaging gives up. "
                        "Any failed optical part is one module covering two "
                        "ports, replaced in two minutes. And modules can be "
                        "bought from several makers."
                    ),
                    expert=(
                        "Q3400-RA: 72 OSFP cages, twin-port 1.6 Tb/s modules "
                        "at about 30 W (NVIDIA). Each lane crosses 14 to 16 "
                        "inches of board and a connector, losing up to 22 dB, "
                        "so the module needs a DSP. Its strengths: a two-port, "
                        "two-minute swap and multi-vendor optics."
                    ),
                ),
            ),
            CatalogOption(
                id="linear-pluggable",
                name="Linear pluggable optics (LPO)",
                summary=(
                    term("LPO", "A pluggable module with the DSP removed")
                    + ": a middle path, not what this twin's trace compares "
                      "against."
                ),
                details=L(
                    standard=(
                        "LPO keeps the cage and drops the module's DSP, relying "
                        "on the switch ASIC's own SerDes to drive the full "
                        "board trace. APNIC's review puts the saving at "
                        "typically 30 to 50 percent of a conventional module's "
                        "power. It keeps the faceplate swap and still pays the "
                        "long electrical path. The catalog names it so the "
                        "comparison is not presented as the only alternative."
                    ),
                    novice=(
                        "A halfway design. It keeps the plug-in module and its "
                        "socket and removes the signal-rebuilding chip from "
                        "the module. The main switching chip has to push the "
                        "signal the whole way across the circuit board by "
                        "itself. One review puts the power saved at 30 to 50 "
                        "percent of an ordinary module's. A failed module can "
                        "still be swapped at the front panel, and the signal "
                        "still has to make the long electrical journey. It is "
                        "listed here so that the trace's comparison is not "
                        "mistaken for the only alternative."
                    ),
                    expert=(
                        "LPO: the cage without the module DSP, the ASIC SerDes "
                        "driving the full trace. Typically 30 to 50 percent of "
                        "a conventional module's power saved (APNIC). Keeps "
                        "the faceplate swap and the long electrical path. Not "
                        "what the trace compares against."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling-power",
        name="Cooling and power",
        blurb=L(
            standard=(
                "All three switches are liquid cooled, and the Q3450-LD takes "
                "DC from the rack."
            ),
            novice=(
                "All three switches are cooled by liquid and not by air. The "
                "one in this twin takes its electricity as direct current from "
                "a power rail shared by the whole rack."
            ),
            expert=(
                "All liquid cooled; the Q3450-LD takes DC from the rack "
                "busbar."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The switch is connected to the same loop of liquid "
                        "coolant as the racks of graphics processors around "
                        "it. Two other twins in this project, for the IR7000 "
                        "rack and the SN6600 switch, describe that arrangement "
                        "from the loop's point of view. Putting the optics "
                        "beside the main chip gathers their heat in one small "
                        "area. A cold plate, a metal block with coolant "
                        "flowing through it, handles that well. A wall of fans "
                        "would struggle. The switch still has two fans as "
                        "well."
                    ),
                    expert=(
                        "Shares the GPU racks' coolant loop (see DellIR7000 "
                        "and DellPowerSwitchSN6600). Optics heat concentrated "
                        "beside the ASIC suits a cold plate. PG25 at 4.3 l/min "
                        "through UQD04 connectors; two fans remain (NVIDIA's "
                        "manual)."
                    ),
                ),
            ),
            CatalogOption(
                id="busbar-48v",
                name="48 V DC busbar feed",
                summary=(
                    "Rack busbar power in place of AC supplies; 3.95 kW per "
                    "switch by Lambda's figure."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "The switch takes its power from a metal rail in the "
                        "rack, called a busbar, that carries direct current, "
                        "and has no power supplies of its own plugged into the "
                        "wall. Lambda, a company that runs these switches, "
                        "says one uses 3.95 kilowatts where an ordinary switch "
                        "uses 7.0, a saving of 3.05. This twin can explain "
                        "about half of that saving from the optics alone, "
                        "using NVIDIA's own figures. No source says where the "
                        "rest comes from. NVIDIA's manual gives only the most "
                        "each switch can draw, which is a different thing from "
                        "what it normally draws."
                    ),
                    expert=(
                        "Lambda: 3.95 kW against 7.0 kW, 3.05 kW saved; 216 "
                        "switches for 10,368 GPUs free 658 kW. The twin's "
                        "optics ledger (72 interfaces at 9 W and 30 W) covers "
                        "1,512 W; the other 1,538 W is itemised nowhere. "
                        "Manual maxima: 4.3 kW on a 40 to 60 V busbar; 7,000 W "
                        "for the Q3400-RA with active cables."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="service",
        name="Serviceability",
        blurb=L(
            standard=(
                "The honest cost. What fails most often stays replaceable from "
                "the front; what replaces the transceiver's optics does not."
            ),
            novice=(
                "The honest cost of this design. The part that fails most "
                "often, the laser, can still be replaced from the front of the "
                "switch. The part that took over the job of the plug-in "
                "module's optics cannot."
            ),
            expert=(
                "The cost: lasers stay front-replaceable; the optics that "
                "replaced the transceiver do not."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Each laser module lights eight ports, so when one "
                        "fails, eight ports go dark. A failed plug-in module "
                        "would have taken out two. In return there are far "
                        "fewer things with lasers in them to fail: 18 laser "
                        "modules, against 72 plug-in modules in the usual "
                        "design. NVIDIA's manual describes replacing a laser "
                        "module with the switch still switched on. It also "
                        "tells owners not to do it themselves and to call "
                        "NVIDIA's service staff. One news report says that in "
                        "designs like this the remaining lasers can turn up "
                        "their output to cover for a failed one. NVIDIA's "
                        "manual describes nothing like that for this switch."
                    ),
                    expert=(
                        "One ELS maps to eight MPO connectors (manual): eight "
                        "ports dark, four times a twin-port module's reach, "
                        "but 18 modules to fail against 72. Hot replacement "
                        "with an extraction tool, connector inspection and "
                        "cleaning, at most 30 minutes with the slot empty, "
                        "through NVIDIA service only. Neighbour-covering (The "
                        "Register) is not described for this switch."
                    ),
                ),
            ),
            CatalogOption(
                id="osa-chassis-service",
                name="Optical sub-assembly fault — chassis service",
                summary=(
                    "A failed sub-assembly takes six ports and has no "
                    "documented faceplate repair."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "If one of the optical units beside the main chip "
                        "fails, six ports are lost, and no published procedure "
                        "exists for mending it from the front of the switch. "
                        "One review says faulty units are replaced while the "
                        "switch is being tested at the factory. Nothing "
                        "describes doing that in a data centre, on a "
                        "liquid-cooled switch whose fibres are sealed inside. "
                        "NVIDIA's manual covers replacing only the laser "
                        "modules and the fans, and tells how to drain the "
                        "coolant to send the switch back. So this twin treats "
                        "the fault as a repair that takes the whole switch out "
                        "of service, and says plainly that this is its own "
                        "reading. NVIDIA's answer is a matter of odds. With "
                        "the lasers moved outside and the plug-in modules "
                        "gone, it claims the switch is ten times more "
                        "reliable."
                    ),
                    expert=(
                        "Six ports, no documented faceplate repair. Socketed, "
                        "and replaced at manufacturing test (APNIC); nothing "
                        "published for a data hall. The manual covers ELS and "
                        "fan replacement and a coolant drain for return "
                        "shipping. Modelled as a switch-out-of-service repair, "
                        "the twin's own reading. NVIDIA's answer: ten times "
                        "better resiliency."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="far-end",
        name="The other end of the link",
        blurb=L(
            standard=(
                "A link has two ends. Co-packaging removes the transceiver "
                "from the switch end only."
            ),
            novice=(
                "Every link has two ends. Putting the optics beside the chip "
                "removes the plug-in module at the switch's end only."
            ),
            expert=(
                "Two ends per link. CPO removes the transceiver at the switch "
                "end only."
            ),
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
                details=L(
                    standard=(
                        "NVIDIA's network adapters still take pluggable "
                        "transceivers; The Register notes this for ConnectX-9, "
                        "and NVIDIA's hardware manual lists an 800 Gb/s "
                        "single-port transceiver for the adapter end of a "
                        "Q3450-LD link. "
                        "A link from this switch to a server therefore still "
                        "has one module, at the far end. Within a rack many "
                        "such links are copper and have none either way."
                    ),
                    novice=(
                        "The network cards that NVIDIA makes for servers still "
                        "take plug-in modules. A link from this switch to a "
                        "server therefore still has one module, at the "
                        "server's end. Inside a single rack, many such links "
                        "are short copper cables, and those have no optical "
                        "module at either end whichever switch is used."
                    ),
                    expert=(
                        "NVIDIA's adapters keep pluggables (The Register on "
                        "ConnectX-9; the manual lists an 800 Gb/s single-port "
                        "transceiver for the adapter end). One module per "
                        "switch-to-server link; in-rack copper has none either "
                        "way."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="supply",
        name="Supply chain and delivery",
        blurb=L(
            standard=(
                "A co-packaged switch is assembled once, by a chain of "
                "specialists, and arrives with its optics already aligned."
            ),
            novice=(
                "A switch of this kind is put together once, by a chain of "
                "specialist companies, and is delivered with its optics "
                "already lined up."
            ),
            expert=(
                "Assembled once by a chain of specialists; arrives with optics "
                "aligned."
            ),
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
                details=L(
                    standard=(
                        "TSMC fabricates the silicon photonics, SPIL packages "
                        "and tests, Lumentum makes laser chips, TFC "
                        "Communication builds laser module sub-assemblies and "
                        "Foxconn assembles the switch. NVIDIA's launch "
                        "announcement also names Coherent, Corning, Fabrinet, "
                        "SENKO, Browave and Sumitomo Electric. A pluggable "
                        "switch buys its optics separately, often from several "
                        "vendors; here the optics are part of the switch."
                    ),
                    novice=(
                        "Five kinds of company take part in turn. One makes "
                        "the silicon chips that handle light. One packages and "
                        "tests them. One makes the laser chips. One builds the "
                        "laser modules. One assembles the finished switch. "
                        "With an ordinary switch the optics are bought "
                        "separately, often from several makers. Here they are "
                        "part of the switch."
                    ),
                    expert=(
                        "TSMC (silicon photonics), SPIL (packaging and test), "
                        "Lumentum (laser chips), TFC Communication (laser "
                        "sub-assemblies), Foxconn (assembly), per "
                        "StorageReview. NVIDIA's launch also names Coherent, "
                        "Corning, Fabrinet, SENKO, Browave and Sumitomo "
                        "Electric. Optics are part of the switch, not a "
                        "separate purchase."
                    ),
                ),
            ),
        ],
    ),
]
