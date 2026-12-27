"""The components-and-options menu for a PowerMax array.

Like the chassis anatomy, the catalog is data, not code. ``region_ids`` tie
each category to the floorplan regions it slots into, so the UI can light up
"where it lives". ``details`` are written for a technically skilled reader who
is new to enterprise storage — Dell jargon (DME, SRDF, SnapVX, FICON,
zHyperlink, memory config) is spelled out on first use. Figures follow Dell's
PowerMax 2500/8500 spec sheet; treat them as product-literature numbers, not
benchmarks.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="array-family",
        name="Array family",
        blurb=L(
            standard=(
                "PowerMax comes in two models built from the same modular parts. "
                "The difference is how far each scales out — how many node pairs, "
                "how many drives, how much cache — and whether the fabric is a "
                "direct link or a redundant mesh."
            ),
            novice=(
                "PowerMax is a large storage system, and it comes in two "
                "models made from the same building blocks. They differ in how "
                "big each can grow: how many pairs of controllers, how many "
                "drives and how much memory. They also differ in how the parts "
                "are wired together inside, with one direct link in the "
                "smaller model and a doubled web of links in the larger."
            ),
            expert=(
                "Two models from one set of modules. They differ in scale-out "
                "ceiling (node pairs, drives, cache) and fabric topology "
                "(direct or dual redundant)."
            ),
        ),
        limits="One family per array; both run PowerMaxOS 10",
        region_ids=["cpu-a", "cpu-b"],
        options=[
            CatalogOption(
                id="family-2500",
                name="PowerMax 2500",
                summary="Single-cabinet array: 1–2 node pairs, up to 8 PBe.",
                details=L(
                    standard=(
                        "The smaller model, and a single-floor-tile system — "
                        "everything fits in one cabinet. Scales from one to two "
                        "node pairs (up to 96 drives) and up to 8 PBe (petabytes "
                        "effective, after data reduction). The two nodes of a pair "
                        "connect over a direct InfiniBand fabric link. Same "
                        "PowerMaxOS 10, same data services, same six-nines "
                        "availability design target as the 8500 — the ceiling is scale, not "
                        "capability. Dell positions it as up to seven times the "
                        "capacity of the previous generation in half the footprint."
                    ),
                    novice=(
                        "The smaller model. Everything fits in one cabinet, "
                        "standing on a single floor tile of a data centre. It "
                        "has one or two pairs of controllers and up to 96 "
                        "drives. Dell quotes its capacity as 8 PBe, meaning "
                        "petabytes effective: the amount of data it can hold "
                        "after the system has squeezed out repeats and "
                        "compressed what is left. It runs the same software, "
                        "offers the same features and is designed to the same "
                        "availability target as the larger model. What it "
                        "lacks is size, not ability."
                    ),
                    expert=(
                        "Single bay, one floor tile: 1 to 2 node pairs, up to "
                        "96 drives, 8 PBe, direct InfiniBand link within the "
                        "pair. Same PowerMaxOS 10, data services and six-nines "
                        "design target as the 8500. Dell: up to 7x the prior "
                        "generation's capacity in half the footprint."
                    ),
                ),
            ),
            CatalogOption(
                id="family-8500",
                name="PowerMax 8500",
                summary="Scale-out flagship: up to 8 node pairs, 18 PBe.",
                details=L(
                    standard=(
                        "The flagship for massive consolidation. Scales to eight "
                        "node pairs (up to 384 drives) and 18 PBe, with the node "
                        "pairs joined by a dual redundant InfiniBand fabric so any "
                        "director reaches any drive with no single fabric to lose. "
                        "System-bay dispersion lets cabinets sit up to 25 m apart "
                        "to work around data-center floor loading. This is the tier "
                        "for the largest mixed open-systems-plus-mainframe estates "
                        "and for Dell's Cyber Recovery vault service."
                    ),
                    novice=(
                        "The larger model, for bringing a great deal of "
                        "storage together in one system. It grows to eight "
                        "pairs of controllers and 384 drives. The pairs are "
                        "joined by two separate internal networks, so any "
                        "controller can reach any drive and losing one network "
                        "cuts nothing off. Its cabinets do not have to stand "
                        "side by side. They can be up to 25 metres apart, "
                        "which helps when a data centre's floor cannot bear "
                        "the weight in one place. This is the model for the "
                        "largest sites that run both ordinary servers and a "
                        "mainframe, and for Dell's isolated recovery vault "
                        "service."
                    ),
                    expert=(
                        "Up to 8 node pairs, 384 drives, 18 PBe, on a dual "
                        "redundant InfiniBand fabric: any director to any "
                        "drive, no single fabric to lose. Bay dispersion to 25 "
                        "m for floor loading. The tier for large mixed "
                        "open-plus-mainframe estates and Cyber Recovery for "
                        "PowerMax."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="node-pairs",
        name="Node pairs (scale-out)",
        blurb=L(
            standard=(
                "The node pair is PowerMax's unit of compute: "
                + term("node pair", "two directors, their cache, connectivity, and software, in a 3U module")
                + ". Adding node pairs adds performance and front-end ports — "
                  "this is scaling out, as opposed to just adding drives."
            ),
            novice=(
                "A node pair is the part of PowerMax that does the thinking: "
                "two controllers, which Dell calls directors, with their "
                "memory, their connections and their software, in one module. "
                "Adding node pairs makes the system faster and gives it more "
                "sockets for servers to connect to. This is called scaling "
                "out. Adding only drives gives more room and no more speed."
            ),
            expert=(
                "The compute unit: two directors with cache, connectivity and "
                "software in 3U. More node pairs add performance and front-end "
                "ports (scale-out), independent of drives."
            ),
        ),
        limits="1–2 node pairs (2500) · 1–8 node pairs (8500)",
        region_ids=["board-a", "board-b", "fabric-bus"],
        options=[
            CatalogOption(
                id="np-single",
                name="Single node pair",
                summary="One 3U engine — two directors, fully redundant.",
                details=L(
                    standard=(
                        "The starting point. Two directors already cover hardware "
                        "failure: either can run the whole array while its partner "
                        "reboots or is replaced. A single node pair is a complete, "
                        "highly available array; adding more is about headroom, not "
                        "basic resilience."
                    ),
                    novice=(
                        "The smallest PowerMax. It already has two "
                        "controllers, and either one can run the whole system "
                        "while the other restarts or is replaced. So a single "
                        "pair is a complete system that survives a hardware "
                        "failure. Adding more pairs buys extra capacity for "
                        "work. It is not needed for basic safety."
                    ),
                    expert=(
                        "Two directors, either able to run the array alone. "
                        "Already highly available; more pairs are for "
                        "headroom."
                    ),
                ),
            ),
            CatalogOption(
                id="np-multi",
                name="Multiple node pairs",
                summary="Scale compute and ports linearly under one array.",
                details=L(
                    standard=(
                        "Additional node pairs join over the Dynamic Fabric and "
                        "present as one array with one management plane. Each pair "
                        "adds directors, cache, and front-end I/O, so IOPS, "
                        "bandwidth, and host connectivity grow with the workload. "
                        "Because drives live in separate DMEs on the fabric, you "
                        "can add node pairs for performance without touching "
                        "capacity, or the reverse."
                    ),
                    novice=(
                        "Further pairs of controllers join over the system's "
                        "internal network and behave as one system managed in "
                        "one place. Each pair brings more controllers, more "
                        "memory and more sockets for servers, so the system "
                        "can do more work and connect more servers as demand "
                        "grows. The drives live in separate shelves on the "
                        "same internal network. That means you can add "
                        "controllers for speed without adding storage space, "
                        "or add storage space without adding controllers."
                    ),
                    expert=(
                        "Pairs join over the Dynamic Fabric as one array, one "
                        "management plane. Each adds directors, cache and "
                        "front-end I/O. Drives sit in DMEs on the fabric, so "
                        "compute and capacity scale independently."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cpu",
        name="Director CPUs (memory config)",
        blurb=L(
            standard=(
                "Each director runs Intel Xeon Scalable processors. Dell packages "
                "the CPU/cache combinations as numbered 'memory configurations'; a "
                "higher config means faster Xeons with more cores and more cache."
            ),
            novice=(
                "Each controller runs on Intel Xeon processors. Dell sells the "
                "processors and the memory together, as numbered packages it "
                "calls memory configurations. A higher number means faster "
                "processors with more cores, and more memory."
            ),
            expert=(
                "Xeon Scalable per director, packaged with cache as numbered "
                "memory configurations."
            ),
        ),
        limits="Xeon per director; core count set by memory config tier",
        region_ids=["cpu-a", "cpu-b"],
        options=[
            CatalogOption(
                id="cpu-base",
                name="Base memory config (Xeon Gold, 16-core class)",
                summary="Entry Xeons — e.g. Gold 5218-class, 16 cores per CPU.",
                details=L(
                    standard=(
                        "The base memory configurations pair a 16-core-class Intel "
                        "Xeon Gold with the smaller cache options. Ample for a "
                        "great many workloads; PowerMax runs its CPUs continuously "
                        "in turbo, so even the base config sustains high clocks. "
                        "Data reduction runs in dedicated hardware, so it does not "
                        "have to compete with host I/O for these cores."
                    ),
                    novice=(
                        "The entry packages pair a 16-core processor with the "
                        "smaller memory sizes. That is plenty for a great many "
                        "jobs. PowerMax always runs its processors at their "
                        "boosted top speed. The work of squeezing data smaller "
                        "is done by separate dedicated hardware, so it does "
                        "not take processor time away from serving the "
                        "servers' reads and writes."
                    ),
                    expert=(
                        "16-core-class Xeon Gold with the smaller cache "
                        "options. CPUs run continuously in turbo. Data "
                        "reduction is in dedicated hardware, off these cores."
                    ),
                ),
            ),
            CatalogOption(
                id="cpu-high",
                name="High memory config (18-core Xeon class and up)",
                summary="Faster Xeons — up to 112 cores per node pair on the 8500.",
                details=(
                    "The upper memory configurations ship higher-core, "
                    "higher-clock Xeons (the spec sheet names the Gold 6240L "
                    "and 6254 and the 8280L) and unlock the largest cache "
                    "options and the highest core counts — Dell's spec sheet "
                    "lists up to 112 cores per node pair and 736 per 8500. "
                    "Chosen where sustained sub-millisecond latency under heavy "
                    "concurrent load is the requirement."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cache",
        name="Cache (global memory)",
        blurb=L(
            standard=(
                "PowerMax serves reads and writes from DRAM it calls 'cache' or "
                "global memory. More cache means more of the working set stays in "
                "memory and more write headroom before destaging to flash."
            ),
            novice=(
                "PowerMax answers reads and writes from fast working memory, "
                "the same kind a computer uses while it runs. Dell calls it "
                "cache or global memory. With more of it, more of the data in "
                "active use stays in memory where it is quick to reach, and "
                "there is more room to take in writes before they have to be "
                "moved onto the flash drives."
            ),
            expert=(
                "DRAM, called cache or global memory. More of it keeps more of "
                "the working set resident and gives more write headroom before "
                "destage."
            ),
        ),
        limits="896 GB – 7.68 TB per node pair · mirrored across the pair",
        region_ids=["cache-a", "cache-b"],
        options=[
            CatalogOption(
                id="cache-896",
                name="896 GB per node pair",
                summary="Entry cache size — the system minimum on a 2500.",
                details=L(
                    standard=(
                        "The smallest cache option. Every dirty write is mirrored "
                        "to the partner director across the fabric before the host "
                        "is acknowledged, and the vault-to-flash modules protect "
                        "the whole of cache on power loss — so even the entry size "
                        "loses nothing across a failure. Fine for capacity-oriented "
                        "or moderate-throughput workloads."
                    ),
                    novice=(
                        "The smallest memory size. Memory forgets everything "
                        "when the power goes, so PowerMax protects it in two "
                        "ways. Every write that has not yet reached the drives "
                        "is copied to the partner controller before the server "
                        "is told the write is safe. And if the power fails, "
                        "special flash modules take a copy of the whole "
                        "memory. So even the smallest size loses nothing in a "
                        "failure. It suits systems bought mainly for storage "
                        "space or for moderate amounts of work."
                    ),
                    expert=(
                        "Smallest option. Dirty writes mirror to the partner "
                        "director before acknowledgement, and vault-to-flash "
                        "covers all of cache on power loss. For "
                        "capacity-oriented or moderate-throughput workloads."
                    ),
                ),
            ),
            CatalogOption(
                id="cache-1792",
                name="1.792 TB per node pair",
                summary="Mainstream cache; the 8500's system minimum.",
                details=(
                    "A common middle option that widens the write buffer and "
                    "keeps more hot data resident. On the 8500 this is the "
                    "floor, since the flagship assumes heavier concurrency."
                ),
            ),
            CatalogOption(
                id="cache-3584",
                name="3.584 TB per node pair",
                summary="Large cache for latency-sensitive consolidation.",
                details=(
                    "Doubles the middle option. The usual pick when many "
                    "latency-critical databases share the array and cache-hit "
                    "rate is what protects response time under bursty load."
                ),
            ),
            CatalogOption(
                id="cache-7680",
                name="7.680 TB per node pair",
                summary="Maximum cache per node pair.",
                details=(
                    "The largest per-node-pair cache. A fully populated 8500 "
                    "reaches roughly 45 TB of raw cache across eight node "
                    "pairs. Chosen for the most demanding OLTP and mixed "
                    "estates where keeping the working set in memory is the "
                    "whole performance strategy."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="NVMe flash drives",
        blurb=L(
            standard=(
                "All capacity is dual-ported 2.5″ NVMe flash in the Dynamic Media "
                "Enclosures — no SAS, no spinning disk. Drives can be added a "
                "single drive at a time, and a pool can mix two adjacent "
                "capacities."
            ),
            novice=(
                "All the storage space is on flash drives of the fast NVMe "
                "kind, held in the drive shelves. There are no spinning disks. "
                "Each drive has two separate connections, so it can still be "
                "reached if one fails. Drives can be added one at a time, and "
                "one pool of storage can mix two neighbouring sizes."
            ),
            expert=(
                "Dual-ported 2.5-inch NVMe flash in the DMEs only. One-drive "
                "increments; a pool can mix two adjacent capacities."
            ),
        ),
        limits="Min 10 drives (open) / 6 (mainframe); 1-drive increments",
        region_ids=["dme"],
        options=[
            CatalogOption(
                id="drive-3_84tb-tlc",
                name="3.84 TB NVMe TLC",
                summary="Small capacity point; most drives per terabyte.",
                details=L(
                    standard=(
                        "Triple-level-cell (TLC) NAND — the mainstream enterprise "
                        "flash grade. Smaller drives mean more drive controllers "
                        "per terabyte, which helps small-block performance, at the "
                        "cost of more slots consumed. A frequent base-capacity "
                        "choice."
                    ),
                    novice=(
                        "The smallest drive on offer. It uses the ordinary "
                        "grade of flash memory for business systems, called "
                        "TLC. Every drive has a small controller chip of its "
                        "own. Building a given amount of space from small "
                        "drives means more of those chips share the work, "
                        "which helps when the data is read and written in many "
                        "small pieces. The cost is that more slots are used "
                        "up."
                    ),
                    expert=(
                        "TLC NAND. More drive controllers per terabyte helps "
                        "small-block performance, at the cost of slots. A "
                        "frequent base-capacity choice."
                    ),
                ),
            ),
            CatalogOption(
                id="drive-7_68tb-tlc",
                name="7.68 TB NVMe TLC",
                summary="Balanced capacity-per-slot for consolidation.",
                details=(
                    "Doubles capacity per slot while keeping TLC endurance. A "
                    "common default: enough density to consolidate broadly, "
                    "small enough that a Flexible-RAID rebuild spread across "
                    "the pool finishes quickly."
                ),
            ),
            CatalogOption(
                id="drive-15_36tb-tlc",
                name="15.36 TB NVMe TLC",
                summary="High density; the widest RAID support.",
                details=(
                    "Large TLC drives supporting every open-systems "
                    "Flexible-RAID layout, including the wide RAID 6 (24+2). Chosen when both "
                    "capacity and resilience options matter and rack space is "
                    "at a premium."
                ),
            ),
            CatalogOption(
                id="drive-30_72tb-qlc",
                name="30.72 TB NVMe (TLC; QLC on the 2500)",
                summary="Maximum capacity per slot — petabytes in one DME.",
                details=L(
                    standard=(
                        "The densest drives, available in TLC and, on the "
                        "PowerMax 2500 only, QLC (quad-level cell — "
                        + term("QLC", "four bits per cell, more capacity per dollar, lower write endurance")
                        + "; the spec sheet lists QLC at 15.36 and 30.72 TB, "
                          "with a restricted set of RAID layouts). A DME of "
                          "these is multiple petabytes raw before data "
                          "reduction; per-terabyte performance is lower "
                          "because fewer drive controllers share the work."
                    ),
                    novice=(
                        "The largest drives. They come in the ordinary TLC "
                        "grade of flash and, on the smaller PowerMax model "
                        "only, in a grade called QLC. QLC stores four bits in "
                        "each memory cell. That gives more space for the "
                        "money, and the cells wear out sooner when written to "
                        "often. QLC drives can also be protected in fewer "
                        "ways. A shelf full of these drives holds several "
                        "petabytes before any squeezing of the data. Per "
                        "terabyte they are slower, because fewer drives, and "
                        "so fewer drive controller chips, share the work."
                    ),
                    expert=(
                        "30.72 TB in TLC, and on the 2500 only, QLC (four bits "
                        "per cell, lower write endurance; listed at 15.36 and "
                        "30.72 TB with restricted RAID layouts). A DME is "
                        "multiple petabytes raw. Lower per-terabyte "
                        "performance: fewer drive controllers."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dme",
        name="Dynamic Media Enclosure (scale-up)",
        blurb=L(
            standard=(
                "The DME is the drive shelf: "
                + term("DME", "a 48-slot NVMe enclosure that attaches to the node pairs over the InfiniBand fabric")
                + ". Adding DMEs is scaling up — more capacity behind the same "
                  "directors."
            ),
            novice=(
                "The DME is the drive shelf: a box with 48 slots for flash "
                "drives. It connects to the controllers over the system's "
                "internal network. Adding shelves gives more storage space "
                "behind the same controllers. This is called scaling up."
            ),
            expert=(
                "48-slot NVMe enclosure on the InfiniBand fabric. More DMEs is "
                "scale-up: capacity behind the same directors."
            ),
        ),
        limits="48 slots per DME · up to 96 drives (2500) / 384 (8500)",
        region_ids=["dme"],
        options=[
            CatalogOption(
                id="dme-48",
                name="48-slot NVMe DME",
                summary="One drive enclosure, reached over the Dynamic Fabric.",
                details=L(
                    standard=(
                        "A 48-drive enclosure of dual-ported NVMe. Because it "
                        "attaches to the fabric rather than to one director's bus, "
                        "every director in the array can reach every drive in the "
                        "DME, and capacity grows without adding controllers. "
                        "Multiple DMEs stack per cabinet; the 8500 spreads them "
                        "across node pairs and, with dispersion, across cabinets "
                        "up to 25 m apart."
                    ),
                    novice=(
                        "A shelf of 48 flash drives, each with two "
                        "connections. In many storage systems a shelf is wired "
                        "to one controller. This one is attached to the "
                        "internal network that all the controllers share. So "
                        "every controller in the system can reach every drive "
                        "in the shelf, and you can add storage space without "
                        "adding controllers. Several shelves stack in one "
                        "cabinet. The larger model spreads them among its "
                        "pairs of controllers, and across cabinets that can "
                        "stand up to 25 metres apart."
                    ),
                    expert=(
                        "48 dual-ported NVMe drives on the fabric, not on one "
                        "director's bus: every director reaches every drive, "
                        "and capacity grows without controllers. The 8500 "
                        "spreads DMEs across node pairs and, with dispersion, "
                        "cabinets up to 25 m apart."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="raid",
        name="Flexible RAID",
        blurb=L(
            standard=(
                "PowerMax protects the pool with Flexible RAID — a choice of RAID "
                "layouts spread across the DME drives with distributed spare "
                "capacity, so rebuilds draw on every remaining drive at once."
            ),
            novice=(
                "RAID is a way of storing data across several drives with some "
                "extra, so that the data survives when a drive fails. PowerMax "
                "offers a choice of RAID arrangements. It also keeps its spare "
                "space spread thinly across all the drives. When a drive "
                "fails, every remaining drive helps rebuild what was lost, all "
                "at once."
            ),
            expert=(
                "A choice of RAID layouts across the DME drives with "
                "distributed spare, so every remaining drive takes part in a "
                "rebuild."
            ),
        ),
        limits="Set per storage resource pool; no mixed-RAID groups",
        region_ids=["dme"],
        options=[
            CatalogOption(
                id="raid-r1",
                name="RAID 1 (1+1) mirror",
                summary="Simple mirroring — highest overhead, simplest rebuild.",
                details=(
                    "Every block written twice. The most capacity you trade "
                    "for protection, but the simplest failure math and fastest "
                    "rebuild. Used where latency predictability outweighs "
                    "efficiency, or for the smallest configurations."
                ),
            ),
            CatalogOption(
                id="raid-r5",
                name="RAID 5 (8+1 / 12+1)",
                summary="Single-parity stripes — efficient, common default.",
                details=L(
                    standard=(
                        "Data plus one parity block per stripe: one drive of "
                        "overhead across many. The everyday choice for open-systems "
                        "workloads that want capacity efficiency and can tolerate "
                        "a single-drive failure with a fast distributed rebuild."
                    ),
                    novice=(
                        "Data is written in rows across several drives, with "
                        "one extra piece in each row called parity. Parity is "
                        "a kind of sum from which any one missing piece can be "
                        "worked out. The cost is about one drive's worth of "
                        "space among many. One drive can fail without loss. "
                        "This is the everyday choice for ordinary servers that "
                        "want to use their space efficiently."
                    ),
                    expert=(
                        "One parity block per stripe: one drive of overhead "
                        "across many. The open-systems default: efficient, "
                        "single-failure tolerant, fast distributed rebuild."
                    ),
                ),
            ),
            CatalogOption(
                id="raid-r6",
                name="RAID 6 (12+2 / 24+2)",
                summary="Dual parity — survives two simultaneous drive failures.",
                details=L(
                    standard=(
                        "Two parity blocks per stripe, so the pool survives two "
                        "concurrent drive failures — important with the largest "
                        "drives, where rebuild windows are longer. The wide 24+2 "
                        "layout maximizes efficiency and is supported on the 15.36 "
                        "and 30.72 TB drives."
                    ),
                    novice=(
                        "Like RAID 5 with two extra pieces in every row. Two "
                        "drives can fail at the same time and no data is lost. "
                        "That matters most with the largest drives, because "
                        "rebuilding a big drive takes longer and a second "
                        "failure has more time to happen. The widest "
                        "arrangement, 24 data pieces with 2 extra, wastes the "
                        "least space, and it is available on the two largest "
                        "drive sizes."
                    ),
                    expert=(
                        "Two parity blocks per stripe: survives two concurrent "
                        "failures, which matters with the largest drives and "
                        "their longer rebuild windows. 24+2 on the 15.36 and "
                        "30.72 TB drives."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Dynamic Fabric (InfiniBand)",
        blurb=L(
            standard=(
                "The InfiniBand fabric is PowerMax's internal interconnect — cache "
                "mirroring, heartbeat, and the path from every director to every "
                "drive. Its topology is what most distinguishes the two models."
            ),
            novice=(
                "PowerMax has a fast private network inside it, built on a "
                "technology called InfiniBand. The controllers use it to copy "
                "their memory to each other, to check that the other is still "
                "alive, and to reach every drive. How this network is laid out "
                "is the main difference between the two models."
            ),
            expert=(
                "The internal InfiniBand interconnect: cache mirroring, "
                "heartbeat, and every director's path to every drive. Its "
                "topology is the main difference between the models."
            ),
        ),
        limits="100 Gb/s per port · direct (2500) or dual redundant (8500)",
        region_ids=["fabric-a", "fabric-b", "fabric-bus"],
        options=[
            CatalogOption(
                id="fabric-direct",
                name="Direct fabric connection (PowerMax 2500)",
                summary="The two directors linked directly at 100 Gb/s.",
                details=(
                    "On a 2500, the pair's two directors connect over a direct "
                    "InfiniBand link. Cache mirrors and drives are reached "
                    "across it at 100 Gb/s per port. Simple and complete for a "
                    "one- or two-node-pair array."
                ),
            ),
            CatalogOption(
                id="fabric-redundant",
                name="Dual redundant fabric (PowerMax 8500)",
                summary="A redundant InfiniBand mesh joining all node pairs.",
                details=L(
                    standard=(
                        "The 8500 uses two independent InfiniBand fabrics so no "
                        "single fabric failure isolates a director. Every node "
                        "pair connects to every other, which is what lets eight "
                        "node pairs behave as one array and any director reach any "
                        "drive in any DME. This mesh is the backbone of "
                        "scale-out."
                    ),
                    novice=(
                        "The larger model has two complete internal networks "
                        "that do not depend on each other. If one fails, no "
                        "controller is cut off. Every pair of controllers is "
                        "connected to every other pair. That is what lets "
                        "eight pairs act as a single storage system, and lets "
                        "any controller reach any drive in any shelf. Growing "
                        "by adding pairs depends on this web of connections."
                    ),
                    expert=(
                        "Two independent InfiniBand fabrics; every node pair "
                        "connects to every other. Eight pairs behave as one "
                        "array and any director reaches any drive in any DME."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="front-end-io",
        name="Front-end I/O modules",
        blurb=L(
            standard=(
                "The hot-swap modules in each director set which fabrics hosts "
                "connect over. Up to eight per node pair (four per director), "
                "always in matching pairs so every host path exists on both "
                "directors."
            ),
            novice=(
                "Each controller has slots for plug-in cards that servers "
                "connect to. Which cards are fitted decides what kinds of "
                "network the servers can use. The cards can be swapped while "
                "the system runs. They always go in as matching pairs, one in "
                "each controller, so every route a server has exists on both "
                "controllers."
            ),
            expert=(
                "Hot-swap modules set the host protocols. Up to eight per node "
                "pair, four per director, always matched across directors."
            ),
        ),
        limits="Up to 8 FE I/O modules per node pair",
        region_ids=["iomod-a1", "iomod-a2", "iomod-b1", "iomod-b2"],
        options=[
            CatalogOption(
                id="fe-fc32",
                name="32 Gb Fibre Channel (FC / FC-NVMe / FICON)",
                summary="The classic SAN fabric plus mainframe FICON.",
                details=L(
                    standard=(
                        "Four 32 Gb FC ports per module, speaking SCSI-over-FC, "
                        "NVMe-over-FC, and — for IBM mainframe — FICON on the same "
                        "hardware. The default in shops with an existing FC SAN: "
                        "dedicated, lossless fabric with mature multipathing on "
                        "every OS. SRDF replication can also ride these ports."
                    ),
                    novice=(
                        "A card with four Fibre Channel ports. Fibre Channel "
                        "is a kind of network built only for storage, which "
                        "never throws data away when it is busy. Ordinary "
                        "servers can talk to the storage over it in two "
                        "languages, an older one and a newer one made for "
                        "flash. An IBM mainframe uses a third, called FICON, "
                        "on the same card. This is the usual choice where a "
                        "Fibre Channel storage network is already in place. "
                        "The system's own copying to a distant site can use "
                        "these ports too."
                    ),
                    expert=(
                        "4 x 32 Gb FC per module: SCSI-FC, FC-NVMe and FICON "
                        "on the same hardware. The default where an FC SAN "
                        "exists. SRDF can ride these ports."
                    ),
                ),
            ),
            CatalogOption(
                id="fe-fc64",
                name="64 Gb Fibre Channel (FC / FC-NVMe)",
                summary="Latest-generation FC for new SAN builds.",
                details=(
                    "Doubles per-port FC bandwidth (multi-mode only), "
                    "backward-compatible with existing switches. A "
                    "future-proofing pick for new fabrics carrying SCSI-FC and "
                    "NVMe-FC."
                ),
            ),
            CatalogOption(
                id="fe-eth100",
                name="100 GbE (iSCSI / NVMe-TCP / SRDF)",
                summary="Maximum Ethernet bandwidth for block over TCP.",
                details=L(
                    standard=(
                        "Two 100 Gb/s Ethernet ports per module for iSCSI, "
                        "NVMe/TCP ("
                        + term("NVMe/TCP", "NVMe carried over ordinary TCP/IP, no special fabric")
                        + "), and IP SRDF replication. The choice for "
                          "bandwidth-hungry workloads on a modern spine-leaf "
                          "network without a Fibre Channel SAN."
                    ),
                    novice=(
                        "A card with two very fast Ethernet ports, for sites "
                        "that reach their storage over the same kind of "
                        "network as everything else and have no Fibre Channel. "
                        "Servers can use the long-established iSCSI, or "
                        "NVMe/TCP, which carries the newer flash-oriented "
                        "commands over ordinary network connections with no "
                        "special network needed. The same ports can carry the "
                        "system's copying to a distant site."
                    ),
                    expert=(
                        "2 x 100 GbE per module: iSCSI, NVMe/TCP, IP SRDF. For "
                        "bandwidth-hungry workloads on a spine-leaf network "
                        "with no FC SAN."
                    ),
                ),
            ),
            CatalogOption(
                id="fe-eth25",
                name="25 / 10 GbE (iSCSI / NVMe-TCP / SRDF)",
                summary="Mainstream Ethernet block and replication ports.",
                details=(
                    "Four 25 Gb or 10 Gb Ethernet ports per module for iSCSI, "
                    "NVMe/TCP, and SRDF over IP. 25 GbE is the current "
                    "datacenter default; 10 GbE reuses existing optics and "
                    "cabling. Also carries the embedded file ports."
                ),
            ),
            CatalogOption(
                id="fe-zhyperlink",
                name="zHyperLink (IBM mainframe)",
                summary="Ultra-low-latency direct link to IBM Z.",
                details=L(
                    standard=(
                        "A short-distance, extremely low-latency point-to-point "
                        "connection to an IBM Z mainframe that shortcuts the "
                        "normal FICON I/O path for synchronous reads — cutting "
                        "response time by an order of magnitude for the hottest "
                        "mainframe data. Up to two ports per node pair."
                    ),
                    novice=(
                        "A very short, very fast private cable straight from "
                        "the storage to an IBM mainframe. A mainframe normally "
                        "reaches storage by a longer route called FICON. For "
                        "the data it reads most often, this link skips that "
                        "route and answers about ten times faster. Each pair "
                        "of controllers can have up to two of these ports."
                    ),
                    expert=(
                        "Short-distance point-to-point link to IBM Z that "
                        "bypasses the FICON path for synchronous reads, an "
                        "order of magnitude faster. Up to two ports per node "
                        "pair."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vault",
        name="Vault to flash & standby power",
        blurb=L(
            standard=(
                "PowerMax's write cache is DRAM, which is volatile. Vault-to-flash "
                "plus the standby power supply is the hardware that guarantees an "
                "acknowledged write survives a power loss."
            ),
            novice=(
                "PowerMax takes in writes into working memory, and working "
                "memory forgets everything the moment power is lost. Two "
                "pieces of hardware cover that risk: flash modules that take a "
                "copy of the memory, and a battery that keeps things running "
                "just long enough to make the copy. Together they are why a "
                "write the system has confirmed is never lost in a power cut."
            ),
            expert=(
                "Write cache is volatile DRAM. Vault-to-flash plus the SPS is "
                "what makes an acknowledged write survive power loss."
            ),
        ),
        limits="2–4 NVMe SED vault modules per node pair (2500) · 4 (8500)",
        region_ids=["vault-a", "vault-b", "sps-a", "sps-b"],
        options=[
            CatalogOption(
                id="vault-modules",
                name="NVMe SED vault-to-flash modules",
                summary="Non-volatile flash that cache is dumped to on power loss.",
                details=L(
                    standard=(
                        "Two to four NVMe SED (self-encrypting drive) flash "
                        "modules per node pair on the 2500, four on the 8500. On "
                        "AC loss, the standby power "
                        "supply keeps the director alive just long enough to copy "
                        "the entire DRAM cache to these modules; on the next boot "
                        "the array validates the vault and restores cache if the "
                        "shutdown was dirty. Because the modules self-encrypt, a "
                        "vaulted copy of cache is never readable off a pulled "
                        "module."
                    ),
                    novice=(
                        "These are flash modules set aside for emergencies. "
                        "Flash keeps its contents without power. If mains "
                        "power fails, a battery keeps the controller running "
                        "just long enough to copy all of its working memory "
                        "onto them. When the system next starts, it checks "
                        "that copy, and if the shutdown was not a clean one it "
                        "puts the memory back before doing anything else. The "
                        "modules scramble whatever is written to them. A "
                        "module pulled out of the machine cannot be read."
                    ),
                    expert=(
                        "NVMe SED modules: 2 to 4 per node pair on the 2500, 4 "
                        "on the 8500. On AC loss the SPS holds the director up "
                        "while all of DRAM cache is copied; next boot "
                        "validates the vault and restores after a dirty "
                        "shutdown. Self-encrypting, so a pulled module is "
                        "unreadable."
                    ),
                ),
            ),
            CatalogOption(
                id="vault-sps",
                name="Standby power supply (SPS)",
                summary="The battery that powers the vault flush — not a UPS.",
                details=L(
                    standard=(
                        "Each director's SPS exists for exactly one scenario: line "
                        "power disappears with dirty data in cache. It is sized for "
                        "the seconds needed to vault, not for minutes of "
                        "ride-through. The SPS self-tests before the array will "
                        "accept writes, so the vault promise is verified, not "
                        "assumed."
                    ),
                    novice=(
                        "A battery in each controller with exactly one job. If "
                        "mains power disappears while memory holds writes that "
                        "have not yet reached the drives, the battery powers "
                        "the controller for the few seconds it takes to copy "
                        "memory to flash. It is not meant to keep the system "
                        "working through a power cut. The battery tests itself "
                        "before the system will accept any writes. The promise "
                        "to save memory is therefore checked in advance, not "
                        "hoped for."
                    ),
                    expert=(
                        "One scenario: line power lost with dirty cache. Sized "
                        "for the seconds of a vault, not for ride-through. "
                        "Self-tests before the array accepts writes."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="PowerMaxOS 10 data services",
        blurb=L(
            standard=(
                "PowerMax ships an inclusive software package — the data services "
                "that shape a design come with the array rather than as separate "
                "purchases. These are the ones that show up in architecture "
                "decisions."
            ),
            novice=(
                "PowerMax comes with its main software features included in "
                "the price of the system. They are not sold one by one. These "
                "are the features that most affect how a system is designed."
            ),
            expert=(
                "An inclusive package. These are the services that drive "
                "design decisions."
            ),
        ),
        limits="Inclusive software package with the array",
        region_ids=["cpu-a", "cpu-b", "cache-a", "cache-b"],
        options=[
            CatalogOption(
                id="sw-data-reduction",
                name="Global inline data reduction",
                summary="Hardware dedup + compression; 5:1 open / 3:1 mainframe guaranteed.",
                details=L(
                    standard=(
                        "Deduplication (identical blocks stored once) and "
                        "compression run inline in dedicated hardware across the "
                        "whole array before data reaches flash — no post-process "
                        "pass. It is on by default and can be switched off per "
                        "storage group. Dell guarantees 5:1 reduction on open "
                        "systems and 3:1 on mainframe, which is why effective "
                        "capacity is quoted well above raw."
                    ),
                    novice=(
                        "Two ways of making data take less room. Deduplication "
                        "stores identical blocks of data only once. "
                        "Compression packs what is left more tightly. Both "
                        "happen as the data arrives, in dedicated hardware, "
                        "before anything is written to flash, so there is no "
                        "tidying-up run afterwards. It is switched on to begin "
                        "with and can be turned off for particular groups of "
                        "volumes. Dell guarantees that data from ordinary "
                        "servers will shrink to a fifth of its size and "
                        "mainframe data to a third. That is why the capacity "
                        "Dell quotes is much larger than the raw size of the "
                        "drives."
                    ),
                    expert=(
                        "Inline dedup and compression in dedicated hardware, "
                        "array-wide, no post-process. On by default, off per "
                        "storage group. Guaranteed 5:1 open, 3:1 mainframe, "
                        "hence effective capacity well above raw."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-snapvx",
                name="SnapVX snapshots & clones",
                summary="Space-efficient point-in-time copies, targetless or linked.",
                details=L(
                    standard=(
                        "SnapVX takes near-instant snapshots that consume only "
                        "changed data. Snapshots can be 'targetless' (kept purely "
                        "for restore) or linked to a target volume to become a "
                        "full-size, writable copy for dev/test — the mechanism "
                        "behind seconds-long database refreshes at near-zero "
                        "capacity."
                    ),
                    novice=(
                        "A snapshot is a record of how a volume looked at one "
                        "moment. SnapVX takes one almost instantly, and the "
                        "snapshot uses space only for data that changes "
                        "afterwards. A snapshot can simply be kept so that you "
                        "can go back to it. Or it can be attached to a second "
                        "volume, and then it behaves as a complete copy that "
                        "can be written to, for developers and testers. That "
                        "is how a copy of a huge database can be ready in "
                        "seconds while using almost no extra space."
                    ),
                    expert=(
                        "Near-instant snapshots consuming only changed data. "
                        "Targetless for restore, or linked to a target as a "
                        "full-size writable copy for dev/test."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-srdf",
                name="SRDF remote replication (incl. SRDF/Metro)",
                summary="Dell's flagship array replication — async, sync, and active/active.",
                details=L(
                    standard=(
                        "SRDF (Symmetrix Remote Data Facility) replicates "
                        "volumes to one or more remote PowerMax arrays. "
                        "Asynchronous mode gives cross-continent DR with a "
                        "short RPO (recovery point objective — "
                        + term("RPO", "how much data you can lose")
                        + "); synchronous gives zero data loss within metro "
                          "distance; and SRDF/Metro presents the same volume "
                          "active/active on two arrays so a whole array or "
                          "site can fail with zero RPO and no host failover "
                          "script. Decades of mainframe and open-systems DR "
                          "are built on SRDF."
                    ),
                    novice=(
                        "SRDF copies volumes to one or more PowerMax systems "
                        "in other places, so the data survives if a whole site "
                        "is lost. It works in three ways. Asynchronous copying "
                        "runs a little behind and works across any distance, "
                        "at the risk of losing the last moments of data. "
                        "Synchronous copying confirms every write at both ends "
                        "first, so nothing is ever lost, and works between "
                        "sites in the same region. SRDF/Metro goes further and "
                        "makes one volume live on two systems at once. A whole "
                        "system or site can then fail with nothing lost and "
                        "nothing for anyone to switch over. Disaster recovery "
                        "for mainframes and ordinary servers has been built on "
                        "SRDF for decades."
                    ),
                    expert=(
                        "Symmetrix Remote Data Facility. Async: long-distance "
                        "DR, short RPO. Sync: zero RPO at metro distance. "
                        "SRDF/Metro: one volume active/active on two arrays, "
                        "zero RPO, no host failover script."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-metro-witness",
                name="SRDF/Metro witness (vWitness or third array)",
                summary="A third party that decides which SRDF/Metro side keeps serving after a failure.",
                details=L(
                    standard=(
                        "An array that loses contact with its SRDF/Metro "
                        "partner cannot tell a cut link from a lost site. The "
                        "witness, either a virtual appliance (vWitness) or a "
                        "third array, grants one side the right to keep "
                        "serving. It belongs in a failure domain apart from "
                        "both sites; without one, the pair falls back to a "
                        "fixed preference called bias."
                    ),
                    novice=(
                        "When the two storage systems stop hearing from each "
                        "other, neither can know whether a cable broke or the "
                        "other site was lost. The witness is a referee in a "
                        "third place that says which one may carry on. It can "
                        "be a small program on a separate computer or a third "
                        "storage system. Without it, a rule fixed beforehand "
                        "decides, and that rule can stop the only survivor."
                    ),
                    expert=(
                        "vWitness or Array Witness, third fault domain. "
                        "Arbitrates partition versus site loss; fallback is "
                        "device bias."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-service-levels",
                name="Service-level provisioning",
                summary="Assign a performance target per storage group, not per drive.",
                details=L(
                    standard=(
                        "Rather than hand-placing data on tiers, an administrator "
                        "assigns a service level (e.g. Diamond, Gold) to a storage "
                        "group and PowerMaxOS holds that response-time target "
                        "automatically. Provisioning becomes a policy statement, "
                        "and the all-NVMe pool makes the targets easy to meet."
                    ),
                    novice=(
                        "In older systems an administrator decided by hand "
                        "which data went on fast drives and which on slow "
                        "ones. Here the administrator gives a group of volumes "
                        "a service level, with a name such as Diamond or Gold, "
                        "which stands for how quickly the storage should "
                        "respond. The system then keeps to that target without "
                        "further help. Setting up storage becomes a matter of "
                        "stating what you want."
                    ),
                    expert=(
                        "A service level (Diamond, Gold and so on) per storage "
                        "group; PowerMaxOS holds the response-time target. "
                        "Provisioning as policy on an all-NVMe pool."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-cyber",
                name="Cyber resiliency & anomaly detection",
                summary="Hardware root of trust, secure snapshots, ransomware detection.",
                details=L(
                    standard=(
                        "PowerMax roots its firmware in a hardware root of trust, "
                        "offers secure (immutable, retention-locked) snapshots that "
                        "an attacker cannot delete, and analyzes I/O for "
                        "ransomware-like behavior. On the 8500 this extends to "
                        "Cyber Recovery for PowerMax — an isolated cyber vault, "
                        "delivered through Dell Professional Services — for a "
                        "known-good restore point kept off the production network."
                    ),
                    novice=(
                        "Protections against attackers. The trust it places in "
                        "its own built-in software starts from a check "
                        "anchored in the hardware. It can take snapshots that "
                        "are locked for a set period, and during that period "
                        "nobody can delete them, attacker or administrator. It "
                        "also watches the pattern of reads and writes for the "
                        "signs of ransomware, software that scrambles data and "
                        "demands payment. On the larger model, Dell's services "
                        "team can add an isolated vault: a known good copy of "
                        "the data kept off the main network, to recover from."
                    ),
                    expert=(
                        "Hardware root of trust for firmware, secure "
                        "(immutable, retention-locked) snapshots, I/O analysis "
                        "for ransomware-like behaviour. On the 8500, Cyber "
                        "Recovery for PowerMax: an isolated vault delivered by "
                        "Dell Professional Services."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management & monitoring",
        blurb=L(
            standard=(
                "PowerMax is driven from Unisphere for PowerMax on the management "
                "network; everything it does is also automatable over REST and "
                "surfaced to Dell's cloud."
            ),
            novice=(
                "PowerMax is run from a program called Unisphere, over a "
                "network kept separate from the one that carries data. "
                "Everything Unisphere can do can also be done by other "
                "software through a programming interface. The system also "
                "reports on its own health to Dell's cloud service."
            ),
            expert=(
                "Unisphere for PowerMax on the management network, a REST API "
                "for everything, telemetry to Dell's cloud."
            ),
        ),
        limits="Management network kept off the data path",
        region_ids=["mgmt-a", "mgmt-b"],
        options=[
            CatalogOption(
                id="mgmt-unisphere",
                name="Unisphere for PowerMax + REST API",
                summary="The management application and its API.",
                details=(
                    "Provisioning, monitoring, SRDF configuration, and upgrades "
                    "in one console, with every operation available over a REST "
                    "API. Storage groups, service levels, and snapshots are "
                    "day-to-day objects; the API is what puts them into "
                    "automation pipelines."
                ),
            ),
            CatalogOption(
                id="mgmt-cloudiq",
                name="CloudIQ / APEX AIOps",
                summary="Dell's cloud monitoring: health, capacity forecasting, anomalies.",
                details=L(
                    standard=(
                        "The array streams telemetry to Dell's cloud service, "
                        "which trends capacity, forecasts exhaustion, scores "
                        "health, and flags anomalies across the whole fleet. "
                        "Read-only by design — control stays on-premises. Pairs "
                        "with the intelligent PDUs' real-time power and "
                        "environmental telemetry."
                    ),
                    novice=(
                        "The system sends measurements about itself to a Dell "
                        "service on the internet. The service tracks how full "
                        "the system is getting and predicts when it will run "
                        "out of room. It gives the system a health score and "
                        "points out anything unusual, across all of a "
                        "customer's systems together. It can only watch. It "
                        "cannot change anything, so control stays on the "
                        "customer's own site."
                    ),
                    expert=(
                        "Telemetry to Dell's cloud: capacity trend and "
                        "exhaustion forecast, health score, fleet-wide "
                        "anomalies. Read-only by design. Pairs with the "
                        "intelligent PDUs' power and environmental telemetry."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-automation",
                name="Ansible / Terraform integration",
                summary="Supported modules and providers for infrastructure-as-code.",
                details=(
                    "Dell maintains Ansible collections and a Terraform "
                    "provider for PowerMax, so storage groups, volumes, "
                    "snapshots, and SRDF pairs live in the same pipelines as "
                    "the compute they serve — storage changes become code "
                    "review, not tickets."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power & PDUs",
        blurb=L(
            standard=(
                "PowerMax racks take utility power through intelligent PDUs and "
                "feed two independent power zones, so the array rides through the "
                "loss of a whole feed."
            ),
            novice=(
                "A PowerMax cabinet takes mains power through power strips "
                "that measure what passes through them. The power is split "
                "into two separate zones inside the cabinet, each able to run "
                "the system. If one whole supply of power from the building is "
                "lost, the system keeps going on the other."
            ),
            expert=(
                "Intelligent PDUs feeding two independent power zones: the "
                "array rides through the loss of a whole feed."
            ),
        ),
        limits="Two power zones · single- or three-phase input",
        region_ids=["psu-a", "psu-b"],
        options=[
            CatalogOption(
                id="pwr-single-phase",
                name="Single-phase input",
                summary="200–240 VAC single-phase line cords, two power zones.",
                details=(
                    "The simpler feed for smaller configurations: 30/32 A "
                    "single-phase cords, one per power zone, sized to the "
                    "number of node pairs and DMEs. A 2500 needs one to two "
                    "cords per zone depending on how full it is."
                ),
            ),
            CatalogOption(
                id="pwr-three-phase",
                name="Three-phase input (Delta or Wye)",
                summary="Higher-density feed for larger configurations.",
                details=L(
                    standard=(
                        "Three-phase power (North American Delta or International "
                        "Wye) for denser cabinets, delivering more capacity per "
                        "cord. Dell's spec sheet puts an 8500 cabinet at about "
                        "11–15 kVA below 26 °C and 14–19 kVA above 35 °C, depending "
                        "on how densely it is packed — three-phase "
                        "keeps the cord count and per-cord current manageable."
                    ),
                    novice=(
                        "Three-phase power is the heavier kind of electrical "
                        "supply that large buildings use, and it delivers more "
                        "through each cable. Fuller cabinets need it. Dell's "
                        "specification sheet shows that a cabinet of the "
                        "larger model uses more power in a hot room than in a "
                        "cool one, because the fans work harder. With "
                        "three-phase power the number of cables, and the "
                        "current in each, stays manageable."
                    ),
                    expert=(
                        "Delta (North America) or Wye (international) for "
                        "denser cabinets. Dell: an 8500 cabinet is about 11 to "
                        "15 kVA below 26 °C and 14 to 19 kVA above 35 °C, "
                        "depending on density."
                    ),
                ),
            ),
            CatalogOption(
                id="pwr-ipdu",
                name="Intelligent PDU",
                summary="Real-time power, voltage, current, temperature, humidity telemetry.",
                details=(
                    "Default from the PowerMax 10.1 release: the PDUs are "
                    "instrumented, streaming environmental and power telemetry "
                    "to Unisphere and CloudIQ so capacity planning includes the "
                    "power envelope, not just the terabytes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cabinet",
        name="Cabinet & dispersion",
        blurb=L(
            standard=(
                "PowerMax is a rack-scale system delivered in a 19″ system bay. "
                "How the bays are arranged — and, on the 8500, how far apart — is "
                "part of the configuration."
            ),
            novice=(
                "PowerMax is delivered as a whole cabinet of equipment, in a "
                "standard-width rack. How the cabinets are laid out is one of "
                "the choices you make when ordering. On the larger model that "
                "includes how far apart they stand."
            ),
            expert=(
                "Rack-scale, in a 19-inch system bay. Bay arrangement, and on "
                "the 8500 separation, is part of the configuration."
            ),
        ),
        limits="Standard 19″ bay · third-party rack option · dispersion (8500)",
        region_ids=[],
        options=[
            CatalogOption(
                id="cab-system-bay",
                name="Dell system bay",
                summary="The engineered 19″ cabinet with PDUs and cable management.",
                details=(
                    "PowerMax ships in a Dell system bay carrying the node "
                    "pairs, DMEs, PDUs, and fabric cabling. A 2500 is a single "
                    "bay (single floor tile); an 8500 can pack up to six node "
                    "pairs into one bay in a dense configuration, or spread "
                    "them for a balanced one."
                ),
            ),
            CatalogOption(
                id="cab-third-party",
                name="Third-party rack mount",
                summary="Mount the components in an existing data-center rack.",
                details=(
                    "For sites standardized on their own racks, PowerMax "
                    "supports third-party rack mounting of the node pairs and "
                    "enclosures rather than the Dell system bay."
                ),
            ),
            CatalogOption(
                id="cab-dispersion",
                name="System-bay dispersion (PowerMax 8500)",
                summary="Separate bays by up to 25 m to work around floor limits.",
                details=L(
                    standard=(
                        "On the 8500, the Dynamic Fabric lets individual or "
                        "contiguous groups of system bays sit up to 82 feet (25 m) "
                        "from the first bay. That solves data-center floor-loading "
                        "constraints and lets a large array route around obstacles "
                        "instead of demanding one continuous run of tiles."
                    ),
                    novice=(
                        "On the larger model the cabinets do not have to stand "
                        "in one row. The internal network reaches far enough "
                        "that a cabinet, or a group of cabinets standing "
                        "together, can be up to 25 metres from the first one. "
                        "That helps when a data centre's floor cannot carry "
                        "the full weight in one spot. It also lets a large "
                        "system go around pillars and other equipment, where "
                        "it would otherwise need one unbroken run of floor "
                        "tiles."
                    ),
                    expert=(
                        "8500 only: bays, singly or in contiguous groups, up "
                        "to 82 ft (25 m) from the first, over the Dynamic "
                        "Fabric. For floor loading and routing around "
                        "obstacles."
                    ),
                ),
            ),
        ],
    ),
]
