"""Component catalog for the PowerEdge R9825 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the map's regions
via ``region_ids`` so the UI can light up where an option physically lives.
Copy is written for a technically skilled reader new to the product: Dell and
industry vocabulary (EPYC, RDIMM, MRDIMM, E3.S, BOSS, PERC, OCP, DLC, iDRAC)
is spelled out on first use. Counts and ratings are from Dell's R9825 and
R9815 product pages (see anatomy.py); the last three categories describe the
consolidation the twin traces, and their figures are the twin's own and
labelled illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_OLD = [f"old-s{i:02d}" for i in range(1, 14)]
_FANS = [f"fan-{i}" for i in range(1, 6)]
_DIMMS = ["dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=(
            "Two servers on the same processor generation: two sockets in "
            "3U, or one socket in 2U."
        ),
        limits="R9825: 3U, two sockets, up to 512 cores. R9815: 2U, one socket, up to 256 cores (Dell)",
        region_ids=["new-3u"],
        options=[
            CatalogOption(
                id="r9825",
                name="PowerEdge R9825",
                summary="Two sockets in 3U: up to 512 cores and 32 memory slots.",
                details=(
                    "The server the twin draws. Dell lists two 6th-"
                    "generation AMD EPYC processors (code name Venice) of "
                    "up to 256 cores each, 32 DDR5 slots, up to 32 E3.S "
                    "drives and up to eight PCIe Gen6 slots in a 3U "
                    "chassis 131.3 mm high. Dell announced it on May 19, "
                    "2026 and said it would be available in the second "
                    "half of 2026; its product page shows no price and "
                    "offers only a sales contact, so the twin does not "
                    "claim it is shipping. One wording difference is worth "
                    "knowing: Dell's press release says \"up to 256 cores "
                    "per system\" for the pair of models, while the R9825 "
                    "product page says up to 512. The twin follows the "
                    "product page."
                ),
            ),
            CatalogOption(
                id="r9815",
                name="PowerEdge R9815",
                summary="One socket in 2U: up to 256 cores and 16 memory slots.",
                details=(
                    "The sibling. One processor of up to 256 cores, 16 "
                    "DDR5 slots (up to 4 TB of RDIMM), up to 24 E3.S "
                    "drives, up to four fans, in a 2U chassis 86.8 mm "
                    "high. It is the same consolidation at half the size, "
                    "and by the twin's core count it holds eight of the "
                    "old row's servers. Two of them take 4U against the "
                    "R9825's 3U, but they are two failure domains instead "
                    "of one, which is the trade the availability category "
                    "below is about."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb="AMD EPYC, 6th generation. The core count is the product.",
        limits="Up to 256 cores per processor (Dell). Model numbers and power ratings not listed",
        region_ids=["cpu-1", "cpu-2"],
        options=[
            CatalogOption(
                id="two-processors",
                name="Two processors, 512 cores",
                summary="The full build, and the one the trace assumes.",
                details=L(
                    standard=(
                        "Two EPYC 9006-series processors in AMD's SP7 socket, "
                        "256 cores and 512 threads each. For scale, the "
                        "densest two-socket server of the generation the twin "
                        "retires had 56 cores. Dell's page lists no model "
                        "numbers, clock speeds or thermal design power, so "
                        "the twin's wattage for a loaded server is "
                        "illustrative and its capacity sum counts a new core "
                        "as one old core, with no credit for speed."
                    ),
                    novice=(
                        "The processor is the chip that does a server's "
                        "computing, and a core is one independent worker inside "
                        "it. This build has two processors with 256 cores each. "
                        "Each core can also keep two streams of work going at "
                        "once, called threads, which gives 512 threads per "
                        "processor. To see how large that is: the most tightly "
                        "packed two-processor server of the generation being "
                        "retired had 56 cores in total. Dell's page does not list "
                        "the exact models, their speeds, or how much heat they "
                        "are designed to give off. So the twin's figure for how "
                        "much electricity a busy server draws is only an example. "
                        "And when the twin adds up capacity, it counts one new "
                        "core as equal to one old core, giving the new chip no "
                        "credit for being faster."
                    ),
                    expert=(
                        "Two EPYC 9006-series in SP7, 256 cores and 512 threads "
                        "each; the densest two-socket server of the retired "
                        "generation had 56 cores. No model numbers, clock speeds "
                        "or TDP on Dell's page, so loaded wattage is illustrative "
                        "and the capacity sum counts a new core as one old core."
                    ),
                ),
            ),
            CatalogOption(
                id="one-processor",
                name="One processor fitted",
                summary="A single-processor R9825, which Dell ties to its largest accelerator option.",
                details=(
                    "Dell lists up to two 675 W double-wide, full-length "
                    "accelerators in a single-processor configuration, "
                    "which implies the second socket's space or power is "
                    "given over to them. With one processor the server "
                    "has 256 cores and half the memory slots in use. Dell "
                    "does not say which slots or risers remain usable, "
                    "and the twin does not guess."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "Thirty-two DDR5 slots. In a consolidation, memory usually "
            "runs out before cores do."
        ),
        limits="32 slots: 8 TB RDIMM at up to 8,000 MT/s, or 4 TB MRDIMM at up to 12,800 MT/s (Dell)",
        region_ids=_DIMMS,
        options=[
            CatalogOption(
                id="rdimm",
                name="RDIMM, for capacity",
                summary="Registered DDR5: up to 8 TB across 32 slots.",
                details=L(
                    standard=(
                        "An RDIMM (registered dual in-line memory module) is "
                        "the ordinary server memory module. Dell lists up to "
                        "8 TB at up to 8,000 MT/s (megatransfers per second), "
                        "which means 256 GB modules in every slot. Thirteen "
                        "old servers with 384 GB each, a common build and an "
                        "illustrative one, hold about 5 TB between them; that "
                        "fits, but only with large modules, and memory is "
                        "often the largest line on the quote."
                    ),
                    novice=(
                        "Memory is the fast working space a server uses while "
                        "programs are running, and it comes on small plug-in "
                        "boards called modules. The RDIMM is the ordinary kind "
                        "for servers. Dell lists up to 8 TB in total, working at "
                        "up to 8,000 MT/s, a measure of how quickly data moves in "
                        "and out. Reaching 8 TB means a 256 GB module in every "
                        "one of the 32 slots. Is that enough for the job in this "
                        "twin? Thirteen old servers with 384 GB each, a common "
                        "build chosen here as an example, hold about 5 TB between "
                        "them. That fits, but only by buying large modules, and "
                        "memory is often the most expensive line on the quote."
                    ),
                    expert=(
                        "Standard registered DDR5. Dell lists up to 8 TB at up to "
                        "8,000 MT/s, which is 256 GB in every slot. Thirteen old "
                        "servers at an illustrative 384 GB hold about 5 TB: it "
                        "fits, on large modules, and memory is often the largest "
                        "line on the quote."
                    ),
                ),
            ),
            CatalogOption(
                id="mrdimm",
                name="MRDIMM, for bandwidth",
                summary="Multiplexed-rank DDR5: up to 4 TB, at up to 12,800 MT/s.",
                details=L(
                    standard=(
                        "An MRDIMM (multiplexed-rank DIMM) "
                        + term(
                            "MRDIMM",
                            "reads two ranks of memory chips at once through a "
                            "multiplexer, so the processor sees a faster channel"
                        )
                        + ". Dell lists up to 12,800 MT/s and a 4 TB ceiling, half "
                        "the RDIMM figure. It suits analytics and in-memory "
                        "databases, where 512 cores would otherwise wait on "
                        "memory. For a plain virtualization row the capacity "
                        "usually matters more."
                    ),
                    novice=(
                        "An MRDIMM is a faster kind of memory module. The memory "
                        "chips on a module are arranged in groups called ranks. "
                        "An ordinary module reads one rank at a time. An MRDIMM "
                        "reads two at once and merges them, so the processor gets "
                        "data from memory more quickly. Dell lists up to 12,800 "
                        "MT/s for these, against 8,000 for ordinary modules, but "
                        "the most you can fit is 4 TB, half as much. They suit "
                        "work that is limited by how fast memory can be read, "
                        "such as analytics and databases that keep everything in "
                        "memory, where 512 cores would otherwise sit waiting. For "
                        "a row of ordinary virtual machines, having more memory "
                        "usually matters more than having faster memory."
                    ),
                    expert=(
                        "Two ranks read at once through a multiplexer. Dell lists "
                        "up to 12,800 MT/s with a 4 TB ceiling, half the RDIMM "
                        "figure. For analytics and in-memory databases where 512 "
                        "cores would wait on memory; a plain virtualization row "
                        "usually wants the capacity."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and boot",
        blurb="NVMe drives at the front, and a separate mirrored boot module.",
        limits="Up to 16 or 32 E3.S Gen6 NVMe; BOSS-N1/N2 boot mirror; PERC H975i or H965i (Dell)",
        region_ids=["e3s-bay"],
        options=[
            CatalogOption(
                id="e3s-16",
                name="16 E3.S drives",
                summary="The smaller front bay, with a listed maximum of 983.04 TB.",
                details=(
                    "E3.S is a drive shape from the EDSFF family "
                    "(Enterprise and Data Center Standard Form Factor), "
                    "the successor to the 2.5-inch drive. Dell lists up "
                    "to 16 on PCIe Gen6 with 983.04 TB as the maximum, "
                    "which works out at 61.44 TB a drive. A consolidated "
                    "virtualization host often needs few local drives, "
                    "because the virtual machines' disks live on a shared "
                    "array; see the PowerStore twin."
                ),
            ),
            CatalogOption(
                id="e3s-32",
                name="32 E3.S drives",
                summary="The full front bay, for hosts that keep their data locally.",
                details=(
                    "Dell lists up to 32 E3.S Gen6 NVMe drives. This is "
                    "the build for software-defined storage or a large "
                    "local database, where the server is also the "
                    "storage. The capacity Dell's page prints for this "
                    "bay looks like a typing error, so the twin does not "
                    "quote it. The listed RAID controllers are the PERC "
                    "H975i and H965i (PERC is the PowerEdge RAID "
                    "Controller line; the PERC 13 twin follows one write "
                    "through a power cut)."
                ),
            ),
            CatalogOption(
                id="boss",
                name="BOSS boot mirror",
                summary="Two M.2 drives in a hardware mirror, for the operating system only.",
                details=L(
                    standard=(
                        "BOSS is Dell's Boot Optimized Storage Solution: a "
                        "small card with two M.2 NVMe drives in hardware RAID "
                        "1, so the hypervisor boots from a mirrored pair that "
                        "is separate from the data drives. Dell lists the "
                        "BOSS-N1 and N2. It matters more after a "
                        "consolidation than before: this one boot device now "
                        "stands behind 104 workloads."
                    ),
                    novice=(
                        "A server needs somewhere to keep the software it starts "
                        "up from. BOSS is a small card Dell makes for that one "
                        "purpose. It holds two small drives that are exact copies "
                        "of each other, so if one fails the server still starts "
                        "from the other. Keeping the start-up software here also "
                        "keeps it apart from the drives that hold data. Dell "
                        "lists two versions, the BOSS-N1 and N2. It matters more "
                        "after a consolidation than before. Where each old server "
                        "had its own, this one start-up device now stands behind "
                        "all 104 workloads."
                    ),
                    expert=(
                        "Two M.2 NVMe drives in hardware RAID 1, so the "
                        "hypervisor boots from a mirrored pair separate from the "
                        "data drives. BOSS-N1 and N2 listed. After consolidation "
                        "one boot device stands behind 104 workloads."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Expansion and networking",
        blurb=(
            "PCIe Gen6 slots. After a consolidation they carry thirteen "
            "servers' worth of traffic."
        ),
        limits="Up to eight Gen6 x16 slots; one OCP 3.0 slot, two more optional; up to two 675 W accelerators (Dell)",
        region_ids=["riser-1", "riser-2"],
        options=[
            CatalogOption(
                id="pcie-gen6",
                name="PCIe Gen6 slots",
                summary="Up to eight slots with x16 connectors.",
                details=L(
                    standard=(
                        "PCI Express generation 6 doubles the per-lane rate "
                        "of Gen5. Dell's release describes the pair of "
                        "servers as bringing \"increased I/O bandwidth\". For "
                        "a consolidation the practical use is network cards: "
                        "the old row had thirteen servers' ports, and the sum "
                        "of their traffic now has to leave through one "
                        "server's links, with a second path for redundancy."
                    ),
                    novice=(
                        "PCI Express is the standard connection for cards that "
                        "plug into a server, such as network cards. Each new "
                        "generation carries data faster, and generation 6 is "
                        "twice as fast as generation 5 on each of its lanes. "
                        "Dell's announcement says only that the two new servers "
                        "bring \"increased I/O bandwidth\". For a consolidation, "
                        "what this is used for is network cards. The old row had "
                        "thirteen servers' worth of network ports. All the "
                        "traffic that used to pass through them now has to leave "
                        "through the links of a single server, with a second "
                        "route in case the first one fails."
                    ),
                    expert=(
                        "Gen6 doubles Gen5's per-lane rate; Dell's release says "
                        "\"increased I/O bandwidth\". In a consolidation the slots "
                        "carry NICs: thirteen servers' traffic leaves through one "
                        "server's links, plus a redundant path."
                    ),
                ),
            ),
            CatalogOption(
                id="ocp",
                name="OCP network card",
                summary="A network card in the Open Compute Project's slot format.",
                details=(
                    "OCP 3.0 is a standard small card slot for network "
                    "adapters, serviceable from the rear without opening "
                    "the lid. Dell lists one Gen4 slot and an option for "
                    "two Gen6 slots. The twin draws the slot as part of "
                    "the riser blocks."
                ),
            ),
            CatalogOption(
                id="accelerators",
                name="Accelerators",
                summary="Up to two 675 W double-wide cards, or eight 75 W single-wide cards.",
                details=(
                    "Dell lists two 675 W double-wide, full-height, "
                    "full-length accelerators in a single-processor "
                    "configuration, or up to eight 75 W half-height "
                    "cards. This is a processor server that can take a "
                    "GPU, not a GPU server; for those see the XE9780 and "
                    "XE9785L twins."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="Air by default, which is the point of the 3U height.",
        limits="Up to five hot-swap fans; direct liquid cooling optional (Dell)",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="air",
                name="Air cooling",
                summary="Five fans and tall heatsinks; no change to the building.",
                details=L(
                    standard=(
                        "Dell's announcement says the R9825 and R9815 bring "
                        "their core density \"without requiring liquid "
                        "cooling or data center retrofits\". The extra rack "
                        "unit over a conventional 2U two-socket server is "
                        "what buys the heatsink volume and the airflow. This "
                        "is the option the trace assumes, and it is why the "
                        "server can go into the same rack as the row it "
                        "replaces."
                    ),
                    novice=(
                        "Most servers are cooled by fans blowing air across them. "
                        "Very powerful ones often need liquid piped to the chips, "
                        "which means new plumbing in the building. Dell's "
                        "announcement says these two servers deliver their large "
                        "core counts \"without requiring liquid cooling or data "
                        "center retrofits\". The price is height. The R9825 is one "
                        "rack unit taller than a usual two-processor server, and "
                        "that extra space is what makes room for larger heatsinks "
                        "and more air. The trace assumes this option. It is the "
                        "reason the new server can go into the same rack as the "
                        "old servers it replaces."
                    ),
                    expert=(
                        "Per Dell, the density comes \"without requiring liquid "
                        "cooling or data center retrofits\". The third rack unit "
                        "buys heatsink volume and airflow. The trace assumes air, "
                        "which is why the server drops into the old row's rack."
                    ),
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling",
                summary="Cold plates on the processors, fed by a coolant loop.",
                details=L(
                    standard=(
                        "Direct liquid cooling (DLC) replaces the processor "
                        "heatsinks with cold plates and carries most of the "
                        "heat away in liquid. Dell lists it as optional. It "
                        "needs a coolant distribution unit and manifolds in "
                        "or beside the rack; the IR7000 and PhysicsCDU twins "
                        "show that loop. For the same processor generation "
                        "built around liquid from the start, see the M9825 "
                        "twin."
                    ),
                    novice=(
                        "With direct liquid cooling, the metal fins that normally "
                        "sit on each processor are replaced by a flat plate with "
                        "liquid flowing through it. The liquid carries most of "
                        "the heat away. Dell lists this as an option. It is not "
                        "free of consequences: the rack needs a unit that pumps "
                        "and cools the liquid, and pipes to share it out to each "
                        "server. The IR7000 and PhysicsCDU twins show how that "
                        "loop works. The M9825 twin shows a system on the same "
                        "generation of processor that was designed around liquid "
                        "from the beginning."
                    ),
                    expert=(
                        "Optional cold plates on the processors. Needs a CDU and "
                        "manifolds in or beside the rack (see IR7000 and "
                        "PhysicsCDU). For the same generation built around "
                        "liquid, see M9825."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb="Two hot-swap supplies; the load has to fit inside one.",
        limits="Titanium, 1,500 W to 3,200 W, AC or high-voltage DC; 1,400 W at -48 V DC (Dell)",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="psu-3200",
                name="3,200 W Titanium",
                summary="The largest supply listed, on 200 to 240 V AC.",
                details=L(
                    standard=(
                        "Titanium is "
                        + term(
                            "Titanium (power supply)",
                            "the top grade of the 80 PLUS efficiency scheme"
                        )
                        + ". A redundant pair means either supply alone can carry "
                        "the server, so the pair's useful rating is one supply's. "
                        "The twin's illustrative full-load figure for a 512-core "
                        "build is about 1,850 W, well inside 3,200 W, which leaves "
                        "room for accelerators and a full drive bay."
                    ),
                    novice=(
                        "A power supply turns electricity from the wall into the "
                        "kind a server's parts use. Some is always lost as heat "
                        "along the way. Titanium is the highest grade in a common "
                        "rating scheme for how little is lost. The server has two "
                        "supplies so that it keeps running if one fails. That "
                        "only works if one supply alone can carry the whole "
                        "server, so the pair is worth one supply's rating and not "
                        "two. The twin's example figure for a fully busy 512-core "
                        "server is about 1,850 W. That is well inside 3,200 W, "
                        "leaving room for add-in cards and a full set of drives."
                    ),
                    expert=(
                        "80 PLUS Titanium. A redundant pair is rated as one "
                        "supply. The twin's illustrative 512-core full load of "
                        "about 1,850 W sits well inside 3,200 W, leaving headroom "
                        "for accelerators and a full drive bay."
                    ),
                ),
            ),
            CatalogOption(
                id="psu-2400",
                name="2,400 W Titanium",
                summary="A smaller supply that still carries the twin's loaded build alone.",
                details=(
                    "Dell lists a 2,400 W unit for 100 to 240 V AC or "
                    "240 V DC. At the twin's illustrative 1,850 W it "
                    "runs nearer the middle of its range, where supplies "
                    "are most efficient. Whether it suits a real build "
                    "depends on processor power ratings Dell has not "
                    "listed."
                ),
            ),
            CatalogOption(
                id="psu-1500",
                name="1,500 W Titanium",
                summary="For lighter builds; not enough for the twin's loaded server on one supply.",
                details=L(
                    standard=(
                        "Dell lists 1,500 W units for several input "
                        "voltages. One of them cannot carry the twin's "
                        "illustrative 1,850 W alone, so a pair would not be "
                        "redundant for the build the trace describes. It is "
                        "here as the reminder that redundancy is a sum too."
                    ),
                    novice=(
                        "Dell also lists smaller, 1,500 W power supplies. A "
                        "server has two supplies so that either one can keep it "
                        "running if the other fails. The twin's example server "
                        "draws about 1,850 W when busy. One 1,500 W supply cannot "
                        "provide that alone, so a pair of them would not really "
                        "protect this build: lose one and the other is "
                        "overloaded. The option is listed here as a reminder that "
                        "having a spare is something you have to add up as well."
                    ),
                    expert=(
                        "One 1,500 W unit cannot carry the twin's illustrative "
                        "1,850 W, so a pair is not redundant for the traced "
                        "build. Redundancy is a sum too."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and security",
        blurb="One controller to patch where there were thirteen.",
        limits="iDRAC with Redfish and RACADM; version not stated on Dell's page",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac",
                name="iDRAC",
                summary="The always-on management controller.",
                details=L(
                    standard=(
                        "iDRAC (integrated Dell Remote Access Controller) is "
                        "a baseboard management controller: a small computer "
                        "with its own network port that powers the server on "
                        "and off, reads sensors and updates firmware. Dell "
                        "lists the Redfish API (the industry-standard REST "
                        "interface for server management) and the RACADM "
                        "command line. The page does not state the iDRAC "
                        "version. The iDRAC and R770 twins follow what a "
                        "controller like this does before the host starts."
                    ),
                    novice=(
                        "iDRAC is a small, separate computer built into the "
                        "server whose only job is to look after it. It has its "
                        "own network connection. Through it, an administrator who "
                        "is somewhere else can switch the server on and off, read "
                        "its temperatures and other sensors, and update its "
                        "built-in software. Dell lists two ways of giving it "
                        "instructions: Redfish, an industry-standard method that "
                        "lets programs do the asking, and a typed command tool "
                        "called RACADM. The page does not say which version of "
                        "iDRAC is fitted. The iDRAC and R770 twins follow what a "
                        "controller like this does before the main server starts."
                    ),
                    expert=(
                        "The BMC: own network port, power control, sensors, "
                        "firmware update. Redfish and RACADM listed; version not "
                        "stated. See the iDRAC and R770 twins for what it does "
                        "before the host starts."
                    ),
                ),
            ),
            CatalogOption(
                id="security",
                name="Firmware and supply-chain checks",
                summary="Signed firmware, Secure Boot and component verification.",
                details=(
                    "Dell lists cryptographically signed firmware, Secure Boot, "
                    "Secure Component Verification ("
                    + term(
                        "Secure Component Verification",
                        "a check that the parts in the delivered server are the "
                        "ones the factory fitted"
                    )
                    + ") and self-encrypting drives with local or external key "
                    "management. With the row's work on one machine, one firmware "
                    "flaw reaches everything, so these matter in proportion."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="old-row",
        name="What it replaces",
        blurb=(
            "The old row decides the ratio. Dell says 13 to 1; the build "
            "behind that figure is not published."
        ),
        limits="The twin's row: 13 x 2U, 32 cores each, 416 cores, 26U (illustrative)",
        region_ids=_OLD,
        options=[
            CatalogOption(
                id="mid-range-row",
                name="A mid-range old row",
                summary="Two 16-core processors per server: thirteen fit by core count alone.",
                details=L(
                    standard=(
                        "The row the trace retires. Thirteen two-socket 2U "
                        "servers with 32 cores each are 416 cores, and 416 "
                        "is less than 512, so the row fits with 96 cores "
                        "spare even if a new core does no more work than an "
                        "old one. By the same count sixteen such servers "
                        "would fit. Every figure for the old row is the "
                        "twin's own and illustrative."
                    ),
                    novice=(
                        "This is the row of old servers the trace switches off. "
                        "There are thirteen of them. Each has two processors and "
                        "32 cores, so the row has 13 times 32, which is 416 "
                        "cores. The new server has 512. Since 416 is less than "
                        "512, the whole row fits with 96 cores to spare, even if "
                        "a new core does no more work than an old one. Counted "
                        "the same way, sixteen such servers would fit. Every "
                        "figure for the old row was chosen by the twin as an "
                        "example. None of them comes from Dell."
                    ),
                    expert=(
                        "Thirteen two-socket 2U servers at 32 cores: 416 cores, "
                        "under 512 with 96 spare at one-for-one, and sixteen such "
                        "servers would fit. All old-row figures are the twin's "
                        "own and illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="dense-row",
                name="A dense old row",
                summary="Two 28-core processors per server: only nine fit by core count.",
                details=L(
                    standard=(
                        "The densest two-socket build of Dell's 14th "
                        "generation had two 28-core processors, 56 cores. "
                        "Thirteen of those are 728 cores, which is more than "
                        "512. Against such a row, 13 to 1 holds only if each "
                        "new core does about 1.4 times the work of an old "
                        "one. That is plausible for processors seven or "
                        "eight years apart, but it is a performance claim "
                        "and needs a benchmark, where the mid-range case "
                        "needs only counting. Dell's footnote for its 13-to-"
                        "1 figure was not in any source the twin could open."
                    ),
                    novice=(
                        "Not every old row is as modest as the one in the trace. "
                        "The most powerful two-processor server of Dell's 14th "
                        "generation had 56 cores. Thirteen of those add up to 728 "
                        "cores, which is more than the new server's 512. Against "
                        "a row like that, replacing thirteen with one works only "
                        "if each new core does about 1.4 times the work of an old "
                        "one. For chips made seven or eight years apart that is "
                        "believable. But it is a claim about speed, and it needs "
                        "a measured test to back it. The mid-range row needs "
                        "nothing more than counting. Dell attaches a footnote to "
                        "its 13-to-1 figure, and the twin could not find that "
                        "footnote in any source it was able to open."
                    ),
                    expert=(
                        "14th-generation maximum was 2 x 28 cores; thirteen are "
                        "728 cores, over 512. 13 to 1 then needs about 1.4x "
                        "per-core performance: plausible across seven or eight "
                        "years, but a benchmark claim where the mid-range case is "
                        "counting. Dell's footnote for the ratio was not in any "
                        "source opened."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="migration",
        name="How the workloads move",
        blurb="The sum is quick. The move is one decision per workload.",
        limits="The twin's move: 104 workloads, one planned restart each (illustrative)",
        region_ids=["dc-network"],
        options=[
            CatalogOption(
                id="cold-migration",
                name="Planned restart (cold migration)",
                summary="Shut down, move, start: required between Intel and AMD hosts.",
                details=L(
                    standard=(
                        "A running virtual machine has been told which "
                        "processor features it may use, and Intel's and "
                        "AMD's differ, so mainstream hypervisors refuse to "
                        "move one live between the two families. The old row "
                        "in this twin is Intel and the R9825 is AMD, so each "
                        "workload is shut down, moved and started again in a "
                        "window its owner agrees to. That is why the trace's "
                        "longest stage is the move and why plannedRestarts "
                        "ends at 104."
                    ),
                    novice=(
                        "A virtual machine is a whole computer that exists as "
                        "software, and many of them share one real server. When a "
                        "virtual machine starts, it is told what the processor "
                        "underneath it can do. Intel's and AMD's processors "
                        "differ in those details. For that reason the common "
                        "systems for running virtual machines refuse to move one "
                        "between the two makes while it is still running. In this "
                        "twin the old servers are Intel and the R9825 is AMD. So "
                        "each workload is shut down, moved, and started again, at "
                        "a time its owner has agreed to. That is why the move is "
                        "the longest stage in the trace, and why the count of "
                        "planned restarts ends at 104, one for each workload."
                    ),
                    expert=(
                        "Mainstream hypervisors do not live-migrate between Intel "
                        "and AMD feature sets. The old row is Intel and the R9825 "
                        "is AMD, so each workload is shut down, moved and "
                        "restarted in an agreed window: hence the longest stage, "
                        "and plannedRestarts ending at 104."
                    ),
                ),
            ),
            CatalogOption(
                id="live-migration",
                name="Live migration",
                summary="No restart, when the old row is already AMD EPYC.",
                details=L(
                    standard=(
                        "If the servers being retired are older AMD EPYC "
                        "machines, a hypervisor can usually move running "
                        "virtual machines onto the new host by masking the "
                        "newer processor's extra features, at the cost of "
                        "not using them until each machine next restarts. "
                        "The trace does not take this path. Whether a given "
                        "hypervisor release supports it for these processors "
                        "is for its vendor to say."
                    ),
                    novice=(
                        "Things are easier if the old servers are also AMD. Then "
                        "the software that runs the virtual machines can usually "
                        "move them to the new server while they keep running. It "
                        "does this by hiding the new processor's extra abilities, "
                        "so that each virtual machine still sees a chip like the "
                        "one it started on. The cost is that those extra "
                        "abilities go unused until each machine is next "
                        "restarted. The trace does not go this way. Whether a "
                        "particular version of that software can do this for "
                        "these processors is a question only its maker can "
                        "answer."
                    ),
                    expert=(
                        "From older EPYC hosts a hypervisor can usually "
                        "live-migrate by masking the newer features, which stay "
                        "unused until each VM's next restart. Not the traced "
                        "path. Support for these processors is for the hypervisor "
                        "vendor to state."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="availability",
        name="Availability design",
        blurb=(
            "Thirteen servers failed one at a time. One server fails all "
            "at once."
        ),
        limits="One host down: 8 workloads before, 104 after (the twin's arithmetic)",
        region_ids=["new-3u"],
        options=[
            CatalogOption(
                id="single-host",
                name="One server",
                summary="The 13-to-1 of the headline, with everything in one failure domain.",
                details=L(
                    standard=(
                        "What the trace draws, to keep the arithmetic "
                        "visible. Redundant supplies, hot-swap fans and a "
                        "mirrored boot device cover the common failures, but "
                        "a failed processor, a firmware update or a "
                        "hypervisor crash stops all 104 workloads. It is "
                        "acceptable for test and batch work and rarely for "
                        "anything else."
                    ),
                    novice=(
                        "This is the setup the trace shows: everything on one "
                        "server, which keeps the sums easy to follow. The server "
                        "has spares for the things that fail most often. It has "
                        "two power supplies, fans that can be replaced while it "
                        "runs, and two copies of its start-up drive. But some "
                        "events stop the whole machine: a failed processor, an "
                        "update to its built-in software, or a crash in the "
                        "software that runs the virtual machines. Any of those "
                        "stops all 104 workloads at once. That is acceptable for "
                        "testing and for jobs that can simply be run again later. "
                        "It is rarely acceptable for anything else."
                    ),
                    expert=(
                        "The traced configuration. Redundant supplies, hot-swap "
                        "fans and a mirrored boot device cover common failures; a "
                        "processor failure, firmware update or hypervisor crash "
                        "stops all 104 workloads. For test and batch work."
                    ),
                ),
            ),
            CatalogOption(
                id="n-plus-one",
                name="A second server for failover",
                summary="Two R9825s, either able to carry the whole load: 13 to 2.",
                details=L(
                    standard=(
                        "The design most sites would buy. Each server alone "
                        "can hold the 416 committed cores, so one can be "
                        "patched or can fail while the other runs "
                        "everything. The row then shrinks from 26U to 6U and "
                        "from about 5.2 kW to roughly 2.5 kW with the load "
                        "shared (illustrative). The ratio is 13 to 2, and it "
                        "is the one to take to a budget meeting."
                    ),
                    novice=(
                        "This is what most sites would actually buy: two of the "
                        "new servers. Either one alone has room for all 416 "
                        "cores' worth of work. So one can be taken out of service "
                        "for updates, or can break down, while the other runs "
                        "everything. The old row then shrinks from 26 rack units "
                        "to 6, and from about 5.2 kW of electricity to roughly "
                        "2.5 kW with the work shared between the two (example "
                        "figures). The honest ratio is therefore thirteen old "
                        "servers to two new ones. That is the figure to take to a "
                        "budget meeting."
                    ),
                    expert=(
                        "Two hosts, each able to hold the 416 committed cores "
                        "alone. 26U to 6U and about 5.2 kW to roughly 2.5 kW "
                        "shared (illustrative). The ratio to budget on is 13 to "
                        "2."
                    ),
                ),
            ),
        ],
    ),
]
