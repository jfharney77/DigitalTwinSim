"""The components-and-options menu for the PowerEdge R760.

Like anatomy.py, the catalog is data, not code: each ``CatalogCategory``
maps to the chassis regions it slots into (``region_ids`` from anatomy.py)
and lists the orderable options, described for a technically skilled reader
who is new to Dell servers. Contents follow Dell's R760 spec sheet; option
lists are representative, not exhaustive.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=(
            "4th- or 5th-generation Intel Xeon Scalable processors. Intel's "
            "tier names — Silver, Gold, Platinum — track core count, clock, "
            "and features like memory speed and UPI links between sockets."
        ),
        limits="1 or 2 sockets, up to 350 W TDP each",
        region_ids=["cpu1", "cpu2"],
        options=[
            CatalogOption(
                id="xeon-silver-4410y",
                name="Xeon Silver 4410Y · 12 cores",
                summary="Entry two-socket part for light, steady workloads.",
                details=(
                    L(
                        standard=(
                            "12 cores at 2.0 GHz base, 150 W. Silver is Intel's "
                            "value tier: lower clocks, memory capped at 4000 MT/s, "
                            "fewer inter-socket links. A sensible pick when the "
                            "server's job is file/print, a small hypervisor, or "
                            "network services that never saturate a modern core — "
                            "you keep the R760's reliability features without "
                            "paying for compute you won't use."
                        ),
                        novice=(
                            "A processor with 12 cores, which are its separate "
                            "working units, running at a base speed of 2.0 GHz and "
                            "using up to 150 watts. Silver is the name Intel gives "
                            "its budget range. The cores are slower, the memory can "
                            "run no faster than 4000 MT/s (a measure of how quickly "
                            "data moves in and out of memory), and there are fewer "
                            "links between the two processors. It is a sensible "
                            "choice when the server has an undemanding job: sharing "
                            "files and printers, running a few virtual machines, or "
                            "providing network services that never keep even one "
                            "modern core fully busy. You still get everything that "
                            "makes the R760 dependable, and you do not pay for "
                            "computing power that would sit unused."
                        ),
                        expert=(
                            "12 cores, 2.0 GHz base, 150 W. Value tier: lower clocks, "
                            "memory capped at 4000 MT/s, fewer UPI links. For "
                            "file/print, a small hypervisor or network services that "
                            "never saturate a core."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xeon-gold-6430",
                name="Xeon Gold 6430 · 32 cores",
                summary="The mainstream virtualization workhorse.",
                details=(
                    L(
                        standard=(
                            "32 cores at 2.1 GHz, 270 W, 4th generation (Sapphire "
                            "Rapids). Gold is the mid tier most R760s ship with: "
                            "full 8-channel DDR5 support and enough cores that a "
                            "pair yields 64 cores / 128 threads in one 2U box — "
                            "the sweet spot for consolidating VMs, where you sell "
                            "cores and memory rather than clock speed."
                        ),
                        novice=(
                            "A processor with 32 cores at 2.1 GHz, using up to 270 "
                            "watts. It belongs to Intel's 4th generation of this "
                            "family, code-named Sapphire Rapids. Gold is the middle "
                            "range and the one most R760s are sold with. It can use "
                            "all eight of the memory pathways (channels) each "
                            "processor has. Fit two of them and one server has 64 "
                            "cores, which the operating system sees as 128 because "
                            "each core can run two streams of work (threads). That is "
                            "the best fit for the commonest job: replacing many small "
                            "servers with virtual machines on a few large ones. In "
                            "that job what you are really handing out is cores and "
                            "memory, and the speed of any one core matters less."
                        ),
                        expert=(
                            "32 cores, 2.1 GHz, 270 W, Sapphire Rapids. The "
                            "mainstream tier: full 8-channel DDR5, and a pair gives "
                            "64 cores / 128 threads in 2U. The VM-consolidation sweet "
                            "spot, where cores and memory matter more than clock."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xeon-gold-6548y-plus",
                name="Xeon Gold 6548Y+ · 32 cores",
                summary="5th-gen Gold: same cores, higher clocks, faster memory.",
                details=(
                    L(
                        standard=(
                            "32 cores at 2.5 GHz, 250 W, 60 MB of L3 cache, 5th "
                            "generation (Emerald Rapids). Against the 4th-gen "
                            "32-core Golds it raises base clocks and memory speed "
                            "(DDR5-5200 on this part; DDR5-5600 is reserved for the "
                            "Platinum tier). Databases and latency-sensitive "
                            "services feel the faster cores and memory more than an "
                            "extra handful of cores."
                        ),
                        novice=(
                            "A processor with 32 cores at 2.5 GHz, using up to 250 "
                            "watts, with 60 MB of fast on-chip storage called L3 "
                            "cache. It comes from Intel's 5th generation, code-named "
                            "Emerald Rapids. Compared with the 32-core Gold of the "
                            "generation before, each core runs faster and the memory "
                            "runs faster too. This model supports memory at a speed "
                            "rating of DDR5-5200. The next step up, DDR5-5600, is "
                            "kept for the Platinum range. Databases, and any service "
                            "where a person is waiting for each answer, gain more "
                            "from faster cores and faster memory than they would from "
                            "a few extra cores."
                        ),
                        expert=(
                            "32 cores, 2.5 GHz, 250 W, 60 MB L3, Emerald Rapids. Over "
                            "the 4th-gen 32-core Golds: higher base clock and "
                            "DDR5-5200 (5600 is Platinum-only). Favours databases and "
                            "latency-sensitive services."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xeon-platinum-8592-plus",
                name="Xeon Platinum 8592+ · 64 cores",
                summary="Maximum core count: 128 cores across two sockets.",
                details=(
                    L(
                        standard=(
                            "64 cores at 1.9 GHz, 350 W, 320 MB of L3 cache, "
                            "DDR5-5600 — the top of the Emerald Rapids stack. "
                            "Platinum buys the highest core counts, "
                            "fastest UPI links between the two sockets, and the "
                            "full accelerator set (AMX for AI inference on-CPU). "
                            "At 350 W each these mandate the high-performance "
                            "cooling options, and per-core software licensing can "
                            "cost more than the silicon — count licenses before "
                            "counting cores."
                        ),
                        novice=(
                            "The largest processor in Intel's 5th generation (Emerald "
                            "Rapids). It has 64 cores at 1.9 GHz, uses up to 350 "
                            "watts, carries 320 MB of on-chip L3 cache, and supports "
                            "the fastest memory, DDR5-5600. Platinum is the top "
                            "range. It buys the most cores, the fastest links between "
                            "the two processors (Intel calls these UPI), and every "
                            "built-in accelerator, including one called AMX that lets "
                            "the processor itself run artificial-intelligence models. "
                            "Two warnings come with it. At 350 watts each, these "
                            "chips can only be cooled with the high-performance "
                            "cooling options. And a lot of business software is "
                            "licensed by the core, so the licences for 128 cores can "
                            "cost more than the processors did. Add up the licences "
                            "before you add up the cores."
                        ),
                        expert=(
                            "64 cores, 1.9 GHz, 350 W, 320 MB L3, DDR5-5600: top of "
                            "Emerald Rapids. Highest core counts, fastest UPI, full "
                            "accelerator set (AMX). 350 W mandates high-performance "
                            "cooling, and per-core licensing can exceed the silicon "
                            "cost."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "32 DDR5 RDIMM slots — 16 per processor, 8 channels each. "
            "RDIMMs (registered DIMMs) buffer the command lines so many "
            "large modules can share a channel, standard in servers."
        ),
        limits=(
            "32 slots, up to 8 TB; up to 5600 MT/s on 5th-gen CPUs (4800 "
            "on 4th-gen) at 1 DIMM per channel, lower with 2 per channel, "
            "and never above what the chosen CPU model supports; "
            "16 slots usable per populated socket"
        ),
        region_ids=["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
        options=[
            CatalogOption(
                id="rdimm-16gb",
                name="16 GB RDIMM",
                summary="Smallest module; fills channels cheaply.",
                details=(
                    L(
                        standard=(
                            "One 16 GB module per channel gets a two-socket box to "
                            "256 GB while keeping every memory channel busy — "
                            "bandwidth comes from populated channels, not from "
                            "module size, so eight small DIMMs per CPU beat two "
                            "big ones for throughput-bound work."
                        ),
                        novice=(
                            "The smallest memory module on the list. Each processor "
                            "reaches its memory through eight separate pathways "
                            "called channels. Putting one 16 GB module on every "
                            "channel gives a two-processor server 256 GB in total and "
                            "keeps all the pathways in use. That matters because the "
                            "speed at which data can flow in and out of memory "
                            "depends on how many channels are filled, and not on how "
                            "big each module is. For work that is limited by that "
                            "flow, eight small modules per processor do better than "
                            "two large ones."
                        ),
                        expert=(
                            "One per channel gives 256 GB in a two-socket box with "
                            "every channel populated. Bandwidth comes from populated "
                            "channels, not module size: eight small DIMMs per CPU "
                            "beat two big ones for throughput-bound work."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="rdimm-32gb",
                name="32 GB RDIMM",
                summary="The default building block for general builds.",
                details=(
                    L(
                        standard=(
                            "The usual choice for virtualization and general "
                            "compute: 16 modules give 512 GB, 32 give 1 TB, at the "
                            "best price per gigabyte on the sheet. Populating one "
                            "DIMM per channel (16 total) preserves full memory "
                            "speed; adding the second slot per channel raises "
                            "capacity but steps the clock down a bin."
                        ),
                        novice=(
                            "The module most servers are built from, for virtual "
                            "machines and for general work. Sixteen of them give 512 "
                            "GB and thirty-two give 1 TB, and this size costs the "
                            "least per gigabyte of anything on the list. There is a "
                            "trade-off in how many you fit. Each of the memory "
                            "pathways (channels) has two slots. With one module on "
                            "each channel, sixteen in all, the memory runs at its "
                            "full speed. Filling the second slot on each channel "
                            "gives you more memory, but all of it then runs one speed "
                            "grade slower."
                        ),
                        expert=(
                            "Default for virtualization and general compute: 16 give "
                            "512 GB, 32 give 1 TB, best price per gigabyte. One DIMM "
                            "per channel (16) keeps full speed; two per channel steps "
                            "the clock down a bin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="rdimm-64gb",
                name="64 GB RDIMM",
                summary="Dense capacity without touching 2 DIMMs per channel.",
                details=(
                    L(
                        standard=(
                            "1 TB from just 16 modules — full speed, and 16 empty "
                            "slots left for growth. The go-to for in-memory "
                            "databases and memory-hungry VM hosts that will expand "
                            "over the server's life."
                        ),
                        novice=(
                            "With these, sixteen modules are enough for 1 TB of "
                            "memory. That is one module on each memory pathway, so "
                            "the memory runs at full speed, and sixteen slots stay "
                            "empty for adding more later. This is the usual choice "
                            "for databases that keep all their data in memory, and "
                            "for servers running many memory-hungry virtual machines "
                            "that are expected to grow during the years the server is "
                            "in service."
                        ),
                        expert=(
                            "1 TB from 16 modules at full speed with 16 slots free. "
                            "The go-to for in-memory databases and VM hosts that will "
                            "grow."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="rdimm-128gb",
                name="128 GB RDIMM",
                summary="Big-memory tier: 4 TB fully populated.",
                details=(
                    L(
                        standard=(
                            "For SAP HANA-class in-memory workloads. 32 of these "
                            "reach 4 TB; 256 GB modules exist for the full 8 TB "
                            "ceiling but at a steep price premium per gigabyte — "
                            "capacities this size are bought because the workload "
                            "demands one box, not because they are economical."
                        ),
                        novice=(
                            "Modules for the largest memory jobs, such as SAP HANA, a "
                            "business database that holds everything in memory. "
                            "Thirty-two of these give 4 TB. Modules of 256 GB also "
                            "exist and take the server to its limit of 8 TB, but each "
                            "gigabyte costs far more at that size. Nobody buys this "
                            "much memory because it is good value. They buy it "
                            "because the job has to run inside a single server and "
                            "nothing smaller will hold it."
                        ),
                        expert=(
                            "SAP HANA-class in-memory workloads. 32 reach 4 TB; 256 "
                            "GB modules reach the 8 TB ceiling at a steep "
                            "per-gigabyte premium. Bought because the workload needs "
                            "one box."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-chassis",
        name="Drive bay configuration",
        blurb=(
            "The R760 chassis is ordered in one of several front-bay "
            "layouts; the backplane is factory-fitted and defines what "
            "drives the server can ever hold, so this choice is permanent."
        ),
        limits="One configuration per chassis, chosen at order time",
        region_ids=["backplane"],
        options=[
            CatalogOption(
                id="bay-12x35",
                name="12× 3.5″ SAS/SATA",
                summary="Big spinning disks for bulk capacity.",
                details=(
                    L(
                        standard=(
                            "Twelve large-form-factor bays for high-capacity hard "
                            "drives (20 TB+ each): a quarter petabyte of raw bulk "
                            "storage in 2U. The choice for backup targets and "
                            "media/object stores where capacity per dollar beats "
                            "IOPS."
                        ),
                        novice=(
                            "Twelve slots for the large 3.5-inch size of drive. That "
                            "is the size of high-capacity hard disks, the kind with "
                            "spinning platters, which now hold 20 TB or more each. "
                            "Twelve of them put about a quarter of a petabyte of "
                            "plain storage space into one server two rack units tall. "
                            "Choose this layout for storing backups, or for large "
                            "collections of media and files, where getting the most "
                            "space for the money matters more than how many small "
                            "reads and writes the drives can do each second (a figure "
                            "called IOPS)."
                        ),
                        expert=(
                            "Twelve LFF bays for 20 TB+ hard drives: a quarter "
                            "petabyte raw in 2U. For backup targets and media or "
                            "object stores where capacity per dollar beats IOPS."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bay-8x25",
                name="8× 2.5″",
                summary="Entry small-form-factor layout.",
                details=(
                    "Eight hot-swap 2.5-inch bays — plenty when the server "
                    "computes more than it stores, or when the real data "
                    "lives on a SAN or NAS elsewhere."
                ),
            ),
            CatalogOption(
                id="bay-16x25",
                name="16× 2.5″ (+2 rear)",
                summary="Balanced bays with optional rear pair.",
                details=(
                    L(
                        standard=(
                            "Sixteen front bays with room for two more at the rear "
                            "— the rear pair is handy as a dedicated mirrored pair "
                            "for logs or metadata, physically separate from the "
                            "data set."
                        ),
                        novice=(
                            "Sixteen drive slots at the front, with space for two "
                            "more at the back of the server. The back pair is useful "
                            "as a separate set of two drives that hold identical "
                            "copies of each other (a mirrored pair). Administrators "
                            "often put a database's log, or the index that describes "
                            "where data is, on a pair like that, so it sits on "
                            "different physical drives from the main data."
                        ),
                        expert=(
                            "Sixteen front bays plus two rear. The rear pair suits a "
                            "dedicated mirror for logs or metadata, physically "
                            "separate from the data set."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bay-24x25",
                name="24× 2.5″ NVMe/SAS/SATA",
                summary="Maximum small-form-factor density (as pictured).",
                details=(
                    L(
                        standard=(
                            "The fully loaded front: 24 hot-swap bays, mixable "
                            "between NVMe (drives on PCIe lanes straight to the "
                            "CPUs) and SAS/SATA through the PERC controller. The "
                            "layout shown in this app's chassis view, and the "
                            "basis of software-defined storage builds like vSAN."
                        ),
                        novice=(
                            "The fullest front the server can have: 24 slots for "
                            "2.5-inch drives, each of which can be pulled out and "
                            "replaced while the server runs. The slots can hold a "
                            "mixture of drive types. NVMe drives connect straight to "
                            "the processors over fast PCIe wiring. SAS and SATA "
                            "drives connect through Dell's storage controller card, "
                            "the PERC. This is the layout drawn in this app's view of "
                            "the chassis. It is also the starting point for "
                            "software-defined storage such as vSAN, where software "
                            "running across several servers pools their drives into "
                            "one store."
                        ),
                        expert=(
                            "24 hot-swap bays, mixable between NVMe on CPU PCIe lanes "
                            "and SAS/SATA behind the PERC. The layout in this app's "
                            "chassis view and the basis of software-defined storage "
                            "builds like vSAN."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bay-16xe3s",
                name="16× EDSFF E3.S NVMe",
                summary="All-flash, direct to the CPUs — no RAID card.",
                details=(
                    L(
                        standard=(
                            "EDSFF E3.S is the ruler-style flash form factor "
                            "designed for NVMe rather than adapted from disks: "
                            "better cooling, denser packing. In the direct-attach "
                            "layout all sixteen ride CPU PCIe Gen5 lanes with no "
                            "controller in the path — lowest latency, with "
                            "redundancy handled in software instead of a PERC."
                        ),
                        novice=(
                            "EDSFF E3.S is a newer shape of flash drive, long and "
                            "thin like a ruler. Older flash drives copied the shape "
                            "of hard disks. This one was designed for flash from the "
                            "start, so it cools better and packs more closely. In "
                            "this layout all sixteen drives are wired straight to the "
                            "processors over the newest and fastest version of the "
                            "PCIe connection, Gen5, with no storage controller card "
                            "in between. That gives the shortest possible delay on "
                            "each read and write. The price is that protection "
                            "against a drive failing has to be done by software, "
                            "because there is no PERC card to do it."
                        ),
                        expert=(
                            "EDSFF E3.S: flash-native ruler form factor, better "
                            "cooled and denser. Direct-attach puts all sixteen on CPU "
                            "PCIe Gen5 lanes with no controller in the path: lowest "
                            "latency, redundancy in software."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb=(
            "What goes in the bays. The split that matters: NVMe rides "
            "PCIe lanes directly for latency; SAS/SATA go through the PERC "
            "controller for hardware RAID."
        ),
        limits="Must match the ordered backplane; mixable within it",
        region_ids=["backplane"],
        options=[
            CatalogOption(
                id="nvme-u2-gen4",
                name="NVMe U.2 SSD (Gen4)",
                summary="The performance tier: flash on PCIe lanes.",
                details=(
                    L(
                        standard=(
                            "U.2 is "
                            + term("U.2", "the 2.5-inch hot-swap package for NVMe flash")
                            + " — up to 15.36 TB per drive, hundreds of thousands of "
                            "IOPS, latency in microseconds. The R760's U.2 bays run at "
                            "PCIe Gen4; Gen5 drive bandwidth comes with the E3.S "
                            "chassis. The default for databases and any "
                            "software-defined storage tier."
                        ),
                        novice=(
                            "U.2 is the name for a flash drive in the familiar "
                            "2.5-inch case that speaks NVMe, the fast connection that "
                            "goes straight to the processors, and that can be swapped "
                            "while the server runs. One drive holds up to 15.36 TB, "
                            "can do hundreds of thousands of small reads and writes "
                            "each second, and answers in millionths of a second. In "
                            "the R760 these slots run at the Gen4 speed of PCIe. The "
                            "faster Gen5 speed is available only in the chassis built "
                            "for E3.S drives. This is the normal choice for databases "
                            "and for any storage that is pooled by software."
                        ),
                        expert=(
                            "2.5-inch hot-swap NVMe: up to 15.36 TB, hundreds of "
                            "thousands of IOPS, microsecond latency. R760 U.2 bays "
                            "run PCIe Gen4; Gen5 comes with the E3.S chassis. Default "
                            "for databases and software-defined storage."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sas-ssd",
                name="SAS SSD (24 Gb/s)",
                summary="Flash behind the RAID controller.",
                details=(
                    L(
                        standard=(
                            "Solid-state, but on the SAS bus through the PERC — "
                            "slower than NVMe, in exchange for battery-backed "
                            "hardware RAID and dual-port paths. The conservative "
                            "choice where the operational model is 'RAID card "
                            "manages the disks'."
                        ),
                        novice=(
                            "A flash drive, with no moving parts, that connects the "
                            "older way: over a link called SAS and through Dell's "
                            "storage controller card, the PERC. That makes it slower "
                            "than NVMe. What you get in return is the controller's "
                            "protection, which joins drives so the loss of one loses "
                            "no data (hardware RAID) and keeps recent writes safe on "
                            "battery power. Each drive also has two connections, so "
                            "there is a second path if one fails. It is the cautious "
                            "choice for teams whose way of working is that the RAID "
                            "card looks after the disks."
                        ),
                        expert=(
                            "Flash on the SAS bus behind the PERC: slower than NVMe, "
                            "in exchange for battery-backed hardware RAID and "
                            "dual-port paths. For the 'RAID card manages the disks' "
                            "operational model."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sas-10k",
                name="2.4 TB 10K SAS HDD",
                summary="Legacy fast spinning disk.",
                details=(
                    L(
                        standard=(
                            "10 000-RPM enterprise disks — the performance tier "
                            "before flash. Still ordered to extend existing arrays "
                            "or meet like-for-like replacement policies; new "
                            "designs almost always favor SSDs."
                        ),
                        novice=(
                            "A hard disk whose platters spin 10,000 times a minute. "
                            "Before flash drives took over, disks like this were the "
                            "fast option in a server. People still order them for two "
                            "reasons: to add to a set of matching disks they already "
                            "have, or because their rules say a failed part must be "
                            "replaced with the same kind. Almost every new design "
                            "uses flash drives."
                        ),
                        expert=(
                            "10,000-RPM enterprise disk, the pre-flash performance "
                            "tier. Ordered to extend existing arrays or for "
                            "like-for-like replacement; new designs favour SSDs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nlsas-20tb",
                name="20 TB NL-SAS HDD",
                summary="Maximum capacity per bay.",
                details=(
                    L(
                        standard=(
                            "Near-line SAS: 7200-RPM high-capacity mechanics with "
                            "a SAS interface. Slow per drive but unbeatable per "
                            "terabyte — the fill for the 12× 3.5″ chassis in "
                            "backup and archive roles."
                        ),
                        novice=(
                            "A very large hard disk. \"Near-line SAS\" means it has the "
                            "mechanics of a high-capacity disk, spinning 7,200 times "
                            "a minute, with the SAS connection that servers use. Each "
                            "one is slow compared with flash, but nothing stores a "
                            "terabyte more cheaply. These are what fill the twelve "
                            "large slots of the 3.5-inch chassis when the server's "
                            "job is holding backups or keeping old data."
                        ),
                        expert=(
                            "7200-RPM high-capacity mechanics on a SAS interface. "
                            "Slow per drive, cheapest per terabyte: the fill for the "
                            "12× 3.5″ chassis in backup and archive roles."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="raid",
        name="RAID / storage controllers",
        blurb=(
            "PERC (PowerEdge RAID Controller) is Dell's hardware RAID "
            "line: it builds redundant volumes across the front drives and "
            "adds battery-backed write cache. Software-defined stacks skip "
            "it for a plain pass-through HBA."
        ),
        limits="One front controller; must match backplane and drive types",
        region_ids=["perc"],
        options=[
            CatalogOption(
                id="perc-h965i",
                name="PERC 12 H965i",
                summary="Current-generation hardware RAID, NVMe-capable.",
                details=(
                    L(
                        standard=(
                            "The PERC 12 generation can RAID NVMe drives as well "
                            "as SAS/SATA, with 8 GB of cache protected by a "
                            "battery — writes acknowledged to the OS survive a "
                            "power cut in cache. Pick it when you want classic "
                            "RAID semantics at today's drive speeds."
                        ),
                        novice=(
                            "Dell's newest storage controller card, from the "
                            "generation called PERC 12. A controller like this joins "
                            "several drives into one set that survives a drive "
                            "failing, which is what RAID means. This generation can "
                            "do that with the fast NVMe drives as well as with SAS "
                            "and SATA ones. It has 8 GB of its own memory, called "
                            "cache, protected by a battery. When the operating system "
                            "is told a write is finished, that write is safe in the "
                            "cache even if the power fails the next instant. Choose "
                            "it when you want RAID to work the way it always has, and "
                            "you want it at the speed of modern drives."
                        ),
                        expert=(
                            "PERC 12: RAIDs NVMe as well as SAS/SATA, 8 GB "
                            "battery-protected cache, so acknowledged writes survive "
                            "a power cut. Classic RAID semantics at current drive "
                            "speeds."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="perc-h755",
                name="PERC 11 H755",
                summary="Previous-gen RAID for SAS/SATA builds.",
                details=(
                    L(
                        standard=(
                            "The proven PERC 11 part: full hardware RAID for "
                            "SAS/SATA with battery-backed cache. Costs less than "
                            "the H965i and is entirely adequate when the drives "
                            "behind it are not NVMe."
                        ),
                        novice=(
                            "The storage controller from the generation before, PERC "
                            "11, and a well-proven part. It does everything a "
                            "hardware RAID card should for SAS and SATA drives: it "
                            "joins them into sets that survive a drive failing, and "
                            "it has battery-protected memory to keep recent writes "
                            "safe. It costs less than the newer H965i. If none of the "
                            "drives behind it are the fast NVMe kind, it is all the "
                            "controller the server needs."
                        ),
                        expert=(
                            "PERC 11: full hardware RAID for SAS/SATA with "
                            "battery-backed cache. Cheaper than the H965i and "
                            "adequate when nothing behind it is NVMe."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hba355i",
                name="HBA355i (pass-through)",
                summary="No RAID — drives exposed raw to the OS.",
                details=(
                    L(
                        standard=(
                            "A plain host bus adapter: every drive appears to the "
                            "OS as itself, no volumes, no cache. Exactly what "
                            "software-defined storage (vSAN, Ceph, Storage Spaces, "
                            "ZFS) wants — those stacks do their own redundancy and "
                            "a RAID card in the path only hides drive state from "
                            "them."
                        ),
                        novice=(
                            "A simple adapter that connects the drives and does "
                            "nothing more. The operating system sees each drive "
                            "exactly as it is. The adapter does not join drives into "
                            "sets and has no memory of its own. That is exactly what "
                            "software-defined storage wants. Products such as vSAN, "
                            "Ceph, Storage Spaces and ZFS protect data against drive "
                            "failure themselves, in software, and to do that they "
                            "need to see the true condition of every drive. A RAID "
                            "card in the way would only hide that from them."
                        ),
                        expert=(
                            "Plain HBA: drives exposed raw, no volumes, no cache. "
                            "What vSAN, Ceph, Storage Spaces and ZFS want; they do "
                            "their own redundancy and a RAID card only hides drive "
                            "state."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="s160",
                name="S160 software RAID",
                summary="Chipset-assisted RAID for boot-simple builds.",
                details=(
                    L(
                        standard=(
                            "RAID in firmware/driver rather than dedicated "
                            "silicon: no cache, no battery, modest performance, "
                            "minimal cost. Defensible for a small mirrored pair on "
                            "a machine whose real storage is elsewhere; most R760 "
                            "buyers who want cheap mirroring use the BOSS-N1 "
                            "instead."
                        ),
                        novice=(
                            "RAID done by the server's built-in software and a "
                            "driver, with no dedicated controller chip. It has no "
                            "cache memory and no battery, it is not fast, and it "
                            "costs almost nothing. It can be justified for one small "
                            "pair of drives holding copies of each other, in a server "
                            "whose real data is stored somewhere else. Most R760 "
                            "buyers who want an inexpensive mirrored pair choose the "
                            "BOSS-N1 boot module for that job."
                        ),
                        expert=(
                            "Firmware/driver RAID: no cache, no battery, modest "
                            "performance, minimal cost. Defensible for a small mirror "
                            "when real storage is elsewhere; most buyers use the "
                            "BOSS-N1 instead."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot device",
        blurb=(
            "Dell's answer to 'where does the OS live': a dedicated "
            "mirrored module at the rear, so data bays stay data bays."
        ),
        limits="One BOSS-N1 module (2× M.2, RAID-1)",
        region_ids=["boss"],
        options=[
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 · 2× 480 GB M.2 NVMe",
                summary="Hot-serviceable mirrored boot module.",
                details=(
                    L(
                        standard=(
                            "BOSS (Boot Optimized Storage Solution) holds two M.2 "
                            "NVMe sticks in a hardware RAID-1 mirror, slid in from "
                            "the rear. The OS or hypervisor lives here: either "
                            "stick can fail and be swapped without opening the lid "
                            "or touching the 24 data bays. Almost every serious "
                            "R760 order includes one — the alternative is burning "
                            "two front bays and PERC configuration on the boot "
                            "volume."
                        ),
                        novice=(
                            "BOSS stands for Boot Optimized Storage Solution. It is a "
                            "small module that slides in at the back of the server "
                            "and holds two M.2 drives, the flat stick-shaped kind "
                            "used in laptops. Its own controller keeps the two as "
                            "identical copies of each other (a RAID-1 mirror). The "
                            "operating system, or the hypervisor that runs virtual "
                            "machines, is installed here. Either stick can fail and "
                            "be replaced without taking the lid off the server and "
                            "without touching the 24 slots that hold data. Nearly "
                            "every serious R760 order includes one. Without it, two "
                            "of the front slots and some setup on the PERC controller "
                            "would have to be spent on the drive the server starts "
                            "from."
                        ),
                        expert=(
                            "Two M.2 NVMe sticks in a hardware RAID-1 mirror, "
                            "rear-serviceable. OS or hypervisor lives here; either "
                            "stick is swapped without opening the lid or touching the "
                            "data bays. The alternative burns two front bays and PERC "
                            "configuration on boot."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Networking",
        blurb=(
            "Primary NIC goes in the OCP 3.0 slot — a standardized "
            "mezzanine from the Open Compute Project that slides in from "
            "the rear without tools and without consuming a PCIe riser "
            "slot. Extra ports go on riser cards."
        ),
        limits="1 OCP 3.0 slot; additional NICs use riser PCIe slots",
        region_ids=["ocp", "riser1", "riser2"],
        options=[
            CatalogOption(
                id="ocp-broadcom-1gbe",
                name="Broadcom quad-port 1 GbE (OCP)",
                summary="Basic connectivity for management-heavy roles.",
                details=(
                    L(
                        standard=(
                            "Four gigabit ports — enough for services that talk "
                            "little (domain controllers, small appliances) or for "
                            "out-of-band segregation of management traffic. "
                            "Costs almost nothing and leaves the risers free."
                        ),
                        novice=(
                            "A network card with four ports, each carrying one "
                            "gigabit per second. That is enough for servers that do "
                            "not send much over the network, such as the ones that "
                            "check logins (domain controllers) or small "
                            "single-purpose machines. It is also useful for keeping "
                            "the traffic that manages the servers on its own separate "
                            "network. It costs very little and leaves the server's "
                            "other card slots, on the risers, free."
                        ),
                        expert=(
                            "Four 1 GbE ports: enough for low-traffic roles (domain "
                            "controllers, small appliances) or segregated management "
                            "traffic. Near-zero cost, risers left free."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ocp-intel-10gbe",
                name="Intel quad-port 10 GbE (OCP)",
                summary="The general-purpose standard.",
                details=(
                    L(
                        standard=(
                            "Four 10 GbE ports covers most enterprise roles: VM "
                            "traffic, backup windows, storage replication. SFP+ "
                            "and Base-T variants exist — match your top-of-rack "
                            "switches."
                        ),
                        novice=(
                            "A network card with four ports of ten gigabits per "
                            "second each. That covers most jobs in a company: traffic "
                            "to and from virtual machines, the nightly backup, and "
                            "copying storage to another site. The card comes in two "
                            "versions. One, called SFP+, takes plug-in modules for "
                            "fibre or short copper cables. The other, called Base-T, "
                            "takes ordinary network cable. Pick the one that matches "
                            "the network switches at the top of your rack."
                        ),
                        expert=(
                            "Four 10 GbE ports cover most enterprise roles: VM "
                            "traffic, backup windows, replication. SFP+ and Base-T "
                            "variants; match the top-of-rack switches."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ocp-broadcom-25gbe",
                name="Broadcom dual-port 25 GbE (OCP)",
                summary="Virtualization-cluster mainstay.",
                details=(
                    L(
                        standard=(
                            "25 GbE is the current per-lane sweet spot in the "
                            "datacenter: one lane of the same signaling 100 GbE "
                            "uses, so switch ports are cheap. Two ports, bonded, "
                            "carry VM, storage (vSAN/NFS), and migration traffic "
                            "for a typical cluster node."
                        ),
                        novice=(
                            "A network card with two ports of 25 gigabits per second "
                            "each. In data centres today that speed is the best "
                            "value. A 100-gigabit link is made of four lanes of the "
                            "same kind of signal, and a 25-gigabit link is just one "
                            "of those lanes, so the switch ports to match are cheap. "
                            "The two ports are normally joined to work as one "
                            "(bonded). Between them they carry everything a typical "
                            "server in a cluster needs: virtual machine traffic, "
                            "storage traffic such as vSAN or NFS, and the traffic "
                            "created when a running virtual machine is moved to "
                            "another server."
                        ),
                        expert=(
                            "25 GbE is one lane of 100 GbE signaling, so switch ports "
                            "are cheap. Two bonded ports carry VM, storage (vSAN/NFS) "
                            "and migration traffic for a typical cluster node."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nvidia-connectx-100gbe",
                name="NVIDIA ConnectX-6 100 GbE (PCIe)",
                summary="High-bandwidth fabric for GPU and storage nodes.",
                details=(
                    L(
                        standard=(
                            "A riser-slot card with RDMA (remote direct memory "
                            "access — NIC-to-NIC transfers that bypass the CPU), "
                            "which GPU clusters and NVMe-over-Fabrics storage "
                            "depend on. Pair with the OCP slot for management "
                            "networks so the 100 GbE ports stay dedicated to data."
                        ),
                        novice=(
                            "A network card that goes in one of the riser slots and "
                            "carries 100 gigabits per second. Its important feature "
                            "is RDMA, remote direct memory access. With RDMA the "
                            "network cards in two servers move data directly between "
                            "the servers' memories, and the processors are not "
                            "involved in each transfer. Clusters of graphics "
                            "processors depend on that. So does storage that reaches "
                            "NVMe drives over the network (NVMe-over-Fabrics). Use "
                            "the server's built-in OCP slot for the management "
                            "network, so that the 100-gigabit ports carry nothing but "
                            "data."
                        ),
                        expert=(
                            "Riser-slot card with RDMA, which GPU clusters and "
                            "NVMe-over-Fabrics depend on. Keep management networks on "
                            "the OCP slot so the 100 GbE ports stay dedicated to "
                            "data."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPUs & accelerators",
        blurb=(
            "The riser slots take datacenter GPUs — passively cooled "
            "cards that rely entirely on the chassis fan wall for airflow."
        ),
        limits=(
            "Up to 2 double-wide 350 W cards, or up to 6 single-wide 75 W "
            "cards; "
            "requires high-performance fans and PSUs sized for the draw"
        ),
        region_ids=["riser1", "riser2"],
        options=[
            CatalogOption(
                id="gpu-l4",
                name="NVIDIA L4 · 24 GB (single-wide, 72 W)",
                summary="Light inference and video at minimal power.",
                details=(
                    L(
                        standard=(
                            "A low-profile 72 W card needing no extra power "
                            "cables. The chassis takes up to six single-wide "
                            "75 W cards; Dell's current GPU matrix qualifies up to "
                            "four L4s in one R760. Right-sized for "
                            "video transcode, virtual desktop graphics, and "
                            "modest ML inference — the 'sprinkle some GPU on it' "
                            "option."
                        ),
                        novice=(
                            "A small graphics processor card that uses 72 watts and "
                            "takes all of its power from the slot, so it needs no "
                            "extra power cables. The chassis has room for up to six "
                            "cards of this width at up to 75 watts each. Dell's "
                            "current list of approved combinations allows up to four "
                            "L4 cards in one R760. It is the right size for "
                            "converting video from one format to another, for giving "
                            "graphics to virtual desktops, and for running modest "
                            "machine-learning models. Think of it as the way to add a "
                            "little graphics processing to an ordinary server."
                        ),
                        expert=(
                            "Low-profile, 72 W, no auxiliary power. Chassis takes six "
                            "single-wide 75 W cards; Dell's GPU matrix qualifies up "
                            "to four L4s. For transcode, VDI graphics and modest "
                            "inference."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpu-l40s",
                name="NVIDIA L40S · 48 GB (double-wide, 350 W)",
                summary="The versatile inference/graphics workhorse.",
                details=(
                    L(
                        standard=(
                            "Ada Lovelace silicon with 48 GB — strong for LLM "
                            "inference, fine-tuning, rendering, and virtual "
                            "workstations. Two fit an R760; at 350 W each they "
                            "push the build to high-performance fans and 2400 W+ "
                            "power supplies."
                        ),
                        novice=(
                            "A large graphics processor card with 48 GB of its own "
                            "memory, from the NVIDIA generation called Ada Lovelace. "
                            "It is strong at running large language models, at "
                            "adjusting an existing model with your own data "
                            "(fine-tuning), at rendering images, and at powering "
                            "virtual workstations. It is twice the width of an "
                            "ordinary card, and two fit in an R760. Each one uses 350 "
                            "watts. That is enough to force two other choices: the "
                            "server must have the high-performance fans, and power "
                            "supplies of 2400 watts or more."
                        ),
                        expert=(
                            "Ada Lovelace, 48 GB: LLM inference, fine-tuning, "
                            "rendering, virtual workstations. Two fit; at 350 W each "
                            "they force high-performance fans and 2400 W+ PSUs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpu-a16",
                name="NVIDIA A16 · 64 GB (double-wide, 250 W)",
                summary="Virtual-desktop card: four GPUs on one board.",
                details=(
                    L(
                        standard=(
                            "Four Ampere GPUs with 16 GB each on a single "
                            "double-wide card, built to slice into many virtual "
                            "desktop sessions rather than to run one big model. Two "
                            "fit an R760. Hopper-class cards such as the H100 NVL "
                            "(up to 400 W) exceed this chassis's 350 W per-card "
                            "limit; Dell's GPU matrix places them in the GPU-dense "
                            "R760xa and the XE-series instead."
                        ),
                        novice=(
                            "One double-width card that carries four separate "
                            "graphics processors, each with 16 GB of memory, from the "
                            "NVIDIA generation called Ampere. It is built to be "
                            "divided among many people's virtual desktops. It is not "
                            "built to run one large model. Two of these cards fit in "
                            "an R760. A note on what does not fit: NVIDIA's "
                            "Hopper-class cards, such as the H100 NVL, can use up to "
                            "400 watts, and this chassis allows at most 350 watts per "
                            "card. Dell's list of approved combinations puts those "
                            "cards in the R760xa, a version of this server built to "
                            "hold more graphics processors, and in the XE series."
                        ),
                        expert=(
                            "Four 16 GB Ampere GPUs on one double-wide card, for "
                            "slicing into VDI sessions. Two fit. Hopper-class cards "
                            "(H100 NVL, up to 400 W) exceed the 350 W per-card limit "
                            "and belong in the R760xa and XE-series."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=(
            "Two hot-swap PSU bays at the rear, normally run 1+1 "
            "redundant: either unit can carry the whole load, each fed "
            "from an independent power feed."
        ),
        limits="2 bays; size for full config draw on ONE unit (redundancy)",
        region_ids=["psu1", "psu2", "pdb"],
        options=[
            CatalogOption(
                id="psu-800w",
                name="800 W Platinum",
                summary="Entry sizing for CPU-only builds.",
                details=(
                    L(
                        standard=(
                            "Covers modest dual-socket configurations without "
                            "GPUs. 80 PLUS Platinum means about 94% efficiency at "
                            "half load, Titanium about 96% — at datacenter scale "
                            "the efficiency class is a real line item on the power "
                            "bill."
                        ),
                        novice=(
                            "The smallest sensible power supply, enough for a modest "
                            "server with two processors and no graphics cards. The "
                            "word Platinum is an efficiency grade from a scheme "
                            "called 80 PLUS. A Platinum supply turns about 94% of the "
                            "electricity it takes in into power the server can use "
                            "when it is working at half its rating, and the rest "
                            "becomes heat. The next grade, Titanium, manages about "
                            "96%. Two percentage points sounds small. Across a whole "
                            "data centre it is a visible line on the electricity "
                            "bill."
                        ),
                        expert=(
                            "Modest dual-socket builds without GPUs. 80 PLUS Platinum "
                            "is about 94% efficient at half load, Titanium about 96%; "
                            "at datacenter scale the class is a real line item."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-1400w",
                name="1400 W Platinum",
                summary="The common choice for loaded two-socket builds.",
                details=(
                    L(
                        standard=(
                            "Headroom for two high-TDP CPUs, 24 drives, and full "
                            "DIMM population with redundancy intact. The default "
                            "on most virtualization and database configurations."
                        ),
                        novice=(
                            "Enough power for two of the hungrier processors, all 24 "
                            "drives and every memory slot filled. It supplies all "
                            "that from one unit, so if the second supply or its power "
                            "feed fails the server keeps running. This is the size "
                            "fitted to most servers built for virtual machines or for "
                            "databases."
                        ),
                        expert=(
                            "Headroom for two high-TDP CPUs, 24 drives and full DIMM "
                            "population with redundancy intact. Default for "
                            "virtualization and database builds."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-2400w",
                name="2400 W Platinum",
                summary="GPU-build sizing.",
                details=(
                    L(
                        standard=(
                            "Required territory once double-wide GPUs join two "
                            "300 W+ CPUs. Note the input side: at full tilt this "
                            "draws more than a 15 A / 120 V circuit supplies — "
                            "these builds assume 200–240 V datacenter power "
                            "distribution."
                        ),
                        novice=(
                            "The size you need once double-width graphics cards are "
                            "added to two processors of 300 watts or more. Pay "
                            "attention to what it plugs into. Working flat out, this "
                            "supply takes more electricity than an ordinary 120 volt, "
                            "15 amp wall circuit can deliver. A server built this way "
                            "assumes the higher-voltage supply, 200 to 240 volts, "
                            "that data centres distribute to their racks."
                        ),
                        expert=(
                            "Needed once double-wide GPUs join two 300 W+ CPUs. At "
                            "full load it exceeds a 15 A / 120 V circuit; assumes "
                            "200–240 V distribution."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-2800w",
                name="2800 W Titanium",
                summary="Dual 350 W GPUs plus everything else.",
                details=(
                    L(
                        standard=(
                            "The top of the usual range (200–240 V input only; a "
                            "3200 W unit exists for 277 VAC feeds), for the "
                            "heaviest accelerator configurations while preserving "
                            "1+1 redundancy. At "
                            "this level rack power budgeting, not the server, is "
                            "usually the binding constraint."
                        ),
                        novice=(
                            "The largest supply normally fitted. It works only on 200 "
                            "to 240 volt power. A 3200 watt unit also exists for "
                            "sites that supply 277 volts. This size is for servers "
                            "with the heaviest sets of accelerator cards, and it lets "
                            "either one of the two supplies still carry the whole "
                            "server alone. When a single server draws this much, the "
                            "limit you run into first is usually how much power the "
                            "rack is allowed, and not anything about the server."
                        ),
                        expert=(
                            "Top of the usual range (200–240 V only; a 3200 W unit "
                            "exists for 277 VAC), for the heaviest accelerator builds "
                            "with 1+1 intact. Here rack power budget is usually the "
                            "binding constraint."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            "Six hot-swap fan modules form a wall behind the drives, "
            "pulling air front-to-rear; iDRAC sets speeds from dozens of "
            "thermal sensors. The fan grade must match the config's heat."
        ),
        limits="6 fan slots; grade dictated by CPU TDP and GPU count",
        region_ids=[f"fan-{i}" for i in range(6)],
        options=[
            CatalogOption(
                id="fans-standard",
                name="Standard fans",
                summary="Quietest and cheapest; CPU-only builds.",
                details=(
                    L(
                        standard=(
                            "Sufficient for mainstream processors and no "
                            "accelerators. Lowest acoustic and power overhead — "
                            "fans are themselves a measurable share of a server's "
                            "idle draw."
                        ),
                        novice=(
                            "The ordinary fans. They are enough for mainstream "
                            "processors when the server has no accelerator cards. "
                            "They are also the quietest choice and use the least "
                            "electricity. That second point matters more than it "
                            "sounds, because the fans account for a noticeable part "
                            "of the power a server uses when it is doing nothing."
                        ),
                        expert=(
                            "Sufficient for mainstream CPUs with no accelerators. "
                            "Lowest acoustic and power overhead; fans are a "
                            "measurable share of idle draw."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="fans-hpr-gold",
                name="High-performance (Gold) fans",
                summary="Mandatory for GPUs and 350 W processors.",
                details=(
                    L(
                        standard=(
                            "Higher static pressure to force air through dense "
                            "heatsinks and passively cooled GPU cards. Dell's "
                            "configurator adds these automatically once the "
                            "thermal load demands them; they are louder and "
                            "hungrier, which is the price of air-cooling 1 kW+ "
                            "of silicon in 2U."
                        ),
                        novice=(
                            "Stronger fans that push harder. They are needed to force "
                            "air through tightly packed cooling fins and through "
                            "graphics cards that have no fans of their own. You do "
                            "not have to remember to order them. Dell's ordering "
                            "system adds them as soon as the parts you have chosen "
                            "produce enough heat to need them. They are louder and "
                            "use more power. That is the cost of cooling more than a "
                            "kilowatt of chips with air alone, in a case only two "
                            "rack units tall."
                        ),
                        expert=(
                            "Higher static pressure for dense heatsinks and passive "
                            "GPU cards. Added automatically by the configurator when "
                            "thermal load demands; louder and hungrier, the price of "
                            "air-cooling 1 kW+ in 2U."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct Liquid Cooling (DLC)",
                summary="Cold plates on the CPUs for top-TDP parts.",
                details=(
                    L(
                        standard=(
                            "Coolant loops to cold plates on each processor, "
                            "removing most CPU heat without airflow. Requires "
                            "rack-level plumbing (manifolds, coolant distribution "
                            "units) — a facility decision, not just a server "
                            "option — but cuts fan power sharply and keeps "
                            "350 W parts at full boost in warm datacenters."
                        ),
                        novice=(
                            "Cooling with liquid. A metal plate, called a cold plate, "
                            "sits on each processor, and coolant flows through it and "
                            "carries most of the processor's heat away without "
                            "needing air to do it. This cannot be decided for one "
                            "server alone. The rack needs pipes to share out the "
                            "coolant (manifolds) and the building needs units to "
                            "circulate it (coolant distribution units), so it is a "
                            "decision about the facility. What it buys is a large cut "
                            "in the power the fans use. It also lets the 350 watt "
                            "processors keep running at their top speed in a warm "
                            "data centre."
                        ),
                        expert=(
                            "Cold plates on each CPU remove most CPU heat without "
                            "airflow. Needs rack manifolds and CDUs, so it is a "
                            "facility decision; cuts fan power sharply and keeps 350 "
                            "W parts at full boost in warm rooms."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Systems management",
        blurb=(
            "iDRAC9 — the always-on management controller — is on every "
            "R760; the license tier sets which of its capabilities are "
            "unlocked. Fleet tooling (OpenManage) builds on it."
        ),
        limits="One iDRAC9, always present; tier is a license key",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac-basic",
                name="iDRAC9 Basic",
                summary="The floor on Dell's smaller servers, not on this one.",
                details=(
                    L(
                        standard=(
                            "The no-cost tier: web UI, Redfish API, hardware "
                            "inventory, health sensors, logs, and remote power "
                            "on/off. Dell makes it the default only on its 100–500 "
                            "series rack and tower servers; a 600-series-and-up "
                            "machine like the R760 starts at Express, so Basic is "
                            "listed here for orientation."
                        ),
                        novice=(
                            "The level that costs nothing. iDRAC is the small "
                            "management computer built into the server, and a licence "
                            "decides which of its features are switched on. Basic "
                            "gives a web page for managing the server, a way for "
                            "programs to do the same (the Redfish API), a list of the "
                            "hardware fitted, health readings, logs, and switching "
                            "the server on and off from a distance. Dell makes Basic "
                            "the starting level only on its smaller servers, the 100 "
                            "to 500 series of rack and tower models. A server from "
                            "the 600 series or above, such as the R760, starts one "
                            "level up at Express. Basic is shown here so the whole "
                            "ladder makes sense."
                        ),
                        expert=(
                            "No-cost tier: web UI, Redfish, inventory, health "
                            "sensors, logs, remote power. Default only on 100–500 "
                            "series servers; the R760 starts at Express, so this is "
                            "listed for orientation."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="idrac-express",
                name="iDRAC9 Express",
                summary="The R760's included baseline.",
                details=(
                    L(
                        standard=(
                            "What every R760 ships with: full web UI, scriptable "
                            "Redfish REST API, remote RACADM command line, and "
                            "firmware updates. No remote console or virtual media "
                            "— those arrive with Enterprise."
                        ),
                        novice=(
                            "The level every R760 comes with. It gives the full web "
                            "page for managing the server, the Redfish interface that "
                            "scripts and programs can call, a command-line tool "
                            "called RACADM that works from another machine, and the "
                            "ability to update the server's built-in software "
                            "(firmware). Two things are missing at this level. You "
                            "cannot see the server's screen from a distance, and you "
                            "cannot make a file on your own computer appear to the "
                            "server as a disc. Both come with Enterprise."
                        ),
                        expert=(
                            "Included on every R760: full web UI, Redfish REST API, "
                            "remote RACADM, firmware updates. No remote console or "
                            "virtual media; those need Enterprise."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="idrac-enterprise",
                name="iDRAC9 Enterprise",
                summary="Remote console and virtual media — no crash cart.",
                details=(
                    L(
                        standard=(
                            "Adds the HTML5 remote console (screen, keyboard, "
                            "mouse as if standing at the machine) and virtual "
                            "media (mount an ISO over the network and install an "
                            "OS from your desk). The feature that makes truly "
                            "remote datacenters practical; most fleets license it "
                            "on everything."
                        ),
                        novice=(
                            "This level adds two features. The first is a remote "
                            "console that runs in a web browser. It shows the "
                            "server's screen and passes on your keyboard and mouse, "
                            "as if you were standing in front of the machine. The "
                            "second is virtual media. It lets you take a disc image "
                            "(an ISO file) on your own computer and make it appear to "
                            "the server as a disc, so you can install an operating "
                            "system from your desk. Together these are what make it "
                            "practical to run a data centre that nobody visits. Most "
                            "organizations buy this licence for every server they "
                            "own."
                        ),
                        expert=(
                            "Adds the HTML5 remote console and virtual media (mount "
                            "an ISO over the network). What makes lights-out "
                            "datacenters practical; most fleets license it "
                            "everywhere."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="idrac-datacenter",
                name="iDRAC9 Datacenter",
                summary="Deep telemetry streaming for large fleets.",
                details=(
                    L(
                        standard=(
                            "Everything in Enterprise plus high-frequency "
                            "telemetry streaming (power, thermals, per-component "
                            "metrics pushed to analytics pipelines), automatic "
                            "certificate management, and idle-server detection. "
                            "Aimed at operators running thousands of nodes."
                        ),
                        novice=(
                            "Everything in Enterprise, plus three things for very "
                            "large sites. The server sends out a constant, detailed "
                            "stream of measurements (power, temperatures, and figures "
                            "for each part) to the systems that analyse them. Its "
                            "security certificates are managed automatically. And it "
                            "can spot servers that are switched on but doing nothing. "
                            "This level is meant for organizations that run thousands "
                            "of servers."
                        ),
                        expert=(
                            "Enterprise plus high-frequency telemetry streaming, "
                            "automatic certificate management and idle-server "
                            "detection. For operators of thousands of nodes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack & chassis hardware",
        blurb=(
            "The parts between the server and the rack — ordered with the "
            "system so the rails match the chassis."
        ),
        limits="Per-chassis accessories",
        region_ids=[],
        options=[
            CatalogOption(
                id="readyrails",
                name="ReadyRails sliding rails",
                summary="Tool-less rails; slide the server out live.",
                details=(
                    L(
                        standard=(
                            "Snap into square-hole racks without tools and let "
                            "the running server slide forward for lid-off service "
                            "— which is how the fans, DIMMs, and risers in this "
                            "app's chassis view are actually reached."
                        ),
                        novice=(
                            "The rails that hold the server in the rack. They snap "
                            "into a rack's square mounting holes with no tools. They "
                            "also slide, so a server that is still running can be "
                            "pulled forward out of the rack and its lid taken off. "
                            "That is how a technician actually reaches the fans, "
                            "memory modules and risers shown in this app's view of "
                            "the chassis."
                        ),
                        expert=(
                            "Tool-less in square-hole racks; the running server "
                            "slides forward for lid-off service, which is how the "
                            "fans, DIMMs and risers are reached."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cable-arm",
                name="Cable management arm",
                summary="Keeps cabling attached while the server slides.",
                details=(
                    L(
                        standard=(
                            "A folding arm that carries power and network cables "
                            "behind the chassis, so sliding the server out on its "
                            "rails doesn't unplug it. Slightly restricts rear "
                            "airflow — dense GPU builds sometimes omit it and "
                            "accept unplugging instead."
                        ),
                        novice=(
                            "A hinged arm fixed behind the server that holds its "
                            "power and network cables. It unfolds as the server "
                            "slides forward on its rails, so the cables stay plugged "
                            "in. It has one drawback: it gets in the way of some of "
                            "the air leaving the back of the server. Servers packed "
                            "with graphics cards are sometimes installed without it "
                            "for that reason, and their owners accept unplugging the "
                            "cables whenever the server has to be pulled out."
                        ),
                        expert=(
                            "Folding arm carrying power and network cables so sliding "
                            "the server out does not unplug it. Slightly restricts "
                            "rear airflow; dense GPU builds sometimes omit it."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bezel",
                name="Locking bezel",
                summary="Front cover: dust filter plus physical lock.",
                details=(
                    L(
                        standard=(
                            "Clips over the drive bays with a key lock — 24 "
                            "hot-swap drives are otherwise removable by anyone "
                            "who can touch the rack. Includes a status LED "
                            "pass-through and, on some models, a dust filter."
                        ),
                        novice=(
                            "A cover that clips over the front of the server and "
                            "locks with a key. Without it, any person who can reach "
                            "the rack can pull out any of the 24 drives, because they "
                            "are designed to be removed while the server runs. The "
                            "cover lets the server's status light show through it. On "
                            "some models it also holds a filter that keeps dust out."
                        ),
                        expert=(
                            "Key-locked front cover; without it 24 hot-swap drives "
                            "are removable by anyone at the rack. Status LED "
                            "pass-through and, on some models, a dust filter."
                        ),
                    )
                ),
            ),
        ],
    ),
]
