"""Component catalog for the PowerEdge XE9685L twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
GPU servers: Dell and NVIDIA vocabulary (HGX, NVLink, HBM, DLC, CDU, RDHx,
BOSS, RDMA, DPU) is spelled out on first use. Counts are Dell's where the
sources in anatomy.py give them; wattages, flows and outcomes not in those
sources are illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"nic-g{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Server platform",
        blurb=L(
            standard=(
                "The same eight-GPU NVIDIA board in three Dell chassis: liquid "
                "cooled with AMD hosts, liquid cooled with Intel hosts, or air "
                "cooled."
            ),
            novice=(
                "Dell puts the same NVIDIA board of eight GPUs into three "
                "different server cases. One is cooled by liquid and has "
                "AMD processors, one is cooled by liquid and has Intel "
                "processors, and one is cooled only by air."
            ),
            expert=(
                "One eight-GPU HGX board, three chassis: DLC with EPYC, "
                "DLC with Xeon, or air."
            ),
        ),
        limits="One eight-GPU HGX board per server in all three; 4U needs a liquid loop, 6U does not",
        region_ids=["coolant-supply", "coolant-return", "fans-cpu", "fans-gpu"],
        options=[
            CatalogOption(
                id="xe9685l-dlc",
                name="XE9685L — 4U direct liquid-cooled, AMD EPYC",
                summary=(
                    "Cold plates on the GPUs, processors and NVLink switches "
                    "bring the server down to 4U in a standard 19-inch rack."
                ),
                details=L(
                    standard=(
                        "DLC (direct liquid cooling) puts a cold plate on each of "
                        "the eight GPUs, both EPYC processors and the NVLink "
                        "switches. Dell's spec sheet says the loop captures 70% "
                        "of the heat the server generates. The rest leaves "
                        "through twelve fans. Dell announced the server on "
                        "November 18, 2024 with the IR5000 rack and said it "
                        "would be available in the first quarter of 2025; a "
                        "spec sheet and a technical guide are published. At "
                        "launch Dell called its 96 GPUs per rack the industry's "
                        "highest GPU density; that is Dell's claim, made at "
                        "that date."
                    ),
                    novice=(
                        "This is the server the twin draws. DLC stands for "
                        "direct liquid cooling. It means a cold plate, a "
                        "metal block with liquid flowing through it, is "
                        "pressed onto each of the hottest chips: the eight "
                        "GPUs, both processors and the chips that link the "
                        "GPUs. Dell's specification sheet says the liquid "
                        "takes away 70% of the heat the server makes. The "
                        "remaining 30% is blown out by twelve fans. Dell "
                        "announced the server on November 18, 2024, "
                        "together with a rack called the IR5000, and said "
                        "it would be on sale in the first three months of "
                        "2025. A specification sheet and a technical guide "
                        "have been published. At launch Dell said that 96 "
                        "GPUs in one rack was the highest in the industry. "
                        "That is Dell's own claim, and it was made on that "
                        "date."
                    ),
                    expert=(
                        "DLC with cold plates on eight GPUs, both EPYC "
                        "sockets and the NVLink switches; Dell's spec "
                        "sheet says the loop captures 70% of generated "
                        "heat, with twelve fans for the rest. Announced "
                        "November 18, 2024 with the IR5000, availability "
                        "stated for Q1 2025; spec sheet and technical "
                        "guide published. The 96 GPUs per rack as "
                        "industry-highest density is Dell's claim as of "
                        "launch."
                    ),
                ),
            ),
            CatalogOption(
                id="xe9680l-dlc",
                name="XE9680L — 4U direct liquid-cooled, Intel Xeon",
                summary=(
                    "The Intel-hosted sibling: the same 4U liquid-cooled "
                    "idea with two Xeon processors."
                ),
                details=L(
                    standard=(
                        "The XE9680L is the liquid-cooled variant of the XE9680 "
                        "this repo has a twin of. It pairs the eight-GPU board "
                        "with Intel Xeon hosts where the XE9685L uses AMD EPYC. "
                        "The choice between them is mostly about the host: core "
                        "count, memory channels and what the rest of the estate "
                        "already runs. The heat ledger this twin keeps would "
                        "have the same shape for either."
                    ),
                    novice=(
                        "A close relative. This repo has a twin of the "
                        "XE9680, which is cooled by air. The XE9680L is "
                        "the version of it cooled by liquid. It has the "
                        "same board of eight GPUs as the XE9685L, with "
                        "Intel Xeon processors where the XE9685L has AMD "
                        "EPYC. Choosing between the two mostly comes down "
                        "to the main processors: how many cores they have, "
                        "how many paths they have to memory, and which "
                        "make the organisation's other servers already "
                        "use. The count of where the heat goes that this "
                        "twin keeps would look the same for either."
                    ),
                    expert=(
                        "The liquid-cooled XE9680: the same HGX board with "
                        "Xeon hosts where the XE9685L uses EPYC. The "
                        "choice is about the host: cores, memory channels, "
                        "the existing estate. The heat ledger has the same "
                        "shape."
                    ),
                ),
            ),
            CatalogOption(
                id="xe9680-air",
                name="XE9680 — 6U air-cooled",
                summary=(
                    "The same class of eight-GPU board cooled entirely by "
                    "fans, for halls with no facility liquid."
                ),
                details=L(
                    standard=(
                        "The XE9680 carries an eight-GPU HGX board in a 6U "
                        "chassis and sends all of its heat into air. It needs no "
                        "coolant loop, which is why it goes into ordinary data "
                        "halls, and it pays in height: 48 rack units hold eight "
                        "of them, 64 GPUs, where they hold twelve XE9685L, 96 "
                        "GPUs. See the XE9680 twin for its power-on story."
                    ),
                    novice=(
                        "The XE9680 holds a board of eight GPUs in a "
                        "taller case and gets rid of all its heat with "
                        "air. Server height is counted in rack units, "
                        "written U, and this one is 6U against the "
                        "XE9685L's 4U. It needs no liquid piped to it, "
                        "which is why it can go into ordinary data halls. "
                        "The price is height. A stack 48 units tall holds "
                        "eight of them, which is 64 GPUs. The same space "
                        "holds twelve XE9685L, which is 96 GPUs. The "
                        "XE9680 twin in this repo tells the story of how "
                        "it powers on."
                    ),
                    expert=(
                        "Eight-GPU HGX in 6U, all heat to air. No loop "
                        "needed, so it fits ordinary halls, at a cost in "
                        "height: 48U holds eight (64 GPUs) against twelve "
                        "XE9685L (96 GPUs). See the XE9680 twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-baseboard",
        name="GPU baseboard",
        blurb=L(
            standard="NVIDIA's HGX board: eight GPUs and their NVLink switches as one unit.",
            novice=(
                "The circuit board NVIDIA designs, called HGX. It carries "
                "the eight GPUs and the chips that link them to each "
                "other, and it comes as one piece."
            ),
            expert=(
                "NVIDIA HGX: eight GPUs plus NVLink switches as a unit."
            ),
        ),
        limits="One board, eight GPUs; every GPU is cold-plated",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="hgx-b200",
                name="NVIDIA HGX B200 (8x Blackwell)",
                summary="Eight Blackwell GPUs, 180 GB of HBM3e and 1,000 W each.",
                details=L(
                    standard=(
                        "HGX is NVIDIA's reference eight-GPU baseboard, which "
                        "server makers build a chassis around. Dell's technical "
                        "guide for the XE9685L lists the HGX B200: eight "
                        "Blackwell GPUs with 180 GB of HBM3e (high-bandwidth "
                        "memory) each, 1,440 GB in the server, at 1,000 W per "
                        "GPU. The guide requires all 24 host memory slots to be "
                        "populated with this board. Eight kilowatts of GPU in "
                        "4U is the load the cold plates exist for."
                    ),
                    novice=(
                        "HGX is NVIDIA's standard design for a board of "
                        "eight GPUs, and server makers build their "
                        "machines around it. Dell's technical guide for "
                        "the XE9685L lists the version called HGX B200. It "
                        "has eight GPUs of the Blackwell generation. Each "
                        "has 180 GB of a very fast kind of memory called "
                        "HBM3e, which makes 1,440 GB in the server, and "
                        "each uses 1,000 watts. The guide also says that "
                        "with this board every one of the 24 slots for the "
                        "server's ordinary memory has to be filled. Eight "
                        "thousand watts of GPU in a case only 4 rack units "
                        "tall is the reason the cold plates are there."
                    ),
                    expert=(
                        "HGX B200 per Dell's technical guide: eight "
                        "Blackwell GPUs, 180 GB HBM3e each (1,440 GB), "
                        "1,000 W per GPU, with all 24 host DIMM slots "
                        "required. Eight kilowatts of GPU in 4U is the "
                        "cold plates' load."
                    ),
                ),
            ),
            CatalogOption(
                id="hgx-h200",
                name="NVIDIA HGX H200 (8x Hopper)",
                summary="The earlier generation Dell named at launch.",
                details=L(
                    standard=(
                        "Dell's November 2024 announcement described the "
                        "XE9685L with the NVIDIA HGX H200 or B200 platforms. "
                        "The technical-guide summary this twin opened lists "
                        "only the B200, so treat the H200 as a launch-time "
                        "option whose current availability this twin could not "
                        "confirm. An H200 GPU draws less than a B200, which "
                        "would lower the liquid side of the ledger; the twin "
                        "models the B200."
                    ),
                    novice=(
                        "An older version of the board. When Dell "
                        "announced the XE9685L in November 2024 it said "
                        "the server would take either the HGX H200 or the "
                        "B200. The summary of the technical guide that "
                        "this twin was able to open lists only the B200. "
                        "So treat the H200 as something offered at launch. "
                        "This twin could not confirm that it can still be "
                        "ordered. An H200 GPU uses less power than a B200, "
                        "so a server with that board would send less heat "
                        "into the liquid. The twin models the B200."
                    ),
                    expert=(
                        "Named with the B200 in Dell's November 2024 "
                        "announcement; the technical-guide summary opened "
                        "lists only the B200, so current H200 availability "
                        "is unconfirmed. Lower GPU power would lower the "
                        "liquid side; the twin models the B200."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="In-box NVLink",
        blurb=L(
            standard="The switch chips that make eight GPUs one domain.",
            novice=(
                "The chips that connect the eight GPUs to one another so "
                "that they can work together as a single group."
            ),
            expert=(
                "The NVSwitch chips: eight GPUs, one domain."
            ),
        ),
        limits="The NVLink domain is eight GPUs and stops at the chassis",
        region_ids=["nvswitch"],
        options=[
            CatalogOption(
                id="nvlink-nvswitch",
                name="NVSwitch on the HGX board",
                summary="NVLink switch chips join all eight GPUs; they have their own cold plate.",
                details=L(
                    standard=(
                        "NVLink is NVIDIA's GPU-to-GPU interconnect. The "
                        "NVSwitch chips on the HGX board connect every GPU to "
                        "every other at full bandwidth, the switched approach "
                        "the XE9785L twin's switchless AMD mesh argues with. "
                        "There is one option because the switches are part of "
                        "the board. What is particular to this chassis is that "
                        "Dell's technical guide gives the NVLink switch its own "
                        "cold-plate loop, so its heat joins the 70% that leaves "
                        "in liquid."
                    ),
                    novice=(
                        "NVLink is NVIDIA's own connection between GPUs. "
                        "The switch chips on the HGX board, called "
                        "NVSwitch, connect every GPU to every other one at "
                        "full speed. The XE9785L twin in this repo shows a "
                        "different design from AMD, where the GPUs are "
                        "wired to each other directly with no switch "
                        "chips, and the two twins make opposite cases. "
                        "There is only one choice in this category because "
                        "the switch chips are part of the board. One thing "
                        "is special to this server. Dell's technical guide "
                        "gives the switch chips their own cold plate and "
                        "liquid circuit, so their heat is part of the 70% "
                        "that leaves in liquid."
                    ),
                    expert=(
                        "NVSwitch on the HGX board gives all-to-all NVLink "
                        "at full bandwidth, the switched design the "
                        "XE9785L twin's switchless mesh argues with. One "
                        "option because it is part of the board. "
                        "Particular to this chassis: its own cold-plate "
                        "loop per the guide, so its heat is in the 70%."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors and memory",
        blurb=L(
            standard="Two AMD EPYC sockets and 24 memory slots: the server around the GPUs.",
            novice=(
                "The ordinary server that surrounds the GPUs: two AMD EPYC "
                "processors and 24 slots for memory."
            ),
            expert=(
                "Two EPYC sockets, 24 DIMM slots."
            ),
        ),
        limits="2 sockets, up to 192 cores each; 24 DDR5 RDIMMs, up to 3 TB",
        region_ids=["cpu-1", "cpu-2", "memory"],
        options=[
            CatalogOption(
                id="epyc-9005",
                name="2x AMD EPYC 9005",
                summary="5th-generation EPYC, up to 192 cores per socket, cold-plated.",
                details=L(
                    standard=(
                        "The host boots the operating system, prepares data "
                        "and launches work on the GPUs. Two sockets give up to "
                        "384 cores beside eight GPUs, a high ratio of host "
                        "cores to GPUs, which helps when CPU-side data "
                        "preparation would otherwise starve the GPUs. Dell's "
                        "technical guide lists processors with default TDP "
                        "(thermal design power) from 300 to 500 W. Both "
                        "processors sit under cold plates."
                    ),
                    novice=(
                        "The main processors start the operating system, "
                        "get the data ready and hand work to the GPUs. Two "
                        "of them give up to 384 cores to go with eight "
                        "GPUs. That is a lot of ordinary computing power "
                        "for each GPU. It helps when the data has to be "
                        "prepared on the processors, because if they fall "
                        "behind, the GPUs are left with nothing to do. "
                        "Dell's technical guide lists processors rated "
                        "from 300 to 500 watts, the rating being the "
                        "amount of heat the cooling has to be able to "
                        "remove. Both processors are under cold plates."
                    ),
                    expert=(
                        "Boots the OS, prepares data, launches GPU work. "
                        "Up to 384 cores for eight GPUs, which helps when "
                        "CPU-side data preparation would starve them. 300 "
                        "to 500 W default TDP per the guide; both sockets "
                        "cold-plated."
                    ),
                ),
            ),
            CatalogOption(
                id="ddr5-24",
                name="24x DDR5 RDIMM, fully populated",
                summary="Twelve modules per processor, 1.5 to 3 TB, air cooled.",
                details=L(
                    standard=(
                        "Dell's technical guide requires every one of the 24 "
                        "slots to be filled with the B200 board, which gives "
                        "1.5 TB, 2.3 TB or 3 TB depending on module size. "
                        "Memory modules have no cold plates. A fully populated "
                        "host dissipates a few hundred watts into the airflow "
                        "(about 480 W in this twin, illustrative), one of the "
                        "larger entries on the air side of the ledger."
                    ),
                    novice=(
                        "Dell's technical guide says every one of the 24 "
                        "memory slots must be filled when the server has "
                        "the B200 board. Depending on the size of the "
                        "modules, that gives 1.5 TB, 2.3 TB or 3 TB of "
                        "memory. Memory modules have no cold plates. When "
                        "every slot is full, they give off a few hundred "
                        "watts into the air moving through the server. "
                        "This twin uses about 480 watts, an illustrative "
                        "figure. That makes memory one of the bigger items "
                        "in the count of heat that goes to air."
                    ),
                    expert=(
                        "All 24 slots required with the B200 board: 1.5, "
                        "2.3 or 3 TB by module size. Unplated: a few "
                        "hundred watts to air when full (about 480 W here, "
                        "illustrative), one of the larger air-side "
                        "entries."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="PCIe slots and networking",
        blurb=L(
            standard="Twelve PCIe Gen5 slots for eight GPUs: one NIC each and four to spare.",
            novice=(
                "The server has twelve slots for add-in cards and eight "
                "GPUs. That allows one network card for each GPU, with "
                "four slots left over for other uses."
            ),
            expert=(
                "Twelve PCIe Gen5 slots, eight GPUs: a NIC each, four "
                "spare."
            ),
        ),
        limits="12x PCIe Gen5 x16 full-height slots behind four PCIe switches; 1x OCP 3.0",
        region_ids=[*_NIC_REGIONS, "extra-slots", "vr-pcie"],
        options=[
            CatalogOption(
                id="nic-400g",
                name="400 Gb/s NIC per GPU",
                summary="One InfiniBand or Ethernet adapter for each GPU's scale-out traffic.",
                details=L(
                    standard=(
                        "Past the chassis the GPUs reach each other over the "
                        "data-center fabric by RDMA (remote direct memory "
                        "access). Giving each GPU its own 400 Gb/s adapter "
                        "keeps eight GPUs from queueing behind one port. "
                        "Dell's technical guide lists single-port 400 Gb/s "
                        "InfiniBand/Ethernet adapters, up to twelve. The "
                        "SN6000 and Quantum-X800 twins are the fabrics these "
                        "ports plug into. Adapters and their optics are air "
                        "cooled."
                    ),
                    novice=(
                        "To reach a GPU in a different server, data has to "
                        "travel over the data centre's network. It does so "
                        "by a method called RDMA, remote direct memory "
                        "access, in which the network card moves the data "
                        "without making the server's main processor handle "
                        "it. If each GPU has its own card, at 400 gigabits "
                        "a second, the eight GPUs do not have to queue up "
                        "behind a single connection. Dell's technical "
                        "guide lists cards of that speed with one "
                        "connector each, for either the InfiniBand or the "
                        "Ethernet standard, and allows up to twelve of "
                        "them. The SN6000 and Quantum-X800 twins in this "
                        "repo show the network equipment these cards plug "
                        "into. The cards, and the optical parts that send "
                        "their signals as light, are cooled by air."
                    ),
                    expert=(
                        "Off-chassis GPU traffic is RDMA over the fabric; "
                        "a 400 Gb/s adapter per GPU avoids eight GPUs "
                        "queueing on one port. The guide lists single-port "
                        "400 Gb/s InfiniBand/Ethernet adapters, up to "
                        "twelve. See the SN6000 and Quantum-X800 twins. "
                        "Adapters and optics are air cooled."
                    ),
                ),
            ),
            CatalogOption(
                id="dpu-400g",
                name="DPUs in the remaining slots",
                summary="Data processing units for storage networking and isolation.",
                details=L(
                    standard=(
                        "A DPU (data processing unit) is a NIC with its own "
                        "processor, used to carry storage traffic and to keep "
                        "tenants apart without spending host cores. With eight "
                        "slots given to the GPU fabric, four remain. Dell's "
                        "technical guide lists 200 Gb/s and 400 Gb/s DPUs "
                        "among the options. How the twelve slots are divided "
                        "is the buyer's decision; eight and four is this "
                        "twin's reading."
                    ),
                    novice=(
                        "A DPU, or data processing unit, is a network card "
                        "with a processor of its own. It is used to carry "
                        "traffic to and from storage, and to keep "
                        "different customers who share the hardware apart "
                        "from each other, without using up the server's "
                        "main processor cores. With eight slots given to "
                        "the GPUs' network, four are left. Dell's "
                        "technical guide lists DPUs at 200 and at 400 "
                        "gigabits a second among the choices. The buyer "
                        "decides how to divide the twelve slots. Eight and "
                        "four is how this twin reads it."
                    ),
                    expert=(
                        "A DPU carries storage traffic and tenant "
                        "isolation without spending host cores. Eight "
                        "slots to the GPU fabric leaves four. The guide "
                        "lists 200 and 400 Gb/s DPUs. The slot split is "
                        "the buyer's; eight and four is this twin's "
                        "reading."
                    ),
                ),
            ),
            CatalogOption(
                id="ocp-25g",
                name="OCP 3.0 25 GbE for the host",
                summary="A small network card for management and ordinary host traffic.",
                details=(
                    "OCP 3.0 is "
                    + "the Open Compute Project's standard slot for a "
                        "server's base network card"
                    + ". Dell lists dual-port 25 GbE cards for it. It "
                    "carries provisioning, monitoring and login traffic, "
                    "which has no business on the GPU fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Local storage",
        blurb=L(
            standard="Front NVMe for staging data, and a mirrored boot module.",
            novice=(
                "Fast drives at the front, where data waits before it goes "
                "to the GPUs, and a small module with two matching drives "
                "that the server starts up from."
            ),
            expert=(
                "Front NVMe staging and a mirrored boot module."
            ),
        ),
        limits="8x 2.5-inch U.2 NVMe, direct attached; no RAID controller",
        region_ids=["nvme-bay"],
        options=[
            CatalogOption(
                id="u2-8",
                name="8x U.2 NVMe",
                summary="Eight front drives wired straight to the host.",
                details=(
                    "The drives stage datasets and checkpoints close to "
                    "the GPUs. They attach directly over PCIe with no PERC "
                    "(Dell's RAID controller) in between. Dell's spec "
                    "sheet gives a raw maximum of 122.88 TB. Bulk data "
                    "lives outside the server on shared storage such as "
                    "the PowerScale or Exascale twins describe."
                ),
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 boot module",
                summary="Two mirrored M.2 drives for the operating system.",
                details=(
                    "BOSS (Boot Optimized Storage Solution) is "
                    + "Dell's small hardware-RAID card that mirrors two "
                        "M.2 NVMe drives"
                    + ". It keeps the operating system off the data drives, "
                    "so all eight front bays stay free for work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb=L(
            standard="The 70%: cold plates in the server, a manifold and a CDU in the rack.",
            novice=(
                "The path that takes away 70% of the heat. It starts with "
                "cold plates inside the server, continues through a pipe "
                "that runs up the rack, and ends at a pumping unit in the "
                "rack called a CDU."
            ),
            expert=(
                "The 70%: cold plates, rack manifold, CDU."
            ),
        ),
        limits="Cold plates on CPUs, GPUs and NVLink switches only; Dell: 70% heat capture",
        region_ids=["coolant-supply", "coolant-return", *_GPU_REGIONS, "cpu-1", "cpu-2", "nvswitch"],
        options=[
            CatalogOption(
                id="cold-plates",
                name="Cold plates on GPUs, CPUs and NVLink switches",
                summary="Liquid takes the heat of the parts that make the most of it.",
                details=L(
                    standard=(
                        "A cold plate is a metal block with coolant channels, "
                        "clamped onto a chip. Dell's technical guide describes "
                        "separate rear tubes for the processor loop and the "
                        "GPU loop, with five loops on the GPU sled, four for "
                        "GPUs and one for the NVLink switch. Dell's spec sheet "
                        "puts the capture at 70% of generated heat. In this "
                        "twin's illustrative ledger that is 9,100 W of a "
                        "12,980 W full load."
                    ),
                    novice=(
                        "A cold plate is a block of metal with channels "
                        "for liquid inside it, clamped onto a chip. Dell's "
                        "technical guide describes separate tubes at the "
                        "back of the server for the processors' circuit "
                        "and for the GPUs' circuit. On the tray that holds "
                        "the GPUs there are five circuits: four for the "
                        "GPUs and one for the chips that link them. Dell's "
                        "specification sheet says the liquid takes away "
                        "70% of the heat the server makes. In this twin's "
                        "count, which is illustrative, that is 9,100 watts "
                        "out of 12,980 watts when the server is working "
                        "flat out."
                    ),
                    expert=(
                        "The guide describes separate rear tubes for the "
                        "CPU and GPU loops, with five loops on the GPU "
                        "sled: four GPU, one NVLink switch. Spec-sheet "
                        "capture is 70% of generated heat: 9,100 W of a "
                        "12,980 W full load in this illustrative ledger."
                    ),
                ),
            ),
            CatalogOption(
                id="rack-cdu",
                name="Rack manifold and CDU",
                summary="The rack side of the loop, which hands the heat to building water.",
                details=L(
                    standard=(
                        "The server's hoses join a manifold that runs up the "
                        "rack, and a CDU (coolant distribution unit) pumps the "
                        "loop and exchanges its heat with the facility's "
                        "water. Dell's Integrated Rack Scalable Systems "
                        "material lists rack-mount CDUs and a rack controller "
                        "with leak detection. Twelve servers put about 109 kW "
                        "into this loop (twin's arithmetic). The IR7000 and "
                        "PhysicsCDU twins tell the loop's own story."
                    ),
                    novice=(
                        "The server's hoses connect to a manifold, a pipe "
                        "that runs up the rack with a connection for each "
                        "server. A CDU, or coolant distribution unit, "
                        "pumps the liquid around and passes its heat to "
                        "the building's water. Dell's material on its "
                        "ready-built racks lists CDUs that mount in the "
                        "rack, and a rack controller that can detect "
                        "leaks. Twelve of these servers put about 109 kW "
                        "of heat into the liquid, by this twin's own sums. "
                        "The IR7000 and PhysicsCDU twins in this repo tell "
                        "the cooling loop's own story."
                    ),
                    expert=(
                        "Server hoses join the rack manifold; a CDU pumps "
                        "the loop and rejects to facility water. Dell's "
                        "Integrated Rack Scalable Systems material lists "
                        "rack-mount CDUs and a rack controller with leak "
                        "detection. Twelve servers load the loop with "
                        "about 109 kW (twin's arithmetic). See the IR7000 "
                        "and PhysicsCDU twins."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-cooling",
        name="Air cooling",
        blurb=L(
            standard="The 30%: twelve fans in the server, and something to take their hot air.",
            novice=(
                "The path that takes away the other 30% of the heat: "
                "twelve fans inside the server, and then something in the "
                "room or on the rack that can deal with the hot air they "
                "blow out."
            ),
            expert=(
                "The 30%: twelve fans and a sink for their exhaust."
            ),
        ),
        limits="12 fans, 6 on the CPU tray and 6 on the GPU tray; never off while the host is on",
        region_ids=["fans-cpu", "fans-gpu", "memory", "vr-pcie", "psu-bank"],
        options=[
            CatalogOption(
                id="fans-12",
                name="12 high-performance fans",
                summary="Air for everything without a cold plate.",
                details=L(
                    standard=(
                        "Dell's technical guide lists twelve fans, six per "
                        "tray, with one spare's worth of redundancy. They cool "
                        "the memory, voltage regulators, PCIe switches and "
                        "cards, and drives. Their own motor power ends up as "
                        "heat in the same air. This is what the fanless XE8812 "
                        "twin removed by putting every heat source on a "
                        "cold-plate branch; here Dell kept standard air-cooled "
                        "parts and a standard rack."
                    ),
                    novice=(
                        "Dell's technical guide lists twelve fans, six on "
                        "each tray, with enough to spare that the server "
                        "keeps running if one fails. They cool everything "
                        "that has no cold plate: the memory, the parts "
                        "that convert electrical power, the switch chips "
                        "and add-in cards, and the drives. The electricity "
                        "that drives the fans' own motors ends up as heat "
                        "in the same air. The XE8812 twin in this repo "
                        "shows a server with no fans, where every source "
                        "of heat was put on a liquid circuit. Here Dell "
                        "kept ordinary air-cooled parts and an ordinary "
                        "rack."
                    ),
                    expert=(
                        "Twelve fans, six per tray, N+1 (Dell's technical "
                        "guide), cooling DIMMs, VRs, PCIe switches and "
                        "cards, and drives; fan motor power lands in the "
                        "same air. The fanless XE8812 removed this by "
                        "plating every source; here Dell kept standard "
                        "air-cooled parts and a standard rack."
                    ),
                ),
            ),
            CatalogOption(
                id="rdhx",
                name="Rear-door heat exchanger on the rack",
                summary="A liquid-cooled door that catches the hot air before it reaches the room.",
                details=L(
                    standard=(
                        "An RDHx (rear-door heat exchanger) is "
                        + term(
                            "rear-door heat exchanger",
                            "a radiator the width of the rack door: the "
                            "servers' exhaust passes through it and gives "
                            "its heat to water",
                        )
                        + ". Twelve of these servers exhaust about 47 kW of "
                        "air heat (twin's arithmetic), far more than most "
                        "rooms can absorb from one rack. Dell's rack "
                        "material lists enclosed rear-door heat "
                        "exchangers; whether a given IR5000 order includes "
                        "one is a configuration this twin could not "
                        "confirm from Dell's pages."
                    ),
                    novice=(
                        "A rear-door heat exchanger, shortened to RDHx, is "
                        "a radiator as wide as the rack's back door, with "
                        "water running through it. The hot air leaving the "
                        "servers passes through it and gives its heat to "
                        "the water. Twelve of these servers blow out about "
                        "47 kW of heat as hot air, by this twin's own "
                        "sums. That is far more than most rooms can take "
                        "from a single rack. Dell's rack material lists "
                        "rear-door heat exchangers. This twin could not "
                        "confirm from Dell's pages whether a particular "
                        "IR5000 rack order comes with one."
                    ),
                    expert=(
                        "An RDHx is a door-width radiator that moves "
                        "exhaust heat into water. Twelve servers exhaust "
                        "about 47 kW to air (twin's arithmetic), beyond "
                        "what most rooms absorb per rack. Dell lists "
                        "enclosed rear-door units; inclusion in a given "
                        "IR5000 order is unconfirmed."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard="Six supplies inside the chassis, on ordinary rack power strips.",
            novice=(
                "Six power supplies built into the server itself, plugged "
                "into the same kind of power strips any rack has."
            ),
            expert=(
                "Six in-chassis PSUs on standard rack PDUs."
            ),
        ),
        limits="6x 3,000 W Titanium; output derates to 2,800 W on 200 to 209 V AC",
        region_ids=["psu-bank"],
        options=[
            CatalogOption(
                id="psu-5-1",
                name="5 + 1: full performance",
                summary="Five supplies carry the load, one is spare.",
                details=(
                    "Five 3,000 W supplies give 15 kW, enough for the "
                    "roughly 13 kW this twin shows at full load, with one "
                    "supply to lose. It does not survive the loss of a "
                    "whole power feed. A supply at 94 to 96% efficiency "
                    "turns the remainder into heat, about 780 W here "
                    "(illustrative), and that heat leaves in air."
                ),
            ),
            CatalogOption(
                id="psu-3-3",
                name="3 + 3: feed redundant",
                summary="Three supplies per feed; survives a feed loss but may throttle.",
                details=L(
                    standard=(
                        "Splitting the supplies across two feeds rides through "
                        "the loss of either one. Three supplies give 9 kW, "
                        "less than the full load, so Dell's guide warns the "
                        "server may throttle in that state. The PhysicsRackPower "
                        "twin is about what those feeds look like from the "
                        "rack's side."
                    ),
                    novice=(
                        "Here three supplies are plugged into one of the "
                        "building's power feeds and three into another, so "
                        "the server keeps running if either feed fails. "
                        "But three supplies deliver 9 kW, which is less "
                        "than the server needs when it is working flat "
                        "out. Dell's guide warns that in that situation "
                        "the server may have to slow itself down. The "
                        "PhysicsRackPower twin in this repo shows what "
                        "those power feeds look like from the rack's side."
                    ),
                    expert=(
                        "3+3 across two feeds rides through the loss of "
                        "either. Three supplies give 9 kW, below full "
                        "load, so the guide warns of throttling in that "
                        "state. See the PhysicsRackPower twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=L(
            standard="The controller that sequences the power-on and watches for leaks.",
            novice=(
                "The small always-on computer that decides the order in "
                "which the server's parts power on, and that watches for "
                "leaks."
            ),
            expert=(
                "Power-on sequencing and leak monitoring."
            ),
        ),
        limits="iDRAC9 on a dedicated port; rack-level control in an integrated rack",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac9",
                name="iDRAC9",
                summary="The always-on management controller in every server.",
                details=(
                    "The iDRAC9 wakes on standby power, sequences the "
                    "power-on, sets fan speed from the temperature "
                    "sensors, and exposes all of it over Redfish (the "
                    "standard HTTP management API). In a server with both "
                    "a liquid loop and fans it is the part that has to "
                    "watch both. The iDRAC twin covers its own bring-up."
                ),
            ),
            CatalogOption(
                id="rack-controller",
                name="Dell Integrated Rack Controller",
                summary="Rack-level leak detection and management with OpenManage Enterprise.",
                details=L(
                    standard=(
                        "In an integrated rack Dell adds a controller above "
                        "the servers that handles rack-level leak detection "
                        "and configuration, working with OpenManage "
                        "Enterprise, Dell's fleet console (which has its own "
                        "twin). The exact interlock between rack flow and "
                        "server power is not something this twin found "
                        "documented; the trace's coolant-first order is its "
                        "reading."
                    ),
                    novice=(
                        "When Dell delivers a whole rack ready built, it "
                        "adds a controller that sits above the servers. It "
                        "handles leak detection and settings for the rack "
                        "as a whole, and it works together with OpenManage "
                        "Enterprise, the Dell program for managing many "
                        "servers at once, which has its own twin in this "
                        "repo. One thing is not settled. This twin did not "
                        "find any document that says exactly how the flow "
                        "of liquid in the rack is tied to permission for a "
                        "server to power on. The order shown in the story, "
                        "liquid first and then power, is this twin's own "
                        "reading."
                    ),
                    expert=(
                        "An integrated rack adds a rack controller for "
                        "rack-level leak detection and configuration, "
                        "working with OpenManage Enterprise. The interlock "
                        "between rack flow and server power was not found "
                        "documented; the trace's coolant-first order is "
                        "this twin's reading."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack integration",
        blurb=L(
            standard="Twelve servers in a standard-width rack, delivered built.",
            novice=(
                "Twelve servers in a rack of the usual width, which "
                "arrives already assembled."
            ),
            expert=(
                "Twelve servers in a 19-inch integrated rack."
            ),
        ),
        limits="Dell: up to 96 GPUs per IR5000; 12 servers x 4U = 48U (twin's arithmetic)",
        region_ids=["coolant-supply", "coolant-return", "psu-bank"],
        options=[
            CatalogOption(
                id="ir5000",
                name="Dell IR5000, factory integrated",
                summary="A standard 19-inch rack built and tested at the factory.",
                details=L(
                    standard=(
                        "The IR5000 is the 19-inch member of Dell's Integrated "
                        "Rack Scalable Systems; the 21-inch IR7000 has its own "
                        "twin. Dell builds, cables and tests the rack before "
                        "shipping, so the site connects power, water and "
                        "network. Dell quotes up to 96 GPUs per rack with this "
                        "server, which is twelve servers. Twelve at 4U is "
                        "48U, so switches and any rack CDU need space beyond "
                        "that; Dell does not state the IR5000's height in the "
                        "pages this twin opened."
                    ),
                    novice=(
                        "The IR5000 is the rack of standard width, 19 "
                        "inches, in Dell's range of ready-built racks. The "
                        "wider one, the 21-inch IR7000, has its own twin "
                        "in this repo. Dell builds the rack, connects the "
                        "cables and tests it before it leaves the factory, "
                        "so the site only has to connect power, water and "
                        "the network. Dell says the rack holds up to 96 "
                        "GPUs with this server, which means twelve "
                        "servers. Twelve servers at 4 rack units each take "
                        "up 48 units. The network switches and any pumping "
                        "unit need room on top of that. The pages this "
                        "twin opened do not say how tall the IR5000 is."
                    ),
                    expert=(
                        "The 19-inch member of Dell's Integrated Rack "
                        "Scalable Systems, built, cabled and tested before "
                        "shipping. Dell quotes up to 96 GPUs per rack, "
                        "twelve servers, 48U, so switches and any rack CDU "
                        "need more; the IR5000's height is not stated in "
                        "the pages opened."
                    ),
                ),
            ),
        ],
    ),
]
