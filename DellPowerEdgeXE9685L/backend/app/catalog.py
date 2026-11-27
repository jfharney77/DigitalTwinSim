"""Component catalog for the PowerEdge XE9685L twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
GPU servers: Dell and NVIDIA vocabulary (HGX, NVLink, HBM, DLC, CDU, RDHx,
BOSS, RDMA, DPU) is spelled out on first use. Counts are Dell's where the
sources in anatomy.py give them; wattages, flows and outcomes not in those
sources are illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"nic-g{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Server platform",
        blurb=(
            "The same eight-GPU NVIDIA board in three Dell chassis: liquid "
            "cooled with AMD hosts, liquid cooled with Intel hosts, or air "
            "cooled."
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
                details=(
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
            ),
            CatalogOption(
                id="xe9680l-dlc",
                name="XE9680L — 4U direct liquid-cooled, Intel Xeon",
                summary=(
                    "The Intel-hosted sibling: the same 4U liquid-cooled "
                    "idea with two Xeon processors."
                ),
                details=(
                    "The XE9680L is the liquid-cooled variant of the XE9680 "
                    "this repo has a twin of. It pairs the eight-GPU board "
                    "with Intel Xeon hosts where the XE9685L uses AMD EPYC. "
                    "The choice between them is mostly about the host: core "
                    "count, memory channels and what the rest of the estate "
                    "already runs. The heat ledger this twin keeps would "
                    "have the same shape for either."
                ),
            ),
            CatalogOption(
                id="xe9680-air",
                name="XE9680 — 6U air-cooled",
                summary=(
                    "The same class of eight-GPU board cooled entirely by "
                    "fans, for halls with no facility liquid."
                ),
                details=(
                    "The XE9680 carries an eight-GPU HGX board in a 6U "
                    "chassis and sends all of its heat into air. It needs no "
                    "coolant loop, which is why it goes into ordinary data "
                    "halls, and it pays in height: 48 rack units hold eight "
                    "of them, 64 GPUs, where they hold twelve XE9685L, 96 "
                    "GPUs. See the XE9680 twin for its power-on story."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-baseboard",
        name="GPU baseboard",
        blurb="NVIDIA's HGX board: eight GPUs and their NVLink switches as one unit.",
        limits="One board, eight GPUs; every GPU is cold-plated",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="hgx-b200",
                name="NVIDIA HGX B200 (8x Blackwell)",
                summary="Eight Blackwell GPUs, 180 GB of HBM3e and 1,000 W each.",
                details=(
                    "HGX is NVIDIA's reference eight-GPU baseboard, which "
                    "server makers build a chassis around. Dell's technical "
                    "guide for the XE9685L lists the HGX B200: eight "
                    "Blackwell GPUs with 180 GB of HBM3e (high-bandwidth "
                    "memory) each, 1,440 GB in the server, at 1,000 W per "
                    "GPU. The guide requires all 24 host memory slots to be "
                    "populated with this board. Eight kilowatts of GPU in "
                    "4U is the load the cold plates exist for."
                ),
            ),
            CatalogOption(
                id="hgx-h200",
                name="NVIDIA HGX H200 (8x Hopper)",
                summary="The earlier generation Dell named at launch.",
                details=(
                    "Dell's November 2024 announcement described the "
                    "XE9685L with the NVIDIA HGX H200 or B200 platforms. "
                    "The technical-guide summary this twin opened lists "
                    "only the B200, so treat the H200 as a launch-time "
                    "option whose current availability this twin could not "
                    "confirm. An H200 GPU draws less than a B200, which "
                    "would lower the liquid side of the ledger; the twin "
                    "models the B200."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="In-box NVLink",
        blurb="The switch chips that make eight GPUs one domain.",
        limits="The NVLink domain is eight GPUs and stops at the chassis",
        region_ids=["nvswitch"],
        options=[
            CatalogOption(
                id="nvlink-nvswitch",
                name="NVSwitch on the HGX board",
                summary="NVLink switch chips join all eight GPUs; they have their own cold plate.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors and memory",
        blurb="Two AMD EPYC sockets and 24 memory slots: the server around the GPUs.",
        limits="2 sockets, up to 192 cores each; 24 DDR5 RDIMMs, up to 3 TB",
        region_ids=["cpu-1", "cpu-2", "memory"],
        options=[
            CatalogOption(
                id="epyc-9005",
                name="2x AMD EPYC 9005",
                summary="5th-generation EPYC, up to 192 cores per socket, cold-plated.",
                details=(
                    "The host boots the operating system, prepares data "
                    "and launches work on the GPUs. Two sockets give up to "
                    "384 cores beside eight GPUs, a high ratio of host "
                    "cores to GPUs, which helps when CPU-side data "
                    "preparation would otherwise starve the GPUs. Dell's "
                    "technical guide lists processors with default TDP "
                    "(thermal design power) from 300 to 500 W. Both "
                    "processors sit under cold plates."
                ),
            ),
            CatalogOption(
                id="ddr5-24",
                name="24x DDR5 RDIMM, fully populated",
                summary="Twelve modules per processor, 1.5 to 3 TB, air cooled.",
                details=(
                    "Dell's technical guide requires every one of the 24 "
                    "slots to be filled with the B200 board, which gives "
                    "1.5 TB, 2.3 TB or 3 TB depending on module size. "
                    "Memory modules have no cold plates. A fully populated "
                    "host dissipates a few hundred watts into the airflow "
                    "(about 480 W in this twin, illustrative), one of the "
                    "larger entries on the air side of the ledger."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="PCIe slots and networking",
        blurb="Twelve PCIe Gen5 slots for eight GPUs: one NIC each and four to spare.",
        limits="12x PCIe Gen5 x16 full-height slots behind four PCIe switches; 1x OCP 3.0",
        region_ids=[*_NIC_REGIONS, "extra-slots", "vr-pcie"],
        options=[
            CatalogOption(
                id="nic-400g",
                name="400 Gb/s NIC per GPU",
                summary="One InfiniBand or Ethernet adapter for each GPU's scale-out traffic.",
                details=(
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
            ),
            CatalogOption(
                id="dpu-400g",
                name="DPUs in the remaining slots",
                summary="Data processing units for storage networking and isolation.",
                details=(
                    "A DPU (data processing unit) is a NIC with its own "
                    "processor, used to carry storage traffic and to keep "
                    "tenants apart without spending host cores. With eight "
                    "slots given to the GPU fabric, four remain. Dell's "
                    "technical guide lists 200 Gb/s and 400 Gb/s DPUs "
                    "among the options. How the twelve slots are divided "
                    "is the buyer's decision; eight and four is this "
                    "twin's reading."
                ),
            ),
            CatalogOption(
                id="ocp-25g",
                name="OCP 3.0 25 GbE for the host",
                summary="A small network card for management and ordinary host traffic.",
                details=(
                    "OCP 3.0 is the Open Compute Project's standard slot "
                    "for a server's base network card. Dell lists dual-port "
                    "25 GbE cards for it. It carries provisioning, "
                    "monitoring and login traffic, which has no business "
                    "on the GPU fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Local storage",
        blurb="Front NVMe for staging data, and a mirrored boot module.",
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
                    "BOSS (Boot Optimized Storage Solution) is Dell's small "
                    "hardware-RAID card that mirrors two M.2 NVMe drives. "
                    "It keeps the operating system off the data drives, so "
                    "all eight front bays stay free for work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb="The 70%: cold plates in the server, a manifold and a CDU in the rack.",
        limits="Cold plates on CPUs, GPUs and NVLink switches only; Dell: 70% heat capture",
        region_ids=["coolant-supply", "coolant-return", *_GPU_REGIONS, "cpu-1", "cpu-2", "nvswitch"],
        options=[
            CatalogOption(
                id="cold-plates",
                name="Cold plates on GPUs, CPUs and NVLink switches",
                summary="Liquid takes the heat of the parts that make the most of it.",
                details=(
                    "A cold plate is a metal block with coolant channels, "
                    "clamped onto a chip. Dell's technical guide describes "
                    "separate rear tubes for the processor loop and the "
                    "GPU loop, with five loops on the GPU sled, four for "
                    "GPUs and one for the NVLink switch. Dell's spec sheet "
                    "puts the capture at 70% of generated heat. In this "
                    "twin's illustrative ledger that is 9,100 W of a "
                    "12,980 W full load."
                ),
            ),
            CatalogOption(
                id="rack-cdu",
                name="Rack manifold and CDU",
                summary="The rack side of the loop, which hands the heat to building water.",
                details=(
                    "The server's hoses join a manifold that runs up the "
                    "rack, and a CDU (coolant distribution unit) pumps the "
                    "loop and exchanges its heat with the facility's "
                    "water. Dell's Integrated Rack Scalable Systems "
                    "material lists rack-mount CDUs and a rack controller "
                    "with leak detection. Twelve servers put about 109 kW "
                    "into this loop (twin's arithmetic). The IR7000 and "
                    "PhysicsCDU twins tell the loop's own story."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-cooling",
        name="Air cooling",
        blurb="The 30%: twelve fans in the server, and something to take their hot air.",
        limits="12 fans, 6 on the CPU tray and 6 on the GPU tray; never off while the host is on",
        region_ids=["fans-cpu", "fans-gpu", "memory", "vr-pcie", "psu-bank"],
        options=[
            CatalogOption(
                id="fans-12",
                name="12 high-performance fans",
                summary="Air for everything without a cold plate.",
                details=(
                    "Dell's technical guide lists twelve fans, six per "
                    "tray, with one spare's worth of redundancy. They cool "
                    "the memory, voltage regulators, PCIe switches and "
                    "cards, and drives. Their own motor power ends up as "
                    "heat in the same air. This is what the fanless XE8812 "
                    "twin removed by putting every heat source on a "
                    "cold-plate branch; here Dell kept standard air-cooled "
                    "parts and a standard rack."
                ),
            ),
            CatalogOption(
                id="rdhx",
                name="Rear-door heat exchanger on the rack",
                summary="A liquid-cooled door that catches the hot air before it reaches the room.",
                details=(
                    "An RDHx (rear-door heat exchanger) is a radiator the "
                    "width of the rack door: the servers' exhaust passes "
                    "through it and gives its heat to water. Twelve of "
                    "these servers exhaust about 47 kW of air heat (twin's "
                    "arithmetic), far more than most rooms can absorb from "
                    "one rack. Dell's rack material lists enclosed "
                    "rear-door heat exchangers; whether a given IR5000 "
                    "order includes one is a configuration this twin could "
                    "not confirm from Dell's pages."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="Six supplies inside the chassis, on ordinary rack power strips.",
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
                details=(
                    "Splitting the supplies across two feeds rides through "
                    "the loss of either one. Three supplies give 9 kW, "
                    "less than the full load, so Dell's guide warns the "
                    "server may throttle in that state. The PhysicsRackPower "
                    "twin is about what those feeds look like from the "
                    "rack's side."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="The controller that sequences the power-on and watches for leaks.",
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
                details=(
                    "In an integrated rack Dell adds a controller above "
                    "the servers that handles rack-level leak detection "
                    "and configuration, working with OpenManage "
                    "Enterprise, Dell's fleet console (which has its own "
                    "twin). The exact interlock between rack flow and "
                    "server power is not something this twin found "
                    "documented; the trace's coolant-first order is its "
                    "reading."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack integration",
        blurb="Twelve servers in a standard-width rack, delivered built.",
        limits="Dell: up to 96 GPUs per IR5000; 12 servers x 4U = 48U (twin's arithmetic)",
        region_ids=["coolant-supply", "coolant-return", "psu-bank"],
        options=[
            CatalogOption(
                id="ir5000",
                name="Dell IR5000, factory integrated",
                summary="A standard 19-inch rack built and tested at the factory.",
                details=(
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
            ),
        ],
    ),
]
