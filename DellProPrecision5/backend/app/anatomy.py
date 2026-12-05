"""Laptop-anatomy data: the Dell Pro Precision 5 16 with its base cover off.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
stylized service view, not a photograph of the board — favor a correct
mental model over millimetres (project scope guardrail).

Read it top to bottom. Fans and heat pipes run across the top. In the middle
is the mainboard row: the graphics chip and its own memory on the left, the
processor in the centre, and hard against the processor's right edge the
compression connector and the LPCAMM2 memory module; the SSD and the
charging circuit sit further right. The battery fills the row beneath, and
the base cover, shown removed, is the strip along the bottom.

Every region carries an ``attach`` field — soldered to the mainboard, a
module of its own, or a separate chassis part — and that field is what the
engine's repair ledger reads. Geometry lessons, pinned by tests: the module
sits right beside the processor with only the connector between them (short
traces are why LPDDR5X can run at this speed at all); the memory is the one
piece of main silicon that is not soldered to the mainboard; and there is
exactly one module, because the machine has exactly one slot.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, Photo, SourceLink, Stat

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_LPCAMM2_MODULE = Photo(
    url="/photos/lpcamm2-module-1600.webp",
    caption="A generic LPCAMM2 memory module (an Essencore part on a trade-show stand, not Dell's). The LPDDR5X chips sit on a small board that is screwed down onto a pad of contacts, so it can be removed.",
    credit="4300streetcar · CC BY 4.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
BOARD_ILLO = Photo(
    url="/lpcamm2-module.svg",
    caption=(
        "An LPCAMM2 module in cross-section, schematically: LPDDR5X chips "
        "soldered to a small board, a compression connector under it, and "
        "screws pressing the stack against the mainboard beside the "
        "processor."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

# Dell's Setup and Specifications document for the Pro Precision 5 16
# (PW516261, May 2026, Rev. A00): one LPCAMM2 slot; 16, 32 or 64 GB;
# 8533 MT/s; dual-channel from the single module.
MODULE_SIZES_GB = (16, 32, 64)
MEMORY_SPEED_MTPS = 8533
MEMORY_SLOTS = 1

ANATOMY = LaptopAnatomy(
    id="pro-precision-5-16",
    name="Dell Pro Precision 5 16 · mobile workstation",
    vendor="Dell Technologies",
    form_factor="16-inch laptop, 358 × 256 mm, 13.78 mm front / 18.36 mm rear, from 2.16 kg",
    generation="Intel Core Ultra Series 3 (Panther Lake) with LPCAMM2 memory",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a 16-inch laptop for engineering and design work, shown "
            "from underneath with its bottom cover taken off. The thing to "
            "look at is its memory, the short-term workspace a computer "
            "needs more of as its jobs get bigger. Thin laptops usually use "
            "a fast, power-saving kind of memory that only works well when "
            "it is very close to the processor, and for years the only way "
            "to get it that close was to solder it permanently to the main "
            "circuit board. If you needed more later, or if it failed, the "
            "whole board had to be replaced, processor and all. Here the "
            "same kind of memory sits on a small card of its own, held "
            "against the board right beside the processor by a few screws. "
            "It is still close enough to be fast, and it comes out with a "
            "screwdriver. The honest limits: there is room for only one "
            "card, so more memory means swapping it rather than adding to "
            "it, and the very fastest soldered memory is still a little "
            "faster."
        ),
        plain=(
            "The Dell Pro Precision 5 16 is a mobile workstation on Intel's "
            "Core Ultra Series 3 (Panther Lake) processors, drawn here from "
            "below with the base cover off. Its memory is LPDDR5X, the "
            "low-power kind that normally has to be soldered next to the "
            "processor because its signals do not survive a long path or an "
            "ordinary socket. In this machine the LPDDR5X sits on an LPCAMM2 "
            "module: a small board pressed against the mainboard by screws, "
            "through a thin compression connector, right beside the "
            "processor. Dell lists one slot taking a 16, 32 or 64 GB module "
            "at 8533 MT/s. So the memory is close to soldered speed and can "
            "still be replaced: for an upgrade, a repair, or reuse in "
            "another machine. One slot means an upgrade replaces the module, "
            "and the fastest soldered LPDDR5X, as in the XPS 14 twin, runs "
            "somewhat faster."
        ),
        standard=(
            "The Dell Pro Precision 5 16 (PW516261) is a 16-inch mobile "
            "workstation on Intel Core Ultra Series 3 (Panther Lake H), with "
            "optional NVIDIA RTX PRO Blackwell graphics, drawn here from "
            "below with the base cover off. Its one idea is where the memory "
            "lives. LPDDR5X (low-power DDR5X) runs at low voltage and needs "
            "a very short, clean path to the processor, which is why thin "
            "laptops solder it to the mainboard; the XPS 14 twin is that "
            "design. Here it sits on an LPCAMM2 module (low-power "
            "compression-attached memory module, a JEDEC standard that grew "
            "out of Dell's CAMM): the memory chips are soldered to a small "
            "board, and screws press that board through a compression "
            "connector onto pads beside the processor. Dell's specification "
            "lists one slot, modules of 16, 32 or 64 GB at 8533 MT/s, "
            "dual-channel from the single module. The memory is therefore "
            "replaceable without touching the mainboard, and the twin's "
            "trace is that job: a 16 GB module out, a 64 GB module in, zero "
            "mainboards replaced. The honest limits are three. There is one "
            "slot, so an upgrade replaces and never adds. Soldered LPDDR5X "
            "still reaches higher speeds (9600 MT/s in the XPS 14 twin). And "
            "the first boot on a new module pays for full memory training, "
            "the longest stage here as it is in the R760 twin."
        ),
        technical=(
            "Pro Precision 5 16 (PW516261): Panther Lake H (Core Ultra 5 "
            "336H / 7 366H / 9 386H), optional RTX PRO 500/1000/2000 "
            "Blackwell with GDDR7, one LPCAMM2 slot (16/32/64 GB LPDDR5X, "
            "8533 MT/s, dual-channel on one module), one M.2 SSD, 64 or "
            "96 Wh. Asserted: mainboardsReplaced = 0 on every step, derived "
            "from the anatomy's attach fields by repair_ledger(); flipping "
            "the memory to soldered makes the same job retire the mainboard "
            "and every part soldered to it. Speed is identical before and "
            "after the swap; installed and usable memory differ only "
            "between fit and train; first-boot training holds the max "
            "dwell. Geometry pinned: module adjacent to the SoC with only "
            "the connector between, one module, memory the only unsoldered "
            "main silicon. Limits: single slot, 64 GB ceiling, 8533 vs "
            "9600 MT/s for soldered."
        ),
        expert=(
            "PW516261: PTL-H, 1× LPCAMM2 (16/32/64 GB LPDDR5X-8533, 2ch), "
            "optional RTX PRO Blackwell. Memory swap retires one module, "
            "zero mainboards; soldered counterfactual retires the board. "
            "Single slot; full retrain on first boot."
        ),
    ),
    regions=[
        BoardRegion(
            id="thermal", kind="cooling", label="Fans and heat pipes",
            x=4, y=3, w=92, h=10, attach="separate",
            description=(
                L(
                    standard=(
                        "The cooling assembly: fans and heat pipes that carry heat "
                        "from the processor and the graphics chip to the rear vents. "
                        "Dell's document offers selectable thermal modes that trade "
                        "fan noise against performance. It matters to this story "
                        "for one reason: the memory module is not under it. The "
                        "module can be reached with only the base cover off (the "
                        "twin's reading of the layout; Dell's service manual was "
                        "not opened)."
                    ),
                    novice=(
                        "This is the cooling system. It is made of fans and heat pipes, "
                        "which are sealed metal tubes that carry heat from one place to "
                        "another. They take heat from the processor and the graphics "
                        "chip to the vents at the back of the laptop. Dell's document "
                        "offers a choice of thermal modes, which trade a quieter fan "
                        "against more performance. The cooling system matters to this "
                        "story for one reason only. The memory module is not underneath "
                        "it. The module can be reached once the bottom cover alone is "
                        "off. That is this twin's reading of the layout, because Dell's "
                        "service manual was not opened."
                    ),
                    expert=(
                        "Fans and heat pipes from CPU and GPU to the rear vents; "
                        "selectable thermal modes. Relevant because the memory module "
                        "is not under it and is reachable with only the base cover off "
                        "(twin's reading; service manual not opened)."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="dgpu", kind="gpu", label="RTX PRO Blackwell GPU",
            x=8, y=18, w=16, h=13, attach="soldered",
            description=(
                L(
                    standard=(
                        "The optional discrete graphics chip: Dell lists the NVIDIA "
                        "RTX PRO 500, 1000 or 2000 Blackwell. Without it the "
                        "processor's integrated graphics drive the display. In a "
                        "laptop of this class the graphics chip is soldered to the "
                        "mainboard (the twin's reading; Dell does not say otherwise "
                        "in the documents opened), so it is one of the parts that "
                        "would leave with the board if the board had to be replaced."
                    ),
                    novice=(
                        "This is a separate graphics chip, and it is optional. Dell "
                        "lists three choices from NVIDIA's Blackwell generation: the "
                        "RTX PRO 500, 1000 or 2000. A laptop ordered without one uses "
                        "the graphics built into the processor to drive the screen. In "
                        "a laptop of this kind the graphics chip is soldered to the "
                        "main circuit board, which means it is permanently attached "
                        "with melted metal. That is this twin's reading, and Dell does "
                        "not say otherwise in the documents that were opened. So the "
                        "graphics chip is one of the parts that would be thrown out "
                        "along with the board if the board ever had to be replaced."
                    ),
                    expert=(
                        "Optional discrete GPU: RTX PRO 500, 1000 or 2000 Blackwell; "
                        "otherwise integrated graphics. Soldered to the mainboard "
                        "(twin's reading), so it leaves with the board in a board "
                        "replacement."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="vram", kind="gpumemory", label="GDDR7 · 6 or 8 GB",
            x=8, y=33, w=16, h=5, attach="soldered",
            description=(
                L(
                    standard=(
                        "The graphics chip's own memory: 6 GB of GDDR7 with the RTX "
                        "PRO 500, 8 GB with the 1000 or 2000 (Dell's table). It is "
                        "soldered beside the graphics chip and is not replaceable. "
                        "That is worth saying plainly, because it limits the claim "
                        "this twin makes: the main memory comes out, the graphics "
                        "memory does not."
                    ),
                    novice=(
                        "The graphics chip has memory of its own, separate from the "
                        "laptop's main memory. It is a type called GDDR7. There is 6 GB "
                        "of it with the RTX PRO 500, and 8 GB with the 1000 or the "
                        "2000, according to Dell's table. It is soldered next to the "
                        "graphics chip and cannot be replaced. That is worth saying "
                        "plainly, because it limits the claim this twin makes. The main "
                        "memory can come out. The graphics memory cannot."
                    ),
                    expert=(
                        "GDDR7 VRAM: 6 GB with the RTX PRO 500, 8 GB with the 1000 or "
                        "2000 (Dell's table). Soldered, not replaceable. The limit on "
                        "this twin's claim: main memory comes out, graphics memory does "
                        "not."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="soc", kind="cpu", label="Core Ultra Series 3",
            x=30, y=18, w=18, h=13, attach="soldered",
            description=(
                L(
                    standard=(
                        "The processor: an Intel Core Ultra 5 336H (12 cores), "
                        "Core Ultra 7 366H or Core Ultra 9 386H (16 cores each), "
                        "codenamed Panther Lake. Dell's document notes the chipset "
                        "is integrated with the processor. It is a soldered "
                        "ball-grid-array part, like every recent laptop processor, "
                        "and it contains the memory controller, which is why the "
                        "memory has to sit next to it."
                    ),
                    novice=(
                        "This is the processor, the chip that runs the laptop's "
                        "programs. Dell offers three: the Intel Core Ultra 5 336H with "
                        "12 cores, and the Core Ultra 7 366H and Core Ultra 9 386H with "
                        "16 cores each. Intel's working name for this family is Panther "
                        "Lake. Dell's document notes that the chipset, a set of "
                        "supporting circuits that used to be a separate chip, is built "
                        "into the processor. Like every recent laptop processor it is "
                        "soldered to the board, through a grid of tiny metal balls on "
                        "its underside. It also contains the memory controller, the "
                        "circuit that talks to the memory. That is why the memory has "
                        "to sit right next to it."
                    ),
                    expert=(
                        "Core Ultra 5 336H (12 cores), Ultra 7 366H or Ultra 9 386H (16 "
                        "cores each), Panther Lake, chipset integrated. Soldered BGA. "
                        "Contains the memory controller, hence the memory's position "
                        "beside it."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="connector", kind="connector", label="Compression connector",
            x=49, y=18, w=3, h=13, attach="soldered",
            description=(
                L(
                    standard=(
                        (
                            "The interface that makes the module possible. An ordinary "
                            "memory socket grips an edge of the module with spring "
                            "contacts, which adds length and electrical discontinuity; "
                            "LPDDR5X signals at 8533 MT/s do not tolerate that. Here "
                            + term("compression connector", "a thin array of contacts is squeezed between pads on the underside of the module and matching pads on the mainboard")
                            + " (the connector actually lies beneath the module; the drawing "
                            "shows it at the module's processor-facing edge so it can be "
                            "seen). The screws supply the pressure. The pads belong to the "
                            "mainboard and stay with it."
                        )
                    ),
                    novice=(
                        "This is the connection that makes a removable memory module "
                        "possible at these speeds. An ordinary memory socket grips one "
                        "edge of the module with small springs. That adds length to the "
                        "electrical path and makes it uneven. This laptop's memory, "
                        "called LPDDR5X, sends signals at a rate of 8533 MT/s, and "
                        "signals that fast cannot cope with such a path. So the "
                        "connection here works differently. A thin sheet of tiny "
                        "contacts is squeezed between metal pads on the underside of "
                        "the module and matching pads on the main board. The screws "
                        "that hold the module down provide the pressure. The connector "
                        "really lies underneath the module. The drawing shows it at the "
                        "edge of the module that faces the processor only so that it "
                        "can be seen. The pads are part of the main board and stay with "
                        "it when the module comes out."
                    ),
                    expert=(
                        "Compression connector: a thin contact array clamped between "
                        "pads under the module and pads on the mainboard, with the "
                        "screws supplying the pressure. An edge socket's length and "
                        "discontinuity would not pass LPDDR5X at 8533 MT/s. Lies "
                        "beneath the module (drawn at its processor-facing edge for "
                        "visibility). The pads stay with the board."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="lpcamm2", photo=PHOTO_LPCAMM2_MODULE, kind="memory", label="LPCAMM2 · LPDDR5X-8533",
            x=52, y=18, w=20, h=13, attach="module",
            description=(
                L(
                    standard=(
                        "The memory module: LPDDR5X chips soldered to a small board "
                        "of their own, held to the mainboard by screws. Dell lists "
                        "one slot, taking a 16, 32 or 64 GB module at 8533 MT/s, "
                        "dual-channel from the single module (an SO-DIMM design "
                        "needs two sticks for that). The chips are still soldered; "
                        "what changed is what they are soldered to. Replace the "
                        "module and the mainboard, the processor and the graphics "
                        "chip all stay where they are. The number of screws on "
                        "Dell's module was not confirmed (iFixit counted three on "
                        "the first LPCAMM2 laptop, a Lenovo)."
                    ),
                    novice=(
                        "This is the memory module, the part this twin is about. The "
                        "memory chips are a low-power type called LPDDR5X. They are "
                        "soldered to a small circuit board of their own, and screws "
                        "hold that small board to the main board. Dell lists one slot. "
                        "It takes a module of 16, 32 or 64 GB that runs at 8533 MT/s, a "
                        "measure of how fast memory moves data. The single module gives "
                        "the processor two separate paths to memory, called "
                        "dual-channel. The older laptop memory stick, the SO-DIMM, "
                        "needs two sticks to do that. The chips are still soldered. "
                        "What has changed is the thing they are soldered to. Replace "
                        "the module, and the main board, the processor and the graphics "
                        "chip all stay where they are. The number of screws on Dell's "
                        "module was not confirmed. The repair site iFixit counted three "
                        "on the first laptop with this kind of module, which was a "
                        "Lenovo."
                    ),
                    expert=(
                        "LPCAMM2: LPDDR5X soldered to its own board, screwed to the "
                        "mainboard. One slot; 16, 32 or 64 GB at 8533 MT/s; "
                        "dual-channel from the single module. Swap it and the "
                        "mainboard, CPU and GPU stay. Screw count on Dell's module "
                        "unconfirmed (iFixit counted three on the first LPCAMM2 laptop, "
                        "a Lenovo)."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="ssd", kind="storage", label="M.2 NVMe SSD",
            x=76, y=18, w=18, h=6, attach="module",
            description=(
                L(
                    standard=(
                        "One M.2 solid-state drive: a 2230-size PCIe Gen 4 drive "
                        "(256 GB to 1 TB) or a 2280-size self-encrypting PCIe Gen 5 "
                        "drive (1 or 2 TB), per Dell's table. Like the memory it is "
                        "a module held by a screw, which has been normal for "
                        "storage for years. A memory swap does not touch it: the "
                        "data on it is exactly as it was."
                    ),
                    novice=(
                        "This is the laptop's storage drive, where files and programs "
                        "are kept. It is a solid-state drive in a small shape called "
                        "M.2. Dell's table offers two kinds. One is a short drive, size "
                        "2230, holding from 256 GB to 1 TB. The other is a longer and "
                        "faster drive, size 2280, holding 1 or 2 TB, which scrambles "
                        "its own contents for security. Like the memory, the drive is a "
                        "separate module held down by a screw. That has been normal for "
                        "storage for years. Swapping the memory does not touch the "
                        "drive. The data on it is exactly as it was."
                    ),
                    expert=(
                        "One M.2 SSD: 2230 PCIe Gen 4 (256 GB to 1 TB) or 2280 "
                        "self-encrypting PCIe Gen 5 (1 or 2 TB), per Dell's table. A "
                        "screwed-down module, as storage long has been. Untouched by a "
                        "memory swap."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="charger", kind="power", label="USB-C power and charging",
            x=76, y=25, w=18, h=6, attach="soldered",
            description=(
                L(
                    standard=(
                        "The circuitry that takes power from a 100 W or 130 W USB-C "
                        "adapter on a Thunderbolt 4 port, runs the machine and "
                        "charges the battery. Drawn as part of the mainboard (the "
                        "twin's reading). Dell says it is bringing modular USB-C "
                        "ports and mainboards to select Pro Precision mobile "
                        "workstations and does not name the models in the release."
                    ),
                    novice=(
                        "These are the circuits that handle incoming power. The laptop "
                        "is powered by a 100 watt or 130 watt adapter with a USB-C "
                        "plug, which goes into one of the Thunderbolt 4 ports. These "
                        "circuits take that power, run the machine with it and charge "
                        "the battery. The map draws them as part of the main board, "
                        "which is this twin's reading. Dell says it is bringing USB-C "
                        "ports and main boards that come apart in pieces to some Pro "
                        "Precision mobile workstations. Its announcement does not name "
                        "which models."
                    ),
                    expert=(
                        "Charging and power-path circuitry for a 100 W or 130 W USB-C "
                        "adapter on a Thunderbolt 4 port, drawn as part of the "
                        "mainboard (twin's reading). Dell says modular USB-C ports and "
                        "mainboards are coming to select Pro Precision models, unnamed."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="battery", kind="battery", label="Battery · 64 or 96 Wh",
            x=8, y=41, w=86, h=11, attach="separate",
            description=(
                L(
                    standard=(
                        "A 4-cell 64 Wh or 6-cell 96 Wh lithium-ion polymer pack. "
                        "It matters to a memory swap because the board must be "
                        "unpowered while the module is out: shutting down is not "
                        "enough while a battery is connected. How Dell's procedure "
                        "isolates the pack on this model was not confirmed; the "
                        "trace treats it as one step."
                    ),
                    novice=(
                        "This is the battery. It is a lithium-ion polymer pack that "
                        "comes in two sizes: four cells storing 64 watt-hours, or six "
                        "cells storing 96. The battery matters when the memory is being "
                        "swapped, because the main board must have no power at all "
                        "while the module is out. Shutting the laptop down is not "
                        "enough for that while a battery is still connected. How Dell's "
                        "procedure disconnects the battery on this model was not "
                        "confirmed. The playback treats it as a single step."
                    ),
                    expert=(
                        "4-cell 64 Wh or 6-cell 96 Wh Li-ion polymer. The board must be "
                        "unpowered while the module is out, and shutdown alone does not "
                        "achieve that with a pack connected. Dell's isolation method on "
                        "this model is unconfirmed; the trace treats it as one step."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="base-cover", kind="cover", label="Base cover (shown removed)",
            x=4, y=54, w=92, h=4, attach="separate",
            description=(
                L(
                    standard=(
                        "The bottom panel of the laptop, drawn as a strip because "
                        "it is off for the whole of this view. It is the only "
                        "thing that has to be removed to reach the memory module "
                        "(the twin's reading; the screw count is not published in "
                        "the documents opened)."
                    ),
                    novice=(
                        "This is the bottom panel of the laptop. The map draws it as a "
                        "thin strip because it is off for the whole of this view. It is "
                        "the only thing that has to be taken off to reach the memory "
                        "module. That is this twin's reading, and the number of screws "
                        "that hold it is not published in the documents that were "
                        "opened."
                    ),
                    expert=(
                        "The base cover, drawn as a strip because it is off throughout. "
                        "The only part removed to reach the module (twin's reading; "
                        "screw count unpublished)."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Memory", value="1 LPCAMM2 slot · 16, 32 or 64 GB LPDDR5X · 8533 MT/s · dual-channel"),
        Stat(label="Processor", value="Intel Core Ultra 5 336H, 7 366H or 9 386H (Panther Lake)"),
        Stat(label="Graphics", value="Integrated, or NVIDIA RTX PRO 500 / 1000 / 2000 Blackwell (6 / 8 / 8 GB GDDR7)"),
        Stat(label="Storage", value="One M.2 SSD: 2230 PCIe Gen 4 up to 1 TB, or 2280 PCIe Gen 5 up to 2 TB"),
        Stat(label="Battery and adapter", value="64 Wh or 96 Wh; 100 W or 130 W USB-C"),
        Stat(label="Size", value="358 × 256 mm, 13.78 to 18.36 mm thick, from 2.16 kg"),
        Stat(label="Availability", value="Announced March 25, 2026; on sale since late May 2026 (Notebookcheck)"),
        Stat(label="The 14-inch sibling", value="Reported with the same LPCAMM memory up to 64 GB (Notebookcheck); Dell's 14-inch document not opened"),
        Stat(label="Name", value="Dell Pro Precision replaces Dell Pro Max for workstations (Dell, March 2026)"),
    ],
    sources=[
        SourceLink(
            label="Dell — Pro Precision 5 16 PW516261 Setup and Specifications, May 2026 Rev. A00 (read from a third-party mirror)",
            url="https://cdn.iceshop.nl/objects/mmo_149622633_1784817160_1966_385394.pdf",
        ),
        SourceLink(
            label="Dell newsroom — commercial PC announcement: \"Dell brings back Precision — now Dell Pro Precision\" (March 25, 2026)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-reimagines-commercial-pcs-with-new-sleek-and-powerful-designs.htm",
        ),
        SourceLink(
            label="Notebookcheck — Dell unveils Pro Precision 5 Series 14 and 16 with Panther Lake and LPCAMM memory",
            url="https://www.notebookcheck.net/Dell-unveils-Dell-Pro-Precision-5-Series-14-and-16-with-Intel-Panther-Lake-and-LPCAMM-memory.1251264.0.html",
        ),
        SourceLink(
            label="Notebookcheck — Pro Precision 5 Series 16 on sale with user-replaceable LPCAMM2 (May 29, 2026)",
            url="https://www.notebookcheck.net/Dell-releases-new-16-inch-laptop-with-64-GB-LPCAMM2-RAM-and-Nvidia-graphics.1310669.0.html",
        ),
        SourceLink(
            label="Notebookcheck — 2026 Dell Pro hands-on (Pro Max to Pro Precision name mapping)",
            url="https://www.notebookcheck.net/Dell-is-back-in-the-laptop-game-2026-Dell-Pro-laptops-hands-on.1271200.0.html",
        ),
        SourceLink(
            label="iFixit — LPCAMM2 memory is finally here (why LPDDR was soldered; how the module attaches)",
            url="https://www.ifixit.com/News/95078/lpcamm2-memory-is-finally-here",
        ),
        SourceLink(
            label="JEDEC — CAMM2 memory module standard, JESD318 (announcement; seen in search results, not opened)",
            url="https://www.jedec.org/node/9357",
        ),
    ],
    photo=BOARD_ILLO,
)


# The trace page's landing prose, leveled like everything else.
UPGRADE_INTRO_TITLE = L(
    novice="What happens when this laptop's memory is swapped for a bigger one",
    plain="A memory upgrade where the memory comes out and the board stays",
    standard="The memory comes out; the mainboard stays",
    technical="Pro Precision 5 16: LPCAMM2 swap 16 to 64 GB, retrain, zero boards",
    expert="LPCAMM2 swap trace",
)

UPGRADE_INTRO = L(
    novice=(
        "A laptop that has run out of memory gets a bigger memory card. The "
        "owner shuts it down, takes off the bottom cover, undoes a few "
        "screws, lifts out the old 16 GB card and screws a 64 GB card into "
        "the same place. The first time it is switched on afterwards the "
        "screen stays dark for a few minutes while the laptop learns how to "
        "talk to the new memory; that wait is the slowest part and it is "
        "normal. Watch two counters. One counts main circuit boards "
        "replaced, and it never leaves zero. The other shows what the same "
        "job would cost in a laptop whose memory is soldered down: the "
        "whole board, with the processor on it."
    ),
    plain=(
        "A working laptop is short of memory, so its 16 GB LPCAMM2 module is "
        "replaced with a 64 GB one. Shut down, cover off, old module out, "
        "new module in, cover on. The first boot runs full memory training "
        "on the new module, which takes a few minutes with a dark screen "
        "and is the longest stage. Then the operating system sees 64 GB at "
        "the same 8533 MT/s as before. The mainboards-replaced counter "
        "stays at zero throughout; the soldered-design counters beside it "
        "show the same job retiring a mainboard and everything soldered to "
        "it. Play the trace and watch each stage light the part involved."
    ),
    standard=(
        "The trace is an upgrade, not a power-on. A Pro Precision 5 16 "
        "working on 16 GB is paging to its SSD, so the 16 GB LPCAMM2 module "
        "is swapped for a 64 GB one: shut down, isolate the battery, base "
        "cover off, module out, module in, cover on. The first boot then "
        "runs full memory training on the unfamiliar module, the longest "
        "stage and the honest cost, before the operating system counts "
        "64 GB at the same 8533 MT/s. The hero counter is mainboards "
        "replaced, which is zero on every step and is computed from how "
        "each part is attached, not typed in. Beside it runs the ledger "
        "for the same machine with its memory soldered: one mainboard, and "
        "the processor, graphics chip and graphics memory with it. Step "
        "times and wattages are illustrative."
    ),
    technical=(
        "16 GB LPCAMM2 out, 64 GB in. installedMemoryGb 16, 0, 64; "
        "usableMemoryGb follows only after training; memorySpeedMtps 8533 "
        "before and after. partsRetired 1, mainboardsReplaced 0 from "
        "repair_ledger(anatomy, memory). cfPartsRetired / "
        "cfMainboardsReplaced from the same function with the memory's "
        "attach flipped to soldered. Training holds the unique max "
        "cycleCost. Times and watts illustrative."
    ),
    expert=(
        "Swap 16 to 64 GB LPCAMM2, full retrain, boot. 1 module retired, "
        "0 boards; soldered counterfactual 1 board."
    ),
)
