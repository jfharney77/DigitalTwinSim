"""Catalog for the Pro Precision 7 R1 twin — backend data.

Ten categories: what you choose when a workstation goes into a rack and its
user stays at a desk. Each maps to regions of the map via ``region_ids``;
use cases in ``usecases.py`` reference these ids (enforced in
tests/test_catalog.py). Product facts are from the sources in
``anatomy.py``, mostly Dell's configurator; anything described as a claim is
Dell's, and network figures are illustrative planning numbers.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "A desktop-class Intel Core Ultra (Series 2), not a server "
            "Xeon. The machine is a workstation that happens to be flat, "
            "and its processor choices are the ones a tower would offer."
        ),
        limits="One socket; 65 W and 125 W parts; the 125 W parts need the larger heatsink and fan option (Dell)",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="core-ultra-9-285k",
                name="Intel Core Ultra 9 285K",
                summary="24 cores, up to 5.7 GHz, 125 W. The part this twin's trace is drawn on.",
                details=(
                    "The top processor Dell lists for the chassis: 24 "
                    "cores, 36 MB of cache, 3.2 to 5.7 GHz, 125 W. Dell "
                    "pairs the 125 W processors with a separate heatsink "
                    "and fan option. In the trace it draws its full 125 W "
                    "rating during the long job, beside the 300 W "
                    "graphics card (illustrative)."
                ),
            ),
            CatalogOption(
                id="core-ultra-7-265",
                name="Intel Core Ultra 7 265",
                summary="20 cores, up to 5.3 GHz, 65 W.",
                details=(
                    "A 65 W part on the standard heatsink. For work that "
                    "is mostly on the graphics card, the lower-power "
                    "processor leaves more of the 1U chassis's cooling to "
                    "the card and makes for a quieter rack."
                ),
            ),
            CatalogOption(
                id="core-ultra-5-235",
                name="Intel Core Ultra 5 235",
                summary="14 cores, up to 5.0 GHz, 65 W. The base configuration.",
                details=(
                    "The processor in Dell's starting configuration, "
                    "which ships with integrated graphics and 8 GB of "
                    "memory. A base R1 is a rack-mounted desktop; the "
                    "workstation is what the options add."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics",
        blurb=(
            "The reason the machine exists. The card renders the picture, "
            "runs the long job, and encodes the stream the desk sees."
        ),
        limits="Up to 300 W per card; dual-card configurations only of the smaller cards (Dell's configurator)",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="rtx-pro-6000-max-q",
                name="NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition",
                summary="96 GB GDDR7 with error correction, 300 W. The top option.",
                details=(
                    "Max-Q is NVIDIA's lower-power version of the RTX PRO "
                    "6000 Blackwell: 300 W where the standard Workstation "
                    "Edition draws 600 W (NVIDIA's figures), built for "
                    "dense chassis. The 96 GB of memory is what decides "
                    "which scenes and models fit. It is the card in this "
                    "twin's trace. On Dell's Canadian configurator it "
                    "costs several times the base system."
                ),
            ),
            CatalogOption(
                id="rtx-pro-5000",
                name="NVIDIA RTX PRO 5000 Blackwell",
                summary="48 GB GDDR7.",
                details=(
                    "Half the memory of the 6000. For CAD, visualisation "
                    "and video work whose scenes fit in 48 GB, it is the "
                    "same remote session at lower cost and lower heat."
                ),
            ),
            CatalogOption(
                id="dual-rtx-pro-4000",
                name="Two NVIDIA RTX PRO 4000 Blackwell",
                summary="2 x 24 GB GDDR7, 145 W each.",
                details=(
                    "Dell lists dual-card configurations of the RTX PRO "
                    "4000 Blackwell and of smaller cards. Two cards are "
                    "two separate memories of 24 GB, not one of 48 GB; "
                    "this repo's DellProMaxGB10 twin makes the same point "
                    "about two boxes."
                ),
            ),
            CatalogOption(
                id="integrated-graphics",
                name="Intel integrated graphics",
                summary="The base configuration, with no card fitted.",
                details=(
                    "Enough for a remote desktop and for processor-bound "
                    "work. Dell also lists entry cards (NVIDIA RTX A400 "
                    "and A1000, AMD Radeon Pro W7400) between this and "
                    "the Blackwell range."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "DDR5 in four modules. Error-correcting (ECC) memory detects "
            "and fixes single-bit errors, which matters for a job that "
            "runs unattended for hours."
        ),
        limits="Up to 128 GB (4 x 32 GB); ECC optional (Dell)",
        region_ids=["memory"],
        options=[
            CatalogOption(
                id="128gb-ecc",
                name="128 GB DDR5 ECC",
                summary="4 x 32 GB with error correction. The maximum.",
                details=(
                    "Dell lists the 4 x 32 GB configuration at up to 4400 "
                    "MT/s, slower than the two-module speeds, which is "
                    "normal for four modules on a desktop platform. 128 "
                    "GB is a desktop-processor ceiling: a tower on a "
                    "workstation-class processor can hold several times "
                    "more."
                ),
            ),
            CatalogOption(
                id="32gb-non-ecc",
                name="32 GB DDR5",
                summary="2 x 16 GB at up to 5600 MT/s, without error correction.",
                details=(
                    "The configuration in Intel's solution brief for the "
                    "machine. Adequate when the work lives in the "
                    "graphics card's memory."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb=(
            "Where the project is kept: in the chassis, in bays that lock, "
            "in a room that locks. Nothing of it is at the desk."
        ),
        limits="Dell states up to 64 TB combined; two front bays plus internal M.2",
        region_ids=["flexbays"],
        options=[
            CatalogOption(
                id="flexbay-nvme",
                name="Front-bay NVMe",
                summary="M.2 or E3.S NVMe drives in the two front bays.",
                details=(
                    "Dell lists M.2 2280 Gen5 self-encrypting drives of 1 "
                    "to 4 TB and a 3.2 TB E3.S drive for the front bays, "
                    "beside two internal M.2 slots. Fast storage for the "
                    "active project; the 112 GB load in the trace reads "
                    "from here."
                ),
            ),
            CatalogOption(
                id="flexbay-hdd",
                name="Front-bay hard drives",
                summary="3.5-inch 7200 RPM drives, 4 to 24 TB each.",
                details=(
                    "Capacity for footage, scans and datasets. Two 24 TB "
                    "drives are 48 TB of the 64 TB Dell quotes; the rest "
                    "is NVMe elsewhere in the chassis. Dell does not "
                    "publish the exact combination behind the 64 TB "
                    "figure."
                ),
            ),
            CatalogOption(
                id="raid",
                name="RAID across the drives",
                summary="RAID 0, 1, 5 and 10 through Intel Rapid Storage Technology.",
                details=(
                    "A mirrored pair (RAID 1) keeps a project available "
                    "through a drive failure. It is not a backup: a "
                    "backup is a copy somewhere else, as this repo's "
                    "DellPowerProtect twin argues."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network and expansion",
        blurb=(
            "The ports the session leaves through, and three PCIe slots. "
            "In this design the network is not an accessory: it is the "
            "cable to the user's monitor."
        ),
        limits="10 GbE and 1 GbE RJ45 on board; three PCIe slots (Gen5 x16, Gen5 x8, Gen4 x4)",
        region_ids=["nic", "link"],
        options=[
            CatalogOption(
                id="onboard-10gbe",
                name="On-board 10 GbE and 1 GbE",
                summary="Two RJ45 ports on the rear panel.",
                details=(
                    "A 4K session stream of tens of megabits per second "
                    "(illustrative) is a small load on either port. The "
                    "10 GbE port's real use is reaching shared storage "
                    "and other machines in the machine room."
                ),
            ),
            CatalogOption(
                id="25gbe-card",
                name="Intel E810 dual-port 25 GbE card",
                summary="An add-in card for faster links to storage.",
                details=(
                    "Dell also lists a dual-port 10 GbE card and a 2.5 "
                    "GbE card. An add-in network card takes one of the "
                    "three slots, and the graphics card takes the x16."
                ),
            ),
            CatalogOption(
                id="desk-link",
                name="The link to the desk",
                summary="Low, steady latency matters more than raw speed.",
                details=(
                    "Every interaction pays the round trip, so the path "
                    "from desk to rack wants to be short and wired. This "
                    "twin's 22 ms and 45 Mbit/s are illustrative planning "
                    "figures for one 4K display; pen work and multiple "
                    "displays ask for more. Across a WAN the same session "
                    "works, with more delay."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            "One 800 W supply runs the machine. A second makes it keep "
            "running when one fails."
        ),
        limits="800 W per supply (Dell); this twin's illustrative peak is about 500 W",
        region_ids=["psus"],
        options=[
            CatalogOption(
                id="dual-800w-redundant",
                name="Dual redundant 800 W supplies",
                summary="Dell: a single supply failure will not bring the system offline.",
                details=(
                    "Redundancy means either supply alone can carry the "
                    "load. The twin's peak, a 300 W card and a 125 W "
                    "processor at full power, is about 500 W "
                    "(illustrative), and a test checks it never exceeds "
                    "800 W. For a machine whose user cannot see it, "
                    "staying up through a supply failure is worth the "
                    "small cost."
                ),
            ),
            CatalogOption(
                id="single-800w",
                name="Single 800 W supply",
                summary="The standard configuration.",
                details=(
                    "Sufficient for any listed configuration by this "
                    "twin's arithmetic. A supply failure is then an "
                    "outage until someone visits the rack."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling and acoustics",
        blurb=(
            "A 1U chassis moves its heat on small, fast fans. The noise is "
            "the price of the density, and the machine room is where it "
            "is paid."
        ),
        limits="Rated to 35 °C ambient (Dell); no noise figure published",
        region_ids=["fans"],
        options=[
            CatalogOption(
                id="thermal-performance",
                name="Thermal table: performance",
                summary="Fans run as hard as the load asks.",
                details=(
                    "Dell describes user-selectable thermal tables that "
                    "favour maximum performance or quieter acoustics. In "
                    "a machine room nobody sits in, performance is the "
                    "obvious choice; the trace runs its fans at 95% "
                    "during the long job (illustrative)."
                ),
            ),
            CatalogOption(
                id="thermal-quiet",
                name="Thermal table: quieter acoustics",
                summary="Trades some performance for less noise.",
                details=(
                    "For a chassis in a small equipment closet near "
                    "people, or on a lab bench. How much performance it "
                    "gives up is not published."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Remote management",
        blurb=(
            "How an administrator reaches a machine nobody sits beside. "
            "Separate from the user's session, and not in its path."
        ),
        limits="Intel vPro; Dell lists no BMC or iDRAC for this chassis",
        region_ids=["vpro"],
        options=[
            CatalogOption(
                id="vpro-enterprise",
                name="Intel vPro Enterprise",
                summary="Dell's default. Out-of-band power control and remote console.",
                details=(
                    "Includes Intel Active Management Technology (AMT), "
                    "which answers on the network independently of the "
                    "operating system: power on, power off, reset, and a "
                    "remote view of the screen for repair. The trace's "
                    "wake step uses it. A PowerEdge server would use an "
                    "iDRAC for this, as in this repo's DellIDRAC twin; "
                    "the R1 is managed like a desktop workstation."
                ),
            ),
            CatalogOption(
                id="standard-manageability",
                name="Intel Standard Manageability",
                summary="A reduced feature set, or vPro disabled entirely.",
                details=(
                    "Dell lists both. With management disabled, a hung "
                    "machine in a rack needs someone to walk to it, which "
                    "undoes much of the point of putting it there."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="remote-access",
        name="Remote access",
        blurb=(
            "The software that sends the workstation's picture to the desk "
            "and brings input back. Dell describes the deployment and "
            "leaves the product to the customer."
        ),
        limits="Dell: secure, remote 1:1 workstation deployments; no protocol named",
        region_ids=["remote-host", "link"],
        options=[
            CatalogOption(
                id="one-to-one-remote",
                name="One user per workstation",
                summary="The whole machine, graphics card included, for one person.",
                details=(
                    "Dell's and Intel's description of the R1's purpose. "
                    "It is the opposite of virtual desktop "
                    "infrastructure, where many users share a server's "
                    "processors and a slice of a graphics card: here "
                    "nothing is shared, so performance is predictable "
                    "and licensing is that of an ordinary workstation. "
                    "The remote-display product is the customer's choice, "
                    "and its bit rates and latency in this twin are "
                    "illustrative."
                ),
            ),
            CatalogOption(
                id="local-console",
                name="Local console",
                summary="The chassis has display outputs and front USB and Thunderbolt 4 ports.",
                details=(
                    "The R1 is still a workstation and can be used with "
                    "a monitor and keyboard attached, for example on a "
                    "lab bench or for setup. Nobody would choose to sit "
                    "beside a 1U chassis at full fan speed for a working "
                    "day."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="desk",
        name="The desk",
        blurb=(
            "What is left where the workstation used to be: a screen, "
            "input devices, and something small to decode the picture."
        ),
        limits="Dell specifies no desk device for the R1",
        region_ids=["monitor", "keyboard-mouse", "desk-client", "tower-space"],
        options=[
            CatalogOption(
                id="thin-client",
                name="A thin client",
                summary="A small device that holds nothing, as in the DellThinClient twin.",
                details=(
                    "The natural partner: this repo's DellThinClient twin "
                    "is the other end of this session, a device that "
                    "decodes pixels and keeps no user data. Check that "
                    "the client can decode a 4K stream at the frame rate "
                    "the work needs; an office-class thin client is "
                    "sized for an office desktop."
                ),
            ),
            CatalogOption(
                id="laptop",
                name="A laptop",
                summary="The same session from a meeting room or from home.",
                details=(
                    "Because the desk holds none of the project, any "
                    "device that runs the remote-display client will do, "
                    "and the user can change devices mid-job, as the "
                    "trace's resume step shows."
                ),
            ),
            CatalogOption(
                id="tower-instead",
                name="A tower instead",
                summary="The deskside alternative, for comparison.",
                details=(
                    "A tower such as the one in this repo's "
                    "DellProMaxTowerT2 twin has no link to depend on and "
                    "no latency: the graphics card drives the monitor "
                    "directly. It also puts the heat, the noise and the "
                    "data in the office, and it can take cards and power "
                    "supplies a 1U chassis cannot. The R1 is the better "
                    "answer only when the desk is the wrong place for "
                    "those things."
                ),
            ),
        ],
    ),
]
