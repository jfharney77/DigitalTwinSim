"""Component catalog for the PowerEdge XE9780 twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
lives on the map. Copy is written for a technically skilled reader new to
GPU servers: Dell and NVIDIA vocabulary (HGX, SXM, NVLink, SuperNIC, OSFP,
HBM, DPU, BOSS, RDMA) is spelled out on first use. Counts are Dell's or
NVIDIA's where the sources in anatomy.py give them; wattages for fans and
whole-server draw, and every outcome figure, are illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"supernic-g{i}" for i in range(1, 9)]
_PORT_REGIONS = [f"port-g{i}" for i in range(1, 9)]
_SLOT_REGIONS = [f"slot-{i}" for i in range(1, 5)]
_GPU_FANS = ["gpu-fans-a", "gpu-fans-b", "gpu-fans-c"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Chassis platform",
        blurb=(
            "The same HGX B300 baseboard at two densities: air cooled in a "
            "10U space, or liquid cooled in 3 OU."
        ),
        limits="One eight-GPU HGX baseboard per server, either way",
        region_ids=[*_GPU_FANS, "cpu-fans"],
        options=[
            CatalogOption(
                id="xe9780-air",
                name="XE9780, air cooled",
                summary=(
                    "A 439.5 mm tall chassis for standard 19-inch racks, "
                    "cooled by twenty fans and nothing else."
                ),
                details=(
                    L(
                        standard=(
                            "The XE9780 needs no liquid loop, which is its reason to "
                            "exist: Dell's announcement says the air-cooled models "
                            "simplify integration into existing enterprise data "
                            "centers. The price is space and fan power. The chassis "
                            "is 439.5 mm tall, a 10U rack space, up to 156 kg, and "
                            "more than a metre deep (Dell's figures), and it carries "
                            "15 GPU fans and 5 CPU fans. Dell announced it on May "
                            "19, 2025 for availability in the second half of 2025; "
                            "its product page lists it as a contact-sales product."
                        ),
                        novice=(
                            "This version is cooled by air alone. It needs no pipes "
                            "and no coolant, and that is the reason it exists. Dell's "
                            "announcement says the air-cooled models are simpler to "
                            "fit into the data centres companies already have. You "
                            "pay for that in space and in the power the fans use. By "
                            "Dell's figures the server is 439.5 mm tall, which takes "
                            "ten of a rack's standard height units (10U). It weighs "
                            "up to 156 kg and is more than a metre deep. Inside are "
                            "15 fans for the graphics processors (GPUs) and 5 for the "
                            "main processors (CPUs). Dell announced it on May 19, "
                            "2025, to be available in the second half of that year. "
                            "Dell's product page does not show a price. It asks "
                            "buyers to contact sales."
                        ),
                        expert=(
                            "No liquid loop: Dell positions the air-cooled models for "
                            "existing enterprise data centers. Cost is space and fan "
                            "power: 439.5 mm (10U), up to 156 kg, over a metre deep, "
                            "15 GPU fans and 5 CPU fans. Announced May 19, 2025 for "
                            "2H 2025; contact-sales."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xe9780l-dlc",
                name="XE9780L, direct liquid cooled",
                summary=(
                    "The same baseboard in 3 OU (Open Rack units) for "
                    "IR7000-class racks, with cold plates on the hot parts."
                ),
                details=(
                    L(
                        standard=(
                            "DLC (direct liquid cooling) puts cold plates on the "
                            "CPUs, GPUs and NVLink switches, by Dell's product "
                            "page, and shrinks the server to 3 OU: 140.5 mm high, "
                            "up to 92.6 kg. It keeps twelve fans for the parts the "
                            "plates do not cover (Dell lists four on the GPU board "
                            "and eight on the host board) and has no power supplies "
                            "of its own; a 33 kW rack power shelf with six 5,500 W "
                            "supplies feeds it. It needs an Open Rack such as "
                            "Dell's IR7000 and a facility that can supply coolant. "
                            "The IR7000 and PhysicsCDU twins in this repo model "
                            "that side."
                        ),
                        novice=(
                            "This version is cooled by liquid. DLC stands for direct "
                            "liquid cooling. Metal plates with coolant flowing "
                            "through them, called cold plates, sit directly on the "
                            "hottest parts. Dell's product page says those are the "
                            "main processors, the graphics processors and the NVLink "
                            "switch chips. With the plates doing most of the work the "
                            "server shrinks to 140.5 mm high, three of the height "
                            "units used by Open Rack (3 OU), and weighs up to 92.6 "
                            "kg. It still has twelve fans for the parts the plates do "
                            "not touch. Dell lists four on the GPU board and eight on "
                            "the host board. It has no power supplies of its own. A "
                            "shelf in the rack rated at 33 kW, holding six 5,500 W "
                            "supplies, feeds it. So it needs two things from its "
                            "surroundings: an Open Rack, such as Dell's IR7000, and a "
                            "building that can supply coolant. The IR7000 and "
                            "PhysicsCDU twins in this repo model that side."
                        ),
                        expert=(
                            "Cold plates on CPUs, GPUs and NVLink switches (Dell's "
                            "page); 3 OU, 140.5 mm, up to 92.6 kg. Twelve fans remain "
                            "(four GPU board, eight host board); no PSUs, fed by a 33 "
                            "kW shelf of six 5,500 W supplies. Needs an Open Rack "
                            "such as the IR7000 and facility coolant."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-baseboard",
        name="GPU baseboard",
        blurb=(
            "NVIDIA's HGX board: eight GPUs, their NVLink switches and, on "
            "B300, their network adapters, delivered as one assembly."
        ),
        limits="Eight SXM GPUs per baseboard; the baseboard is chosen whole, not per GPU",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="hgx-b300",
                name="NVIDIA HGX B300 NVL8 (Blackwell Ultra)",
                summary=(
                    "Eight Blackwell Ultra GPUs, 270 GB and 1,100 W each by "
                    "Dell's listing, with eight ConnectX-8 SuperNICs on the "
                    "same board."
                ),
                details=(
                    L(
                        standard=(
                            "HGX is "
                            + "NVIDIA's reference GPU baseboard, which server makers build a chassis around"
                            + ". SXM is the socketed module form the GPUs take on it. "
                            "Dell lists the B300 build as eight GPUs at 270 GB of "
                            "HBM3E (high-bandwidth memory) and 1,100 W each. The "
                            "memory figure varies by source: NVIDIA's HGX page says "
                            "2.1 TB for the board, which matches 8 x 270 GB, while "
                            "NVIDIA's reference architecture says 288 GB per GPU. This "
                            "twin uses Dell's 270 GB. The part that matters here is "
                            "what else is on the board: eight ConnectX-8 SuperNICs, "
                            "one per GPU."
                        ),
                        novice=(
                            "HGX is a circuit board designed by NVIDIA that already "
                            "carries the graphics processors (GPUs) and the parts "
                            "that connect them. Server makers such as Dell build a "
                            "case around it. The GPUs plug into sockets on the board "
                            "as modules, in a shape NVIDIA calls SXM. Dell lists the "
                            "B300 version as eight GPUs. Each has 270 GB of HBM3E, a "
                            "very fast kind of memory made for GPUs, and each uses "
                            "1,100 watts. The sources do not agree on the memory. "
                            "NVIDIA's HGX page says 2.1 TB for the whole board, which "
                            "matches eight times 270 GB. NVIDIA's reference "
                            "architecture, its recommended design, says 288 GB per "
                            "GPU. This twin uses Dell's 270 GB. The important thing "
                            "for this twin is what else is on the board: eight "
                            "ConnectX-8 SuperNICs, one network adapter for each GPU."
                        ),
                        expert=(
                            "NVIDIA's reference baseboard with SXM GPU modules. Dell: "
                            "eight GPUs at 270 GB HBM3E and 1,100 W. Sources differ "
                            "on memory (NVIDIA HGX page 2.1 TB per board, reference "
                            "architecture 288 GB per GPU); this twin uses 270 GB. The "
                            "point: eight ConnectX-8 SuperNICs on the board, one per "
                            "GPU."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hgx-b200",
                name="NVIDIA HGX B200 (Blackwell)",
                summary=(
                    "Eight Blackwell GPUs, 180 GB and 1,000 W each by "
                    "Dell's listing, with GPU networking on cards in the "
                    "host's slots."
                ),
                details=(
                    L(
                        standard=(
                            "The previous step of the same family, and the useful "
                            "contrast. Dell's page gives a B200 build up to twelve "
                            "PCIe card slots, eight at 75 W and four at up to "
                            "150 W, and lists embedded OSFP ports only for B300. "
                            "Reading the eight 75 W slots as the per-GPU network "
                            "card slots is this twin's inference. The twin's trace "
                            "and map are the B300 build."
                        ),
                        novice=(
                            "The board from the step before in the same family. It is "
                            "listed because the comparison is useful. Dell's page "
                            "gives a B200 server up to twelve slots for add-in cards, "
                            "eight that can each supply 75 watts and four that can "
                            "supply up to 150 watts. The page lists built-in network "
                            "sockets (embedded OSFP ports) only for the B300. This "
                            "twin reads the eight 75 watt slots as the places where "
                            "one network card per GPU would go. That reading is the "
                            "twin's own conclusion, and Dell does not state it. "
                            "Everything the twin plays back and draws is the B300 "
                            "version."
                        ),
                        expert=(
                            "Previous step, for contrast. Dell: up to twelve PCIe "
                            "slots (eight 75 W, four up to 150 W), embedded OSFP only "
                            "on B300. Reading the eight 75 W slots as per-GPU NIC "
                            "slots is this twin's inference. Trace and map are B300."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="Scale-up fabric (inside the tray)",
        blurb="NVLink through on-board switches joins the eight GPUs into one domain.",
        limits="Eight GPUs per NVLink domain; it does not extend past the tray",
        region_ids=["nvswitch", *_GPU_REGIONS],
        options=[
            CatalogOption(
                id="nvlink-5",
                name="NVLink 5 with on-board NVLink switches",
                summary=(
                    "1.8 TB/s per GPU and 14.4 TB/s across the eight, by "
                    "NVIDIA's figures."
                ),
                details=(
                    L(
                        standard=(
                            "NVLink is NVIDIA's GPU-to-GPU interconnect, and the "
                            "switch chips on the HGX baseboard let any GPU reach any "
                            "other at full rate. Scale-up means "
                            + term("scale-up (GPUs)", "making one machine's GPUs act as one larger device")
                            + "; scale-out means joining many machines over a network. "
                            "This option is fixed by the baseboard. The domain is "
                            "eight GPUs and ends there, the boundary the XE9680 twin "
                            "is about."
                        ),
                        novice=(
                            "NVLink is NVIDIA's own way of connecting one graphics "
                            "processor (GPU) directly to another. Switch chips on the "
                            "HGX board let any of the eight GPUs talk to any other at "
                            "full speed. Two terms are worth knowing. Scale-up means "
                            "making the GPUs inside one machine behave like a single "
                            "larger device. Scale-out means joining many machines "
                            "together over a network. There is nothing to choose "
                            "here, because the board decides it. The group of GPUs "
                            "joined by NVLink is eight, and it ends at eight. The "
                            "XE9680 twin in this repo is about that boundary."
                        ),
                        expert=(
                            "GPU-to-GPU interconnect; baseboard switch chips give "
                            "any-to-any at full rate. Fixed by the baseboard. The "
                            "scale-up domain is eight GPUs and ends there, the "
                            "boundary the XE9680 twin is about."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-out",
        name="Scale-out networking (GPU fabric)",
        blurb=(
            "One network port per GPU for traffic to other servers. On B300 "
            "it is part of the GPU baseboard."
        ),
        limits="Eight embedded OSFP cages on a B300 build; no PCIe card slot involved",
        region_ids=[*_NIC_REGIONS, *_PORT_REGIONS],
        options=[
            CatalogOption(
                id="cx8-on-board",
                name="8x ConnectX-8 SuperNIC, integrated on the HGX B300 baseboard",
                summary=(
                    "One SuperNIC per GPU, up to 800 Gb/s each by NVIDIA's "
                    "figure, driving eight OSFP cages on the GPU tray."
                ),
                details=(
                    L(
                        standard=(
                            "A SuperNIC is a network adapter built for GPU-to-GPU "
                            "traffic using RDMA (remote direct memory access: data "
                            "moves between machines' memories without the host "
                            "CPU). NVIDIA's reference architecture states that "
                            "ConnectX-8 is integrated onto the HGX B300 baseboard "
                            "with a 1:1 GPU-to-NIC ratio, and Dell lists 'Embedded "
                            "OSFP: 8 x CX8' as the B300 default. OSFP is the "
                            "pluggable module format for 400 and 800 Gb/s links. "
                            "There is one option in this category on purpose: it "
                            "is the architecture, not a menu. What you give up is "
                            "the choice of adapter and the ability to replace one "
                            "without touching the GPU tray. ConnectX-8 supports "
                            "both Ethernet and InfiniBand; which Dell qualifies on "
                            "this server is not stated in the sources this twin "
                            "opened."
                        ),
                        novice=(
                            "A SuperNIC is a network adapter made for traffic between "
                            "graphics processors (GPUs) in different machines. It "
                            "uses RDMA, remote direct memory access, which moves data "
                            "from one machine's memory to another's without the main "
                            "processor handling it. NVIDIA's reference architecture, "
                            "its recommended design, says the ConnectX-8 adapter is "
                            "built onto the HGX B300 board, one for every GPU. Dell "
                            "lists \"Embedded OSFP: 8 x CX8\" as standard on a B300 "
                            "server. OSFP is the kind of socket that takes plug-in "
                            "modules for links of 400 and 800 gigabits per second. "
                            "This category has only one entry, on purpose. It is how "
                            "the machine is built, and not a list to pick from. You "
                            "give up two things: choosing a different adapter, and "
                            "replacing an adapter without disturbing the GPU tray. "
                            "ConnectX-8 can work on either of two kinds of network, "
                            "Ethernet and InfiniBand. The sources this twin opened do "
                            "not say which of those Dell approves on this server."
                        ),
                        expert=(
                            "RDMA adapter for GPU-to-GPU traffic. NVIDIA's reference "
                            "architecture: ConnectX-8 integrated on the HGX B300 "
                            "baseboard, 1:1 with GPUs; Dell lists 'Embedded OSFP: 8 x "
                            "CX8' as default. One option because it is the "
                            "architecture. Cost: no adapter choice, no swap without "
                            "the GPU tray. Ethernet or InfiniBand qualification on "
                            "this server is not stated in the sources opened."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="card-slots",
        name="PCIe card slots",
        blurb=(
            "Four slots on a B300 build, and none of them needed for GPU "
            "networking."
        ),
        limits="B300: 4x Gen5 x16 full-height half-length, 150 W each; plus one OCP 3.0 slot",
        region_ids=_SLOT_REGIONS,
        options=[
            CatalogOption(
                id="storage-nic",
                name="Storage and front-end network card",
                summary=(
                    "A conventional NIC that connects the host to storage "
                    "and to users, separate from the GPU fabric."
                ),
                details=(
                    L(
                        standard=(
                            "Model weights, datasets and checkpoints arrive from "
                            "external storage, and users arrive over the "
                            "data-center network. That traffic goes through the "
                            "host, so it uses a card here or the OCP 3.0 slot (OCP "
                            "is the Open Compute Project's standard for a compact "
                            "network card; Dell lists one, with eight PCIe lanes). "
                            "Keeping it off the GPU fabric means a large data load "
                            "does not compete with GPU-to-GPU traffic."
                        ),
                        novice=(
                            "An AI server needs more than its links between graphics "
                            "processors (GPUs). The trained values that make up a "
                            "model (its weights), the data it learns from, and the "
                            "saved copies of its progress (checkpoints) all come from "
                            "storage outside the server. The people using it arrive "
                            "over the data centre's ordinary network. All of that "
                            "traffic passes through the host part of the server. So "
                            "it needs a network card in one of these slots, or in the "
                            "OCP 3.0 slot. OCP is the Open Compute Project's standard "
                            "for a compact network card, and Dell lists one such "
                            "slot, with eight PCIe lanes. Keeping this traffic off "
                            "the GPU network means that loading a large amount of "
                            "data does not slow down the GPUs talking to each other."
                        ),
                        expert=(
                            "Weights, datasets, checkpoints and users arrive through "
                            "the host, on a card here or in the OCP 3.0 slot (Dell "
                            "lists one, x8). Keeping it off the GPU fabric stops data "
                            "loads competing with GPU-to-GPU traffic."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bluefield-3-dpu",
                name="NVIDIA BlueField-3 DPU",
                summary=(
                    "A network card with its own processor, for the "
                    "north-south network."
                ),
                details=(
                    L(
                        standard=(
                            "A DPU (data processing unit) runs networking, storage "
                            "and security functions on its own processor so the "
                            "host does not have to. North-south means traffic "
                            "between the cluster and everything outside it. "
                            "NVIDIA's reference architecture recommends one "
                            "BlueField-3 per server with HGX B300 and notes that "
                            "some configurations draw more than 75 W, which the "
                            "150 W slots here allow for. Whether Dell offers it on "
                            "the XE9780 is not confirmed by the sources this twin "
                            "opened."
                        ),
                        novice=(
                            "A DPU, data processing unit, is a network card with its "
                            "own processor. It does networking, storage and security "
                            "work itself, so the server's main processors do not have "
                            "to. \"North-south\" is the usual name for traffic between "
                            "a group of servers and everything outside it. NVIDIA's "
                            "reference architecture recommends one BlueField-3 DPU in "
                            "each server that has an HGX B300 board. It notes that "
                            "some versions of the card use more than 75 watts. The "
                            "slots here can supply 150 watts, which allows for that. "
                            "The sources this twin opened do not confirm whether Dell "
                            "offers this card on the XE9780."
                        ),
                        expert=(
                            "DPU for the north-south network. NVIDIA's reference "
                            "architecture recommends one BlueField-3 per HGX B300 "
                            "server and notes some configurations exceed 75 W, which "
                            "the 150 W slots allow. Dell availability on the XE9780 "
                            "is not confirmed by the sources opened."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors",
        blurb="Two Intel Xeon 6 processors: the feeder, not the star.",
        limits="Two sockets, up to 86 cores each",
        region_ids=["host-cpus"],
        options=[
            CatalogOption(
                id="xeon-6",
                name="2x Intel Xeon 6",
                summary="Up to 86 cores per socket, air cooled like everything else here.",
                details=(
                    L(
                        standard=(
                            "The host boots the operating system, prepares data, "
                            "and launches work on the GPUs. Dell's page calls these "
                            "6th Generation Intel Xeon Scalable processors, with up "
                            "to 86 cores each. NVIDIA's reference architecture asks "
                            "for at least 48 cores per socket on an HGX B300 server "
                            "and recommends 56, with the baseboard's PCIe links "
                            "spread evenly across the two sockets."
                        ),
                        novice=(
                            "The host is the ordinary computer inside the server. Its "
                            "two main processors start the operating system, get data "
                            "ready, and start work running on the graphics processors "
                            "(GPUs). Dell's page calls them 6th Generation Intel Xeon "
                            "Scalable processors, with up to 86 cores, or separate "
                            "working units, in each. NVIDIA's reference architecture "
                            "asks for at least 48 cores in each processor on a server "
                            "with an HGX B300 board, and recommends 56. It also asks "
                            "that the board's PCIe connections to the host be divided "
                            "evenly between the two processors."
                        ),
                        expert=(
                            "Host boots the OS, prepares data and launches GPU work. "
                            "Dell: 6th Generation Xeon Scalable, up to 86 cores each. "
                            "NVIDIA's reference architecture: at least 48 cores per "
                            "socket, 56 recommended, baseboard PCIe links split "
                            "evenly across sockets."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="System memory",
        blurb="DDR5 for the host, separate from the HBM on the GPUs.",
        limits="32 DDR5 RDIMM slots, up to 6,400 MT/s, 4 TB maximum",
        region_ids=["host-cpus"],
        options=[
            CatalogOption(
                id="ddr5-rdimm",
                name="DDR5 RDIMM, up to 32 x 128 GB",
                summary="Host memory for data preparation and for staging what the GPUs will load.",
                details=(
                    L(
                        standard=(
                            "An RDIMM is a registered memory module, the standard "
                            "server type. Host memory holds the operating system, "
                            "the data pipeline and the page cache for files on "
                            "their way to the GPUs. NVIDIA's reference "
                            "architecture asks for at least 2 TB of system memory "
                            "on an HGX B300 server, roughly matching the GPU "
                            "memory it feeds; Dell's maximum here is 4 TB."
                        ),
                        novice=(
                            "An RDIMM is the standard kind of memory module used in "
                            "servers. This is the host's memory, separate from the "
                            "memory on the graphics processors (GPUs). It holds the "
                            "operating system, the software that prepares data, and "
                            "copies of files that are on their way to the GPUs. "
                            "NVIDIA's reference architecture asks for at least 2 TB "
                            "of it on a server with an HGX B300 board. That is "
                            "roughly as much as the GPU memory it has to keep "
                            "supplied. The most Dell allows in this server is 4 TB."
                        ),
                        expert=(
                            "Host memory holds the OS, the data pipeline and the page "
                            "cache feeding the GPUs. NVIDIA's reference architecture "
                            "asks for at least 2 TB, roughly matching GPU memory; "
                            "Dell's maximum is 4 TB."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Local storage",
        blurb="Front NVMe drives for scratch and staging, and a mirrored boot module.",
        limits="16 E3.S or 10 U.2 NVMe bays, direct attached; BOSS-N1 for boot",
        region_ids=["nvme-bay"],
        options=[
            CatalogOption(
                id="e3s-nvme",
                name="Up to 16x E3.S NVMe",
                summary="The denser bay option: sixteen drives, 122.88 TB at most by Dell's figure.",
                details=(
                    L(
                        standard=(
                            "E3.S is a newer drive shape from the EDSFF family, "
                            "designed for servers and easier to cool than the "
                            "older 2.5-inch format. The drives attach directly to "
                            "the host with no RAID controller between them. They "
                            "hold datasets and checkpoints close to the GPUs."
                        ),
                        novice=(
                            "E3.S is a newer shape of flash drive. It belongs to a "
                            "family of shapes called EDSFF that was designed for "
                            "servers, and it is easier to keep cool than the older "
                            "2.5-inch shape. The drives are wired straight to the "
                            "host. There is no RAID controller, the card that would "
                            "otherwise join drives into protected sets, in between. "
                            "Their job is to keep the data a model learns from, and "
                            "the saved copies of its progress, close to the graphics "
                            "processors."
                        ),
                        expert=(
                            "EDSFF server form factor, easier to cool than 2.5-inch. "
                            "Direct-attached, no RAID controller. Holds datasets and "
                            "checkpoints near the GPUs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="u2-nvme",
                name="Up to 10x U.2 NVMe",
                summary="The 2.5-inch option: ten drives, 153.6 TB at most by Dell's figure.",
                details=(
                    "U.2 is the established 2.5-inch NVMe format. Fewer "
                    "bays than E3.S but larger drives are available, so "
                    "the maximum capacity Dell lists is higher."
                ),
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 boot module",
                summary="Two mirrored M.2 drives that hold the operating system.",
                details=(
                    L(
                        standard=(
                            "BOSS is Dell's Boot Optimized Storage Subsystem: a "
                            "small hardware RAID 1 pair of M.2 NVMe drives. It "
                            "keeps the operating system off the data drives, so "
                            "those can be wiped or replaced without reinstalling."
                        ),
                        novice=(
                            "BOSS is Dell's Boot Optimized Storage Subsystem. It is a "
                            "small module holding two M.2 drives, the flat "
                            "stick-shaped kind, and its own controller keeps them as "
                            "identical copies of each other (RAID 1). If one fails, "
                            "the other carries on. The operating system lives here. "
                            "Keeping it away from the data drives means those can be "
                            "erased or replaced without having to install the "
                            "operating system again."
                        ),
                        expert=(
                            "Hardware RAID 1 pair of M.2 NVMe drives. Keeps the OS "
                            "off the data drives, which can then be wiped or replaced "
                            "without reinstalling."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Air cooling",
        blurb="Twenty fans carry everything: there is no liquid in this chassis.",
        limits="15 hot-swap GPU fans and 5 cold-swap CPU fans (Dell); fan power is not published",
        region_ids=[*_GPU_FANS, "cpu-fans"],
        options=[
            CatalogOption(
                id="fan-set",
                name="15 GPU fans + 5 CPU fans",
                summary=(
                    "Standard-grade fans; the GPU set can be replaced "
                    "while the server runs."
                ),
                details=(
                    L(
                        standard=(
                            "Hot swap means a part can be replaced with the server "
                            "running; cold swap means it must be powered down. "
                            "Dell lists the fifteen GPU fans as hot swap and the "
                            "five CPU fans as cold swap. The GPU set moves air "
                            "across about 8.8 kW of GPU heat. This twin shows fan "
                            "power reaching about 1.6 kW at full load, roughly 12% "
                            "of the server's draw. Those numbers are illustrative, "
                            "chosen to show the order of magnitude: fan power "
                            "rises with about the cube of fan speed, so the last "
                            "few degrees of cooling are the expensive ones."
                        ),
                        novice=(
                            "Two terms first. A hot-swap part can be replaced while "
                            "the server is running. A cold-swap part can only be "
                            "replaced with the server switched off. Dell lists the "
                            "fifteen fans for the graphics processors (GPUs) as hot "
                            "swap and the five for the main processors as cold swap. "
                            "The GPU fans have to move air across about 8.8 kilowatts "
                            "of heat. In this twin the fans themselves use about 1.6 "
                            "kilowatts when the server is working at full load, which "
                            "is roughly 12% of everything the server draws. Those "
                            "figures are illustrative. They were chosen to show the "
                            "right scale and are not Dell's. The reason the share is "
                            "so large is that the power a fan uses rises with about "
                            "the cube of its speed: double the speed and it uses "
                            "about eight times the power. So the last few degrees of "
                            "cooling are the expensive ones."
                        ),
                        expert=(
                            "Dell: fifteen GPU fans hot swap, five CPU fans cold "
                            "swap. The GPU set moves air across about 8.8 kW. This "
                            "twin shows about 1.6 kW of fan power at full load, "
                            "roughly 12% of draw; illustrative. Fan power goes with "
                            "about the cube of speed."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb="Twelve supplies in the chassis, enough to lose half of them.",
        limits="12x 3,200 W Titanium, 200 to 240 V AC or 240 V DC, hot swap redundant",
        region_ids=["psu-a", "psu-b"],
        options=[
            CatalogOption(
                id="psu-3200-titanium",
                name="12x 3,200 W Titanium power supply",
                summary="38.4 kW installed; half of it, 19.2 kW, covers the server.",
                details=(
                    L(
                        standard=(
                            "Titanium is the top 80 PLUS efficiency grade. Dell "
                            "lists twelve supplies as hot swap and redundant. This "
                            "twin assumes they split six and six across two "
                            "feeds, which is what reseller listings the twin did "
                            "not open say, so that either feed can fail. The "
                            "arithmetic supports it: six supplies give 19.2 kW, "
                            "and the twin's illustrative full load is about 13 kW. "
                            "At 200 to 240 V the server needs high-voltage "
                            "circuits; it is not a machine for a wall socket."
                        ),
                        novice=(
                            "A power supply turns mains electricity into the kind the "
                            "server's parts use. Titanium is the best grade in the 80 "
                            "PLUS efficiency scheme, meaning the least power is "
                            "wasted as heat. Dell lists twelve supplies, says they "
                            "can be replaced while the server runs, and says they are "
                            "redundant, meaning there are more than the server needs. "
                            "This twin assumes they are split into two groups of six, "
                            "each group on its own power feed, so that either feed "
                            "can fail. That split is what reseller listings say, and "
                            "the twin did not open those listings. The arithmetic "
                            "supports it. Six supplies give 19.2 kilowatts, and the "
                            "twin's illustrative full load is about 13 kilowatts. The "
                            "supplies need 200 to 240 volts, so the server has to be "
                            "on high-voltage circuits. It is not a machine you plug "
                            "into a wall socket."
                        ),
                        expert=(
                            "Top 80 PLUS grade. Dell: twelve, hot swap, redundant. "
                            "The six-and-six split across two feeds is this twin's "
                            "assumption, from reseller listings not opened; six give "
                            "19.2 kW against an illustrative 13 kW full load. 200 to "
                            "240 V circuits required."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Systems management",
        blurb="iDRAC10 sequences the power-on and runs the fan loop.",
        limits="One embedded iDRAC10 with dedicated Ethernet ports",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac10",
                name="iDRAC10",
                summary=(
                    "The always-on management controller: remote console, "
                    "inventory, firmware, thermals and fans."
                ),
                details=(
                    L(
                        standard=(
                            "The iDRAC (integrated Dell Remote Access Controller) "
                            "is the server's BMC, a small computer that runs "
                            "whenever the server has AC power. It exposes Redfish "
                            "(the standard management API) and RACADM (Dell's "
                            "command line). Dell's page lists two dedicated iDRAC "
                            "Ethernet ports and an iDRAC Direct USB-C port on the "
                            "front. NVIDIA's reference architecture has the "
                            "baseboard report to the BMC over SMBus, which is how "
                            "the iDRAC sees GPU temperatures and sets fan speed "
                            "to match."
                        ),
                        novice=(
                            "The iDRAC, integrated Dell Remote Access Controller, is "
                            "a small separate computer inside the server. The general "
                            "name for such a thing is BMC. It runs whenever the "
                            "server has mains power, even while the server itself is "
                            "switched off. Administrators reach it in two ways: "
                            "Redfish, a standard interface that programs can call, "
                            "and RACADM, Dell's own command-line tool. Dell's page "
                            "lists two network sockets reserved for the iDRAC and, on "
                            "the front, a USB-C socket called iDRAC Direct. NVIDIA's "
                            "reference architecture has the GPU board report to the "
                            "BMC over a simple internal connection called SMBus. That "
                            "is how the iDRAC learns the temperatures of the graphics "
                            "processors and sets the fan speeds to suit."
                        ),
                        expert=(
                            "The server's BMC, live whenever AC is present. Redfish "
                            "and RACADM; two dedicated Ethernet ports and a front "
                            "iDRAC Direct USB-C port (Dell). Per NVIDIA's reference "
                            "architecture the baseboard reports over SMBus, which is "
                            "how it sees GPU temperatures and sets fan speed."
                        ),
                    )
                ),
            ),
        ],
    ),
]
