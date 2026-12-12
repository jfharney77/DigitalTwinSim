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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 5)]
_PORTS = ["ports-embedded", "ocp-1", "ocp-2"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="build",
        name="Sled build",
        blurb=L(
            standard=(
                "The first choice, and the two answers cannot be combined: a "
                "face full of 25 GbE ports, or fewer, faster ports and card "
                "slots."
            ),
            novice=(
                "The first thing to decide, and you cannot have both. One "
                "build fills the front of the sled with network ports that run "
                "at 25 gigabits a second. The other has fewer ports that are "
                "faster, plus slots for add-in cards."
            ),
            expert=(
                "Either 25 GbE port density, or fewer, faster ports and PCIe "
                "slots. Mutually exclusive."
            ),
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
                details=L(
                    standard=(
                        "This is the build the twin draws, and the one Dell's "
                        "single-server claim rests on. A distributed unit (DU) "
                        "is "
                        + term("distributed unit", "the computer at a cell site that runs the radio network's real-time processing")
                        + ", and it needs one "
                        "fronthaul link for each radio unit on the mast plus "
                        "links back toward the network. Dell's blog says "
                        "demanding sites need 16 to 24 ports. With 24 on one "
                        "face the links for a whole site land on one sled. "
                        "The price is that there is no PCIe slot: nothing can "
                        "be added later that is not an OCP network card."
                    ),
                    novice=(
                        "This is the build the twin draws, and the one behind Dell's "
                        "claim that a single server can run a whole cell site. The job "
                        "it does is called a distributed unit, DU for short: the "
                        "computer at a cell site that runs the radio network's "
                        "real-time processing. It needs one cable, called a fronthaul "
                        "link, to every radio unit on the mast, and more links back "
                        "toward the rest of the network. Dell's blog says demanding "
                        "sites need 16 to 24 ports. This build has 24 on its front, so "
                        "every link for a site can plug into one sled. The price is "
                        "that it has no PCIe slot, the general-purpose slot for add-in "
                        "cards. The only thing that can be added later is an OCP "
                        "network card."
                    ),
                    expert=(
                        "The drawn build, and the basis of Dell's single-server claim. "
                        "A DU needs one fronthaul link per radio unit plus transport; "
                        "Dell's blog puts demanding sites at 16 to 24 ports, and 24 on "
                        "one face lands a whole site on one sled. No PCIe slot: only "
                        "OCP NICs can be added."
                    ),
                ),
            ),
            CatalogOption(
                id="flexible",
                name="Flexible",
                summary=(
                    "Two embedded 100 GbE QSFP ports and three full-height "
                    "PCIe Gen5 slots, in place of the 25 GbE ports."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "The other build gives up ports to gain slots for add-in "
                        "cards. By Dell's page it has three: two with eight lanes and "
                        "one with sixteen, full height and half length. It suits a "
                        "sled that is doing something other than connecting radios. "
                        "That might be a centralized unit ("
                        + term("centralized unit", "the part of the radio network that runs further from the mast")
                        + "), a packet core at "
                        "the edge, or running AI models on a card Dell has validated. "
                        "Dell's release says GPU support is possible on request. This "
                        "is not the build that runs a site on one sled. According to a "
                        "reseller's copy of Dell's technical guide, the eight-port OCP "
                        "cards are not supported in it."
                    ),
                    expert=(
                        "Trades ports for three full-height, half-length PCIe slots "
                        "(two x8, one x16, per Dell's page). For a CU, an edge packet "
                        "core, or inference on a validated card; GPU support on "
                        "request per Dell's release. Not the one-sled DU. The "
                        "eight-port OCP cards are unsupported here, per a reseller's "
                        "copy of Dell's technical guide."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            standard=(
                "One Intel Xeon 6 SoC. Core count decides how many sectors a "
                "sled can carry, so it decides whether one sled is enough."
            ),
            novice=(
                "The sled has one processor, an Intel Xeon 6 SoC. A cell site "
                "is divided into sectors, the directions its antennas point, "
                "and each sector needs a share of the processor's cores. So "
                "the number of cores decides how many sectors one sled can "
                "serve, and with that, whether one sled is enough for the site."
            ),
            expert=(
                "One Xeon 6 SoC. Cores bound sectors per sled, and so whether "
                "one sled suffices."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "XCC stands for extreme core count, the larger of the two "
                        "processor packages. A reseller's copy of Dell's technical "
                        "guide names two parts in it: the 64-core 6766P-B, and the "
                        "72-core 6776P-B, which draws 325 W. The same guide marks both "
                        "as not available when the sled first launched, so check what "
                        "can actually be ordered before planning around them. The "
                        "twin's example site has three sectors and needs 54 cores. "
                        "That fits in 72 and does not fit in 40. Be clear about where "
                        "that sum comes from. It is the twin's own illustration. Dell "
                        "publishes no figure for cores per sector or for sectors per "
                        "sled."
                    ),
                    expert=(
                        "Extreme core count. Reseller's copy of Dell's technical "
                        "guide: 64-core 6766P-B and 72-core 6776P-B (325 W), both "
                        "marked not available at initial launch. The twin's "
                        "illustrative three-sector site needs 54 cores: fits 72, not "
                        "40. That sum is the twin's; Dell publishes no "
                        "cores-per-sector or sectors-per-sled figure."
                    ),
                ),
            ),
            CatalogOption(
                id="hcc-40",
                name="Xeon 6 SoC, HCC, up to 40 cores",
                summary=(
                    "The smaller package: up to 40 cores and four memory "
                    "channels, at lower power."
                ),
                details=L(
                    standard=(
                        "HCC stands for high core count. The reseller's guide "
                        "lists the 40-core 6716P-B at 235 W as the launch "
                        "part. It suits a smaller site, or a sled in a "
                        "two-sled DU. On the twin's illustrative site the "
                        "arithmetic for this part comes to two sleds, and the "
                        "API serves that figure beside the headline one so "
                        "the comparison is visible."
                    ),
                    novice=(
                        "HCC stands for high core count, the smaller of the two "
                        "processor packages. The reseller's guide lists the 40-core "
                        "6716P-B, at 235 W, as the part available at launch. It suits "
                        "a smaller site, or a site whose work is split across two "
                        "sleds. On the twin's example site the sum for this part comes "
                        "out at two sleds. The twin's API reports that figure next to "
                        "the headline one, so the two can be compared."
                    ),
                    expert=(
                        "High core count. Launch part per the reseller's guide: "
                        "40-core 6716P-B, 235 W. For a smaller site or a two-sled DU; "
                        "on the twin's illustrative site it computes to two sleds, "
                        "served by the API beside the headline figure."
                    ),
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
                details=L(
                    standard=(
                        "Layer 1, also called the physical layer or PHY, is "
                        "the signal processing for each antenna. Its heaviest "
                        "part is forward error correction (FEC), "
                        + term("forward error correction", "the coding that lets a receiver recover data from a noisy signal")
                        + ". Cloud RAN servers used to carry a PCIe "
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
                    novice=(
                        "A radio network's software is described in layers. Layer 1, "
                        "also called the physical layer or PHY, is the signal "
                        "processing done for each antenna. The heaviest part of it is "
                        "forward error correction, FEC: coding that lets a receiver "
                        "recover the data even when the signal is noisy. Servers for "
                        "Cloud RAN used to carry an add-in card to do this sum. Intel "
                        "built the accelerator into the processor in the generation "
                        "before this one, and the Xeon 6 SoC keeps it there. So this "
                        "sled did not introduce the idea. It inherited it. The "
                        "category has only one option because there is nothing to "
                        "choose: the accelerator comes with the processor. One caution "
                        "about this description. What the accelerator takes over is "
                        "general background. It is not taken from an Intel document, "
                        "because this twin could not open one."
                    ),
                    expert=(
                        "L1 (PHY) is per-antenna signal processing; FEC is its "
                        "heaviest part. Formerly a PCIe accelerator card; integrated "
                        "by Intel one generation earlier and kept in the Xeon 6 SoC, "
                        "so this sled inherits the integration. One option by design: "
                        "it comes with the processor. The offload description is "
                        "general background, not from an Intel document this twin "
                        "could open."
                    ),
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
                details=L(
                    standard=(
                        "The module sizes (16, 32, 64 and 96 GB) are from the "
                        "reseller's copy of Dell's guide. A DU uses little "
                        "memory by server standards. The rule that matters is "
                        "to fill every channel, because layer 1 moves large "
                        "blocks of samples and is limited by memory bandwidth "
                        "before capacity. Fewer modules also train faster at "
                        "power-on, which is one reason this sled reaches its "
                        "operating system sooner than a 32-slot rack server."
                    ),
                    novice=(
                        "The module sizes (16, 32, 64 and 96 GB) come from the "
                        "reseller's copy of Dell's guide. By server standards a "
                        "distributed unit needs little memory. What matters is to put "
                        "a module on every memory channel, the separate paths between "
                        "processor and memory. Layer 1 moves large blocks of radio "
                        "samples around, so it is held back by how fast memory can be "
                        "read and written before it is held back by how much there is. "
                        "There is a side benefit to having few modules. The sled tests "
                        "and tunes each one at power-on, a step called training, and "
                        "fewer modules train sooner. That is one reason this sled "
                        "reaches its operating system faster than a rack server with "
                        "32 slots."
                    ),
                    expert=(
                        "Sizes 16, 32, 64 and 96 GB per the reseller's copy of Dell's "
                        "guide. Populate every channel: L1 is memory-bandwidth-bound "
                        "before capacity-bound. Fewer modules also train faster, one "
                        "reason this sled reaches the OS sooner than a 32-slot rack "
                        "server."
                    ),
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
                details=L(
                    standard=(
                        "Present in every network-optimized sled. In the "
                        "twin's site two carry transport: midhaul to the "
                        "centralized unit (the part of the radio network that "
                        "runs further from the mast) and backhaul. Those two "
                        "are also where timing arrives. Dell's page does not "
                        "say what silicon drives these ports."
                    ),
                    novice=(
                        "Every network-optimized sled has these eight ports. In the "
                        "twin's example site two of them are used for transport, the "
                        "links back into the operator's network. One is midhaul, which "
                        "goes to the centralized unit (the part of the radio network "
                        "that runs further from the mast). The other is backhaul. The "
                        "same two links are where the site's timing arrives. Dell's "
                        "page does not say what chips drive these ports."
                    ),
                    expert=(
                        "In every network-optimized sled. In the twin's site two carry "
                        "transport (midhaul to the CU, and backhaul) and timing "
                        "arrives on those two. Dell's page does not name the silicon."
                    ),
                ),
            ),
            CatalogOption(
                id="ocp-e830",
                name="Intel E830-XXVDA8F OCP card, 8 x SFP28",
                summary=(
                    "An eight-port 25 GbE card with hardware timing "
                    "support, up to two per sled."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "This is a network card built to OCP NIC 3.0, the Open Compute "
                        "Project's standard for network cards, in its taller form "
                        "(DSFF). Dell's release names the adapter and three timing "
                        "features it supports. PTP is the Precision Time Protocol. "
                        "PTM, Precision Time Measurement, carries time between the "
                        "card and the processor over PCIe. SyncE is Synchronous "
                        "Ethernet. These exist because of fronthaul, the links to the "
                        "radios. The radio data on those links is useless unless both "
                        "ends agree on the time to well under a millionth of a second. "
                        "That is only possible when hardware at the port itself stamps "
                        "each packet with the time."
                    ),
                    expert=(
                        "DSFF OCP NIC 3.0. Dell's release names the adapter with PTP, "
                        "PTM and SyncE. Fronthaul needs sub-microsecond agreement "
                        "between both ends, which requires hardware timestamping at "
                        "the port."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the path the trace shows, and the role Dell's release "
                        "names for the sled: a timing follower, which takes its time "
                        "from elsewhere. The time comes over the transport links from "
                        "a grandmaster, the reference clock in the operator's network. "
                        "Two mechanisms work together. SyncE takes a steady frequency, "
                        "the rate at which the clock ticks, from the line itself. PTP "
                        "supplies phase and time of day, by exchanging messages with "
                        "the grandmaster that hardware stamps with the time. This "
                        "needs no antenna and no view of the sky. It does depend on "
                        "the transport network having been built to carry accurate "
                        "time. Getting locked takes minutes, and in the trace it is "
                        "the longest stage. The five minutes shown there is "
                        "illustrative."
                    ),
                    expert=(
                        "The traced path and the role Dell's release names: timing "
                        "follower. SyncE gives frequency from the line; PTP gives "
                        "phase and time of day via hardware-stamped exchange with a "
                        "grandmaster. No antenna or sky view, but the transport "
                        "network must be built for accurate time. Lock takes minutes, "
                        "the longest stage in the trace; the five minutes is "
                        "illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="gnss",
                name="GNSS receiver",
                summary=(
                    "An optional satellite receiver with its antenna on a "
                    "front SMA connector."
                ),
                details=L(
                    standard=(
                        "GNSS (global navigation satellite systems, GPS among "
                        "them) gives a site its own time reference, "
                        "independent of the transport network. Dell's page "
                        "lists the antenna connector as optional; the "
                        "reseller's guide names a u-blox receiver. The cost "
                        "is an antenna with a clear view of the sky and "
                        "exposure to jamming, which is why many operators "
                        "use both sources and let one back up the other."
                    ),
                    novice=(
                        "GNSS means global navigation satellite systems, of which GPS "
                        "is one. A receiver gives the site a time reference of its own "
                        "that does not depend on the transport network. Dell's page "
                        "lists the antenna connector as optional, and the reseller's "
                        "guide names a u-blox receiver. There are two costs. The site "
                        "needs an antenna with a clear view of the sky, and the signal "
                        "can be jammed. That is why many operators fit both sources "
                        "and let one back up the other."
                    ),
                    expert=(
                        "A site-local time reference independent of transport. Antenna "
                        "connector optional per Dell's page; u-blox receiver per the "
                        "reseller's guide. Needs sky view and is exposed to jamming, "
                        "so many operators run both sources as mutual backup."
                    ),
                ),
            ),
            CatalogOption(
                id="holdover-module",
                name="Timing module with holdover oscillator",
                summary=(
                    "An optional module that keeps time accurate for hours "
                    "if the source is lost."
                ),
                details=L(
                    standard=(
                        "From the reseller's copy of Dell's guide: a Microchip "
                        "timing module with a phase-locked loop for PTP and "
                        "SyncE and an oven-controlled crystal oscillator rated "
                        "for four or eight hours of holdover, listed as not "
                        "available at initial launch. Holdover is what lets a "
                        "site stay on air through a timing outage; without "
                        "it, a site that loses its source must stop "
                        "transmitting once its clock has drifted out of "
                        "bounds. The timing-loss scenarios play an outage on "
                        "this crystal (about 13.7 hours to the 1.5 us budget, "
                        "estimated) and on a plain one (about 20 minutes)."
                    ),
                    novice=(
                        "This comes from the reseller's copy of Dell's guide. It is a "
                        "timing module made by Microchip. It has a phase-locked loop, "
                        "a circuit that keeps the sled's clock in step with PTP and "
                        "SyncE, and an oven-controlled crystal oscillator, a very "
                        "stable clock source, rated to hold time for four or eight "
                        "hours. The guide lists it as not available at initial launch. "
                        "Holding time like this is called holdover, and it is what "
                        "lets a site stay on air when its timing source is lost for a "
                        "while. Without it, a site that loses its source has to stop "
                        "transmitting once its clock has drifted too far. The twin's "
                        "timing-loss scenarios show an outage with this crystal, about "
                        "fourteen hours of margin, and without it, about twenty "
                        "minutes. Those figures are estimates."
                    ),
                    expert=(
                        "Per the reseller's copy of Dell's guide: Microchip timing "
                        "module, PLL for PTP and SyncE, OCXO rated for four or eight "
                        "hours of holdover, not available at initial launch. Holdover "
                        "keeps a site on air through a timing outage; without it the "
                        "site must stop transmitting once drift is out of bounds. "
                        "Scenarios timing-loss / timing-loss-tcxo: ~13.7 h vs ~20 min "
                        "to 1.5 us (estimated)."
                    ),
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
                details=L(
                    standard=(
                        "One drive sits on the main board for the operating "
                        "system and two on a riser, by the reseller's guide, "
                        "which also says there is no RAID controller and no "
                        "BOSS mirrored boot module. A DU keeps no user data, "
                        "so a failed boot drive is recovered by reinstalling "
                        "over the network through iDRAC, not by a mirror."
                    ),
                    novice=(
                        "By the reseller's guide, one drive sits on the main board and "
                        "holds the operating system, and two more sit on a riser. The "
                        "guide also says there is no RAID controller and no BOSS "
                        "module, Dell's mirrored boot module that keeps two copies of "
                        "the boot drive. That is acceptable here because a distributed "
                        "unit keeps no user data. If the boot drive fails, the sled is "
                        "not rescued by a second copy. It is reinstalled over the "
                        "network through iDRAC, its management controller."
                    ),
                    expert=(
                        "One M.2 on the main board for the OS, two on a riser; no RAID "
                        "controller and no BOSS (reseller's guide). A DU holds no user "
                        "data, so a failed boot drive is recovered by network "
                        "reinstall through iDRAC, not a mirror."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Telecom sites run on direct current at -48 volts. The reason "
                        "is the backup: it is a string of batteries, and equipment can "
                        "run straight from it. Dell lists only the 1,400 W DC supply "
                        "for this sled and no version for AC mains. The chassis holds "
                        "two sleds. The second bay can take another XR8720t or, in "
                        "Dell's example, an XR8620t running edge and AI software next "
                        "to the distributed unit. The reseller's guide adds that both "
                        "supplies are required when the temperature is 55 degrees C. "
                        "The PhysicsXR app in this repo simulates the power and "
                        "cooling of this chassis family."
                    ),
                    expert=(
                        "-48 V DC because the backup is a battery string and equipment "
                        "runs from it directly. Only the 1,400 W DC supply is listed; "
                        "no AC. Two sleds per chassis: a second XR8720t or, in Dell's "
                        "example, an XR8620t for edge and AI. Both supplies required "
                        "at 55 degrees C (reseller's guide). PhysicsXR simulates this "
                        "chassis family."
                    ),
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
                details=L(
                    standard=(
                        "NEBS (Network Equipment-Building System) Level 3 is "
                        "the telecom industry's test standard for heat, "
                        "shock, fire and electrical safety; GR-3108 Class 1 "
                        "covers equipment in outdoor cabinets. Dell quotes "
                        "-5 to 55 degrees C. The fans are not hot-swappable "
                        "and the airflow is reversed, by the reseller's "
                        "guide."
                    ),
                    novice=(
                        "Two ratings say where this sled may be installed. NEBS, the "
                        "Network Equipment-Building System, is the telecom industry's "
                        "test standard for heat, shock, fire and electrical safety, "
                        "and Level 3 is the one quoted here. GR-3108 Class 1 covers "
                        "equipment in outdoor cabinets. Dell quotes an operating range "
                        "of -5 to 55 degrees C. Two details come from the reseller's "
                        "guide. The fans are not hot-swappable, so one cannot be "
                        "changed while the sled runs. And the airflow is reversed."
                    ),
                    expert=(
                        "NEBS Level 3 and GR-3108 Class 1 (outdoor cabinets); -5 to 55 "
                        "degrees C per Dell. Fans not hot-swappable, airflow reversed "
                        "(reseller's guide)."
                    ),
                ),
            ),
            CatalogOption(
                id="heater",
                name="Heater Manager for cold start",
                summary=(
                    "Pre-heats the sled so it can start below freezing."
                ),
                details=L(
                    standard=(
                        "From the reseller's copy of Dell's guide: with the "
                        "heater the operating range extends down to -20 "
                        "degrees C, warming from -20 to 5 takes about five "
                        "and a half minutes, and pre-heating can draw up to "
                        "470 W per sled. The twin's trace starts at a "
                        "moderate temperature and does not include the "
                        "pre-heat; PhysicsXR's cold-start scenario is the "
                        "place to see that physics."
                    ),
                    novice=(
                        "The sled's normal range stops at -5 degrees C, so for colder "
                        "sites it can warm itself before starting. From the reseller's "
                        "copy of Dell's guide: with the heater the sled can operate "
                        "down to -20 degrees C, warming it from -20 to 5 takes about "
                        "five and a half minutes, and while it warms it can draw up to "
                        "470 W. The twin's trace starts at a moderate temperature and "
                        "leaves the warming out. To see that physics, use the "
                        "cold-start scenario in the PhysicsXR app."
                    ),
                    expert=(
                        "Per the reseller's copy of Dell's guide: range extends to -20 "
                        "degrees C, -20 to 5 takes about five and a half minutes, "
                        "pre-heat up to 470 W per sled. Not in the trace; see "
                        "PhysicsXR's cold-start scenario."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "iDRAC, the integrated Dell Remote Access Controller, is a "
                        "small computer in the sled that is always on. An operator far "
                        "away can reach it in three ways: a web console, an interface "
                        "for programs called the Redfish API, and a command-line tool "
                        "called RACADM. Dell's page lists three security features: a "
                        "silicon root of trust, signed firmware and Secure Boot. The "
                        "reseller's guide is not consistent about the version. One "
                        "table says iDRAC10 and another describes the licence tiers of "
                        "iDRAC9, so confirm it when ordering. The sled also has a "
                        "dry-contact input. With it the sled can report a cabinet "
                        "alarm, such as a door opening, with no separate monitoring "
                        "hardware."
                    ),
                    expert=(
                        "Web console, Redfish and RACADM. Silicon root of trust, "
                        "signed firmware and Secure Boot per Dell's page. The "
                        "reseller's guide says iDRAC10 in one table and iDRAC9 licence "
                        "tiers in another: confirm when ordering. Dry-contact input "
                        "reports cabinet alarms without separate hardware."
                    ),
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
                details=L(
                    standard=(
                        "A real-time kernel bounds how late a thread can run, "
                        "which layer 1 needs because a radio slot is half a "
                        "millisecond or less. Dell's release carries "
                        "statements from Wind River, Red Hat, SUSE and "
                        "Canonical about supporting this sled."
                    ),
                    novice=(
                        "The kernel is the core of an operating system, and it decides "
                        "which piece of software runs at each moment. A real-time "
                        "kernel puts a limit on how late any piece can be. Layer 1, "
                        "the radio signal processing, needs that guarantee, because a "
                        "radio slot lasts half a millisecond or less. Dell's release "
                        "carries statements from Wind River, Red Hat, SUSE and "
                        "Canonical about supporting this sled."
                    ),
                    expert=(
                        "Bounded scheduling latency, needed because an L1 slot is half "
                        "a millisecond or less. Dell's release carries support "
                        "statements from Wind River, Red Hat, SUSE and Canonical."
                    ),
                ),
            ),
            CatalogOption(
                id="du-software",
                name="Distributed unit software",
                summary=(
                    "The RAN vendor's layer-1 and layer-2 code, running as "
                    "containers."
                ),
                details=L(
                    standard=(
                        "Dell's release quotes Ericsson and Samsung on their "
                        "Cloud RAN software and this sled, and TELUS and "
                        "Vodafone as operators. How many sectors one sled "
                        "carries depends on this software, the radio "
                        "configuration and the processor chosen, and neither "
                        "Dell nor the vendors publish a figure in the sources "
                        "read; the three sectors in the trace are "
                        "illustrative."
                    ),
                    novice=(
                        "The software that turns the sled into a distributed unit "
                        "comes from a radio network vendor. Dell's release quotes "
                        "Ericsson and Samsung on their Cloud RAN software and this "
                        "sled, and TELUS and Vodafone as operators. How many sectors "
                        "one sled can carry depends on that software, on how the "
                        "radios are set up and on which processor is chosen. Neither "
                        "Dell nor the vendors give a figure in the sources read for "
                        "this twin. The three sectors in the trace are illustrative."
                    ),
                    expert=(
                        "Ericsson and Samsung are quoted on Cloud RAN software for "
                        "this sled, TELUS and Vodafone as operators. Sectors per sled "
                        "depend on software, radio configuration and processor; no "
                        "figure is published in the sources read. Three sectors is "
                        "illustrative."
                    ),
                ),
            ),
        ],
    ),
]
