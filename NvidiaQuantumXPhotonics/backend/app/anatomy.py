"""Switch-map data: one NVIDIA co-packaged-optics switch, drawn as a light path.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The geometry is
stylized, a logical map and not a board photo. One of the Q3450-LD's four
ASIC packages is drawn in full and the other three as one block (project
scope guardrail: a correct mental model over real counts).

Left to right, the map reads as the path a bit takes out of the switch:

* the **liquid loop** and the **48 V busbar** at the far left;
* one **Quantum-X800 ASIC** with its six **optical sub-assemblies** drawn
  touching it, because they sit on the same package;
* **fibre** inside the chassis: data lanes out along the top, laser light in
  along the bottom;
* the **faceplate**: 144 MPO fibre connectors above, the external laser
  source modules below;
* and the **far end** of every link.

Between the fibre runs, dashed, is what is not there: the long **board
trace** a pluggable switch needs from the ASIC to the faceplate, ending in
the **cages and DSP modules** that would stand where the fibre connectors
are. Those two ghost regions are drawn and never built.

The geometry lessons, all pinned by tests: every optical sub-assembly
touches the ASIC and is nowhere near the faceplate; the ghost trace is at
least 28 times longer than the gap between ASIC and engine (14 inches
against half an inch, NVIDIA's figures); the ghost cages stand in the
faceplate column; and the lasers are at the faceplate, not on the package.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, SourceLink, Stat, SwitchAnatomy, SwitchRegion

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_QUANTUM_X800_OPENED = Photo(
    url="/photos/quantum-x800-opened-1600.webp",
    caption=(
        "Not the co-packaged switch: an NVIDIA Quantum-X800 InfiniBand switch"
        " of the pluggable generation, opened at COMPUTEX 2024. Blue cable "
        "bundles carry the signals between the switch chips (under the square"
        " frames) and the transceiver cages at the faceplate on the left. "
        "Co-packaged optics shortens that electrical run to the width of a "
        "package."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)
PHOTO_QSFP_OPENED = Photo(
    url="/photos/qsfp-opened-1600.webp",
    caption=(
        "A pluggable optical module with its shell off: a 40 Gb/s QSFP cable "
        "end, far slower than this switch's ports but the same idea. The gold"
        " edge contacts plug into a faceplate cage; the small board converts "
        "between electrical signals and light for the fibres. This is the "
        "part a co-packaged switch deletes."
    ),
    credit="Dragon Sully · CC0 · Wikimedia Commons",
)
PHOTO_MTP_CONNECTOR = Photo(
    url="/photos/mtp-connector-1280.webp",
    caption=(
        "An MPO fibre connector (US Conec's MTP brand; this one holds 8 "
        "fibres, the switch's hold 12). With no transceiver cages, connectors"
        " of this kind are what the faceplate carries."
    ),
    credit="Kirnehkrib · CC BY-SA 3.0 · Wikimedia Commons",
)

LIGHTPATH_ILLO = Photo(
    url="/cpo-lightpath.svg",
    caption=(
        "The transceiver deleted, schematically: on top, a pluggable port "
        "(ASIC, a long board trace, a cage with a DSP module and its own "
        "lasers); below, a co-packaged port (ASIC, optical engine on the same "
        "package, fibre to the faceplate, laser light from a shared external "
        "source)."
    ),
    credit="Schematic illustration by this project — not an NVIDIA product image",
)

_OSA_DESC = L(
    standard=(
        "One optical sub-assembly (NVIDIA's term), one of six on this ASIC's "
        "package. It carries three silicon-photonics optical engines, each "
        "1.6 Tb/s in each direction over eight lanes of 200 Gb/s, so one "
        "sub-assembly is 4.8 Tb/s, or six 800 Gb/s ports. An engine turns the "
        "ASIC's electrical bits into light with micro-ring modulators, tiny "
        "silicon rings that pass or block laser light, and turns arriving light "
        "back into bits with photodetectors. It has eight fibres out, eight in, "
        "and two more that bring laser light in. NVIDIA says the sub-assembly "
        "mates with the package through a socket. No source says it can be "
        "changed in the field, so the twin treats a failed one as a chassis "
        "repair. On the Ethernet switches the engines are soldered down."
    ),
    novice=(
        "One of the six optical units fixed beside this main chip. Each unit "
        "holds three optical engines, and an engine is the part that changes "
        "signals between electricity and light. Going out, it uses tiny rings "
        "of silicon that either pass laser light or block it, and the pattern "
        "of light and dark is the data. Coming in, light detectors turn the "
        "arriving light back into electrical signals. One unit carries the "
        "traffic of six of the switch's ports. NVIDIA says the unit fits into "
        "the chip package through a socket. No source says it can be replaced "
        "on site. So this twin treats a failed unit as a repair that needs the "
        "whole switch taken out."
    ),
    expert=(
        "One of six OSAs on the package: three silicon-photonics engines of "
        "1.6 Tb/s each way over eight 200 Gb/s lanes, 4.8 Tb/s, six 800 Gb/s "
        "ports. Micro-ring modulators out, photodetectors in; per engine 8 "
        "fibres out, 8 in, 2 laser inputs. Socketed (NVIDIA); no field "
        "replacement is documented, so a fault is treated as a chassis repair. "
        "Soldered on the Ethernet models."
    ),
)


def _osa(i: int) -> SwitchRegion:
    top = i <= 3
    col = (i - 1) % 3
    return SwitchRegion(
        id=f"osa-{i}", kind="engine", label=f"OSA {i}",
        x=20.5 + 8 * col, y=17 if top else 45, w=7, h=6, description=_OSA_DESC,
    )


ANATOMY = SwitchAnatomy(
    id="cpo-switch",
    name="NVIDIA Quantum-X Photonics Q3450-LD · co-packaged optics",
    vendor="NVIDIA (silicon photonics fabricated by TSMC)",
    form_factor="4U liquid-cooled switch, 144 × 800 Gb/s on MPO fibre connectors",
    generation="Quantum-X800 InfiniBand · shipping since early 2026 · Ethernet sibling: Spectrum-X Photonics SN6810 / SN6800",
    year=2026,
    width=100,
    height=70,
    overview=L(
        novice=(
            "This is a network switch, the box that passes data between the "
            "computers in an AI data center. Inside a switch, data is "
            "electricity. Between switches it travels as light in glass "
            "fibre, because light goes farther. Something has to convert one "
            "to the other. For twenty years that job belonged to a "
            "transceiver: a finger-sized module, with its own laser and its "
            "own signal-cleaning chip, pushed into a socket on the front of "
            "the switch, one for every cable or two. This switch has none. "
            "The converter is a sliver of silicon mounted right beside the "
            "switch chip, and the laser light is supplied by eighteen "
            "shared modules on the front. The electrical signal now travels "
            "under half an inch where it used to travel more than a foot, "
            "so it needs less power and no cleaning chip. The map draws the "
            "deleted parts as dashed ghosts. The price is repair: a failed "
            "laser module is replaced from the front, but the converter is "
            "now inside the machine."
        ),
        plain=(
            "A co-packaged-optics switch does its electrical-to-optical "
            "conversion on the switch chip's own package. Ordinary switches "
            "do it in pluggable transceivers at the faceplate, each with its "
            "own lasers and a DSP (digital signal processor) to clean up a "
            "signal that has crossed 14 to 16 inches of circuit board. Here "
            "the optical engine sits beside the ASIC, under half an inch "
            "away, and the laser light comes from 18 shared modules in the "
            "faceplate. NVIDIA's Q3450-LD has 144 ports of 800 Gb/s and no "
            "transceivers; the same ports on pluggables take 72 twin-port "
            "modules. The map draws the missing trace and cages dashed. "
            "The cost is serviceability: lasers can be swapped from the "
            "front, the optical engines cannot."
        ),
        standard=(
            "NVIDIA's co-packaged-optics (CPO) switches move the optics from "
            "the faceplate onto the switch package. The Quantum-X Photonics "
            "Q3450-LD, the InfiniBand model shipping since early 2026, has "
            "four Quantum-X800 ASICs; each package carries six optical "
            "sub-assemblies of three silicon-photonics engines, 72 engines "
            "and 576 lanes of 200 Gb/s in all, leaving the faceplate as 144 "
            "MPO fibre connectors. Light comes from 18 external laser "
            "source (ELS) modules of eight lasers each. The pluggable "
            "transceiver is deleted: the same 144 ports on a Quantum-X800 "
            "Q3400-RA take 72 twin-port modules, each with a DSP and its "
            "own lasers. NVIDIA puts the electrical loss at about 4 dB "
            "against 22 dB and claims 3.5 times the power efficiency. The "
            "map draws the board trace and cages a pluggable switch needs "
            "as dashed ghosts. The honest cost is repair: the ELS is "
            "field-replaceable, and nothing published says the optical "
            "sub-assembly is. The Ethernet siblings, Spectrum-X Photonics "
            "SN6810 and SN6800, follow the same design."
        ),
        technical=(
            "Q3450-LD: 4 x Quantum-X800 (28.8 Tb/s each, 115.2 Tb/s), 6 "
            "socketed OSAs per package, 3 COUPE-based MRM engines per OSA "
            "(1.6T Tx + 1.6T Rx, 8 x 200G PAM4, 8 Tx + 8 Rx + 2 laser "
            "fibres), 324 fibres per package; 18 ELS x 8 CW lasers = 144, "
            "one laser per four lanes; 144 MPO, 48 V busbar, liquid cooled. "
            "Counterfactual: Q3400-RA, 72 OSFP cages, twin-port DSP modules, "
            "one laser per lane (576). NVIDIA: ~22 dB to ~4 dB electrical "
            "loss, 30 W to 9 W per interface, 3.5x efficiency, 4x fewer "
            "lasers. Asserted: pluggableTransceivers = 0 from the path "
            "model; lanes, lasers and fibres balance exactly; the OSA "
            "fault is the only step with no faceplate repair and holds max "
            "dwell. Spectrum-X Photonics: SN6810 (102.4T, 128 x 800G) and "
            "SN6800 (409.6T, 512 x 800G), engines solder-reflowed."
        ),
        expert=(
            "Q3450-LD CPO: 4 ASICs, 24 OSAs, 72 MRM engines, 576 x 200G, "
            "144 MPO, 18 ELS / 144 lasers. 0 pluggables vs 72. ~4 dB vs "
            "~22 dB (NVIDIA). ELS is a FRU; the OSA is not documented as one."
        ),
    ),
    regions=[
        SwitchRegion(
            id="cooling", kind="cooling", label="Liquid loop",
            x=2, y=24, w=14, h=12,
            description=L(
                standard=(
                    "The Q3450-LD is liquid cooled. Lambda's teardown of an "
                    "early unit shows four quick-disconnect coolant connections "
                    "on the rear feeding two internal loops; NVIDIA's hardware "
                    "manual gives the same (four UQD04 ports, two parallel "
                    "loops) and lists two fans as well. NVIDIA gives the "
                    "reason as the onboard silicon photonics: micro-ring "
                    "modulators shift with temperature, so the package is held "
                    "steady. The lasers are kept out of this heat on purpose, "
                    "in modules at the faceplate with their own thermal control."
                ),
                novice=(
                    "The switch is cooled by liquid. Coolant comes in and goes "
                    "out through four quick-release connections on the back "
                    "and runs through two loops inside. The switch has two "
                    "fans as well. NVIDIA gives the reason for liquid as the "
                    "optical parts on the chip package. The tiny rings that "
                    "put data onto light change their behaviour with "
                    "temperature, so the package has to be kept at a steady "
                    "temperature. The lasers are deliberately kept away from "
                    "this heat. They are in modules at the front panel that "
                    "control their own temperature."
                ),
                expert=(
                    "Four UQD04 quick disconnects, two parallel internal "
                    "loops, two fans (Lambda's teardown; NVIDIA's manual). The "
                    "reason is the on-package photonics: micro-rings shift "
                    "with temperature. Lasers sit outside this heat, in "
                    "faceplate modules with their own thermal control."
                ),
            ),
        ),
        SwitchRegion(
            id="busbar", kind="power", label="48 V busbar",
            x=2, y=40, w=14, h=8,
            description=L(
                standard=(
                    "Power arrives as 48 V DC from the rack's busbar, not from "
                    "AC supplies in the switch (Lambda). Lambda quotes 3.95 kW "
                    "for this switch against 7.0 kW for a standard one, a "
                    "difference of 3.05 kW. The twin's own optics ledger "
                    "accounts for 1,512 W of that; no source itemises the rest. "
                    "NVIDIA's hardware manual gives this switch's input as 40 "
                    "to 60 V and its maximum as 4.3 kW, and the pluggable "
                    "Q3400-RA's maximum with active cables as 7,000 W."
                ),
                novice=(
                    "Where the switch gets its electricity. Power arrives as "
                    "direct current from a metal rail in the rack, called a "
                    "busbar, and the switch has no mains power supplies of its "
                    "own. Lambda, a company that runs these switches, says one "
                    "uses 3.95 kilowatts where an ordinary switch uses 7.0. "
                    "This twin can account for about half of that difference "
                    "from the optics. No source says where the rest comes "
                    "from."
                ),
                expert=(
                    "48 V DC from the rack busbar (Lambda). 3.95 kW against "
                    "7.0 kW, 3.05 kW apart; the twin's optics ledger covers "
                    "1,512 W and no source itemises the rest. Manual: 40 to 60 "
                    "V input, 4.3 kW maximum; 7,000 W maximum for the Q3400-RA "
                    "with active cables."
                ),
            ),
        ),
        *[_osa(i) for i in range(1, 4)],
        SwitchRegion(
            id="asic", kind="asic", label="Quantum-X800 ASIC",
            x=20, y=24, w=24, h=20,
            description=L(
                standard=(
                    "One Quantum-X800 InfiniBand switch ASIC, 28.8 Tb/s, one "
                    "of four in the chassis. Its SerDes ("
                    + "the serializer circuits that drive each high-speed lane"
                    + ") run at 200 Gb/s. In a pluggable switch each lane has "
                      "to drive 14 to 16 inches of board to reach a module at "
                      "the faceplate; NVIDIA puts the loss on that path at up "
                      "to 22 dB. Here the lane crosses the package to an "
                      "optical engine under half an inch away, at about 4 dB. "
                      "The six sub-assemblies are drawn touching the ASIC "
                      "because that distance is the design."
                ),
                novice=(
                    "One of the four main switching chips in the box. It "
                    "decides where each piece of data goes. It sends data out "
                    "on very fast electrical lanes. In an ordinary switch, "
                    "each lane has to push its signal 14 to 16 inches across "
                    "the circuit board to reach a plug-in module at the front, "
                    "and the signal loses most of its strength on the way. "
                    "Here the signal goes less than half an inch, to an "
                    "optical engine right beside the chip, and loses far less. "
                    "The six optical units are drawn touching the chip because "
                    "that short distance is the whole point of the design."
                ),
                expert=(
                    "Quantum-X800 InfiniBand ASIC, 28.8 Tb/s, one of four, 200 "
                    "Gb/s SerDes. Pluggable path: 14 to 16 inches of board, up "
                    "to 22 dB (NVIDIA). Here: under half an inch across the "
                    "package, about 4 dB."
                ),
            ),
        ),
        *[_osa(i) for i in range(4, 7)],
        SwitchRegion(
            id="data-fiber", kind="fiber", label="Data fibre · 576 lanes",
            x=50, y=15, w=24, h=8,
            description=L(
                standard=(
                    "Fibre inside the chassis, from the optical engines to the "
                    "faceplate. Every lane is its own fibre in each direction: "
                    "576 out and 576 in for the whole switch. Four lanes each "
                    "way share one MPO connector, which makes one 800 Gb/s "
                    "port. This is where a pluggable switch has copper: the "
                    "signal is already light when it leaves the package."
                ),
                novice=(
                    "Glass fibre inside the box, running from the optical "
                    "engines to the front panel. Every lane of data has a "
                    "fibre to itself in each direction. Four lanes each way "
                    "come together in one connector at the front, and that "
                    "connector is one port. An ordinary switch has copper "
                    "wiring in this place. Here the signal is already light "
                    "when it leaves the chip package."
                ),
                expert=(
                    "Internal fibre, engines to faceplate: one fibre per lane "
                    "per direction, 576 out and 576 in. Four lanes each way "
                    "per MPO, one 800 Gb/s port. Fibre where a pluggable "
                    "switch has copper."
                ),
            ),
        ),
        SwitchRegion(
            id="ghost-trace", kind="ghost",
            photo=PHOTO_QUANTUM_X800_OPENED,
            label="Board trace · not built",
            x=46, y=30, w=30, h=6,
            description=L(
                standard=(
                    "The copper that is not there. In a pluggable switch every "
                    "200 Gb/s lane runs 14 to 16 inches across the circuit "
                    "board from the ASIC to a cage at the faceplate (NVIDIA's "
                    "figure), losing up to 22 dB on the way. That loss is why "
                    "each module needs a DSP to rebuild the signal. It is drawn "
                    "dashed, to scale against the gap between this ASIC and its "
                    "engines, and it lights only on the step that compares the "
                    "two electrical paths."
                ),
                novice=(
                    "Copper wiring that this switch does not have. In an "
                    "ordinary switch every fast lane runs 14 to 16 inches "
                    "across the circuit board, from the main chip to a socket "
                    "at the front, and loses most of its signal strength on "
                    "the way. That loss is why each plug-in module needs a "
                    "special chip to rebuild the signal. The wiring is drawn "
                    "dashed, at its true length compared with the small gap "
                    "between this chip and its optical engines. It lights up "
                    "only on the step that compares the two electrical routes."
                ),
                expert=(
                    "The absent board trace: 14 to 16 inches per 200 Gb/s lane "
                    "and up to 22 dB (NVIDIA), the reason each module carries "
                    "a DSP. Dashed, to scale against the ASIC-to-engine gap; "
                    "lit only on the path-comparison step."
                ),
            ),
        ),
        SwitchRegion(
            id="laser-fiber", kind="fiber", label="Laser fibre · light in",
            x=50, y=45, w=24, h=6,
            description=L(
                standard=(
                    "Fibre carrying steady, unmodulated laser light from the "
                    "external laser sources back to the optical engines. Each "
                    "engine has two laser inputs, so the whole switch has 144, "
                    "one per laser. The light carries no data on this run. It "
                    "is raw material: the engine's modulators put the bits on "
                    "it."
                ),
                novice=(
                    "Fibre that carries plain, steady laser light from the "
                    "laser modules at the front back to the optical engines. "
                    "On this stretch the light carries no data at all. It is "
                    "raw material. The engines put the data onto it."
                ),
                expert=(
                    "CW laser light from the ELS to the engines, unmodulated: "
                    "two inputs per engine, 144 for the switch, one per laser."
                ),
            ),
        ),
        SwitchRegion(
            id="mpo", kind="faceplate", label="144 × MPO",
            photo=PHOTO_MTP_CONNECTOR,
            x=78, y=13, w=10, h=12,
            description=L(
                standard=(
                    "The faceplate's data ports: 144 MPO connectors, one per "
                    "800 Gb/s port. MPO (multi-fibre push-on) is "
                    + term("MPO", "a passive connector that joins a ribbon of fibres at once")
                    + ". It has no electronics, no laser and no power draw. "
                      "The cable plugs straight into the switch. On the "
                      "Q3400-RA, the pluggable switch with the same ASIC, this "
                      "space holds 72 cages."
                ),
                novice=(
                    "The data sockets on the front of the switch: 144 fibre "
                    "connectors, one for each port. The connector joins a "
                    "ribbon of several fibres in one go. It has no electronics "
                    "and no laser in it, and it uses no power. A cable plugs "
                    "straight into the switch. The switch with plug-in modules "
                    "that uses the same main chip has 72 module sockets in "
                    "this space."
                ),
                expert=(
                    "144 MPO connectors, one per 800 Gb/s port: passive, "
                    "unpowered, cable direct to the switch. On the Q3400-RA "
                    "this space holds 72 cages."
                ),
            ),
        ),
        SwitchRegion(
            id="ghost-cages", kind="ghost",
            photo=PHOTO_QSFP_OPENED,
            label="72 cages",
            x=78, y=28, w=10, h=10,
            description=L(
                standard=(
                    "The transceivers that are not there. The same 144 ports on "
                    "a Quantum-X800 Q3400-RA are 72 OSFP cages, each taking a "
                    "twin-port 1.6 Tb/s module. Each module holds a DSP, drivers "
                    "and its own lasers, and NVIDIA says such a module uses "
                    "around 30 W, more than half of it in the DSP. They are "
                    "drawn dashed in the faceplate column, where they would "
                    "stand, and light only on the step that counts them."
                ),
                novice=(
                    "Plug-in modules that this switch does not have. The "
                    "switch with plug-in modules that uses the same main chip "
                    "has 72 sockets for the same 144 ports, each holding a "
                    "module that serves two ports. Every module contains a "
                    "chip to rebuild the signal, parts to drive its lasers, "
                    "and the lasers themselves. NVIDIA says such a module uses "
                    "about 30 watts, and that the signal-rebuilding chip takes "
                    "more than half of that. The modules are drawn dashed "
                    "where they would be, and light up only on the step that "
                    "counts them."
                ),
                expert=(
                    "The absent transceivers: 72 OSFP cages on a Q3400-RA, "
                    "twin-port 1.6 Tb/s modules with DSP, drivers and lasers, "
                    "around 30 W each with more than half in the DSP (NVIDIA). "
                    "Dashed; lit only on the step that counts them."
                ),
            ),
        ),
        SwitchRegion(
            id="els-bank", kind="laser", label="18 × ELS",
            x=78, y=42, w=10, h=14,
            description=L(
                standard=(
                    "The external laser sources (ELS): 18 modules in the "
                    "faceplate, eight lasers each, 144 lasers for the whole "
                    "switch. One laser lights four lanes, where a pluggable "
                    "module has a laser per lane; that is NVIDIA's four-times-"
                    "fewer-lasers claim, and the twin's arithmetic agrees. "
                    "Lasers are the part of an optical link most likely to "
                    "fail, so they are the part kept field-replaceable: an ELS "
                    "is replaced at the faceplate with the switch powered, by a "
                    "service procedure in NVIDIA's hardware manual. That manual "
                    "maps each laser to one MPO connector, so one ELS is 32 "
                    "lanes, eight ports."
                ),
                novice=(
                    "The laser modules in the front panel. There are 18, with "
                    "eight lasers in each, which makes 144 lasers for the "
                    "whole switch. One laser supplies four lanes of data, "
                    "where a plug-in module has one laser for every lane. That "
                    "is the basis of NVIDIA's claim of four times fewer "
                    "lasers, and this twin's arithmetic agrees with it. Lasers "
                    "are the part of an optical link most likely to fail. So "
                    "they are the part that has been kept replaceable. A laser "
                    "module is changed at the front panel with the switch "
                    "still switched on. Each module lights eight ports."
                ),
                expert=(
                    "18 ELS x 8 lasers = 144, one per four lanes against one "
                    "per lane in a pluggable (NVIDIA's four-times-fewer claim; "
                    "the twin's arithmetic agrees). The likeliest failure "
                    "stays a FRU: hot faceplate replacement by the service "
                    "procedure in NVIDIA's manual. One ELS is 32 lanes, eight "
                    "ports."
                ),
            ),
        ),
        SwitchRegion(
            id="far-end", kind="farend", label="Far end",
            x=92, y=13, w=6, h=43,
            description=L(
                standard=(
                    "Everything past the faceplate: the fibre plant, and the "
                    "other end of each link. Between two of these switches both "
                    "ends are co-packaged. At a server the far end is still a "
                    "pluggable transceiver in the network card; The Register "
                    "notes NVIDIA keeps pluggables on its ConnectX-9 adapters. "
                    "The transceiver is deleted from the switch, not from the "
                    "data center."
                ),
                novice=(
                    "Everything beyond the front panel: the building's fibre "
                    "cabling and the far end of every link. Between two "
                    "switches of this kind, neither end has a plug-in module. "
                    "At a server, the far end still has a plug-in module in "
                    "the server's network card. The plug-in module has been "
                    "removed from the switch. It has not been removed from the "
                    "data centre."
                ),
                expert=(
                    "Past the faceplate: fibre plant and far ends. CPO at both "
                    "ends between two of these switches; a pluggable in the "
                    "NIC at a server (The Register on ConnectX-9). Deleted "
                    "from the switch, not from the data center."
                ),
            ),
        ),
        SwitchRegion(
            id="other-packages", kind="package", label="3 more ASIC packages",
            x=20, y=58, w=24, h=8,
            description=L(
                standard=(
                    "The other three ASIC packages, each like the one drawn "
                    "above: one Quantum-X800 ASIC and six optical "
                    "sub-assemblies. Four packages make 24 sub-assemblies, 72 "
                    "engines and 576 lanes, which is 144 ports of 800 Gb/s. "
                    "Some of each ASIC's capacity links the four together "
                    "inside the chassis; NVIDIA does not publish that internal "
                    "wiring, and the twin does not draw it."
                ),
                novice=(
                    "The other three main chips, each with six optical units "
                    "of its own, like the one drawn above. Four of these "
                    "together make up the switch's 144 ports. Some of each "
                    "chip's capacity is used to connect the four chips to one "
                    "another inside the box. NVIDIA does not publish how that "
                    "is wired, and this twin does not draw it."
                ),
                expert=(
                    "Three more packages of one ASIC and six OSAs: 24 OSAs, 72 "
                    "engines, 576 lanes, 144 x 800 Gb/s. Inter-ASIC wiring is "
                    "unpublished and not drawn."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Ports", value="144 × 800 Gb/s InfiniBand (XDR) on MPO connectors"),
        Stat(label="Switching capacity", value="115.2 Tb/s: four Quantum-X800 ASICs at 28.8 Tb/s"),
        Stat(label="Optical engines", value="72 (6 sub-assemblies × 3 engines per ASIC package), 8 × 200 Gb/s each way"),
        Stat(label="Lasers", value="144 in 18 external laser source modules (pluggable build: 576, twin's count)"),
        Stat(label="Pluggable transceivers", value="0 (Q3400-RA, same ports: 72 twin-port modules)"),
        Stat(label="Electrical loss, ASIC to optics (NVIDIA)", value="about 4 dB, against up to 22 dB"),
        Stat(label="Power per 1.6 Tb/s interface (NVIDIA)", value="as low as 9 W, against often 30 W"),
        Stat(label="Whole switch (Lambda)", value="3.95 kW, against 7.0 kW for a standard switch"),
        Stat(label="Maximum power (NVIDIA manual)", value="4.3 kW; Q3400-RA 7,000 W with active cables"),
        Stat(label="Form factor", value="4U, liquid cooled with two fans, 48 V DC busbar (40 to 60 V)"),
        Stat(label="Status", value="Quantum-X Photonics shipping since early 2026 and reported across more than 10,000 GPUs at Lambda in November 2026; Spectrum-X Photonics reported in full production August 2026, with no deployment details published by November 25, 2026"),
    ],
    photo=LIGHTPATH_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA newsroom, Mar 18, 2025 — NVIDIA Announces Spectrum-X Photonics, Co-Packaged Optics Networking Switches",
            url="https://nvidianews.nvidia.com/news/nvidia-spectrum-x-co-packaged-optics-networking-switches-ai-factories",
        ),
        SourceLink(
            label="NVIDIA Technical Blog, Aug 18, 2025 — Scaling AI Factories with Co-Packaged Optics for Better Power Efficiency (30 W / 9 W, 22 dB / 4 dB, model numbers)",
            url="https://developer.nvidia.com/blog/scaling-ai-factories-with-co-packaged-optics-for-better-power-efficiency/",
        ),
        SourceLink(
            label="NVIDIA Technical Blog, Aug 26, 2025 — How Industry Collaboration Fosters NVIDIA Co-Packaged Optics (engines, sub-assemblies, ELS counts)",
            url="https://developer.nvidia.com/blog/how-industry-collaboration-fosters-nvidia-co-packaged-optics",
        ),
        SourceLink(
            label="NVIDIA Technical Blog, Mar 27, 2025 — A New Era in Data Center Networking with NVIDIA Silicon Photonics-based Network Switching (14–16 in against half an inch)",
            url="https://developer.nvidia.com/blog/a-new-era-in-data-center-networking-with-nvidia-silicon-photonics-based-network-switching/",
        ),
        SourceLink(
            label="Lambda, June 1, 2026 — Unbox one of NVIDIA's first co-packaged optics switches with us (Q3450-LD teardown, 3.95 kW against 7.0 kW)",
            url="https://lambda.com/blog/unbox-one-of-nvidias-first-co-packaged-optics-samples-with-lambda",
        ),
        SourceLink(
            label="APNIC Blog (Sharada Yeluri), May 7, 2025 — Co-packaged optics: a deep dive (324 fibres per package, replaceable modules at manufacturing test)",
            url="https://blog.apnic.net/2025/05/07/co-packaged-optics-a-deep-dive/",
        ),
        SourceLink(
            label="The Register, Nov 22, 2025 — Co-packaged optics have officially found their killer app (blast radius, pluggables kept on the NIC)",
            url="https://www.theregister.com/2025/11/22/cpo_ai_nvidia_broadcom/",
        ),
        SourceLink(
            label="StorageReview, Aug 15, 2026 — NVIDIA Spectrum-X Ethernet Photonics enters full production",
            url="https://www.storagereview.com/news/nvidia-spectrum-x-ethernet-photonics-enters-full-production-with-4x-fewer-lasers-and-a-five-vendor-cpo-supply-chain",
        ),
        SourceLink(
            label="Glenn K. Lockwood — Spectrum-X Photonics notes (Q3450-LD in production at Lambda, June 2026)",
            url="https://www.glennklockwood.com/garden/spectrum-x-photonics",
        ),
        SourceLink(
            label="NVIDIA Q32xx and Q34xx XDR 800Gb/s InfiniBand Switch Systems User Manual, v1.6, Nov 24, 2026 (Q3400-RA: 144 ports over 72 OSFP cages, 7,000 W maximum; Q3450-LD: 144 MPO, 18 ELS, 4.3 kW maximum, two fans)",
            url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/introduction",
        ),
        SourceLink(
            label="Same manual — FRU Replacements (ELS: 8 lasers each, one per MPO connector, Class 4; replacement through NVIDIA service)",
            url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/fru-replacements",
        ),
        SourceLink(
            label="Same manual — ELS Replacement Procedure for Q3450-LD Systems (extraction tool, connector inspection and cleaning, 30-minute limit)",
            url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/els-replacement-procedure-for-q3450-ld-systems",
        ),
        SourceLink(
            label="GCN, Nov 18, 2026 — Lambda connects 10,000 Blackwell Ultra GPUs with NVIDIA photonics switches (secondary report of the SC26 announcement)",
            url="https://gcn.com/?p=23342",
        ),
        SourceLink(
            label="NVIDIA Spectrum-6 SN6000 Switch Systems Hardware User Manual, Nov 2026 (SN6810-LD and SN6800-LD ordering numbers, MMC-16 ports, QSFP112 ports)",
            url="https://networking-docs.nvidia.com/sn6000hw/ordering-information",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
LIGHTPATH_INTRO_TITLE = L(
    novice="How a switch lost the plug-in parts on its front",
    plain="Where the transceiver went",
    standard="The pluggable transceiver is deleted",
    technical="Q3450-LD: one lane's path, CPO against pluggable",
    expert="CPO: 0 pluggables, ~4 dB, ELS-fed",
)

LIGHTPATH_INTRO = L(
    novice=(
        "Follow one bit of data out of a network switch. It starts as "
        "electricity in the switch chip and has to leave as light in a glass "
        "fibre. The counters on the right follow two switches at once: this "
        "one, and an ordinary one with plug-in transceivers on its front. "
        "Watch the transceiver row: this switch has none at every step, the "
        "ordinary one has 72. Then watch what that costs. Near the end two "
        "things break. The first is fixed from the front in minutes. The "
        "second is not, and that step stays on screen longest."
    ),
    plain=(
        "The trace follows one bit out through a port of NVIDIA's Q3450-LD: "
        "laser light in from the shared sources, a short electrical hop "
        "across the package, a modulator that puts the bit on the light, and "
        "out through a fibre connector. Each step also carries the same 144 "
        "ports built with pluggable transceivers. A ledger step totals the "
        "power and loss. Two failure steps follow: a laser module, swapped "
        "at the faceplate, and an optical sub-assembly, which is not."
    ),
    standard=(
        "The trace follows one bit through a port of the Quantum-X Photonics "
        "Q3450-LD: the external laser sources light, the ASIC's SerDes "
        "drives under half an inch of package, a micro-ring modulator puts "
        "the bit on the light, and it leaves through an MPO connector with "
        "no transceiver in the path. Every step carries a counterfactual, "
        "the same 144 ports on 72 pluggable modules. A ledger step sets "
        "NVIDIA's per-interface figures against each other. Then the cost: "
        "a failed laser module takes eight ports and is swapped at the "
        "faceplate; a failed optical sub-assembly takes six and has no "
        "faceplate repair, and it is the longest stage."
    ),
    technical=(
        "Steps 0-6: bring-up along one lane (ELS on, 200G SerDes across the "
        "package at ~4 dB, MRM, MPO out, link). Step 7: ledger, 72 x 9 W "
        "against 72 x 30 W (NVIDIA per-interface figures, twin's "
        "multiplication). Steps 8-9: ELS fault (32 lanes, FRU) and OSA "
        "fault (24 lanes, chassis service, max dwell). Counterfactual per "
        "step: Q3400-RA-style, 72 twin-port DSP modules, 576 lasers."
    ),
    expert=(
        "One lane, CPO vs pluggable CF; ledger; ELS fault (FRU) then OSA "
        "fault (not)."
    ),
)
