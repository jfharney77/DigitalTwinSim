"""The Pro Precision 5 as a menu: what you choose, and what stays a choice.

Most of a laptop is decided on the order form and never again. This catalog
puts the memory decisions first because here they are different: the size is
a choice that can be revisited, and the form factor is the reason. Categories
map to anatomy regions via ``region_ids``; ``tests/test_catalog.py`` checks
every id resolves. Figures are from Dell's Setup and Specifications document
for the PW516261 unless a line says otherwise.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="model",
        name="Model",
        blurb=(
            L(
                standard=(
                    "The Pro Precision 5 series is the entry tier of Dell's mobile "
                    "workstations, in two screen sizes, with thinner siblings "
                    "beside them."
                ),
                novice=(
                    "Dell calls its laptops for demanding professional work mobile "
                    "workstations. The Pro Precision 5 series is the starting level "
                    "of that range. It comes in two screen sizes, and there are "
                    "thinner versions alongside them."
                ),
                expert=(
                    "Entry tier of Dell's mobile workstations: two screen sizes, "
                    "plus thinner S siblings."
                ),
            )
        ),
        limits="This twin draws the 16-inch; the 14-inch is described from press coverage.",
        region_ids=["soc", "lpcamm2"],
        options=[
            CatalogOption(
                id="pp5-16",
                name="Dell Pro Precision 5 16 (PW516261)",
                summary="16-inch mobile workstation with one LPCAMM2 slot and optional RTX PRO Blackwell graphics.",
                details=(
                    L(
                        standard=(
                            "The subject of this twin. Dell's own specification "
                            "document lists one LPCAMM2 memory slot, three Panther "
                            "Lake processors, three optional discrete graphics "
                            "chips and a minimum weight of 2.16 kg. Dell announced "
                            "the series on March 25, 2026 for May; Notebookcheck "
                            "reported it on sale in the US, UK and Germany on May "
                            "29, 2026, from $2,722 in the US. Under the 2025 naming "
                            "this tier was called Dell Pro Max; the Pro Max Plus "
                            "twin describes a machine from the tier above, which "
                            "keeps the old name until a Pro Precision 9 replaces it "
                            "(Notebookcheck's reading of Dell's plans)."
                        ),
                        novice=(
                            "This is the laptop this twin is about. Dell's own "
                            "specification document lists one slot for an LPCAMM2 memory "
                            "module, a choice of three processors from Intel's Panther Lake "
                            "family, three optional separate graphics chips, and a weight "
                            "starting at 2.16 kg. Dell announced the series on March 25, "
                            "2026, to arrive in May. The website Notebookcheck reported it "
                            "on sale in the US, the UK and Germany on May 29, 2026, from "
                            "$2,722 in the US. Under the names Dell used in 2025, this "
                            "level of laptop was called Dell Pro Max. The Pro Max Plus twin "
                            "describes a laptop from the level above. That level keeps the "
                            "old name until a Pro Precision 9 replaces it, which is how "
                            "Notebookcheck reads Dell's plans."
                        ),
                        expert=(
                            "This twin's subject. Dell's spec document: one LPCAMM2 slot, "
                            "three Panther Lake processors, three optional discrete GPUs, "
                            "2.16 kg minimum. Announced March 25, 2026 for May; on sale in "
                            "the US, UK and Germany on May 29, 2026, from $2,722 "
                            "(Notebookcheck). Formerly the Dell Pro Max tier; the Pro Max "
                            "Plus twin's machine is the tier above, keeping the old name "
                            "until a Pro Precision 9 (Notebookcheck's reading)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pp5-14",
                name="Dell Pro Precision 5 14",
                summary="The 14-inch sibling, reported with the same memory design.",
                details=(
                    "Notebookcheck reports the same three processors, up to "
                    "64 GB of LPCAMM LPDDR5X-8533, a 72 Wh battery, and "
                    "either integrated graphics or the RTX PRO 500 "
                    "Blackwell. Dell's specification document for the "
                    "14-inch was not opened for this twin, so the slot "
                    "count and module sizes are assumed to match the 16 "
                    "rather than confirmed."
                ),
            ),
            CatalogOption(
                id="pp5-s",
                name="Dell Pro Precision 5 14S / 16S",
                summary="Thinner, lighter siblings with integrated graphics only.",
                details=(
                    "Announced alongside for May 2026. Notebookcheck "
                    "describes them as thinner and lighter with no "
                    "discrete graphics option, and Dell's release quotes up "
                    "to 64 GB of 8533 MT/s LPCAMM2 memory for the S models. "
                    "Listed for orientation; nothing else in this twin "
                    "describes them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-form-factor",
        name="Memory form factor",
        blurb=(
            L(
                standard=(
                    "Three ways to put memory in a laptop. This machine uses the "
                    "first; the other two are here because the argument only makes "
                    "sense against them."
                ),
                novice=(
                    "There are three ways to put memory into a laptop. This laptop "
                    "uses the first one. The other two are listed because the case "
                    "for the first one only makes sense when it is set beside them."
                ),
                expert=(
                    "Three memory form factors; this machine uses the first, the "
                    "others are the comparison."
                ),
            )
        ),
        limits="Fixed by the mainboard design; you choose it by choosing the laptop.",
        region_ids=["lpcamm2", "connector"],
        options=[
            CatalogOption(
                id="ff-lpcamm2",
                name="LPCAMM2 module",
                summary="LPDDR5X on a small board, screwed down beside the processor. Fast, low-power, and removable.",
                details=(
                    L(
                        standard=(
                            (
                                "LPCAMM2 stands for low-power compression-attached memory "
                                "module. Dell developed the original CAMM and JEDEC, "
                                + term("JEDEC", "the memory standards body")
                                + ", standardised it as CAMM2 (JESD318), with a variant for "
                                "LPDDR5X. The memory chips are soldered to the module; the "
                                "module is pressed onto mainboard pads through a compression "
                                "connector by screws. One module provides both memory channels. "
                                "In this machine: one slot, 16 to 64 GB, 8533 MT/s. Its costs "
                                "are a single slot, a ceiling below what the fastest soldered "
                                "memory reaches, and fewer module suppliers than SO-DIMM has."
                            )
                        ),
                        novice=(
                            "LPCAMM2 stands for low-power compression-attached memory "
                            "module. Dell developed the first version, called CAMM. JEDEC, "
                            "the industry body that sets memory standards, then made it a "
                            "standard named CAMM2 (JESD318), with a version for the "
                            "low-power memory type LPDDR5X. The memory chips are soldered "
                            "to the module. Screws press the module down onto pads on the "
                            "main board, through a connector that works by being squeezed. "
                            "A single module gives the processor both of its paths to "
                            "memory. In this laptop there is one slot, for 16 to 64 GB, at "
                            "8533 MT/s. It has three costs. There is only the one slot. Its "
                            "top speed is below what the fastest soldered memory reaches. "
                            "And fewer companies make these modules than make the older "
                            "SO-DIMM sticks."
                        ),
                        expert=(
                            "Low-power compression-attached memory module: Dell's CAMM, "
                            "standardised by JEDEC as CAMM2 (JESD318) with an LPDDR5X "
                            "variant. Chips soldered to the module; module screwed onto "
                            "mainboard pads through a compression connector; both channels "
                            "from one module. Here: one slot, 16 to 64 GB, 8533 MT/s. "
                            "Costs: single slot, a ceiling below the fastest soldered "
                            "memory, fewer suppliers than SO-DIMM."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ff-soldered",
                name="Soldered LPDDR5X",
                summary="The same kind of memory reflowed onto the mainboard. Fastest and thinnest, and permanent.",
                details=(
                    L(
                        standard=(
                            "The design the XPS 14 twin describes: LPDDR5X chips on "
                            "the mainboard beside the processor package, 16 GB at "
                            "7467 MT/s or 32 and 64 GB at 9600 MT/s. It has the "
                            "shortest possible signal path, takes the least height, "
                            "and is why that laptop can be 14.6 mm thick. The cost "
                            "is that capacity is chosen once. Adding memory, or "
                            "replacing memory that has failed, means replacing the "
                            "mainboard and everything else soldered to it. Not an "
                            "option on the Pro Precision 5; shown for comparison."
                        ),
                        novice=(
                            "This is the design the XPS 14 twin describes. The LPDDR5X "
                            "memory chips are attached with melted metal directly to the "
                            "main board, right beside the processor. That laptop has 16 GB "
                            "running at 7467 MT/s, or 32 or 64 GB running at 9600 MT/s. "
                            "This design gives the signals the shortest possible distance "
                            "to travel and takes up the least height. It is the reason that "
                            "laptop can be 14.6 mm thick. The cost is that the amount of "
                            "memory is chosen once, for good. Adding memory, or replacing "
                            "memory that has failed, means replacing the main board and "
                            "everything else soldered to it. This is not available on the "
                            "Pro Precision 5. It is shown here for comparison."
                        ),
                        expert=(
                            "The XPS 14 twin's design: LPDDR5X on the mainboard beside the "
                            "processor package, 16 GB at 7467 MT/s or 32 and 64 GB at 9600 "
                            "MT/s. Shortest signal path, least height, hence 14.6 mm. "
                            "Capacity is fixed; adding or replacing memory means a "
                            "mainboard. Not offered on the Pro Precision 5."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ff-sodimm",
                name="DDR5 SO-DIMM",
                summary="The familiar stick in a socket. Replaceable and widely sold, but slower, taller and hungrier.",
                details=(
                    L(
                        standard=(
                            "SO-DIMM (small-outline dual in-line memory module) is "
                            "the laptop memory stick of the last two decades. It "
                            "plugs into an angled edge socket, and that socket's "
                            "electrical stub is why it carries ordinary DDR5 and "
                            "not LPDDR5X. Two sticks are needed for dual-channel "
                            "operation, the pair takes more board area and height "
                            "than one LPCAMM2 module, and DDR5 draws more power at "
                            "idle than LPDDR5X. Its strengths are real: two slots "
                            "allow adding memory without discarding any, and "
                            "modules are sold everywhere. Notebookcheck reports "
                            "Dell's non-workstation Pro 5 laptops offer soldered, "
                            "LPCAMM2 or SO-DIMM layouts on a shared mainboard "
                            "design. Shown for comparison."
                        ),
                        novice=(
                            "SO-DIMM stands for small-outline dual in-line memory module. "
                            "It is the memory stick that laptops have used for the last "
                            "twenty years. It pushes into a slanted socket that grips one "
                            "edge. That socket leaves a short dead-end branch on the "
                            "electrical path, called a stub. The stub is the reason an "
                            "SO-DIMM carries ordinary DDR5 memory and not the faster "
                            "low-power type, LPDDR5X. It takes two sticks to give the "
                            "processor both of its paths to memory. The pair takes up more "
                            "room on the board, and more height, than one LPCAMM2 module. "
                            "DDR5 also uses more power when the laptop is doing little. Its "
                            "strengths are real, though. With two slots, memory can be "
                            "added without throwing any away, and the sticks are sold "
                            "everywhere. Notebookcheck reports that Dell's Pro 5 laptops, "
                            "the ones that are not workstations, offer soldered, LPCAMM2 or "
                            "SO-DIMM memory on a shared design of main board. It is shown "
                            "here for comparison."
                        ),
                        expert=(
                            "The laptop stick of two decades, in an angled edge socket "
                            "whose stub limits it to DDR5, not LPDDR5X. Two sticks for "
                            "dual-channel; more area and height than one LPCAMM2; higher "
                            "idle power. Strengths: two slots allow additive upgrades, and "
                            "modules are sold everywhere. Dell's non-workstation Pro 5 "
                            "laptops offer soldered, LPCAMM2 or SO-DIMM on a shared "
                            "mainboard design (Notebookcheck)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-size",
        name="Memory module",
        blurb="One slot, three module sizes, one speed.",
        limits="One LPCAMM2 slot; 16 GB minimum, 64 GB maximum.",
        region_ids=["lpcamm2"],
        options=[
            CatalogOption(
                id="mem-16",
                name="16 GB LPCAMM2, 8533 MT/s",
                summary="The base configuration, and the module the trace takes out.",
                details=(
                    L(
                        standard=(
                            "A single 16 GB module, dual-channel. It is the US "
                            "starting configuration Notebookcheck reports. Buying "
                            "it is a reasonable decision here in a way it is not on "
                            "a soldered machine, because it is not final."
                        ),
                        novice=(
                            "This is one 16 GB module, which gives the processor both of "
                            "its paths to memory. Notebookcheck reports it as the starting "
                            "configuration in the US. On this laptop, buying the smallest "
                            "size is a sensible decision in a way that it is not on a "
                            "laptop with soldered memory. Here the choice can be changed "
                            "later."
                        ),
                        expert=(
                            "Single 16 GB module, dual-channel; the US starting "
                            "configuration per Notebookcheck. A reasonable purchase here "
                            "because it is not final."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mem-32",
                name="32 GB LPCAMM2, 8533 MT/s",
                summary="The middle size, at the same speed.",
                details=(
                    "A single 32 GB module, dual-channel, at the same "
                    "8533 MT/s as the others. Dell lists no speed "
                    "difference between sizes, so capacity is the only "
                    "thing an upgrade changes."
                ),
            ),
            CatalogOption(
                id="mem-64",
                name="64 GB LPCAMM2, 8533 MT/s",
                summary="The largest module Dell lists, and the one the trace fits.",
                details=(
                    L(
                        standard=(
                            "A single 64 GB module, dual-channel. It is the "
                            "ceiling: with one slot there is no way to go past it. "
                            "Whether larger third-party modules would train on "
                            "this board is not something Dell documents. A server "
                            "that runs out of memory slots has another way out, "
                            "which the PowerEdge R7725 twin describes (memory on "
                            "CXL cards); a laptop does not."
                        ),
                        novice=(
                            "This is one 64 GB module, which gives the processor both of "
                            "its paths to memory. It is the upper limit. With a single slot "
                            "there is no way to go beyond it. Dell does not say whether "
                            "larger modules from other makers would start up correctly on "
                            "this board. A server that runs out of memory slots has another "
                            "way to add memory, which the PowerEdge R7725 twin describes: "
                            "memory on add-in cards that use a link called CXL. A laptop "
                            "has no such way out."
                        ),
                        expert=(
                            "Single 64 GB module, dual-channel; the ceiling with one slot. "
                            "Whether larger third-party modules would train is "
                            "undocumented. Servers have CXL cards as a way out (R7725 "
                            "twin); a laptop does not."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="Three Intel Core Ultra Series 3 (Panther Lake) H-class processors.",
        limits="Soldered; chosen at order time. The chipset is integrated with the processor.",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="cpu-336h",
                name="Intel Core Ultra 5 336H",
                summary="12 cores: 4 performance, 4 efficient, 4 low-power efficient.",
                details=(
                    "Twelve cores and twelve threads, up to 4.6 GHz. Dell's "
                    "table lists it at 65 W. It is the US base option."
                ),
            ),
            CatalogOption(
                id="cpu-366h",
                name="Intel Core Ultra 7 366H",
                summary="16 cores: 4 performance, 8 efficient, 4 low-power efficient.",
                details=(
                    "Sixteen cores and sixteen threads, up to 4.8 GHz, "
                    "listed at 80 W. The low-power efficient cores are the "
                    "island the XPS 14 twin is about."
                ),
            ),
            CatalogOption(
                id="cpu-386h",
                name="Intel Core Ultra 9 386H",
                summary="The same 16-core layout, up to 4.9 GHz.",
                details=(
                    (
                        "Sixteen cores and sixteen threads, up to 4.9 GHz, listed at 80 "
                        "W. Notebookcheck reports it with vPro, "
                        + term("vPro", "Intel's business management feature set")
                        + "."
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics",
        blurb="Integrated graphics, or one of three NVIDIA RTX PRO Blackwell chips.",
        limits="Soldered, with its own soldered GDDR7; chosen at order time.",
        region_ids=["dgpu", "vram"],
        options=[
            CatalogOption(
                id="gpu-integrated",
                name="Intel integrated graphics",
                summary="No discrete chip; the processor drives the display and shares main memory.",
                details=(
                    L(
                        standard=(
                            "Without a discrete chip, graphics use the main memory, "
                            "which makes the LPCAMM2 module's size a graphics "
                            "decision as well."
                        ),
                        novice=(
                            "A laptop without a separate graphics chip uses the graphics "
                            "built into the processor. Those have no memory of their own "
                            "and borrow from the laptop's main memory. So on such a laptop, "
                            "choosing the size of the memory module is also a decision "
                            "about graphics."
                        ),
                        expert=(
                            "Integrated graphics share main memory, so module size is also "
                            "a graphics decision."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpu-rtx500",
                name="NVIDIA RTX PRO 500 Blackwell",
                summary="6 GB of GDDR7.",
                details=(
                    "The entry workstation chip, with certified drivers "
                    "for professional applications. Its 6 GB of graphics "
                    "memory is soldered and cannot be changed later."
                ),
            ),
            CatalogOption(
                id="gpu-rtx1000",
                name="NVIDIA RTX PRO 1000 Blackwell",
                summary="8 GB of GDDR7.",
                details="The middle option on the 16-inch model, with 8 GB of soldered GDDR7.",
            ),
            CatalogOption(
                id="gpu-rtx2000",
                name="NVIDIA RTX PRO 2000 Blackwell",
                summary="8 GB of GDDR7; the top option on the 16-inch model.",
                details=(
                    L(
                        standard=(
                            "The largest graphics chip Dell lists for this model. "
                            "Its memory is the clearest limit on this twin's "
                            "claim: 8 GB is 8 GB for the life of the mainboard."
                        ),
                        novice=(
                            "This is the most powerful graphics chip Dell lists for this "
                            "model. Its memory marks the clearest limit on what this twin "
                            "claims. The chip's 8 GB is soldered in place. It will be 8 GB "
                            "for as long as the main board lasts."
                        ),
                        expert=(
                            "The top GPU Dell lists here. Its soldered 8 GB is the clearest "
                            "limit on this twin's claim."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="One M.2 solid-state drive, in one of two sizes of slot.",
        limits="One drive.",
        region_ids=["ssd"],
        options=[
            CatalogOption(
                id="ssd-2230",
                name="M.2 2230, PCIe Gen 4",
                summary="256 GB, 512 GB or 1 TB.",
                details=(
                    "The short M.2 format. Like the memory module it is "
                    "held by a screw and can be replaced, which has been "
                    "ordinary for storage far longer than for LPDDR memory."
                ),
            ),
            CatalogOption(
                id="ssd-2280",
                name="M.2 2280 self-encrypting, PCIe Gen 5",
                summary="1 TB or 2 TB.",
                details=(
                    "The full-length format with hardware encryption. A "
                    "memory swap never touches it, so the drive's "
                    "encryption keys and contents are not part of the job."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery",
        blurb="Two pack sizes.",
        limits="One pack; isolate it before touching the memory.",
        region_ids=["battery"],
        options=[
            CatalogOption(
                id="batt-64",
                name="4-cell, 64 Wh",
                summary="The default pack.",
                details=(
                    (
                        "Lithium-ion polymer with ExpressCharge, "
                        + term("ExpressCharge", "Dell's fast-charging mode")
                        + ". Notebookcheck also reports a long-life-cycle variant of each "
                        "capacity."
                    )
                ),
            ),
            CatalogOption(
                id="batt-96",
                name="6-cell, 96 Wh",
                summary="The larger pack.",
                details=(
                    "Half as much energy again, for the same chassis. "
                    "Dell's release says customer-replaceable batteries "
                    "are coming to select Pro Precision mobile "
                    "workstations; it does not name this model."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power adapter",
        blurb="USB-C, on either Thunderbolt 4 port.",
        limits="100 W or 130 W.",
        region_ids=["charger"],
        options=[
            CatalogOption(
                id="adapter-100",
                name="100 W USB-C adapter",
                summary="The smaller adapter.",
                details="Enough for configurations without the larger graphics chips.",
            ),
            CatalogOption(
                id="adapter-130",
                name="130 W USB-C adapter",
                summary="The larger adapter.",
                details=(
                    "For configurations with discrete graphics. Which "
                    "adapter ships with which configuration is not in the "
                    "document this twin read."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="service",
        name="Service path",
        blurb=(
            L(
                standard=(
                    "Who does the swap, and what happens to the module that comes "
                    "out. This is where the form factor turns into money and waste."
                ),
                novice=(
                    "This section is about who actually swaps the memory, and what "
                    "happens to the module that comes out. It is the point where "
                    "the choice of how memory is attached turns into money spent or "
                    "saved and into waste made or avoided."
                ),
                expert=(
                    "Who swaps, and where the displaced module goes: where form "
                    "factor becomes money and waste."
                ),
            )
        ),
        limits="The procedure shown is the twin's reading; follow Dell's service manual.",
        region_ids=["base-cover", "lpcamm2"],
        options=[
            CatalogOption(
                id="svc-self",
                name="Upgrade at the desk",
                summary="Cover off, module swapped, cover on.",
                details=(
                    L(
                        standard=(
                            "Notebookcheck describes the memory as "
                            "user-replaceable. The job is the trace: about twelve "
                            "illustrative minutes including the first-boot "
                            "training. Whether Dell classes the module as a "
                            "customer-replaceable unit for warranty purposes on "
                            "this model was not confirmed."
                        ),
                        novice=(
                            "Notebookcheck describes the memory as something the owner can "
                            "replace. The job is the one the playback shows. It takes about "
                            "twelve minutes, an illustrative figure, and that includes the "
                            "slow first start-up while the laptop tunes itself to the new "
                            "memory. One thing was not confirmed. Dell has a list of parts "
                            "that customers may replace themselves without affecting the "
                            "warranty. Whether the memory module is on that list for this "
                            "model is not known."
                        ),
                        expert=(
                            "User-replaceable per Notebookcheck. The job is the trace: "
                            "about twelve illustrative minutes including first-boot "
                            "training. Whether Dell classes the module as a CRU for "
                            "warranty on this model is unconfirmed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="svc-repair",
                name="Replace a failed module",
                summary="A memory fault becomes a module swap, not a mainboard swap.",
                details=(
                    L(
                        standard=(
                            "When soldered memory fails, the repair is a new "
                            "mainboard: the processor and graphics chip are "
                            "replaced because a memory chip beside them died. Here "
                            "the ledger is one module. The diagnosis still has to "
                            "be right; a fault in the processor's memory "
                            "controller would look similar and would still mean a "
                            "board."
                        ),
                        novice=(
                            "When soldered memory fails, the repair is a new main board. A "
                            "working processor and a working graphics chip are replaced "
                            "because one memory chip next to them died. Here the repair "
                            "uses up one module and nothing else. The diagnosis still has "
                            "to be right, though. A fault in the processor's memory "
                            "controller, the circuit that talks to the memory, would look "
                            "much the same, and it would still mean a new board."
                        ),
                        expert=(
                            "Soldered memory failure means a new mainboard, CPU and GPU "
                            "included. Here the ledger is one module. The diagnosis must "
                            "still be right: a memory-controller fault looks similar and "
                            "still means a board."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="svc-reuse",
                name="Reuse the module that came out",
                summary="The displaced module still works and fits any LPCAMM2 slot of the same type.",
                details=(
                    L(
                        standard=(
                            "Because the standard is JEDEC's and not one vendor's, "
                            "a 16 GB module displaced by an upgrade can go into "
                            "another LPCAMM2 machine or back into stock. This is "
                            "the repairability and reuse argument the Circular "
                            "Design spec makes for whole products, applied to one "
                            "part."
                        ),
                        novice=(
                            "The standard for these modules belongs to JEDEC, the industry "
                            "body for memory, and not to any single company. So a 16 GB "
                            "module that comes out during an upgrade still has a use. It "
                            "can go into another laptop that takes LPCAMM2 modules, or back "
                            "into the store room. The Circular Design spec in this repo "
                            "argues that whole products should be easy to repair and reuse. "
                            "This is the same argument, applied to one part."
                        ),
                        expert=(
                            "A JEDEC standard, not one vendor's, so a displaced 16 GB "
                            "module can go into another LPCAMM2 machine or back to stock. "
                            "The Circular Design repair-and-reuse argument applied to one "
                            "part."
                        ),
                    )
                ),
            ),
        ],
    ),
]
