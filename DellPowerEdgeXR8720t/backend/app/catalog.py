"""Component catalog for the PowerEdge XR8720t twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
the product: telecom vocabulary (DU, RU, fronthaul, midhaul, PTP, SyncE,
GNSS, TDD, NEBS) is spelled out on first use. Counts and ratings are from
the sources in anatomy.py (Dell's release, product page and blog, and a
reseller's copy of Dell's technical guide); anything else is labelled
illustrative or general background."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 5)]
_PORTS = ["ports-embedded", "ocp-1", "ocp-2"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="build",
        name="Sled build",
        blurb=(
            "The first choice, and the two answers cannot be combined: a "
            "face full of 25 GbE ports, or fewer, faster ports and card "
            "slots."
        ),
        limits="One build per sled; half-width 2U, 431 mm deep",
        region_ids=_PORTS,
        options=[
            CatalogOption(
                id="network-optimized",
                name="Network-optimized",
                summary=(
                    "Eight embedded SFP28 ports and room for two eight-port "
                    "OCP cards: up to 24 ports at 25 Gb/s, and no PCIe slots."
                ),
                details=(
                    "This is the build the twin draws, and the one Dell's "
                    "single-server claim rests on. A distributed unit (DU) "
                    "is the computer at a cell site that runs the radio "
                    "network's real-time processing, and it needs one "
                    "fronthaul link for each radio unit on the mast plus "
                    "links back toward the network. Dell's blog says "
                    "demanding sites need 16 to 24 ports. With 24 on one "
                    "face the links for a whole site land on one sled. "
                    "The price is that there is no PCIe slot: nothing can "
                    "be added later that is not an OCP network card."
                ),
            ),
            CatalogOption(
                id="flexible",
                name="Flexible",
                summary=(
                    "Two embedded 100 GbE QSFP ports and three full-height "
                    "PCIe Gen5 slots, in place of the 25 GbE ports."
                ),
                details=(
                    "The other build trades port count for slots: two x8 "
                    "and one x16, full height and half length, by Dell's "
                    "page. It suits a sled doing something other than "
                    "fronthaul, such as a centralized unit, a packet core "
                    "at the edge, or inference with a card Dell has "
                    "validated; Dell's release says GPU support is "
                    "possible on request. It is not the one-sled DU. The "
                    "OCP eight-port cards are not supported in this build, "
                    "according to a reseller's copy of Dell's technical "
                    "guide."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "One Intel Xeon 6 SoC. Core count decides how many sectors a "
            "sled can carry, so it decides whether one sled is enough."
        ),
        limits="One socket; HCC up to 40 cores, XCC up to 72 (Dell)",
        region_ids=["cores", "vran-boost"],
        options=[
            CatalogOption(
                id="xcc-72",
                name="Xeon 6 SoC, XCC, up to 72 cores",
                summary=(
                    "The large package: up to 72 cores and eight memory "
                    "channels. The part this twin's one-sled site needs."
                ),
                details=(
                    "XCC stands for extreme core count. A reseller's copy "
                    "of Dell's technical guide names two parts, the "
                    "64-core 6766P-B and the 72-core 6776P-B at 325 W, and "
                    "marks both as not available at initial launch; check "
                    "what is orderable before planning on them. The twin's "
                    "illustrative three-sector site needs 54 cores, which "
                    "fits in 72 and not in 40. That sum is the twin's, not "
                    "Dell's: Dell publishes no cores-per-sector or "
                    "sectors-per-sled figure."
                ),
            ),
            CatalogOption(
                id="hcc-40",
                name="Xeon 6 SoC, HCC, up to 40 cores",
                summary=(
                    "The smaller package: up to 40 cores and four memory "
                    "channels, at lower power."
                ),
                details=(
                    "HCC stands for high core count. The reseller's guide "
                    "lists the 40-core 6716P-B at 235 W as the launch "
                    "part. It suits a smaller site, or a sled in a "
                    "two-sled DU. On the twin's illustrative site the "
                    "arithmetic for this part comes to two sleds, and the "
                    "API serves that figure beside the headline one so "
                    "the comparison is visible."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="accelerator",
        name="Layer-1 acceleration",
        blurb=(
            "Where the hardest radio arithmetic runs. Here it is inside "
            "the processor, so this category has one option."
        ),
        limits="Integrated; no card, no slot used",
        region_ids=["vran-boost"],
        options=[
            CatalogOption(
                id="vran-boost",
                name="Intel vRAN Boost (integrated)",
                summary=(
                    "An accelerator for layer-1 work, built into the Xeon 6 "
                    "SoC package."
                ),
                details=(
                    "Layer 1, also called the physical layer or PHY, is "
                    "the signal processing for each antenna. Its heaviest "
                    "part is forward error correction (FEC), the coding "
                    "that lets a receiver recover data from a noisy "
                    "signal. Cloud RAN servers used to carry a PCIe "
                    "accelerator card for it. Intel put the accelerator "
                    "inside the processor in the generation before this "
                    "one, and the Xeon 6 SoC keeps it there, so this sled "
                    "inherits the integration and does not introduce it. "
                    "There is one option on purpose: it is not something "
                    "to choose, it comes with the processor. The "
                    "description of what it offloads is general "
                    "background, not taken from an Intel document this "
                    "twin was able to open."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Registered DDR5, one module per channel.",
        limits="4 slots with HCC, 8 with XCC; up to 6,400 MT/s; 384 or 768 GB (Dell)",
        region_ids=["dimm-a", "dimm-b"],
        options=[
            CatalogOption(
                id="ddr5-rdimm",
                name="DDR5 RDIMM",
                summary=(
                    "Registered DDR5 modules, 16 to 96 GB each, at up to "
                    "6,400 megatransfers per second."
                ),
                details=(
                    "The module sizes (16, 32, 64 and 96 GB) are from the "
                    "reseller's copy of Dell's guide. A DU uses little "
                    "memory by server standards. The rule that matters is "
                    "to fill every channel, because layer 1 moves large "
                    "blocks of samples and is limited by memory bandwidth "
                    "before capacity. Fewer modules also train faster at "
                    "power-on, which is one reason this sled reaches its "
                    "operating system sooner than a 32-slot rack server."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fronthaul",
        name="Fronthaul and transport ports",
        blurb=(
            "The links to the radios, and the links back to the network. "
            "All of them are on the front face."
        ),
        limits="Up to 24 SFP28 at 10/25 GbE in the network-optimized build; 600 Gb/s total",
        region_ids=_PORTS,
        options=[
            CatalogOption(
                id="embedded-sfp28",
                name="Embedded 8 x SFP28",
                summary="Eight 10/25 GbE ports that are part of the sled.",
                details=(
                    "Present in every network-optimized sled. In the "
                    "twin's site two carry transport: midhaul to the "
                    "centralized unit (the part of the radio network that "
                    "runs further from the mast) and backhaul. Those two "
                    "are also where timing arrives. Dell's page does not "
                    "say what silicon drives these ports."
                ),
            ),
            CatalogOption(
                id="ocp-e830",
                name="Intel E830-XXVDA8F OCP card, 8 x SFP28",
                summary=(
                    "An eight-port 25 GbE card with hardware timing "
                    "support, up to two per sled."
                ),
                details=(
                    "A DSFF OCP NIC 3.0 card: the Open Compute Project's "
                    "network card standard in its taller form. Dell's "
                    "release names this adapter and its timing features: "
                    "PTP (Precision Time Protocol), PTM (Precision Time "
                    "Measurement, the PCIe mechanism for carrying time "
                    "between the card and the processor) and SyncE "
                    "(Synchronous Ethernet). Fronthaul is the reason. The "
                    "radio data on these links is useless unless both "
                    "ends agree on the time to well under a microsecond, "
                    "and that is only possible if packets are stamped by "
                    "hardware at the port."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="timing",
        name="Timing source",
        blurb=(
            "Where the sled gets its time. No sector transmits until this "
            "is locked."
        ),
        limits="2 x SMA ePPS in/out; 1 x SMA GNSS (optional)",
        region_ids=["timing", "ports-embedded"],
        options=[
            CatalogOption(
                id="network-ptp-synce",
                name="Network timing: PTP with SyncE",
                summary=(
                    "The sled follows a grandmaster clock in the "
                    "operator's network over its transport links."
                ),
                details=(
                    "The path the trace shows, and the role Dell's "
                    "release names: a timing follower. SyncE gives "
                    "frequency from the line itself; PTP gives phase and "
                    "time of day by exchanging hardware-stamped messages "
                    "with a grandmaster. It needs no antenna and no sky "
                    "view, and it depends on the transport network being "
                    "built to carry accurate time. Lock takes minutes, "
                    "and in the trace it is the longest stage; the five "
                    "minutes shown is illustrative."
                ),
            ),
            CatalogOption(
                id="gnss",
                name="GNSS receiver",
                summary=(
                    "An optional satellite receiver with its antenna on a "
                    "front SMA connector."
                ),
                details=(
                    "GNSS (global navigation satellite systems, GPS among "
                    "them) gives a site its own time reference, "
                    "independent of the transport network. Dell's page "
                    "lists the antenna connector as optional; the "
                    "reseller's guide names a u-blox receiver. The cost "
                    "is an antenna with a clear view of the sky and "
                    "exposure to jamming, which is why many operators "
                    "use both sources and let one back up the other."
                ),
            ),
            CatalogOption(
                id="holdover-module",
                name="Timing module with holdover oscillator",
                summary=(
                    "An optional module that keeps time accurate for hours "
                    "if the source is lost."
                ),
                details=(
                    "From the reseller's copy of Dell's guide: a Microchip "
                    "timing module with a phase-locked loop for PTP and "
                    "SyncE and an oven-controlled crystal oscillator rated "
                    "for four or eight hours of holdover, listed as not "
                    "available at initial launch. Holdover is what lets a "
                    "site stay on air through a timing outage; without "
                    "it, a site that loses its source must stop "
                    "transmitting once its clock has drifted out of "
                    "bounds. The twin's trace does not model an outage."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="Internal M.2 drives for the operating system and platform. There are no drive bays.",
        limits="Up to three M.2 NVMe, not hot-swappable; 5.76 TB (Dell)",
        region_ids=["m2"],
        options=[
            CatalogOption(
                id="m2-nvme",
                name="M.2 NVMe",
                summary="Internal solid-state drives, 480 GB to 1.92 TB each.",
                details=(
                    "One drive sits on the main board for the operating "
                    "system and two on a riser, by the reseller's guide, "
                    "which also says there is no RAID controller and no "
                    "BOSS mirrored boot module. A DU keeps no user data, "
                    "so a failed boot drive is recovered by reinstalling "
                    "over the network through iDRAC, not by a mirror."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Chassis and power",
        blurb=(
            "The sled has no power supply. It slides into a chassis that "
            "has two, and shares them."
        ),
        limits="XR8000r: two half-width 2U sleds; two 1,400 W -48 VDC supplies",
        region_ids=["power-in"],
        options=[
            CatalogOption(
                id="xr8000r-dc",
                name="XR8000r chassis, -48 V DC",
                summary=(
                    "A 2U short-depth chassis with two redundant 1,400 W "
                    "DC supplies shared by its sleds."
                ),
                details=(
                    "Telecom sites distribute -48 V DC because the backup "
                    "is a battery string and equipment runs from it "
                    "directly. Dell lists only the 1,400 W DC supply for "
                    "this sled and no AC option. The chassis holds two "
                    "sleds, so the second bay can take another XR8720t "
                    "or, in Dell's example, an XR8620t running edge and "
                    "AI software beside the DU. The reseller's guide "
                    "adds that both supplies are required at 55 degrees "
                    "C. The PhysicsXR app in this repo simulates this "
                    "chassis family's power and cooling."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling and environment",
        blurb="Fans in the sled, rated for an outdoor cabinet.",
        limits="-5 to 55 degrees C; NEBS Level 3; GR-3108 Class 1 (Dell)",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="fan-modules",
                name="Four fan modules",
                summary="Two sets of cabled fans, four modules, in the sled.",
                details=(
                    "NEBS (Network Equipment-Building System) Level 3 is "
                    "the telecom industry's test standard for heat, "
                    "shock, fire and electrical safety; GR-3108 Class 1 "
                    "covers equipment in outdoor cabinets. Dell quotes "
                    "-5 to 55 degrees C. The fans are not hot-swappable "
                    "and the airflow is reversed, by the reseller's "
                    "guide."
                ),
            ),
            CatalogOption(
                id="heater",
                name="Heater Manager for cold start",
                summary=(
                    "Pre-heats the sled so it can start below freezing."
                ),
                details=(
                    "From the reseller's copy of Dell's guide: with the "
                    "heater the operating range extends down to -20 "
                    "degrees C, warming from -20 to 5 takes about five "
                    "and a half minutes, and pre-heating can draw up to "
                    "470 W per sled. The twin's trace starts at a "
                    "moderate temperature and does not include the "
                    "pre-heat; PhysicsXR's cold-start scenario is the "
                    "place to see that physics."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="How a site nobody visits is installed, watched and repaired.",
        limits="iDRAC with front RJ45 and USB-C; dry-contact input",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="idrac",
                name="iDRAC",
                summary=(
                    "The always-on management controller: remote power, "
                    "console, sensors and reinstall."
                ),
                details=(
                    "iDRAC (integrated Dell Remote Access Controller) "
                    "serves a web console, the Redfish API and the RACADM "
                    "command line. Dell's page lists a silicon root of "
                    "trust, signed firmware and Secure Boot. The "
                    "reseller's guide gives the version as iDRAC10 in one "
                    "table and describes iDRAC9 licence tiers in another, "
                    "so confirm it when ordering. The dry-contact input "
                    "lets the sled report a cabinet alarm, such as a door "
                    "opening, without separate monitoring hardware."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Software",
        blurb=(
            "Dell supplies the sled. The radio software and the platform "
            "under it come from others."
        ),
        limits="Not a Dell part; listed operating systems per Dell's page",
        region_ids=["cores", "m2"],
        options=[
            CatalogOption(
                id="rt-platform",
                name="Real-time Linux and container platform",
                summary=(
                    "Wind River, Red Hat, SUSE or Ubuntu, with real-time "
                    "kernels."
                ),
                details=(
                    "A real-time kernel bounds how late a thread can run, "
                    "which layer 1 needs because a radio slot is half a "
                    "millisecond or less. Dell's release carries "
                    "statements from Wind River, Red Hat, SUSE and "
                    "Canonical about supporting this sled."
                ),
            ),
            CatalogOption(
                id="du-software",
                name="Distributed unit software",
                summary=(
                    "The RAN vendor's layer-1 and layer-2 code, running as "
                    "containers."
                ),
                details=(
                    "Dell's release quotes Ericsson and Samsung on their "
                    "Cloud RAN software and this sled, and TELUS and "
                    "Vodafone as operators. How many sectors one sled "
                    "carries depends on this software, the radio "
                    "configuration and the processor chosen, and neither "
                    "Dell nor the vendors publish a figure in the sources "
                    "read; the three sectors in the trace are "
                    "illustrative."
                ),
            ),
        ],
    ),
]
