"""Catalog data: what a PowerStore Elite is configured from.

Backend data, not frontend code, like every twin. Written for a technically
skilled reader who is new to storage arrays: Dell vocabulary (E3 NVMe,
RDMA, data reduction ratio, multipathing, QLC/TLC) is spelled out on first
use. Figures come from Dell's DTW 2026 launch materials and press coverage
(see anatomy.py sources); they are the vendor's claims, labeled as such
where it matters.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="model",
        name="Appliance model",
        blurb=(
            "Three Elite models — Dell names them PowerStore 1500, 5500 and "
            "9500 — share the same 3U chassis and the same software; they "
            "differ in processor cores, memory, and how many bays are open. "
            "Per-model figures below are from StorageReview's hands-on "
            "review."
        ),
        limits="1 model per appliance · up to 4 appliances per cluster",
        region_ids=["elite-cpu-a", "elite-cpu-b", "elite-bay"],
        options=[
            CatalogOption(
                id="elite-1500",
                name="PowerStore 1500 (Elite)",
                summary="The entry point to the Elite platform.",
                details=L(
                    standard=(
                        "The smallest Elite, and the successor to the 1200T. "
                        "Same 3U chassis, same PowerStoreOS and data services "
                        "as its bigger siblings, with one processor per node "
                        "(48 cores in all), 512 GB of memory, 24 drive bays "
                        "open at launch and a 100 Gb node interconnect; a later "
                        "controller swap is reported to unlock all 40 bays. "
                        "Dell's 3x IOPS claim compares this model with the "
                        "1200T. Because "
                        "clustering is mixed-generation and mixed-model, a 1500 "
                        "bought today can later share a cluster with a larger "
                        "Elite, or with the prior-generation array it arrived to "
                        "relieve."
                    ),
                    novice=(
                        "The smallest of the three Elite models, and the "
                        "replacement for an earlier model called the 1200T. It "
                        "uses the same 3U case and the same software, "
                        "PowerStoreOS, as the two bigger models, with all the "
                        "same features. Each of its two controller nodes, the "
                        "computers that run the storage, has one processor, "
                        "giving 48 cores in all. It has 512 GB of memory and a "
                        "100-gigabit link between the two nodes. At launch 24 of "
                        "its 40 drive slots can be used. Swapping in different "
                        "controllers later is reported to open all 40. Dell's "
                        "claim of three times as many operations per second "
                        "compares this model with the 1200T. Systems of different "
                        "generations and sizes can be joined into one cluster, so "
                        "a 1500 bought today can later share a cluster with a "
                        "larger Elite, or with the older system it was bought to "
                        "take the load off."
                    ),
                    expert=(
                        "Successor to the 1200T. Same 3U chassis, PowerStoreOS "
                        "and data services; one processor per node (48 cores "
                        "total), 512 GB, 24 bays open at launch, 100 Gb node "
                        "interconnect; a later controller swap is reported to "
                        "unlock all 40. Dell's 3x IOPS claim is 1500 against "
                        "1200T. Clusters with larger Elites or prior-generation "
                        "arrays."
                    ),
                ),
            ),
            CatalogOption(
                id="elite-5500",
                name="PowerStore 5500 (Elite)",
                summary="The midrange workhorse of the line.",
                details=(
                    "The volume model: two processors per node (96 cores "
                    "in all), 1 TB of memory, all 40 bays. Dell's 'up to "
                    "50% more cores' figure compares this model with the "
                    "prior generation's 3200T. For most consolidation "
                    "estates — block plus file plus VMs — this is the "
                    "default answer."
                ),
            ),
            CatalogOption(
                id="elite-9500",
                name="PowerStore 9500 (Elite)",
                summary="The top model, for the heaviest consolidation.",
                details=(
                    "Maximum cores (128 in all) and 2 TB of memory. Dell's "
                    "5.8 PB, 3x throughput and 3x density figures are all "
                    "drawn on this model, against the 9200T. "
                    "Where a single 3U appliance is asked to hold the full "
                    "5.8 PB effective and serve it at the platform's "
                    "ceiling, this is the configuration doing it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors & dynamic core allocation",
        blurb=(
            "Intel Xeon Scalable processors with up to 50% more cores "
            "(Dell's comparison: the new 5500 against the 3200T) — and "
            "software that moves those cores to where the load is."
        ),
        limits="2 nodes per appliance · active/active",
        region_ids=["elite-cpu-a", "elite-cpu-b"],
        options=[
            CatalogOption(
                id="xeon-scalable",
                name="Intel Xeon Scalable (per node)",
                summary="Up to 50% more cores than the prior generation, by Dell's count.",
                details=L(
                    standard=(
                        "Each of the two controller nodes carries one Intel "
                        "Xeon Scalable processor on the 1500 and two on the "
                        "5500 and 9500. Every data service — deduplication, "
                        "compression, RAID math, replication — runs on these "
                        "cores, so the +50% core count is a direct input to the "
                        "3x performance claim."
                    ),
                    novice=(
                        "A PowerStore has two controller nodes, the computers "
                        "that run the storage. Each has one Intel Xeon processor "
                        "in the 1500 model and two in the 5500 and 9500. "
                        "Everything the storage does to data is worked out on "
                        "these processors' cores: spotting and removing "
                        "duplicates, squeezing data smaller, the sums that guard "
                        "against a failed drive, and copying data to another "
                        "system. So having 50% more cores feeds directly into "
                        "Dell's claim of three times the performance."
                    ),
                    expert=(
                        "One Xeon Scalable per node on the 1500, two on the 5500 "
                        "and 9500. Deduplication, compression, RAID math and "
                        "replication all run on these cores, so +50% cores is a "
                        "direct input to the 3x performance claim."
                    ),
                ),
            ),
            CatalogOption(
                id="dynamic-cores",
                name="Dynamic core allocation",
                summary="CPU resources follow the workload as it shifts.",
                details=L(
                    standard=(
                        "Dell's launch material says dynamic core allocation "
                        "adjusts CPU resources as workloads fluctuate, and "
                        "StorageReview describes resources shared dynamically "
                        "between block and file services. Dell has not "
                        "published the mechanism in more detail than that. "
                        "Dell's claim for the automation layer as "
                        "a whole is up to 95% less manual effort than "
                        "traditional array management — the tuning the "
                        "administrator no longer does."
                    ),
                    novice=(
                        "A storage system does several kinds of work at once, and "
                        "how much of each varies through the day. Dell's launch "
                        "material says the Elite shifts its processor cores to "
                        "wherever the work is as demand rises and falls. A "
                        "hands-on review by StorageReview describes processing "
                        "power being shared in this way between serving raw disk "
                        "volumes and serving files. Dell has not published how it "
                        "works in any more detail than that. For the automation "
                        "as a whole, Dell claims up to 95% less manual effort "
                        "than managing a traditional storage system. That is the "
                        "adjusting an administrator no longer has to do by hand."
                    ),
                    expert=(
                        "Per Dell, CPU resources adjust as workloads fluctuate; "
                        "StorageReview describes dynamic sharing between block "
                        "and file services. Mechanism unpublished. Dell claims up "
                        "to 95% less manual effort than traditional array "
                        "management for the automation layer as a whole."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory & Metadata Acceleration",
        blurb=(
            "DDR5 DIMM banks per node, and a software change to the "
            "metadata layer that Dell credits with faster reads."
        ),
        limits="Per-node DIMM banks · mirrored write cache via NVRAM",
        region_ids=["elite-dimm-a", "elite-dimm-b"],
        options=[
            CatalogOption(
                id="ddr5",
                name="DDR5 system memory",
                summary="A memory generation up from the prior array.",
                details=(
                    "DDR5 feeds the nodes' caches and metadata structures "
                    "with more bandwidth per DIMM than the prior "
                    "generation's memory — necessary headroom once the "
                    "fabric moves from PCIe Gen 3 to Gen 5. Part of it "
                    "also serves as the battery-backed write cache."
                ),
            ),
            CatalogOption(
                id="metadata-acceleration",
                name="Metadata Acceleration",
                summary="Reads up to 70% faster, by Dell's own test.",
                details=L(
                    standard=(
                        "Every read consults metadata — where a block lives, "
                        "whether it is deduplicated, which snapshot chain owns "
                        "it — so a faster metadata path is a faster read. "
                        "Metadata Acceleration is a PowerStoreOS 5.0 feature "
                        "that Dell says serves all PowerStore customers, not "
                        "only Elite. The 'up to 70% faster' figure is Dell's "
                        "internal test of a PowerStore 500T on OS 4.3 against "
                        "OS 5.0, with a read-only 8 KB workload. Dell has not "
                        "published how it works."
                    ),
                    novice=(
                        "Before a storage system can read any data, it has to "
                        "look up some facts about it. Where is this block kept? "
                        "Is it a shared copy standing in for several duplicates? "
                        "Which saved point in time does it belong to? Those facts "
                        "are called metadata. Because every read starts with that "
                        "look-up, making the look-up faster makes every read "
                        "faster. Metadata Acceleration is a feature of "
                        "PowerStoreOS 5.0 that does this. Dell says it is for all "
                        "PowerStore customers, not only those with an Elite. The "
                        "figure of up to 70% faster comes from Dell's own test of "
                        "a small PowerStore 500T, comparing software version 4.3 "
                        "with 5.0, on a workload that only read data in 8 KB "
                        "pieces. Dell has not published how the feature works."
                    ),
                    expert=(
                        "Every read resolves metadata (location, deduplication, "
                        "snapshot ownership), so a faster metadata path is a "
                        "faster read. A PowerStoreOS 5.0 feature for all "
                        "PowerStore, not only Elite. 'Up to 70% faster' is Dell's "
                        "internal test of a 500T, OS 4.3 against 5.0, read-only 8 "
                        "KB. Mechanism unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives — the E3 NVMe bay",
        blurb=(
            "40 low-profile E3 NVMe slots per 3U appliance, taking QLC or "
            "TLC flash — up to 3x the density of the prior generation, by "
            "Dell's comparison of a 9500 at 6:1 with a 9200T at 5:1."
        ),
        limits="Up to 40 slots per appliance (24 on the 1500 at launch) · dual-ported · QLC or TLC",
        region_ids=["elite-bay", "elite-nvram"],
        options=[
            CatalogOption(
                id="e3-tlc",
                name="TLC E3 NVMe drives",
                summary="Triple-level-cell flash for the performance-first estate.",
                details=L(
                    standard=(
                        "TLC (triple-level cell) NAND stores three bits per "
                        "cell — the endurance-and-latency choice. E3 is the "
                        "EDSFF low-profile form factor replacing 2.5″ drives "
                        "industry-wide: more silicon per slot, better airflow, "
                        "and part of how 40 drives fit in 3U where 25 fit in "
                        "2U. StorageReview lists TLC drives at 3.84, 7.68 and "
                        "15.36 TB."
                    ),
                    novice=(
                        "Flash memory stores data in tiny cells. TLC flash stores "
                        "three bits in each cell. Compared with denser kinds it "
                        "lasts through more rewriting and responds faster, so it "
                        "is the choice when those matter most. E3 is the shape of "
                        "the drive: a slim new standard that is replacing the "
                        "2.5-inch drive across the industry. It fits more memory "
                        "chips into each slot and lets air flow through more "
                        "easily. That is part of how 40 drives fit into a 3U case "
                        "where 25 fitted into 2U before. StorageReview lists TLC "
                        "drives of 3.84, 7.68 and 15.36 TB."
                    ),
                    expert=(
                        "Three bits per cell: the endurance and latency choice. "
                        "E3 is the EDSFF low-profile form factor replacing "
                        "2.5-inch, part of how 40 drives fit in 3U where 25 fit "
                        "in 2U. StorageReview lists 3.84, 7.68 and 15.36 TB."
                    ),
                ),
            ),
            CatalogOption(
                id="e3-qlc",
                name="QLC E3 NVMe drives",
                summary="Quad-level-cell flash for capacity-first economics.",
                details=L(
                    standard=(
                        "QLC (quad-level cell) NAND stores four bits per cell — "
                        "denser and cheaper per terabyte, at some cost in write "
                        "endurance the array's cache-fronted write path is "
                        "designed to absorb. StorageReview lists the QLC drive "
                        "at 30.72 TB. QLC behind the 6:1 reduction "
                        "guarantee is how the 5.8 PB-effective headline is "
                        "reached."
                    ),
                    novice=(
                        "QLC flash stores four bits in each cell where TLC stores "
                        "three. That makes it hold more and cost less for each "
                        "terabyte. The drawback is that it wears out sooner when "
                        "written to often. The Elite is designed to soften that, "
                        "because new writes land first in a separate fast cache "
                        "and reach the QLC drives later. StorageReview lists the "
                        "QLC drive at 30.72 TB. Filling the slots with QLC "
                        "drives, and counting on the guaranteed six-to-one "
                        "shrinking of data, is how Dell arrives at its headline "
                        "figure of 5.8 PB of effective capacity."
                    ),
                    expert=(
                        "Four bits per cell: denser and cheaper per terabyte, "
                        "with lower write endurance that the cache-fronted write "
                        "path is designed to absorb. StorageReview lists 30.72 "
                        "TB. QLC behind the 6:1 guarantee is how 5.8 PB effective "
                        "is reached."
                    ),
                ),
            ),
            CatalogOption(
                id="nvme-nvram",
                name="Persistent write cache (SDPM)",
                summary="Writes acknowledge from mirrored, battery-backed memory.",
                details=L(
                    standard=(
                        "Every incoming write lands in a persistent cache, "
                        "mirrored across both nodes, before the host is "
                        "acknowledged — it is why write latency stays flat while "
                        "the capacity drives are busy destaging. The prior "
                        "generation used NVRAM drives in the front bay for this. "
                        "By StorageReview's account Elite uses software-defined "
                        "persistent memory instead: "
                        + term(
                            "software-defined persistent memory",
                            "battery-backed DDR5 that the firmware copies to an "
                            "M.2 flash device on power loss"
                        )
                        + ", which hands the drive slots back to capacity."
                    ),
                    novice=(
                        "When a computer sends data to be saved, the Elite first "
                        "puts it in a fast holding area called a cache, and keeps "
                        "a copy of it on each of its two controller nodes. Only "
                        "then does it tell the computer the data is safe. The "
                        "cache is built so that its contents survive a power cut. "
                        "This is why saving stays quick even while the main "
                        "drives are busy: moving data from the cache onto those "
                        "drives happens afterwards. The previous generation used "
                        "special drives in the front slots for this cache. "
                        "According to StorageReview, the Elite uses ordinary "
                        "memory backed by a battery. If the power fails, the "
                        "system copies that memory onto a small flash device. The "
                        "front slots that the special drives used to take are now "
                        "free for storage."
                    ),
                    expert=(
                        "Writes land in a persistent cache mirrored across both "
                        "nodes before the host is acknowledged, keeping write "
                        "latency flat during destage. The prior generation used "
                        "NVRAM drives in the front bay; per StorageReview, Elite "
                        "uses software-defined persistent memory: battery-backed "
                        "DDR5 copied to M.2 flash on power loss, returning the "
                        "slots to capacity."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="reduction",
        name="Data reduction — the 6:1 guarantee",
        blurb=(
            "Always-on inline deduplication and compression, now guaranteed "
            "at 6:1 — raised from the prior generation's 5:1."
        ),
        limits="Always-on · guarantee subject to Dell's program terms",
        region_ids=["elite-cpu-a", "elite-cpu-b", "elite-bay"],
        options=[
            CatalogOption(
                id="drr-guarantee",
                name="6:1 data reduction guarantee",
                summary="Dell guarantees 6 TB stored per TB of flash, under its program terms.",
                details=L(
                    standard=(
                        "Data reduction ratio (DRR) is "
                        + term(
                            "DRR",
                            "how many terabytes of host data fit per terabyte of "
                            "physical flash after deduplication and compression"
                        )
                        + ". Elite raises Dell's guaranteed floor from 5:1 to 6:1 — "
                        "the vendor's own 'industry-best' claim — and it is the "
                        "multiplier that turns the 40-slot bay into up to 5.8 PB "
                        "effective. Dell's footnote limits it to new arrays first "
                        "installed with PowerStoreOS 5.0. As with every reduction "
                        "guarantee, real ratios depend on the data; pre-compressed "
                        "or encrypted workloads reduce less."
                    ),
                    novice=(
                        "Storage systems make data smaller before saving it, by "
                        "keeping only one copy of anything repeated and by "
                        "compressing the rest. The data reduction ratio says how "
                        "much that achieves: how many terabytes of a customer's "
                        "data fit on one terabyte of actual flash. Dell "
                        "guarantees a minimum. With the Elite it raises that "
                        "minimum from five to one to six to one, which Dell "
                        "itself calls the best in the industry. That ratio is "
                        "what turns 40 drive slots into as much as 5.8 PB of "
                        "effective space. A footnote from Dell limits the "
                        "guarantee to new systems first installed with "
                        "PowerStoreOS 5.0. As with every such guarantee, what you "
                        "actually get depends on your data. Data that has already "
                        "been compressed or encrypted shrinks less."
                    ),
                    expert=(
                        "Guaranteed floor raised from 5:1 to 6:1 (Dell's own "
                        "'industry-best' claim): the multiplier behind 5.8 PB "
                        "effective from 40 slots. Limited by Dell's footnote to "
                        "new arrays first installed with PowerStoreOS 5.0. "
                        "Pre-compressed or encrypted data reduces less."
                    ),
                ),
            ),
            CatalogOption(
                id="inline-services",
                name="Enhanced inline dedupe & compression",
                summary="Reduction runs in the write path, not as an afterthought.",
                details=L(
                    standard=(
                        "Deduplication and compression happen inline, before "
                        "data lands on flash, on the nodes' extra cores. "
                        "Running reduction inline rather than as a scheduled "
                        "post-process is what lets the guarantee be a floor "
                        "rather than a best case."
                    ),
                    novice=(
                        "The Elite removes duplicate data and compresses what is "
                        "left as the data arrives, before it is written to the "
                        "flash drives. That work is done on the extra processor "
                        "cores in the controller nodes. Some systems save the "
                        "data first and shrink it later as a scheduled job. Doing "
                        "it on arrival is what lets Dell promise the six-to-one "
                        "figure as a minimum, and not just as the result on a "
                        "good day."
                    ),
                    expert=(
                        "Reduction runs inline on the nodes' extra cores before "
                        "data lands on flash. Inline, not scheduled post-process, "
                        "is what makes the guarantee a floor."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="frontend",
        name="Front-end connectivity",
        blurb=(
            "Up to 40 network ports per appliance — twice the current "
            "generation, in Dell's words — fed by PCIe Gen 5."
        ),
        limits="Up to 40 ports per appliance · both nodes must match",
        region_ids=["elite-io-a", "elite-io-b"],
        options=[
            CatalogOption(
                id="fc64",
                name="64 Gb Fibre Channel (128 Gb-ready)",
                summary="The SAN personality, one speed grade ahead of the estate.",
                details=L(
                    standard=(
                        "Fibre Channel remains the enterprise SAN's transport "
                        "of record; Elite ships 64 Gb ports with the optics "
                        "path ready for 128 Gb. Both nodes carry matching "
                        "modules so either node can serve any host path — the "
                        "multipathing that makes the trace's cutover invisible."
                    ),
                    novice=(
                        "Fibre Channel is a kind of network made only for "
                        "connecting computers to storage, and it is still what "
                        "large organisations use for that. The Elite comes with "
                        "ports that run at 64 gigabits, built so that they can be "
                        "raised to 128 later. Both controller nodes have the same "
                        "set of ports, so either node can serve any connected "
                        "computer. Each computer therefore has more than one "
                        "route to its data. That is what lets the switch from the "
                        "old system to the new one, in this twin's trace, happen "
                        "without the computers noticing."
                    ),
                    expert=(
                        "64 Gb FC with the optics path ready for 128 Gb. Matching "
                        "modules on both nodes so either serves any host path: "
                        "the multipathing that makes the trace's cutover "
                        "invisible."
                    ),
                ),
            ),
            CatalogOption(
                id="eth100",
                name="100 Gb Ethernet (200/400 Gb-ready)",
                summary="iSCSI, NVMe-oF and file traffic at AI-era speeds.",
                details=(
                    "100 GbE ports carry iSCSI, NVMe over TCP, NFS and SMB, "
                    "with the platform ready for 200/400 Gb Ethernet. "
                    "Dell's 3x throughput claim (a 9500 against a 9200T, "
                    "70/30 read/write, 1 MB blocks) rides on these ports "
                    "plus the larger port count."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="interconnect",
        name="Node interconnect & cluster network",
        blurb=(
            "Two different wires. A 200 Gb RDMA link joins the two "
            "controller nodes inside the Elite; an Ethernet cluster network "
            "joins the appliances, and mixed-generation rebalancing runs "
            "on that one."
        ),
        limits="Node link inside each appliance · cluster network via top-of-rack switches",
        region_ids=["cluster-mesh", "elite-board-a", "elite-board-b"],
        options=[
            CatalogOption(
                id="rdma-200",
                name="200 Gb RDMA node interconnect",
                summary="The in-chassis link that mirrors writes between the two nodes.",
                details=L(
                    standard=(
                        "RDMA (remote direct memory access) lets one node "
                        "place data directly in its partner's memory without "
                        "a CPU round trip on either side. On Elite the link "
                        "is cable-free, routed across the midplane, and "
                        "dedicated to write ingest — the mirroring every "
                        "acknowledged write needs. StorageReview puts it at "
                        "200 GbE on the 5500 and 9500 and 100 GbE on the "
                        "1500, against 2× 10 GbE in the prior generation. It "
                        "does not leave the chassis."
                    ),
                    novice=(
                        "The two controller nodes in an Elite keep a copy of "
                        "every incoming write on each other, and they need a very "
                        "fast link to do it. RDMA is the technique that link "
                        "uses. It lets one node put data straight into the "
                        "other's memory, without either processor having to stop "
                        "and handle it. In the Elite the link has no cable. It "
                        "runs across the board that both nodes plug into, and it "
                        "is used for nothing but those incoming writes. "
                        "StorageReview puts it at 200 gigabits on the 5500 and "
                        "9500 and 100 gigabits on the 1500, where the previous "
                        "generation had two 10-gigabit links. It never leaves the "
                        "case."
                    ),
                    expert=(
                        "Cable-free across the midplane and dedicated to write "
                        "ingest, the mirroring every acknowledged write needs. "
                        "Per StorageReview 200 GbE on the 5500 and 9500 and 100 "
                        "GbE on the 1500, against 2x 10 GbE before. It does not "
                        "leave the chassis."
                    ),
                ),
            ),
            CatalogOption(
                id="cluster-network",
                name="Intra-cluster Ethernet network",
                summary="The path between appliances, and the one migrations take.",
                details=L(
                    standard=(
                        "Appliances in one PowerStore cluster reach each other "
                        "over internal management and data networks that run "
                        "through the top-of-rack Ethernet switches; Dell's "
                        "clustering white paper says volume migration between "
                        "appliances uses the data network. This is the strip "
                        "drawn between the two generations, and the wire the "
                        "twin's rebalance runs on. Its speed in the trace is "
                        "illustrative."
                    ),
                    novice=(
                        "A cluster is several PowerStore systems managed as one. "
                        "They talk to each other over ordinary Ethernet, through "
                        "the network switches at the top of the rack, using "
                        "networks set aside for management and for data. Dell's "
                        "white paper on clustering says that when a volume is "
                        "moved from one system to another, it travels over the "
                        "data network. This is the strip drawn between the two "
                        "generations on the map, and the wire the twin's "
                        "rebalancing runs on. The speed it is given in the trace "
                        "is an example, not a published figure."
                    ),
                    expert=(
                        "Cluster members reach each other over internal "
                        "management and data networks through the top-of-rack "
                        "Ethernet switches; per Dell's clustering white paper, "
                        "inter-appliance volume migration uses the data network. "
                        "The strip between the generations, and the wire the "
                        "rebalance runs on. Trace speed illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="modernization",
        name="Modernization — clustering & in-place upgrades",
        blurb=(
            "The launch's signature: grow, refresh and upgrade the estate "
            "without a migration project. This category is the twin's whole "
            "trace, sold as line items."
        ),
        limits="Mixed generations in one cluster · up to 4 appliances · no forklift required",
        region_ids=["cluster-mesh", "prior-cpu-a", "prior-cpu-b", "elite-mgmt-a", "elite-mgmt-b"],
        options=[
            CatalogOption(
                id="mixed-gen-cluster",
                name="Mixed-generation clustering",
                summary="Existing PowerStore arrays join an Elite cluster live.",
                details=L(
                    standard=(
                        term(
                            "mixed-generation clustering",
                            "A prior-generation PowerStore joins the Elite's "
                            "cluster with no service interruption: one management "
                            "plane, one pool, two hardware generations"
                        )
                        + ". Volumes then rebalance live over the cluster network. "
                        "This is the option the twin's whole trace demonstrates — "
                        "the downtime counter pinned at zero is this line item "
                        "working."
                    ),
                    novice=(
                        "An older PowerStore can join the same cluster as a new "
                        "Elite without any service being interrupted. From then "
                        "on there is one place to manage both, one shared pool of "
                        "storage, and two generations of hardware working side by "
                        "side. Volumes are then moved between them over the "
                        "cluster network while they stay in use. This is the "
                        "option that the whole of this twin's trace demonstrates. "
                        "The downtime counter that stays at zero all the way "
                        "through is this item doing its job."
                    ),
                    expert=(
                        "A prior-generation PowerStore joins the Elite's cluster "
                        "with no service interruption: one management plane, one "
                        "pool, two generations, then live rebalance over the "
                        "cluster network. The trace's subject; the zero downtime "
                        "counter is this line item."
                    ),
                ),
            ),
            CatalogOption(
                id="controller-swap",
                name="In-place controller upgrades",
                summary="Swap the brains, keep the chassis, drives and data.",
                details=L(
                    standard=(
                        "Within an Elite appliance, future controller "
                        "generations are meant to swap into the same chassis "
                        "without replacing the E3 drives or migrating data — "
                        "the modular architecture TechTarget's coverage "
                        "highlights, and what Dell's Lifecycle Extension "
                        "program calls data-in-place upgrades. "
                        "The refresh cycle shrinks from 'replace the array' to "
                        "'replace the canisters'."
                    ),
                    novice=(
                        "The controllers are the parts of the system that do the "
                        "computing. In an Elite they are meant to be replaceable "
                        "with a future generation, in the same case, without "
                        "changing the drives and without moving any data. "
                        "Coverage by TechTarget picks out this modular design, "
                        "and Dell's Lifecycle Extension programme calls the "
                        "result a data-in-place upgrade. Keeping the system up to "
                        "date then means swapping two modules. It no longer means "
                        "replacing the whole thing."
                    ),
                    expert=(
                        "Future controller generations are meant to swap into the "
                        "same chassis, keeping the E3 drives and data in place: "
                        "the modular architecture TechTarget highlights, and "
                        "Lifecycle Extension's data-in-place upgrade. Refresh "
                        "becomes 'replace the canisters'."
                    ),
                ),
            ),
            CatalogOption(
                id="repurpose",
                name="Repurpose the prior generation",
                summary="The old array takes a second role instead of a skip.",
                details=L(
                    standard=(
                        "After cutover, the older appliance stays a cluster "
                        "member and is reassigned — snapshot retention, test "
                        "and development estate. Because it never left "
                        "the cluster, the reassignment is a policy change, not "
                        "a project. Making it a replication target is a different "
                        "move: PowerStore replicates between clusters, so the "
                        "appliance is removed and redeployed as a remote system. "
                        "Either way, refresh stops producing e-waste on a "
                        "schedule."
                    ),
                    novice=(
                        "Once the work has moved to the new system, the old one "
                        "stays in the cluster and is given a lighter job, such as "
                        "keeping older saved copies or serving testing and "
                        "development. Because it never left the cluster, giving "
                        "it that job is a change of settings and not a project. "
                        "Making it the place that receives copies for disaster "
                        "recovery is a different matter. PowerStore sends those "
                        "copies between separate clusters, so the old system "
                        "would have to be removed from this one and set up again "
                        "as a remote system. In both cases, replacing equipment "
                        "no longer means throwing equipment away on a schedule."
                    ),
                    expert=(
                        "After cutover the older appliance stays in the cluster "
                        "for snapshot retention or test and development: a policy "
                        "change. As a replication target it must be removed and "
                        "redeployed as a remote system, since PowerStore "
                        "replicates between clusters. Either way refresh stops "
                        "producing e-waste."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="autonomous",
        name="Autonomous operations",
        blurb=(
            "Built-in AI that balances, tunes and forecasts continuously — "
            "Dell's claim: up to 95% less manual effort."
        ),
        limits="Cluster-wide · always-on",
        region_ids=["elite-mgmt-a", "elite-mgmt-b"],
        options=[
            CatalogOption(
                id="ai-balancing",
                name="Continuous workload balancing",
                summary="Placement and load decisions made by the array, not a human.",
                details=(
                    "The platform watches every volume's behavior and "
                    "moves work between nodes, appliances and generations "
                    "to keep the cluster balanced — the day-2 form of the "
                    "same machinery the join trace shows once. Dell "
                    "attributes the 'up to 95% less manual effort' figure "
                    "to this automation layer; treat it as the vendor's "
                    "own benchmark of toil removed."
                ),
            ),
            CatalogOption(
                id="aiops",
                name="CloudIQ / APEX AIOps integration",
                summary="Fleet-level health, forecasting and anomaly detection.",
                details=(
                    "Telemetry streams to Dell's AIOps service for "
                    "capacity forecasting, performance anomaly detection "
                    "and fleet health scoring — the pipeline this repo's "
                    "DellCloudIQ twin walks through end to end."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="resilience",
        name="Resilience & cyber recovery",
        blurb=(
            "Replication, snapshots, and byte-level ransomware detection "
            "on the primary array."
        ),
        limits="Cyber Detect from Q3 2026 on PowerStore",
        region_ids=["elite-nvram", "elite-bbu-a", "elite-bbu-b", "prior-bay"],
        options=[
            CatalogOption(
                id="replication",
                name="Native replication & snapshots",
                summary="Async replication and space-efficient snapshots, in the OS.",
                details=(
                    "Volume snapshots and asynchronous replication are "
                    "PowerStoreOS features, not add-ons — and the "
                    "repurposed prior-generation array is their natural "
                    "target, which is exactly the second job the trace "
                    "assigns it."
                ),
            ),
            CatalogOption(
                id="cyber-detect",
                name="Dell Cyber Detect",
                summary="ML ransomware detection against snapshots, at the byte level.",
                details=L(
                    standard=(
                        "Cyber Detect inspects snapshot content at the byte "
                        "level — entropy, not file names — to name the last "
                        "clean copy after an attack. Dell cites 99.99% "
                        "effectiveness from an Omdia/ESG report commissioned "
                        "by Index Engines, whose analysis engine it uses. It "
                        "reaches PowerStore in Q3 2026; this "
                        "repo's DellCyberDetect twin is that product's own "
                        "story, told in full."
                    ),
                    novice=(
                        "Ransomware scrambles a victim's data. Afterwards the "
                        "urgent question is which saved copy is the most recent "
                        "one from before the damage. Cyber Detect answers it by "
                        "examining what is actually inside each saved copy, "
                        "looking at how random the contents appear, not at what "
                        "the files are called. Dell quotes 99.99% effectiveness. "
                        "That figure comes from a report by Omdia/ESG which was "
                        "paid for by Index Engines, the company whose analysis "
                        "software Dell uses. The feature reaches PowerStore in "
                        "the third quarter of 2026. This repo's DellCyberDetect "
                        "twin tells that product's story in full."
                    ),
                    expert=(
                        "Byte-level inspection of snapshot content (entropy, not "
                        "file names) to name the last clean copy. 99.99% "
                        "effectiveness per an Omdia/ESG report commissioned by "
                        "Index Engines, whose engine it uses. On PowerStore in Q3 "
                        "2026; see the DellCyberDetect twin."
                    ),
                ),
            ),
            CatalogOption(
                id="vaulting",
                name="BBU-backed cache vaulting",
                summary="No acknowledged write is lost to a power cut.",
                details=L(
                    standard=(
                        "Battery backup units power each node just long enough "
                        "on AC loss to copy cached writes from memory to "
                        "non-volatile flash. The contract is inherited unchanged from the "
                        "prior generation — availability features carry "
                        "across generations the same way cluster membership "
                        "does."
                    ),
                    novice=(
                        "Each controller node has a battery. If the mains power "
                        "fails, the battery keeps the node running just long "
                        "enough to copy the writes still held in memory onto "
                        "flash storage, which keeps its contents without power. "
                        "This saving step is called vaulting. The promise is "
                        "exactly the same as in the previous generation. Features "
                        "that keep the system available carry over from one "
                        "generation to the next, in the same way that belonging "
                        "to a cluster does."
                    ),
                    expert=(
                        "On AC loss the BBUs power each node long enough to copy "
                        "cached writes from memory to non-volatile flash. The "
                        "contract is inherited unchanged from the prior "
                        "generation."
                    ),
                ),
            ),
        ],
    ),
]
