"""The Pro Precision 5 as a menu: what you choose, and what stays a choice.

Most of a laptop is decided on the order form and never again. This catalog
puts the memory decisions first because here they are different: the size is
a choice that can be revisited, and the form factor is the reason. Categories
map to anatomy regions via ``region_ids``; ``tests/test_catalog.py`` checks
every id resolves. Figures are from Dell's Setup and Specifications document
for the PW516261 unless a line says otherwise.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="model",
        name="Model",
        blurb=(
            "The Pro Precision 5 series is the entry tier of Dell's mobile "
            "workstations, in two screen sizes, with thinner siblings "
            "beside them."
        ),
        limits="This twin draws the 16-inch; the 14-inch is described from press coverage.",
        region_ids=["soc", "lpcamm2"],
        options=[
            CatalogOption(
                id="pp5-16",
                name="Dell Pro Precision 5 16 (PW516261)",
                summary="16-inch mobile workstation with one LPCAMM2 slot and optional RTX PRO Blackwell graphics.",
                details=(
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
            "Three ways to put memory in a laptop. This machine uses the "
            "first; the other two are here because the argument only makes "
            "sense against them."
        ),
        limits="Fixed by the mainboard design; you choose it by choosing the laptop.",
        region_ids=["lpcamm2", "connector"],
        options=[
            CatalogOption(
                id="ff-lpcamm2",
                name="LPCAMM2 module",
                summary="LPDDR5X on a small board, screwed down beside the processor. Fast, low-power, and removable.",
                details=(
                    "LPCAMM2 stands for low-power compression-attached "
                    "memory module. Dell developed the original CAMM and "
                    "JEDEC, the memory standards body, standardised it as "
                    "CAMM2 (JESD318), with a variant for LPDDR5X. The "
                    "memory chips are soldered to the module; the module is "
                    "pressed onto mainboard pads through a compression "
                    "connector by screws. One module provides both memory "
                    "channels. In this machine: one slot, 16 to 64 GB, "
                    "8533 MT/s. Its costs are a single slot, a ceiling "
                    "below what the fastest soldered memory reaches, and "
                    "fewer module suppliers than SO-DIMM has."
                ),
            ),
            CatalogOption(
                id="ff-soldered",
                name="Soldered LPDDR5X",
                summary="The same kind of memory reflowed onto the mainboard. Fastest and thinnest, and permanent.",
                details=(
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
            ),
            CatalogOption(
                id="ff-sodimm",
                name="DDR5 SO-DIMM",
                summary="The familiar stick in a socket. Replaceable and widely sold, but slower, taller and hungrier.",
                details=(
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
                    "A single 16 GB module, dual-channel. It is the US "
                    "starting configuration Notebookcheck reports. Buying "
                    "it is a reasonable decision here in a way it is not on "
                    "a soldered machine, because it is not final."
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
                    "A single 64 GB module, dual-channel. It is the "
                    "ceiling: with one slot there is no way to go past it. "
                    "Whether larger third-party modules would train on "
                    "this board is not something Dell documents. A server "
                    "that runs out of memory slots has another way out, "
                    "which the PowerEdge R7725 twin describes (memory on "
                    "CXL cards); a laptop does not."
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
                    "Sixteen cores and sixteen threads, up to 4.9 GHz, "
                    "listed at 80 W. Notebookcheck reports it with vPro, "
                    "Intel's business management feature set."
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
                    "Without a discrete chip, graphics use the main memory, "
                    "which makes the LPCAMM2 module's size a graphics "
                    "decision as well."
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
                    "The largest graphics chip Dell lists for this model. "
                    "Its memory is the clearest limit on this twin's "
                    "claim: 8 GB is 8 GB for the life of the mainboard."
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
                    "Lithium-ion polymer with ExpressCharge, Dell's "
                    "fast-charging mode. Notebookcheck also reports a "
                    "long-life-cycle variant of each capacity."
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
            "Who does the swap, and what happens to the module that comes "
            "out. This is where the form factor turns into money and waste."
        ),
        limits="The procedure shown is the twin's reading; follow Dell's service manual.",
        region_ids=["base-cover", "lpcamm2"],
        options=[
            CatalogOption(
                id="svc-self",
                name="Upgrade at the desk",
                summary="Cover off, module swapped, cover on.",
                details=(
                    "Notebookcheck describes the memory as "
                    "user-replaceable. The job is the trace: about twelve "
                    "illustrative minutes including the first-boot "
                    "training. Whether Dell classes the module as a "
                    "customer-replaceable unit for warranty purposes on "
                    "this model was not confirmed."
                ),
            ),
            CatalogOption(
                id="svc-repair",
                name="Replace a failed module",
                summary="A memory fault becomes a module swap, not a mainboard swap.",
                details=(
                    "When soldered memory fails, the repair is a new "
                    "mainboard: the processor and graphics chip are "
                    "replaced because a memory chip beside them died. Here "
                    "the ledger is one module. The diagnosis still has to "
                    "be right; a fault in the processor's memory "
                    "controller would look similar and would still mean a "
                    "board."
                ),
            ),
            CatalogOption(
                id="svc-reuse",
                name="Reuse the module that came out",
                summary="The displaced module still works and fits any LPCAMM2 slot of the same type.",
                details=(
                    "Because the standard is JEDEC's and not one vendor's, "
                    "a 16 GB module displaced by an upgrade can go into "
                    "another LPCAMM2 machine or back into stock. This is "
                    "the repairability and reuse argument the Circular "
                    "Design spec makes for whole products, applied to one "
                    "part."
                ),
            ),
        ],
    ),
]
