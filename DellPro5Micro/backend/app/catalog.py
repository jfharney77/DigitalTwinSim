"""Components and options for the Dell Pro 5 Micro twin — backend data.

Each category maps to regions of the map through ``region_ids`` (checked in
tests/test_catalog.py). Option facts follow StorageReview's November 2026
review, Liliputing's and Notebookcheck's launch reports; anything else is
labelled as this twin's reading. Watts quoted for components are
illustrative unless they are an adapter rating or a listed base power.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "A mobile Intel Core Ultra Series 3 (Panther Lake) processor, "
            "soldered to the board as in a laptop. It is the largest line "
            "in the power ledger and the reason the ledger fits inside an "
            "external adapter's rating at all."
        ),
        limits="Two choices, both soldered; no socket and no desktop-class option",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="ultra-5-335",
                name="Intel Core Ultra 5 335 vPro",
                summary="The base processor: 8 cores, 8 threads, up to 4.6 GHz.",
                details=(
                    "Eight cores and threads with a 12 MB cache and a "
                    "neural processing unit (NPU) rated at 47 TOPS "
                    "(StorageReview, Liliputing). It is the processor in "
                    "the $1,617 configuration StorageReview priced. Its "
                    "power ratings were not in any source this twin could "
                    "open. The DellXPS14 twin uses the closely related "
                    "Core Ultra 5 325 on a battery."
                ),
            ),
            CatalogOption(
                id="ultra-7-366h",
                name="Intel Core Ultra 7 366H vPro",
                summary="16 cores (4P + 8E + 4LPE), up to 4.8 GHz, 25 W base power.",
                details=(
                    "Four performance cores, eight efficient cores and "
                    "four low-power efficient cores, 16 threads, an 18 MB "
                    "cache, integrated graphics with four Xe3 cores and a "
                    "50 TOPS NPU (StorageReview). StorageReview priced it "
                    "at $460 over the base processor. This twin's trace is "
                    "drawn on it. H-class means a mobile part meant for "
                    "performance laptops; in this chassis it is cooled by "
                    "one blower, and a 30-minute all-core loop held about "
                    "95% of its first pass."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "Two DDR5 SO-DIMM slots: the short, socketed modules laptops "
            "use. Socketed means replaceable, which soldered laptop memory "
            "is not."
        ),
        limits="16 to 64 GB across two slots; 5600, 6400 or 7200 MT/s by processor and configuration; no ECC option (Notebookcheck)",
        region_ids=["sodimm-a", "sodimm-b"],
        options=[
            CatalogOption(
                id="mem-16gb",
                name="16 GB DDR5-5600",
                summary="The base configuration.",
                details=(
                    "The memory in the base build StorageReview priced. "
                    "Enough for office work; the slots leave room to add "
                    "more later without replacing the machine."
                ),
            ),
            CatalogOption(
                id="mem-64gb",
                name="64 GB DDR5-5600 (2 x 32 GB)",
                summary="The maximum, as tested by StorageReview.",
                details=(
                    "Two 32 GB SO-DIMMs. StorageReview listed the upgrade "
                    "at $1,530 in November 2026, the largest single line "
                    "in its $4,500 review configuration. Memory this size "
                    "is what lets local AI models and several virtual "
                    "machines run on the desk; its draw in this twin (up "
                    "to 5 W under load) is illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb=(
            "Two M.2 slots for solid-state drives. The work is kept here, "
            "inside the box on the desk."
        ),
        limits="Two M.2 2230/2280 slots, bus speed up to PCIe Gen 4 per Dell; largest reported configuration 2 TB (Notebookcheck)",
        region_ids=["m2-a", "m2-b"],
        options=[
            CatalogOption(
                id="ssd-512-qlc",
                name="512 GB PCIe Gen 4 QLC SSD",
                summary="The base drive.",
                details=(
                    "The drive in the base configuration StorageReview "
                    "priced. QLC (four bits per cell) flash is the less "
                    "expensive kind, suited to an office workload."
                ),
            ),
            CatalogOption(
                id="ssd-1tb-sed",
                name="1 TB self-encrypting TLC SSD",
                summary="An Opal 2.0 self-encrypting drive, as tested.",
                details=(
                    "StorageReview's unit carried a Sandisk PC SN8050S "
                    "1 TB M.2 2280 drive with Opal 2.0 self-encryption: "
                    "the drive encrypts everything written to it and "
                    "unlocks at boot. Because this machine keeps its data "
                    "locally, the drive's encryption is what protects a "
                    "stolen unit. The DellThinClient twin answers the "
                    "same worry by storing nothing."
                ),
            ),
            CatalogOption(
                id="ssd-second",
                name="Second M.2 SSD",
                summary="A second drive in the second slot.",
                details=(
                    "For a mirrored pair or a separate data volume. In "
                    "the trace the second drive is lit only in the "
                    "ports-loaded step, when a backup reads from both."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power adapter",
        blurb=(
            "The power supply, which is not in the box. Its rating is the "
            "budget for the processor, memory, drives, fan and everything "
            "the ports power."
        ),
        limits="90 W on the barrel jack or 100 W over USB Type-C; no internal supply and no higher-wattage option reported",
        region_ids=["mains", "adapter", "dc-in"],
        options=[
            CatalogOption(
                id="adapter-90w-barrel",
                name="90 W AC adapter, 4.5 mm barrel",
                summary="The adapter the review unit shipped with: 19.5 V, 4.62 A.",
                details=(
                    "The adapter this twin's trace runs on. 19.5 V at "
                    "4.62 A is 90 W of direct current at the plug. The "
                    "day's peak in the trace is 85 W, which leaves 5 W; "
                    "the watts behind that peak are illustrative."
                ),
            ),
            CatalogOption(
                id="adapter-100w-usbc",
                name="100 W USB Type-C adapter",
                summary="The alternative, at the same price (StorageReview).",
                details=(
                    "Power arrives through the rear 20 Gbit/s Type-C port "
                    "using USB Power Delivery. It adds 10 W of headroom "
                    "to the same ledger and frees the barrel jack."
                ),
            ),
            CatalogOption(
                id="power-from-display",
                name="Power from a USB-C monitor or dock",
                summary="One cable for power and picture.",
                details=(
                    "The rear Type-C port carries DisplayPort Alt Mode "
                    "and accepts up to 100 W, so a monitor or dock that "
                    "supplies USB Power Delivery can be the adapter "
                    "(Liliputing notes the single-cable arrangement). The "
                    "budget is then whatever that monitor or dock offers, "
                    "which may be less than 90 W; how the Pro 5 Micro "
                    "behaves on a smaller supply is not published. The "
                    "DellThunderboltDock twin shows the negotiation that "
                    "decides the figure."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            "One heatsink and one blower for the whole machine. It sets "
            "how much power can be turned into heat indefinitely, which "
            "is the limit on sustained work."
        ),
        limits="No options: the cooler is part of the design. Operating range 0 to 35 °C (StorageReview)",
        region_ids=["cooling"],
        options=[
            CatalogOption(
                id="heatsink-blower",
                name="Processor heatsink with blower",
                summary="Under the top cover, over the processor.",
                details=(
                    "Removing the top cover exposes the heatsink and "
                    "blower beside the memory and drive slots "
                    "(StorageReview). Dell says the system runs about 10% "
                    "cooler than the previous model (via Liliputing; no "
                    "test conditions given). StorageReview's 30-minute "
                    "loop settled at 0.954 of the first pass and the "
                    "review unit exposed no thermal or performance mode "
                    "to choose from. Fan duty and heat figures in this "
                    "twin are illustrative; no temperature is shown "
                    "because none was measured."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ports",
        name="Fixed ports",
        blurb=(
            "The connectors every unit has. Each USB port is also a small "
            "power outlet drawing on the adapter's budget."
        ),
        limits="No Thunderbolt port listed; Ethernet is 1 GbE",
        region_ids=["usb-ports", "video-out", "ethernet"],
        options=[
            CatalogOption(
                id="front-ports",
                name="Front: headset jack, USB-A 5 Gbit/s, USB-C 10 Gbit/s",
                summary="The ports reached from the desk.",
                details=(
                    "A combined headset jack, one USB 3.2 Gen 1 Type-A "
                    "and one USB 3.2 Gen 2 Type-C (StorageReview)."
                ),
            ),
            CatalogOption(
                id="rear-ports",
                name="Rear: USB, HDMI 2.1, DisplayPort 1.4a, RJ45, USB-C 20 Gbit/s",
                summary="Displays, network and the port that can also take power.",
                details=(
                    "Two USB 2.0 with Smart Power On, two USB 3.2 Gen 1 "
                    "Type-A, HDMI 2.1, DisplayPort 1.4a, gigabit Ethernet "
                    "on an Intel i219-LM, and a USB 3.2 Gen 2x2 Type-C "
                    "with DisplayPort Alt Mode and 100 W power input, "
                    "plus the 4.5 mm DC-in, a Kensington slot and a "
                    "padlock ring (StorageReview). Three displays from "
                    "the base ports, four with daisy-chaining."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="option-module",
        name="Option port module",
        blurb=(
            "One rear bay fitted with a port of the buyer's choice. It is "
            "the machine's only expansion point."
        ),
        limits="One bay, one module, chosen at order time",
        region_ids=["module-bay"],
        options=[
            CatalogOption(
                id="module-dual-dp",
                name="Dual DisplayPort 1.4a module",
                summary="Raises the display count to six.",
                details=(
                    "Two more DisplayPort outputs driven by the "
                    "integrated graphics (StorageReview). It is the "
                    "nearest thing to a graphics upgrade the machine "
                    "has, and it adds outputs, not rendering power."
                ),
            ),
            CatalogOption(
                id="module-serial",
                name="Serial, or PS/2 with serial",
                summary="For tills, scales, scanners and industrial equipment.",
                details=(
                    "Legacy connectors that point-of-sale and factory "
                    "equipment still use. A VGA module is offered for "
                    "old displays for the same reason."
                ),
            ),
            CatalogOption(
                id="module-fibre",
                name="1 GbE fibre",
                summary="An optical network port.",
                details=(
                    "For sites wired with fibre to the desk. The same "
                    "option appears on the Dell Pro Micro Thin Client in "
                    "the DellThinClient twin."
                ),
            ),
            CatalogOption(
                id="module-video-usb",
                name="USB-C, DisplayPort 2.1, HDMI 2.1 or dual USB-A",
                summary="A further modern port.",
                details=(
                    "A 10 Gbit/s Type-C with DisplayPort Alt Mode, a "
                    "DisplayPort 2.1 (UHBR20) output, an HDMI 2.1 FRL "
                    "output, or two 10 Gbit/s Type-A ports "
                    "(StorageReview)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="wireless",
        name="Wireless",
        blurb="An M.2 2230 card for Wi-Fi and Bluetooth.",
        limits="One M.2 2230 slot; optional external antenna connector",
        region_ids=["wifi"],
        options=[
            CatalogOption(
                id="wifi7-be211",
                name="Intel Wi-Fi 7 BE211 with Bluetooth 6.0",
                summary="As tested; up to 5,760 Mbit/s.",
                details=(
                    "The card in StorageReview's unit. An Intel BE213 is "
                    "also listed."
                ),
            ),
            CatalogOption(
                id="wifi6e-mt7922",
                name="MediaTek Wi-Fi 6E MT7922",
                summary="The lower-cost option.",
                details=(
                    "Wi-Fi 6E for sites that have not moved to Wi-Fi 7 "
                    "access points."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and security",
        blurb=(
            "What lets an IT department run hundreds of these without "
            "visiting them, and what protects the data they hold."
        ),
        limits="Remote management needs the wired network and standby power from the adapter",
        region_ids=["management", "ethernet"],
        options=[
            CatalogOption(
                id="vpro-amt",
                name="Intel vPro Enterprise with Active Management Technology",
                summary="Reach the machine with the operating system down.",
                details=(
                    "Out-of-band management: an administrator can power "
                    "the machine on, reach its firmware and reinstall it "
                    "over the network. In the trace this is why the "
                    "management and Ethernet blocks are lit on standby "
                    "power before the button is pressed. It is the client "
                    "counterpart of the server controller in the "
                    "DellIDRAC twin. Dell adds Dell Command Update, "
                    "SafeBIOS and BIOS recovery (StorageReview)."
                ),
            ),
            CatalogOption(
                id="tpm-and-locks",
                name="TPM 2.0, Kensington slot and padlock ring",
                summary="Keys in hardware, and the box fixed to the desk.",
                details=(
                    "A discrete Trusted Platform Module on the review "
                    "unit, holding the keys that disk encryption depends "
                    "on, and two physical ways to stop a 1.2 kg computer "
                    "leaving in a bag."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mounting",
        name="Stand and mounting",
        blurb=(
            "Where a litre-sized desktop goes. The external adapter is "
            "what makes the box light and thin enough to hang."
        ),
        limits="Dell's full list of mounts for this model was not in any source opened; the two below are from StorageReview's configuration notes",
        region_ids=[],
        options=[
            CatalogOption(
                id="vertical-stand",
                name="OptiPlex Micro and Thin Client Vertical Stand",
                summary="Stands the box on its edge; listed as a no-cost option.",
                details=(
                    "The stand keeps the older OptiPlex name and is "
                    "shared with the thin client, because the two "
                    "machines share a chassis size."
                ),
            ),
            CatalogOption(
                id="monitor-mount",
                name="Monitor-mount kit",
                summary="Fixes the box behind a display.",
                details=(
                    "With the box behind the monitor and power arriving "
                    "over USB Type-C, the desk shows a screen and one "
                    "cable. The adapter still exists; it is the monitor's."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operating-system",
        name="Operating system",
        blurb="What runs on the drives.",
        limits="Dell markets the Windows configurations as Copilot+ PCs; that label depends on the NPU",
        region_ids=["m2-a", "soc"],
        options=[
            CatalogOption(
                id="windows-11-pro",
                name="Windows 11 Pro",
                summary="As tested; Windows 11 Home is also offered.",
                details=(
                    "Dell calls the Pro 5 Micro its first Pro series "
                    "desktop to support Microsoft's Copilot+ features, "
                    "which require an NPU of at least 40 TOPS; the mobile "
                    "processor's NPU is rated at 47 or 50. That is a "
                    "second thing the laptop parts bring besides low "
                    "power."
                ),
            ),
            CatalogOption(
                id="ubuntu-or-none",
                name="Ubuntu 24.04 LTS, or no operating system",
                summary="For Linux desks and for organisations with their own image.",
                details="Both are listed by StorageReview as order options.",
            ),
        ],
    ),
]
