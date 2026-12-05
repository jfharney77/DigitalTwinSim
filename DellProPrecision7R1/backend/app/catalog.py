"""Catalog for the Pro Precision 7 R1 twin — backend data.

Ten categories: what you choose when a workstation goes into a rack and its
user stays at a desk. Each maps to regions of the map via ``region_ids``;
use cases in ``usecases.py`` reference these ids (enforced in
tests/test_catalog.py). Product facts are from the sources in
``anatomy.py``, mostly Dell's configurator; anything described as a claim is
Dell's, and network figures are illustrative planning numbers.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            standard=(
                "A desktop-class Intel Core Ultra (Series 2), not a server "
                "Xeon. The machine is a workstation that happens to be flat, "
                "and its processor choices are the ones a tower would offer."
            ),
            novice=(
                "The main processor is an Intel Core Ultra, Series 2, of "
                "the kind made for desktop computers. It is not a Xeon, "
                "the kind made for servers. The machine is a desktop "
                "workstation built in a flat shape, and the processors on "
                "offer are the ones a tower would have."
            ),
            expert=(
                "Desktop-class Core Ultra (Series 2), not Xeon: a tower's "
                "processor list in a flat chassis."
            ),
        ),
        limits="One socket; 65 W and 125 W parts; the 125 W parts need the larger heatsink and fan option (Dell)",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="core-ultra-9-285k",
                name="Intel Core Ultra 9 285K",
                summary="24 cores, up to 5.7 GHz, 125 W. The part this twin's trace is drawn on.",
                details=L(
                    standard=(
                        "The top processor Dell lists for the chassis: 24 "
                        "cores, 36 MB of cache, 3.2 to 5.7 GHz, 125 W. Dell "
                        "pairs the 125 W processors with a separate heatsink "
                        "and fan option. In the trace it draws its full 125 W "
                        "rating during the long job, beside the 300 W "
                        "graphics card (illustrative)."
                    ),
                    novice=(
                        "The most powerful processor Dell lists for this "
                        "machine. It has 24 cores, each of which can work "
                        "on its own task, and runs at speeds from 3.2 to "
                        "5.7 GHz. It uses 125 watts. Dell supplies the 125 "
                        "watt processors with their own larger cooler and "
                        "fan, as a separate option. In the twin's story it "
                        "uses its full 125 watts during the long job, next "
                        "to the graphics card's 300 watts. Both figures "
                        "are illustrative."
                    ),
                    expert=(
                        "Top CPU listed: 24 cores, 36 MB cache, 3.2 to 5.7 "
                        "GHz, 125 W, paired with a separate heatsink and "
                        "fan option. In the trace it draws its full 125 W "
                        "during the long job beside the 300 W GPU "
                        "(illustrative)."
                    ),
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
        blurb=L(
            standard=(
                "The reason the machine exists. The card renders the picture, "
                "runs the long job, and encodes the stream the desk sees."
            ),
            novice=(
                "The graphics card is the reason this machine exists. This "
                "one part draws the picture, runs the long job, and turns "
                "the picture into the video the desk sees."
            ),
            expert=(
                "The point of the machine: renders, computes, encodes the "
                "stream."
            ),
        ),
        limits="Up to 300 W per card; dual-card configurations only of the smaller cards (Dell's configurator)",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="rtx-pro-6000-max-q",
                name="NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition",
                summary="96 GB GDDR7 with error correction, 300 W. The top option.",
                details=L(
                    standard=(
                        "Max-Q is NVIDIA's lower-power version of the RTX PRO "
                        "6000 Blackwell: 300 W where the standard Workstation "
                        "Edition draws 600 W (NVIDIA's figures), built for "
                        "dense chassis. The 96 GB of memory is what decides "
                        "which scenes and models fit. It is the card in this "
                        "twin's trace. On Dell's Canadian configurator it "
                        "costs several times the base system."
                    ),
                    novice=(
                        "Max-Q is the name NVIDIA gives to a lower-power "
                        "version of a graphics card, built for cramped "
                        "cases. This is the Max-Q version of the RTX PRO "
                        "6000 Blackwell. By NVIDIA's figures it uses 300 "
                        "watts where the ordinary version uses 600. It has "
                        "96 GB of memory of its own, and that amount is "
                        "what decides which 3D scenes and which artificial "
                        "intelligence models will fit on it. This is the "
                        "card in the twin's story. On Dell's ordering page "
                        "for Canada, the card costs several times as much "
                        "as the basic machine."
                    ),
                    expert=(
                        "The Max-Q variant of the RTX PRO 6000 Blackwell: "
                        "300 W against the standard Workstation Edition's "
                        "600 W (NVIDIA), for dense chassis. Its 96 GB "
                        "decides which scenes and models fit. The trace's "
                        "card. Several times the base system's price on "
                        "Dell's Canadian configurator."
                    ),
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
                details=L(
                    standard=(
                        "Dell lists dual-card configurations of the RTX PRO "
                        "4000 Blackwell and of smaller cards. Two cards are "
                        "two separate memories of 24 GB, not one of 48 GB; "
                        "this repo's DellProMaxGB10 twin makes the same point "
                        "about two boxes."
                    ),
                    novice=(
                        "Dell lists setups with two graphics cards, using "
                        "the RTX PRO 4000 Blackwell or smaller cards. "
                        "There is a catch. Two cards with 24 GB each do "
                        "not add up to one card with 48 GB. Each card's "
                        "memory is separate, so a job that needs more than "
                        "24 GB in one place still does not fit. The "
                        "DellProMaxGB10 twin in this repo makes the same "
                        "point about joining two whole machines."
                    ),
                    expert=(
                        "Dual RTX PRO 4000 Blackwell and smaller dual "
                        "configurations are listed. Two cards are two 24 "
                        "GB memories, not one 48 GB; the DellProMaxGB10 "
                        "twin makes the same point about two boxes."
                    ),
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
        blurb=L(
            standard=(
                "DDR5 in four modules. Error-correcting (ECC) memory detects "
                "and fixes single-bit errors, which matters for a job that "
                "runs unattended for hours."
            ),
            novice=(
                "The machine's working memory, of a type called DDR5, in "
                "four slots. Error-correcting memory, known as ECC, can "
                "find and fix a fault in a single bit of stored data. That "
                "matters for a job that runs for hours with nobody "
                "watching it."
            ),
            expert=(
                "DDR5 in four modules; ECC matters for long unattended "
                "jobs."
            ),
        ),
        limits="Up to 128 GB (4 x 32 GB); ECC optional (Dell)",
        region_ids=["memory"],
        options=[
            CatalogOption(
                id="128gb-ecc",
                name="128 GB DDR5 ECC",
                summary="4 x 32 GB with error correction. The maximum.",
                details=L(
                    standard=(
                        "Dell lists the 4 x 32 GB configuration at up to 4400 "
                        "MT/s, slower than the two-module speeds, which is "
                        "normal for four modules on a desktop platform. 128 "
                        "GB is a desktop-processor ceiling: a tower on a "
                        "workstation-class processor can hold several times "
                        "more."
                    ),
                    novice=(
                        "The most memory the machine takes: four modules "
                        "of 32 GB. Dell lists this setup at a speed of up "
                        "to 4400 MT/s. That is slower than the speeds "
                        "listed with only two modules, which is normal "
                        "when all four slots are filled on a desktop "
                        "processor. The 128 GB limit comes from using a "
                        "desktop processor. A tower built around a "
                        "workstation processor can hold several times as "
                        "much."
                    ),
                    expert=(
                        "4 x 32 GB at up to 4400 MT/s, slower than "
                        "two-module speeds, as usual for four DIMMs on a "
                        "desktop platform. 128 GB is the desktop-processor "
                        "ceiling; a workstation-class tower holds several "
                        "times more."
                    ),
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
        blurb=L(
            standard=(
                "Where the project is kept: in the chassis, in bays that lock, "
                "in a room that locks. Nothing of it is at the desk."
            ),
            novice=(
                "Where the project is stored. It is inside the machine, in "
                "bays that lock, in a room that locks. None of it is at "
                "the desk."
            ),
            expert=(
                "The project's home: lockable bays in a locked room, "
                "nothing at the desk."
            ),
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
                details=L(
                    standard=(
                        "A mirrored pair (RAID 1) keeps a project available "
                        "through a drive failure. It is not a backup: a "
                        "backup is a copy somewhere else, as this repo's "
                        "DellPowerProtect twin argues."
                    ),
                    novice=(
                        "RAID is a way of combining drives. RAID 1 keeps "
                        "two drives as exact copies of each other, so if "
                        "one fails the project is still there on the "
                        "other. That is not the same as a backup. A backup "
                        "is a copy kept somewhere else, away from this "
                        "machine. The DellPowerProtect twin in this repo "
                        "makes that argument."
                    ),
                    expert=(
                        "RAID 1 keeps the project available through a "
                        "drive failure. It is not a backup, which is a "
                        "copy elsewhere; see the DellPowerProtect twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network and expansion",
        blurb=L(
            standard=(
                "The ports the session leaves through, and three PCIe slots. "
                "In this design the network is not an accessory: it is the "
                "cable to the user's monitor."
            ),
            novice=(
                "The network sockets that the session's pictures leave "
                "through, and three slots for add-in cards. In most "
                "computers the network is an extra. In this design it is, "
                "in effect, the cable to the user's screen."
            ),
            expert=(
                "Session egress ports and three PCIe slots. Here the "
                "network is the monitor cable."
            ),
        ),
        limits="10 GbE and 1 GbE RJ45 on board; three PCIe slots (Gen5 x16, Gen5 x8, Gen4 x4)",
        region_ids=["nic", "link"],
        options=[
            CatalogOption(
                id="onboard-10gbe",
                name="On-board 10 GbE and 1 GbE",
                summary="Two RJ45 ports on the rear panel.",
                details=L(
                    standard=(
                        "A 4K session stream of tens of megabits per second "
                        "(illustrative) is a small load on either port. The "
                        "10 GbE port's real use is reaching shared storage "
                        "and other machines in the machine room."
                    ),
                    novice=(
                        "One session's video for a 4K screen is tens of "
                        "megabits a second, an illustrative figure. That "
                        "is a light load for either of the two built-in "
                        "sockets. What the 10 gigabit socket is really for "
                        "is reaching shared storage and the other machines "
                        "in the machine room."
                    ),
                    expert=(
                        "A 4K session stream at tens of Mbit/s "
                        "(illustrative) is trivial on either port. The 10 "
                        "GbE port's real job is shared storage and "
                        "machine-room traffic."
                    ),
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
                details=L(
                    standard=(
                        "Every interaction pays the round trip, so the path "
                        "from desk to rack wants to be short and wired. This "
                        "twin's 22 ms and 45 Mbit/s are illustrative planning "
                        "figures for one 4K display; pen work and multiple "
                        "displays ask for more. Across a WAN the same session "
                        "works, with more delay."
                    ),
                    novice=(
                        "Everything the user does has to travel to the "
                        "rack, and the changed picture has to travel back, "
                        "before they see a result. So the route between "
                        "desk and rack should be short and should use "
                        "cables, not wireless. This twin uses a delay of "
                        "22 milliseconds and a network load of 45 megabits "
                        "a second. Those are illustrative figures for "
                        "planning, for one 4K screen. Drawing with a pen, "
                        "or using several screens, asks more of the "
                        "network. The same session works over a "
                        "long-distance connection too, with more delay."
                    ),
                    expert=(
                        "Every interaction pays the round trip, so keep "
                        "the path short and wired. The 22 ms and 45 Mbit/s "
                        "here are illustrative planning figures for one 4K "
                        "display; pen work and multiple displays need "
                        "more. A WAN works, with more delay."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard=(
                "One 800 W supply runs the machine. A second makes it keep "
                "running when one fails."
            ),
            novice=(
                "One power supply rated at 800 watts is enough to run the "
                "machine. Adding a second means the machine keeps running "
                "if one of them fails."
            ),
            expert=(
                "One 800 W supply runs it; a second adds redundancy."
            ),
        ),
        limits="800 W per supply (Dell); this twin's illustrative peak is about 500 W",
        region_ids=["psus"],
        options=[
            CatalogOption(
                id="dual-800w-redundant",
                name="Dual redundant 800 W supplies",
                summary="Dell: a single supply failure will not bring the system offline.",
                details=L(
                    standard=(
                        "Redundancy means either supply alone can carry the "
                        "load. The twin's peak, a 300 W card and a 125 W "
                        "processor at full power, is about 500 W "
                        "(illustrative), and a test checks it never exceeds "
                        "800 W. For a machine whose user cannot see it, "
                        "staying up through a supply failure is worth the "
                        "small cost."
                    ),
                    novice=(
                        "Two power supplies protect the machine only if "
                        "either one can power the whole thing by itself. "
                        "In this twin the machine's greatest power use, "
                        "with a 300 watt graphics card and a 125 watt "
                        "processor both working flat out, is about 500 "
                        "watts, an illustrative figure. One of the twin's "
                        "tests checks that it never goes above 800. The "
                        "user of this machine cannot see it and cannot "
                        "walk over to it. For such a machine, staying on "
                        "when a power supply fails is worth the small "
                        "extra cost."
                    ),
                    expert=(
                        "Redundancy requires either supply to carry the "
                        "load. The twin's peak, a 300 W GPU and a 125 W "
                        "CPU, is about 500 W (illustrative), test-checked "
                        "under 800 W. For an unattended machine, riding "
                        "through a PSU failure is worth the cost."
                    ),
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
        blurb=L(
            standard=(
                "A 1U chassis moves its heat on small, fast fans. The noise is "
                "the price of the density, and the machine room is where it "
                "is paid."
            ),
            novice=(
                "A case only one rack unit tall has room only for small "
                "fans, and they have to spin fast to carry the heat away. "
                "That makes noise. The noise is the price of packing so "
                "much into so little space, and it is made in the machine "
                "room where nobody has to hear it."
            ),
            expert=(
                "1U means small, fast, loud fans. The machine room absorbs "
                "the noise."
            ),
        ),
        limits="Rated to 35 °C ambient (Dell); no noise figure published",
        region_ids=["fans"],
        options=[
            CatalogOption(
                id="thermal-performance",
                name="Thermal table: performance",
                summary="Fans run as hard as the load asks.",
                details=L(
                    standard=(
                        "Dell describes user-selectable thermal tables that "
                        "favour maximum performance or quieter acoustics. In "
                        "a machine room nobody sits in, performance is the "
                        "obvious choice; the trace runs its fans at 95% "
                        "during the long job (illustrative)."
                    ),
                    novice=(
                        "Dell says the user can choose between cooling "
                        "settings, one that gives the most performance and "
                        "one that is quieter. In a machine room where "
                        "nobody sits, performance is the obvious choice. "
                        "In the twin's story the fans run at 95% of full "
                        "speed during the long job, an illustrative "
                        "figure."
                    ),
                    expert=(
                        "Dell offers selectable thermal tables for "
                        "performance or acoustics. In an unoccupied "
                        "machine room performance is the obvious pick; the "
                        "trace runs fans at 95% in the long job "
                        "(illustrative)."
                    ),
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
        blurb=L(
            standard=(
                "How an administrator reaches a machine nobody sits beside. "
                "Separate from the user's session, and not in its path."
            ),
            novice=(
                "How support staff reach a machine that nobody sits next "
                "to. It is a separate route from the one the user's "
                "session takes, and the session does not pass through it."
            ),
            expert=(
                "The administrator's out-of-band path, separate from the "
                "session."
            ),
        ),
        limits="Intel vPro; Dell lists no BMC or iDRAC for this chassis",
        region_ids=["vpro"],
        options=[
            CatalogOption(
                id="vpro-enterprise",
                name="Intel vPro Enterprise",
                summary="Dell's default. Out-of-band power control and remote console.",
                details=L(
                    standard=(
                        "Includes Intel Active Management Technology (AMT), "
                        "which answers on the network independently of the "
                        "operating system: power on, power off, reset, and a "
                        "remote view of the screen for repair. The trace's "
                        "wake step uses it. A PowerEdge server would use an "
                        "iDRAC for this, as in this repo's DellIDRAC twin; "
                        "the R1 is managed like a desktop workstation."
                    ),
                    novice=(
                        "This option includes Intel Active Management "
                        "Technology, or AMT. AMT answers on the network "
                        "whether or not the machine's operating system is "
                        "running. Through it an administrator can switch "
                        "the machine on or off, restart it, and see its "
                        "screen from somewhere else in order to fix it. "
                        "The step in the twin's story where the machine is "
                        "woken up uses it. A Dell PowerEdge server would "
                        "have a separate management chip called an iDRAC "
                        "for this, as the DellIDRAC twin in this repo "
                        "shows. The R1 is managed the way a desktop "
                        "workstation is."
                    ),
                    expert=(
                        "Includes Intel AMT, which answers out of band: "
                        "power on, off, reset and a remote screen view for "
                        "repair. The trace's wake step uses it. A "
                        "PowerEdge would use an iDRAC (see the DellIDRAC "
                        "twin); the R1 is managed like a desktop "
                        "workstation."
                    ),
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
        blurb=L(
            standard=(
                "The software that sends the workstation's picture to the desk "
                "and brings input back. Dell describes the deployment and "
                "leaves the product to the customer."
            ),
            novice=(
                "The program that sends the workstation's picture to the "
                "desk and brings the user's key presses and mouse "
                "movements back. Dell describes how the machine is meant "
                "to be used this way, and leaves the choice of program to "
                "the customer."
            ),
            expert=(
                "The remote-display software. Dell describes the "
                "deployment, not the product."
            ),
        ),
        limits="Dell: secure, remote 1:1 workstation deployments; no protocol named",
        region_ids=["remote-host", "link"],
        options=[
            CatalogOption(
                id="one-to-one-remote",
                name="One user per workstation",
                summary="The whole machine, graphics card included, for one person.",
                details=L(
                    standard=(
                        "Dell's and Intel's description of the R1's "
                        "purpose. It is the opposite of virtual desktop "
                        "infrastructure, "
                        + term(
                            "virtual desktop infrastructure",
                            "where many users share a server's processors "
                            "and a slice of a graphics card",
                        )
                        + ": here nothing is shared, so performance is "
                        "predictable and licensing is that of an ordinary "
                        "workstation. The remote-display product is the "
                        "customer's choice, and its bit rates and latency "
                        "in this twin are illustrative."
                    ),
                    novice=(
                        "This is what Dell and Intel say the R1 is for: "
                        "one person using one whole machine from a "
                        "distance. It is the opposite of a common setup "
                        "called virtual desktop infrastructure, where many "
                        "users share the processors of one server and each "
                        "gets a slice of a graphics card. Here nothing is "
                        "shared. So the machine's speed is predictable, "
                        "and the software licences needed are the ones for "
                        "an ordinary workstation. The customer chooses the "
                        "program that carries the picture. The network "
                        "speeds and delay this twin shows for it are "
                        "illustrative."
                    ),
                    expert=(
                        "Dell's and Intel's stated purpose. The opposite "
                        "of VDI, where users share a server's CPUs and a "
                        "slice of a GPU: nothing is shared, so performance "
                        "is predictable and licensing is an ordinary "
                        "workstation's. The remote-display product is the "
                        "customer's choice; its bit rates and latency here "
                        "are illustrative."
                    ),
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
        blurb=L(
            standard=(
                "What is left where the workstation used to be: a screen, "
                "input devices, and something small to decode the picture."
            ),
            novice=(
                "What remains on the desk now that the workstation has "
                "gone: a screen, a keyboard and mouse, and a small device "
                "to unpack the picture."
            ),
            expert=(
                "What stays at the desk: display, input, a small decoder."
            ),
        ),
        limits="Dell specifies no desk device for the R1",
        region_ids=["monitor", "keyboard-mouse", "desk-client", "tower-space"],
        options=[
            CatalogOption(
                id="thin-client",
                name="A thin client",
                summary="A small device that holds nothing, as in the DellThinClient twin.",
                details=L(
                    standard=(
                        "The natural partner: this repo's DellThinClient twin "
                        "is the other end of this session, a device that "
                        "decodes pixels and keeps no user data. Check that "
                        "the client can decode a 4K stream at the frame rate "
                        "the work needs; an office-class thin client is "
                        "sized for an office desktop."
                    ),
                    novice=(
                        "The natural partner for this machine. A thin "
                        "client is "
                        + term(
                            "thin client",
                            "a small box that only shows pictures sent "
                            "from another computer and keeps none of the "
                            "user's data",
                        )
                        + ". The DellThinClient twin in this repo shows one, "
                        "and it is the other end of this session. One "
                        "thing to check: the device has to be able to "
                        "unpack video for a 4K screen at the number of "
                        "pictures a second the work needs. A thin client "
                        "made for office use is sized for an ordinary "
                        "office desktop, which is a much lighter load."
                    ),
                    expert=(
                        "The natural partner and the other end of this "
                        "session (see the DellThinClient twin): decodes "
                        "pixels, keeps no user data. Check 4K decode at "
                        "the required frame rate; an office-class thin "
                        "client is sized for an office desktop."
                    ),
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
                details=L(
                    standard=(
                        "A tower such as the one in this repo's "
                        "DellProMaxTowerT2 twin has no link to depend on and "
                        "no latency: the graphics card drives the monitor "
                        "directly. It also puts the heat, the noise and the "
                        "data in the office, and it can take cards and power "
                        "supplies a 1U chassis cannot. The R1 is the better "
                        "answer only when the desk is the wrong place for "
                        "those things."
                    ),
                    novice=(
                        "The other choice is to keep a tower at the desk, "
                        "such as the one in the DellProMaxTowerT2 twin in "
                        "this repo. A tower does not depend on any network "
                        "and adds no delay, because its graphics card is "
                        "plugged straight into the screen. But it puts the "
                        "heat, the noise and the data in the office. It "
                        "can also take larger graphics cards and power "
                        "supplies than a case one rack unit tall has room "
                        "for. The R1 is the better answer only when the "
                        "desk is the wrong place for the heat, the noise "
                        "or the data."
                    ),
                    expert=(
                        "A tower (see DellProMaxTowerT2) has no link "
                        "dependency and no latency, and takes cards and "
                        "PSUs a 1U chassis cannot. It also puts heat, "
                        "noise and data in the office. The R1 wins only "
                        "when the desk is the wrong place for those."
                    ),
                ),
            ),
        ],
    ),
]
