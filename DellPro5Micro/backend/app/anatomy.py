"""Map of a Dell Pro 5 Micro and its power path, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where the watts go, not a board
photo (project scope guardrail).

The drawing is built around one boundary, the chassis wall. Left of it is
what sits outside the 1.17-litre box: the wall outlet, the external AC
adapter, and the bus-powered devices the USB ports feed. Right of it is the
box. Its left edge is a column of connectors (the DC-in jack level with the
adapter, the USB ports level with the devices they power), and its interior
is laptop parts: on-board voltage regulators, the embedded controller, a
mobile Core Ultra processor under a heatsink with one blower, two SO-DIMMs,
two M.2 SSDs and a Wi-Fi card.

The geometry makes the twin's argument in space. The only region that
converts AC to DC is outside the chassis; nothing of that kind is drawn
inside. The heatsink and blower are the largest thing in the box and sit
directly over the processor. And the adapter is drawn larger than the
processor it feeds, which is roughly true of the real objects.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_OPTIPLEX_3060_MICRO = Photo(
    url="/photos/optiplex-3060-micro-1600.webp",
    caption="A Dell OptiPlex 3060 Micro, an earlier generation of Dell's one-litre desktop, not the Pro 5 Micro this twin models. There is no power supply in a case this size; it sits outside, as a brick.",
    credit="Cjp24 · CC BY-SA 4.0 · Wikimedia Commons",
)

ANATOMY = DeskAnatomy(
    id="pro-5-micro-p5m1260",
    name="Dell Pro 5 Micro (P5M1260) · 90 W external adapter",
    vendor="Dell Technologies",
    form_factor="Micro desktop, 182 x 178 x 36 mm, about 1.17 litres (StorageReview)",
    generation="Intel Core Ultra Series 3 (Panther Lake) mobile processors",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "The Dell Pro 5 Micro is a desktop computer about the size of a "
            "thick paperback: a little over one litre. It is that small "
            "because it is built from the parts of a laptop. The processor "
            "is a laptop processor, the memory is on the short sticks "
            "laptops use (called SO-DIMMs), the drives are the gum-stick "
            "kind (called M.2), and the power supply is not inside the box "
            "at all. It is the brick on the floor, the same sort of adapter "
            "a laptop has. This map is drawn around the wall of the box. On "
            "the left, outside, are the wall socket, the adapter, and the "
            "gadgets you plug into the USB ports. On the right is the box "
            "itself. The adapter is rated at 90 watts, and that number is "
            "the whole machine's allowance: the processor, the memory, the "
            "drives, the fan and anything the USB ports power all share it. "
            "Inside, the biggest thing is the metal heatsink and its one "
            "fan, sitting on top of the processor. A small box with one fan "
            "can only get rid of so much heat, so after the first burst of "
            "a long job the machine runs a little slower. That is the price "
            "of the size. Next to nothing was given up in what it can do "
            "day to day; what was given up is headroom."
        ),
        plain=(
            "The Dell Pro 5 Micro is a 1.17-litre desktop built from laptop "
            "parts: a mobile processor, SO-DIMM memory (the short modules "
            "laptops use), M.2 solid-state drives, and an external power "
            "adapter in place of an internal power supply. The map is drawn "
            "around the chassis wall. Outside, on the left, are the wall "
            "outlet, the 90 W adapter and the devices the USB ports power. "
            "Inside, on the right, a column of connectors leads to the "
            "voltage regulators, the processor under its heatsink and "
            "single blower, the memory, the drives and the Wi-Fi card. The "
            "adapter's 90 W rating is the budget for all of it, including "
            "whatever the ports hand on to other devices. The heatsink is "
            "the largest thing in the box, and it is still small, so a long "
            "all-core job settles a few percent below its opening speed. "
            "The trade is a ceiling on power and heat in exchange for a "
            "desktop that fits behind a monitor."
        ),
        standard=(
            "The Dell Pro 5 Micro (P5M1260) is a 1.17-litre desktop built "
            "from laptop parts, and this map is drawn around the boundary "
            "that follows from that: the chassis wall. Outside it, on the "
            "left, are the wall outlet, the external 90 W AC adapter (a "
            "4.5 mm barrel plug at 19.5 V; a 100 W USB Type-C adapter is "
            "the alternative), and the bus-powered devices the USB ports "
            "feed. Inside, a column of connectors on the chassis edge leads "
            "to the on-board voltage regulators, an embedded controller "
            "with Intel vPro management, a mobile Intel Core Ultra Series 3 "
            "processor (up to the Core Ultra 7 366H) under a heatsink with "
            "one blower, two DDR5 SO-DIMM slots, two M.2 SSD slots and an "
            "M.2 Wi-Fi card. There is no AC-to-DC supply in the box and no "
            "slot for a graphics card. The adapter's rating is therefore "
            "the whole machine's power budget, shared by the processor, "
            "the memory, the drives, the fan and whatever the ports deliver "
            "to other devices. The heat ceiling is the other half of the "
            "trade: StorageReview's 30-minute all-core loop settled at "
            "about 95% of its first pass. The watts in this twin are "
            "illustrative; Dell publishes the adapter ratings and not the "
            "draw."
        ),
        technical=(
            "P5M1260: 1.17 L, 182 x 178 x 36 mm. Outside the chassis: mains, "
            "a 90 W 19.5 V barrel adapter (or 100 W USB-C PD), bus-powered "
            "USB loads. Chassis edge: DC-in, USB, HDMI and DisplayPort, "
            "1 GbE, one option-module bay. Inside: DC-DC regulators, EC "
            "plus vPro Enterprise with AMT, Core Ultra 5 335 or Core Ultra "
            "7 366H (4P + 8E + 4LPE, 25 W base) under a heatsink and one "
            "blower, 2 x DDR5 SO-DIMM (16 to 64 GB), 2 x M.2 2230/2280, "
            "M.2 2230 WLAN. No internal AC-DC stage, no card slot. Budget: "
            "sum of all loads including downstream USB must not exceed the "
            "adapter rating. Thermal ceiling: sustained all-core about "
            "0.954 of first pass (StorageReview). Per-component watts are "
            "illustrative."
        ),
        expert=(
            "1.17 L, mobile H-class SoC, 2 x SO-DIMM, 2 x M.2, one blower. "
            "External 90 W brick (or 100 W USB-C PD) is the only AC-DC "
            "stage and the whole budget, USB loads included. Sustained "
            "about 0.954 of burst (StorageReview)."
        ),
    ),
    regions=[
        # ---- Outside the box ---------------------------------------------
        DeskRegion(
            id="mains", kind="mains", label="Wall outlet", zone="outside",
            x=3, y=4, w=17, h=10,
            description=L(
                standard=(
                    "Alternating current from the building. Nothing in the "
                    "chassis touches it: the conversion to low-voltage direct "
                    "current happens in the adapter, on the floor."
                ),
                novice=(
                    "The socket in the wall, which supplies the building's "
                    "alternating current. Nothing inside the computer's case ever "
                    "touches it. The adapter on the floor turns it into the "
                    "low-voltage direct current the computer uses."
                ),
                expert=(
                    "Building AC. Never enters the chassis; AC-to-DC conversion is "
                    "in the adapter."
                ),
            ),
        ),
        DeskRegion(
            id="adapter", kind="adapter", label="90 W adapter", zone="outside",
            x=3, y=20, w=17, h=14,
            description=L(
                standard=(
                    "The external AC adapter, the machine's only AC-to-DC "
                    "conversion stage. The unit StorageReview tested shipped "
                    "with a 90 W adapter on a 4.5 mm barrel plug (19.5 V, "
                    "4.62 A); a 100 W USB Type-C adapter is offered at the same "
                    "price, and the rear Type-C port accepts 100 W, so a "
                    "monitor or dock that supplies USB Power Delivery can be "
                    "the adapter. Its rating is the budget for everything in "
                    "the box and everything the ports power. Its conversion "
                    "loss is shed here, outside the chassis, which is heat the "
                    "blower never has to move. The same idea appears in the "
                    "DellAlienware and DellThunderboltDock twins; the "
                    "DellProMaxTowerT2 twin is the opposite case, with the "
                    "supply inside the case and sized for a graphics card."
                ),
                novice=(
                    "The power adapter, a brick on the cable outside the computer. "
                    "It is the only place where the alternating current from the "
                    "wall is turned into the direct current the machine runs on. "
                    "The unit StorageReview tested came with a 90 W adapter on a "
                    "round 4.5 mm barrel plug (19.5 volts, 4.62 amps). A 100 W "
                    "adapter with a USB Type-C plug is offered at the same price. "
                    "The Type-C port on the back accepts 100 W, so a monitor or "
                    "dock that supplies power over USB (USB Power Delivery) can do "
                    "the adapter's job. The adapter's rating is the budget for "
                    "everything in the box and everything the ports supply power "
                    "to. Converting electricity always wastes a little as heat. "
                    "Here that heat is given off outside the case, so the blower "
                    "inside never has to move it. The DellAlienware and "
                    "DellThunderboltDock twins show the same idea. The "
                    "DellProMaxTowerT2 twin is the opposite case: its supply is "
                    "inside the case and sized for a graphics card."
                ),
                expert=(
                    "External adapter, the only AC-to-DC stage. 90 W on a 4.5 mm "
                    "barrel (19.5 V, 4.62 A) as tested; 100 W Type-C at the same "
                    "price; the rear Type-C accepts 100 W, so a USB PD monitor or "
                    "dock can serve. Its rating is the budget for the box and its "
                    "ports. Conversion loss is shed outside the chassis. Compare "
                    "DellAlienware and DellThunderboltDock; DellProMaxTowerT2 is "
                    "the internal-supply opposite."
                ),
            ),
        ),
        DeskRegion(
            id="usb-devices", kind="peripheral", label="USB devices", zone="outside",
            x=3, y=40, w=17, h=14,
            description=L(
                standard=(
                    "Bus-powered devices: portable drives, a webcam, a phone "
                    "charging. They have no supply of their own, so every watt "
                    "they use comes through the Pro 5 Micro's ports and out of "
                    "the same adapter budget. The power is delivered here, "
                    "outside the box, so it is not heat the blower removes."
                ),
                novice=(
                    "Things plugged into the USB ports that take their power from "
                    "the computer: portable drives, a webcam, a phone on charge. "
                    "Such devices are called bus-powered. They have no power "
                    "supply of their own, so every watt they use passes through "
                    "the Pro 5 Micro's ports and comes out of the same adapter "
                    "budget. That power is used out here, outside the box. It does "
                    "not become heat the blower has to remove."
                ),
                expert=(
                    "Bus-powered loads (portable drives, webcam, charging phone). "
                    "Every watt comes through the ports from the adapter budget, "
                    "and is dissipated outside the box, not by the blower."
                ),
            ),
        ),
        # ---- The chassis edge --------------------------------------------
        DeskRegion(
            id="dc-in", kind="dcin", label="DC in", zone="chassis",
            x=28, y=20, w=5, h=14,
            description=L(
                standard=(
                    "The 4.5 mm DC-in jack. Direct current at 19.5 V arrives "
                    "here, already converted. The rear USB Type-C port "
                    "(20 Gbit/s, DisplayPort Alt Mode) can take the machine's "
                    "power in its place at up to 100 W, which lets one cable "
                    "from a monitor carry both power and picture. Either way, "
                    "this is the single point where the budget enters."
                ),
                novice=(
                    "The round 4.5 mm socket where the adapter plugs in. Direct "
                    "current at 19.5 volts arrives here, already converted from "
                    "the wall supply. The USB Type-C port on the back can take the "
                    "machine's power in place of this socket, at up to 100 W. That "
                    "port also sends out the picture (DisplayPort Alt Mode), so "
                    "one cable from a monitor can carry both power and picture. "
                    "Whichever is used, this is the single point where the whole "
                    "power budget enters the machine."
                ),
                expert=(
                    "4.5 mm DC-in at 19.5 V. The rear Type-C (20 Gbit/s, DP Alt "
                    "Mode) can replace it at up to 100 W for single-cable power "
                    "and video. Either way, the one entry point for the budget."
                ),
            ),
        ),
        DeskRegion(
            id="usb-ports", kind="usb", label="USB ports", zone="chassis",
            x=28, y=40, w=5, h=14,
            description=L(
                standard=(
                    "Seven fixed USB ports: on the front a 5 Gbit/s Type-A and "
                    "a 10 Gbit/s Type-C; on the rear two USB 2.0 with Smart "
                    "Power On, two 5 Gbit/s Type-A, and the 20 Gbit/s Type-C. "
                    "Each one is a small power outlet. What they deliver to "
                    "bus-powered devices is drawn from the adapter like any "
                    "internal load. Dell does not publish a combined power "
                    "limit for the ports."
                ),
                novice=(
                    "The machine has seven USB ports that every unit comes with. "
                    "On the front are a Type-A port at 5 gigabits a second and a "
                    "Type-C port at 10. On the back are two older USB 2.0 ports "
                    "with Smart Power On, two Type-A ports at 5 gigabits a second, "
                    "and the Type-C port at 20. Each port also supplies power to "
                    "whatever is plugged into it. That power is taken from the "
                    "adapter just like the power for any part inside the box. Dell "
                    "does not publish a limit on how much the ports can supply in "
                    "total."
                ),
                expert=(
                    "Seven fixed USB ports: front 5 Gbit/s Type-A and 10 Gbit/s "
                    "Type-C; rear 2 x USB 2.0 (Smart Power On), 2 x 5 Gbit/s "
                    "Type-A, 20 Gbit/s Type-C. Port power is an adapter load like "
                    "any other. No published combined limit."
                ),
            ),
        ),
        DeskRegion(
            id="module-bay", kind="module", label="Option port", zone="chassis",
            x=28, y=4, w=5, h=10,
            description=L(
                standard=(
                    "One configurable rear bay, fitted at order time. "
                    "StorageReview lists the choices: USB Type-C with "
                    "DisplayPort Alt Mode, DisplayPort 2.1, HDMI 2.1, VGA, two "
                    "USB Type-A, PS/2 with serial, serial alone, 1 GbE fibre, "
                    "or a dual DisplayPort 1.4a module that raises the display "
                    "count to six. It is the machine's one expansion point: "
                    "there is no slot for a card."
                ),
                novice=(
                    "One bay on the back that is fitted with a port chosen when "
                    "the machine is ordered. StorageReview lists the choices: USB "
                    "Type-C that can also carry a picture (DisplayPort Alt Mode), "
                    "DisplayPort 2.1, HDMI 2.1, VGA, two USB Type-A ports, PS/2 "
                    "with serial, serial alone, a 1-gigabit fibre network port, or "
                    "a module with two DisplayPort 1.4a outputs that raises the "
                    "number of displays to six. This bay is the only way to expand "
                    "the machine. There is no slot for an add-in card."
                ),
                expert=(
                    "One order-time rear bay (StorageReview): Type-C with DP Alt "
                    "Mode, DP 2.1, HDMI 2.1, VGA, dual USB-A, PS/2 with serial, "
                    "serial, 1 GbE fibre, or dual DP 1.4a for six displays. The "
                    "only expansion point; no card slot."
                ),
            ),
        ),
        # ---- Inside the box ----------------------------------------------
        DeskRegion(
            id="regulators", kind="regulator", label="Voltage regulators", zone="chassis",
            x=36, y=20, w=10, h=14,
            description=L(
                standard=(
                    "On-board DC-to-DC converters that step the adapter's "
                    "19.5 V down to what each part uses: about a volt for the "
                    "processor's cores, a little more for memory, 3.3 V and 5 V "
                    "for drives and ports. They convert DC to DC only. Their "
                    "losses are counted in this twin's platform column, and the "
                    "split is illustrative."
                ),
                novice=(
                    "Small converters on the main board. The adapter delivers 19.5 "
                    "volts, and no part inside uses that directly. The converters "
                    "step it down to what each part needs: about one volt for the "
                    "processor's cores, a little more for memory, and 3.3 and 5 "
                    "volts for drives and ports. They only change one "
                    "direct-current voltage into another. They waste a little "
                    "power doing it, and this twin counts that loss in its "
                    "platform column. The way the loss is divided up is "
                    "illustrative."
                ),
                expert=(
                    "On-board DC-to-DC regulators from 19.5 V: about 1 V for "
                    "cores, a little more for memory, 3.3 V and 5 V for drives and "
                    "ports. Losses sit in the platform column; the split is "
                    "illustrative."
                ),
            ),
        ),
        DeskRegion(
            id="management", kind="management", label="EC + vPro", zone="chassis",
            x=36, y=40, w=10, h=14,
            description=L(
                standard=(
                    "The embedded controller (EC), "
                    + term("embedded controller", "a microcontroller that watches the power button, sequences the rails and drives the fan")
                    + ", and Intel vPro Enterprise with Active Management "
                    "Technology (AMT), which lets an administrator reach the "
                    "machine over the wired network while the operating system "
                    "is down. Both run on standby power from the moment the "
                    "adapter is connected. The standby draw shown is "
                    "illustrative."
                ),
                novice=(
                    "Two parts that are awake whenever the adapter is plugged in, "
                    "even with the computer off. The embedded controller, EC, is a "
                    "small chip that watches the power button, switches on the "
                    "internal power supplies (rails) in the right order, and runs "
                    "the fan. Intel vPro Enterprise with Active Management "
                    "Technology, AMT, lets an administrator reach the machine over "
                    "the wired network while its operating system is not running. "
                    "Both run on standby power from the moment the adapter is "
                    "connected. The standby wattage shown is illustrative."
                ),
                expert=(
                    "EC (power button, rail sequencing, fan) and Intel vPro "
                    "Enterprise with AMT (out-of-band access over wired Ethernet). "
                    "Both on standby power from adapter connect; standby draw "
                    "illustrative."
                ),
            ),
        ),
        DeskRegion(
            id="cooling", kind="cooling", label="Heatsink + blower", zone="chassis",
            x=50, y=4, w=30, h=16,
            description=L(
                standard=(
                    "A heatsink over the processor and one blower that pushes "
                    "air through it. It is the largest part in the box and the "
                    "reason sustained work runs below burst: a litre of chassis "
                    "and one fan can move only so much heat. Dell says the "
                    "system runs about 10% cooler than the previous model "
                    "(reported by Liliputing; the test conditions are not "
                    "given). StorageReview found no processor temperature "
                    "sensor its tools could read, so this twin shows fan duty "
                    "and heat to remove, both illustrative, and no temperature."
                ),
                novice=(
                    "A heatsink, a block of metal fins, sits on the processor, and "
                    "one blower pushes air through it. It is the largest part in "
                    "the box. It is also why long jobs run a little slower than "
                    "short bursts: a case of one litre with one fan can only move "
                    "so much heat. Dell says the system runs about 10% cooler than "
                    "the previous model. Liliputing reported that, and the test "
                    "conditions are not given. StorageReview's tools could not "
                    "find a processor temperature sensor to read. So this twin "
                    "shows how hard the fan is working and how much heat there is "
                    "to remove, both illustrative, and shows no temperature."
                ),
                expert=(
                    "Heatsink and single blower: the largest part, and why "
                    "sustained runs below burst. Dell claims about 10% cooler than "
                    "the previous model (via Liliputing, no conditions). No "
                    "readable CPU temperature sensor per StorageReview, so the "
                    "twin shows fan duty and heat, both illustrative, and no "
                    "temperature."
                ),
            ),
        ),
        DeskRegion(
            id="soc", photo=PHOTO_OPTIPLEX_3060_MICRO, kind="soc", label="Core Ultra 7 366H", zone="chassis",
            x=50, y=22, w=14, h=12,
            description=L(
                standard=(
                    "An Intel Core Ultra Series 3 (Panther Lake) mobile "
                    "processor, soldered to the board as in a laptop. The Core "
                    "Ultra 7 366H vPro has 16 cores (4 performance, 8 "
                    "efficient, 4 low-power efficient), 16 threads, up to "
                    "4.8 GHz, a 25 W base power and integrated graphics with "
                    "four Xe3 cores; the Core Ultra 5 335 vPro is the 8-core "
                    "option. The neural processing unit (NPU) is rated at 50 "
                    "TOPS (47 on the 335), which is what makes this, in Dell's "
                    "words, its first Pro desktop to support Copilot+. The "
                    "DellXPS14 twin runs the same processor family on a "
                    "battery. The power limits Dell sets for burst and "
                    "sustained work are not published; this twin's 60 W and "
                    "52 W are illustrative."
                ),
                novice=(
                    "The processor: an Intel Core Ultra Series 3 chip, code-named "
                    "Panther Lake, of a kind made for laptops and soldered to the "
                    "board as it would be in one. The Core Ultra 7 366H vPro has "
                    "16 cores, the units that do the computing: 4 performance "
                    "cores, 8 efficient ones and 4 low-power efficient ones. It "
                    "runs at up to 4.8 GHz, has a base power of 25 W, and has "
                    "graphics built in, with four Xe3 cores. The Core Ultra 5 335 "
                    "vPro is the 8-core choice. Each has a neural processing unit, "
                    "NPU, a part built for running AI models, rated at 50 TOPS (47 "
                    "on the 335). That is what makes this, in Dell's words, its "
                    "first Pro desktop to support Copilot+. The DellXPS14 twin "
                    "runs the same processor family on a battery. Dell does not "
                    "publish the power limits it sets for short bursts and for "
                    "sustained work. The 60 W and 52 W in this twin are "
                    "illustrative."
                ),
                expert=(
                    "Soldered mobile Core Ultra Series 3 (Panther Lake). Core "
                    "Ultra 7 366H vPro: 16 cores (4P + 8E + 4LPE), 16 threads, up "
                    "to 4.8 GHz, 25 W base power, four-Xe3-core iGPU; Core Ultra 5 "
                    "335 vPro is the 8-core option. NPU 50 TOPS (47 on the 335), "
                    "hence Dell's first Copilot+ Pro desktop. Same family as the "
                    "DellXPS14 twin. Burst and sustained limits unpublished; 60 W "
                    "and 52 W are illustrative."
                ),
            ),
        ),
        DeskRegion(
            id="sodimm-a", kind="memory", label="SO-DIMM 1", zone="chassis",
            x=68, y=22, w=12, h=5,
            description=L(
                standard=(
                    "The first of two DDR5 SO-DIMM slots. A SO-DIMM (small "
                    "outline dual in-line memory module) is "
                    + term("SO-DIMM", "the short memory stick laptops use")
                    + ". The two slots take 16 to 64 GB in "
                    "total at 5600, 6400 or 7200 MT/s depending on processor "
                    "and configuration. Being socketed, the memory can be "
                    "replaced, unlike the soldered LPDDR5X in the XPS 14."
                ),
                novice=(
                    "The first of two memory slots. They take DDR5 SO-DIMMs. A "
                    "SO-DIMM, short for small outline dual in-line memory module, "
                    "is the short memory stick that laptops use. Together the two "
                    "slots hold from 16 to 64 GB, at a speed of 5600, 6400 or 7200 "
                    "MT/s depending on the processor and configuration. The memory "
                    "plugs into a socket, so it can be replaced. The LPDDR5X "
                    "memory in the XPS 14 is soldered down and cannot."
                ),
                expert=(
                    "First of two DDR5 SO-DIMM slots: 16 to 64 GB total at 5600, "
                    "6400 or 7200 MT/s by processor and configuration. Socketed, "
                    "unlike the XPS 14's soldered LPDDR5X."
                ),
            ),
        ),
        DeskRegion(
            id="sodimm-b", kind="memory", label="SO-DIMM 2", zone="chassis",
            x=68, y=29, w=12, h=5,
            description=(
                "The second SO-DIMM slot, identical to the first. "
                "StorageReview's unit carried two 32 GB DDR5-5600 modules. "
                "Notebookcheck notes the machine cannot currently be "
                "ordered with error-correcting (ECC) memory."
            ),
        ),
        DeskRegion(
            id="m2-a", kind="storage", label="M.2 SSD 1", zone="chassis",
            x=50, y=38, w=14, h=7,
            description=L(
                standard=(
                    "The first of two M.2 slots for solid-state drives, "
                    "accepting the 2230 and 2280 lengths; Dell lists the bus "
                    "speed as up to PCIe Gen 4. The work is kept here, on the "
                    "desk, which is the opposite of the DellThinClient twin: "
                    "that machine shares this chassis size and stores nothing "
                    "of the user's."
                ),
                novice=(
                    "The first of two slots for solid-state drives. The slots are "
                    "the M.2 kind and take drives of two lengths, called 2230 and "
                    "2280. Dell lists the connection speed as up to PCIe Gen 4. "
                    "This is where the user's work is kept: here, in the box on "
                    "the desk. The DellThinClient twin is the opposite. That "
                    "machine has the same size of case and stores nothing of the "
                    "user's."
                ),
                expert=(
                    "First of two M.2 2230/2280 SSD slots, up to PCIe Gen 4 per "
                    "Dell. Work is stored locally, the opposite of the "
                    "DellThinClient twin, which shares the chassis size and stores "
                    "nothing."
                ),
            ),
        ),
        DeskRegion(
            id="m2-b", kind="storage", label="M.2 SSD 2", zone="chassis",
            x=50, y=47, w=14, h=7,
            description=(
                "The second M.2 SSD slot, identical to the first. Two "
                "drives allow a mirrored pair or a separate data volume. "
                "The largest configuration Notebookcheck reports is 2 TB."
            ),
        ),
        DeskRegion(
            id="wifi", kind="wireless", label="Wi-Fi card", zone="chassis",
            x=68, y=38, w=12, h=7,
            description=(
                "A third M.2 slot, 2230 length, for the wireless card: "
                "Intel Wi-Fi 7 BE211 with Bluetooth 6.0 as tested, with "
                "Intel BE213 and MediaTek Wi-Fi 6E MT7922 as the other "
                "options (StorageReview). An external antenna connector is "
                "optional."
            ),
        ),
        DeskRegion(
            id="video-out", kind="video", label="HDMI + DP", zone="chassis",
            x=84, y=22, w=12, h=12,
            description=L(
                standard=(
                    "HDMI 2.1 and DisplayPort 1.4a outputs on the rear, driven "
                    "by the processor's integrated graphics. With the Type-C "
                    "port's DisplayPort Alt Mode the base machine runs three "
                    "displays, four with DisplayPort daisy-chaining. There is "
                    "no discrete graphics option of any kind."
                ),
                novice=(
                    "Two sockets on the back for monitors, one HDMI 2.1 and one "
                    "DisplayPort 1.4a. The picture comes from the graphics built "
                    "into the processor. Counting the Type-C port, which can also "
                    "carry a picture (DisplayPort Alt Mode), the base machine runs "
                    "three displays, or four when monitors are chained one to the "
                    "next over DisplayPort. No separate graphics card of any kind "
                    "is offered."
                ),
                expert=(
                    "HDMI 2.1 and DP 1.4a on the iGPU. With Type-C DP Alt Mode, "
                    "three displays, four with daisy-chaining. No discrete "
                    "graphics option."
                ),
            ),
        ),
        DeskRegion(
            id="ethernet", kind="network", label="1 GbE", zone="chassis",
            x=84, y=38, w=12, h=16,
            description=L(
                standard=(
                    "The RJ45 gigabit Ethernet port on an Intel i219-LM "
                    "controller. It is the path vPro's Active Management "
                    "Technology uses to reach the machine while it is off, so "
                    "it stays live on standby power."
                ),
                novice=(
                    "The socket for the wired network (an RJ45 gigabit Ethernet "
                    "port), run by an Intel i219-LM controller chip. vPro's Active "
                    "Management Technology uses this port to reach the machine "
                    "while it is switched off. For that reason it stays live on "
                    "standby power."
                ),
                expert=(
                    "RJ45 1 GbE on an Intel i219-LM. AMT's path to the machine "
                    "while off, so live on standby."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro 5 Micro (P5M1260)"),
        Stat(label="Size", value="182 x 178 x 36 mm, about 1.17 litres, 1.10 to 1.32 kg (StorageReview)"),
        Stat(label="Processors", value="Intel Core Ultra 5 335 vPro · Core Ultra 7 366H vPro (16 cores, 25 W base)"),
        Stat(label="Memory", value="Two DDR5 SO-DIMM slots, 16 to 64 GB"),
        Stat(label="Storage", value="Two M.2 2230/2280 SSD slots, plus an M.2 2230 slot for Wi-Fi"),
        Stat(label="Power", value="External: 90 W 4.5 mm barrel (19.5 V, 4.62 A) or 100 W USB Type-C"),
        Stat(label="AC-to-DC supplies inside the chassis", value="None"),
        Stat(label="Expansion", value="One option-port bay; no card slot"),
        Stat(label="Sustained all-core vs first pass", value="About 95% over 30 minutes (StorageReview, Cinebench loop)"),
        Stat(label="Thermals (Dell's claim)", value="About 10% cooler than the previous model (via Liliputing)"),
        Stat(label="Availability", value="On sale since spring 2026 (Liliputing: from March 31; Notebookcheck: worldwide by April 8)"),
        Stat(label="Watts in this twin", value="Illustrative, except the adapter ratings and the 25 W base power"),
    ],
    sources=[
        SourceLink(
            label="StorageReview — Dell Pro 5 Micro review, November 2026 (model P5M1260, dimensions, processors, SO-DIMM and M.2 slots, 90 W barrel / 100 W USB-C adapters, ports, option modules, 30-minute Cinebench loop)",
            url="https://www.storagereview.com/review/dell-pro-5-micro-review",
        ),
        SourceLink(
            label="Liliputing — Dell Pro 5 Micro is an Intel Panther Lake mini PC for business, March 2026 (launch specifications, Dell's Copilot+ and 10%-cooler claims, availability from March 31)",
            url="https://liliputing.com/dell-pro-5-micro-is-an-intel-panther-lake-mini-pc-for-business/",
        ),
        SourceLink(
            label="Notebookcheck — Dell releases new mini PC globally with Intel Panther Lake and up to 64 GB RAM, April 2026 (worldwide sale, prices, 2 TB maximum, no ECC option)",
            url="https://www.notebookcheck.net/Dell-releases-new-mini-PC-globally-with-Intel-Panther-Lake-and-up-to-64-GB-RAM.1268798.0.html",
        ),
        SourceLink(
            label="Notebookcheck — Dell launches new mini PC with up to 64 GB RAM and Intel Panther Lake (launch report; adapter options, seen in search results only)",
            url="https://www.notebookcheck.net/Dell-launches-new-mini-PC-with-up-to-64-GB-RAM-and-Intel-Panther-Lake.1258704.0.html",
        ),
        SourceLink(
            label="Dell — Dell Pro 5 Micro P5M1260 Setup and Specifications (confirms the product name and model number; the specification tables did not load when this twin was written)",
            url="https://www.dell.com/support/manuals/en-us/dell-pro-p5m1260-micro/dellpro5-micro-p5m1260_ss_a00",
        ),
        SourceLink(
            label="Dell — Setup and Specifications, PDF edition (90 W barrel and 100 W USB Type-C adapters, 20 V at 5 A)",
            url="https://dl.dell.com/content/manual28210416-dell-pro-5-micro-p5m1260-setup-and-specifications.pdf?language=en-us",
        ),
    ],
)


DAY_INTRO_TITLE = L(
    novice="One working day on a 90-watt allowance",
    plain="A day on the adapter: every watt has to fit in 90",
    standard="A day on the adapter: the brick is the budget",
    technical="Power ledger against a 90 W external adapter: standby, boot, idle, burst, sustained, ports loaded",
    expert="Adapter-budget ledger trace",
)

DAY_INTRO = L(
    novice=(
        "Follow a small desktop computer through one working day. The Dell "
        "Pro 5 Micro has no power supply inside it. Its power comes from a "
        "brick on the floor, the kind a laptop uses, and that brick can "
        "deliver 90 watts and no more. Everything shares that allowance: "
        "the processor, the memory, the drives, the fan, and anything you "
        "plug into the USB ports. Step through the day and watch the "
        "machine being plugged in, started, left idle, given a heavy job, "
        "kept on that job for half an hour, and then asked to power some "
        "USB gadgets as well. Two numbers to watch. Watts over budget "
        "stays at zero the whole day, even at the busiest moment, when "
        "only 5 watts are spare. And performance starts the heavy job at "
        "100 and settles at 95, because one small fan can only carry away "
        "so much heat. Those two limits are what a one-litre desktop costs."
    ),
    plain=(
        "Follow a Dell Pro 5 Micro through a working day on its external "
        "90 W adapter. The box has no internal power supply, so the "
        "adapter's rating is the budget for the processor, memory, drives, "
        "fan and whatever the USB ports power. The day goes from unplugged "
        "to standby, boot, idle, a burst of all-core work, the same work "
        "half an hour later, the same work with USB devices drawing 15 W, "
        "and sleep. Watch watts over budget stay at zero while headroom "
        "shrinks to 5 W, and watch performance settle from 100 to 95 once "
        "the heat catches up."
    ),
    standard=(
        "Follow a Dell Pro 5 Micro (Core Ultra 7 366H) through a working "
        "day on its external 90 W adapter. There is no power supply in the "
        "chassis, so the adapter's rating is the budget for everything: "
        "the processor package, memory, drives, the platform (fan, "
        "regulators, network), and whatever the USB ports deliver to other "
        "devices. Each step is a stretch of the day at constant draw, and "
        "the engine sums a five-column ledger against the rating. Watch "
        "over-budget watts read zero on every step while headroom falls to "
        "5 W with the ports loaded, and watch performance settle at 95% of "
        "the first pass during the sustained run, the figure StorageReview "
        "measured. The adapter ratings and that ratio are sourced; the "
        "watts per component are illustrative."
    ),
    technical=(
        "Trace on the 366H with the 90 W barrel adapter. Ledger per step: "
        "package + memory + storage + platform + ports = system; headroom "
        "= rating - system; overBudgetWatts = max(0, system - rating) = 0 "
        "throughout; peak 85 W with 15 W of downstream USB. Wall = system "
        "/ efficiency, with the loss outside the chassis. Sustained "
        "all-core 95% of first pass (StorageReview). Component watts and "
        "efficiency illustrative."
    ),
    expert=(
        "90 W brick, five-column ledger, over-budget 0 on every step, "
        "peak 85 W with USB loads. Sustained 95% of burst."
    ),
)


# Where the watts travel (future_enhancements/11). Three hops, each in the gap
# between two blocks so no marker crosses a label: wall to adapter, adapter to
# the DC jack, and the USB ports back out to what they feed. The rate on each
# is a trace field; nothing here states a number.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_POWER = dict(kind="power", unit="W")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="wall-to-adapter", label="AC from the wall", rate_field="wall_watts", **_POWER,
        points=[
            (_R["mains"].x + _R["mains"].w / 2, _R["mains"].y + _R["mains"].h),
            (_R["adapter"].x + _R["adapter"].w / 2, _R["adapter"].y),
        ],
    ),
    FlowPath(
        id="adapter-to-jack", label="DC from the adapter", rate_field="system_watts", **_POWER,
        points=[
            (_R["adapter"].x + _R["adapter"].w, _R["adapter"].y + _R["adapter"].h / 2),
            (_R["dc-in"].x, _R["dc-in"].y + _R["dc-in"].h / 2),
        ],
    ),
    FlowPath(
        id="ports-to-devices", label="Delivered through the USB ports", rate_field="ports_watts", **_POWER,
        points=[
            (_R["usb-ports"].x, _R["usb-ports"].y + _R["usb-ports"].h / 2),
            (_R["usb-devices"].x + _R["usb-devices"].w, _R["usb-devices"].y + _R["usb-devices"].h / 2),
        ],
    ),
]})
