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
                details=(
                    "Two EPYC 9006-series processors in AMD's SP7 socket, "
                    "256 cores and 512 threads each. For scale, the "
                    "densest two-socket server of the generation the twin "
                    "retires had 56 cores. Dell's page lists no model "
                    "numbers, clock speeds or thermal design power, so "
                    "the twin's wattage for a loaded server is "
                    "illustrative and its capacity sum counts a new core "
                    "as one old core, with no credit for speed."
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
                details=(
                    "An RDIMM (registered dual in-line memory module) is "
                    "the ordinary server memory module. Dell lists up to "
                    "8 TB at up to 8,000 MT/s (megatransfers per second), "
                    "which means 256 GB modules in every slot. Thirteen "
                    "old servers with 384 GB each, a common build and an "
                    "illustrative one, hold about 5 TB between them; that "
                    "fits, but only with large modules, and memory is "
                    "often the largest line on the quote."
                ),
            ),
            CatalogOption(
                id="mrdimm",
                name="MRDIMM, for bandwidth",
                summary="Multiplexed-rank DDR5: up to 4 TB, at up to 12,800 MT/s.",
                details=(
                    "An MRDIMM (multiplexed-rank DIMM) reads two ranks of "
                    "memory chips at once through a multiplexer, so the "
                    "processor sees a faster channel. Dell lists up to "
                    "12,800 MT/s and a 4 TB ceiling, half the RDIMM "
                    "figure. It suits analytics and in-memory databases, "
                    "where 512 cores would otherwise wait on memory. For "
                    "a plain virtualization row the capacity usually "
                    "matters more."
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
                details=(
                    "BOSS is Dell's Boot Optimized Storage Solution: a "
                    "small card with two M.2 NVMe drives in hardware RAID "
                    "1, so the hypervisor boots from a mirrored pair that "
                    "is separate from the data drives. Dell lists the "
                    "BOSS-N1 and N2. It matters more after a "
                    "consolidation than before: this one boot device now "
                    "stands behind 104 workloads."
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
                details=(
                    "PCI Express generation 6 doubles the per-lane rate "
                    "of Gen5. Dell's release describes the pair of "
                    "servers as bringing \"increased I/O bandwidth\". For "
                    "a consolidation the practical use is network cards: "
                    "the old row had thirteen servers' ports, and the sum "
                    "of their traffic now has to leave through one "
                    "server's links, with a second path for redundancy."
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
                details=(
                    "Dell's announcement says the R9825 and R9815 bring "
                    "their core density \"without requiring liquid "
                    "cooling or data center retrofits\". The extra rack "
                    "unit over a conventional 2U two-socket server is "
                    "what buys the heatsink volume and the airflow. This "
                    "is the option the trace assumes, and it is why the "
                    "server can go into the same rack as the row it "
                    "replaces."
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling",
                summary="Cold plates on the processors, fed by a coolant loop.",
                details=(
                    "Direct liquid cooling (DLC) replaces the processor "
                    "heatsinks with cold plates and carries most of the "
                    "heat away in liquid. Dell lists it as optional. It "
                    "needs a coolant distribution unit and manifolds in "
                    "or beside the rack; the IR7000 and PhysicsCDU twins "
                    "show that loop. For the same processor generation "
                    "built around liquid from the start, see the M9825 "
                    "twin."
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
                details=(
                    "Titanium is the top grade of the 80 PLUS efficiency "
                    "scheme. A redundant pair means either supply alone "
                    "can carry the server, so the pair's useful rating is "
                    "one supply's. The twin's illustrative full-load "
                    "figure for a 512-core build is about 1,850 W, well "
                    "inside 3,200 W, which leaves room for accelerators "
                    "and a full drive bay."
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
                details=(
                    "Dell lists 1,500 W units for several input "
                    "voltages. One of them cannot carry the twin's "
                    "illustrative 1,850 W alone, so a pair would not be "
                    "redundant for the build the trace describes. It is "
                    "here as the reminder that redundancy is a sum too."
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
                details=(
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
            ),
            CatalogOption(
                id="security",
                name="Firmware and supply-chain checks",
                summary="Signed firmware, Secure Boot and component verification.",
                details=(
                    "Dell lists cryptographically signed firmware, "
                    "Secure Boot, Secure Component Verification (a check "
                    "that the parts in the delivered server are the ones "
                    "the factory fitted) and self-encrypting drives with "
                    "local or external key management. With the row's "
                    "work on one machine, one firmware flaw reaches "
                    "everything, so these matter in proportion."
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
                details=(
                    "The row the trace retires. Thirteen two-socket 2U "
                    "servers with 32 cores each are 416 cores, and 416 "
                    "is less than 512, so the row fits with 96 cores "
                    "spare even if a new core does no more work than an "
                    "old one. By the same count sixteen such servers "
                    "would fit. Every figure for the old row is the "
                    "twin's own and illustrative."
                ),
            ),
            CatalogOption(
                id="dense-row",
                name="A dense old row",
                summary="Two 28-core processors per server: only nine fit by core count.",
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="live-migration",
                name="Live migration",
                summary="No restart, when the old row is already AMD EPYC.",
                details=(
                    "If the servers being retired are older AMD EPYC "
                    "machines, a hypervisor can usually move running "
                    "virtual machines onto the new host by masking the "
                    "newer processor's extra features, at the cost of "
                    "not using them until each machine next restarts. "
                    "The trace does not take this path. Whether a given "
                    "hypervisor release supports it for these processors "
                    "is for its vendor to say."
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
                details=(
                    "What the trace draws, to keep the arithmetic "
                    "visible. Redundant supplies, hot-swap fans and a "
                    "mirrored boot device cover the common failures, but "
                    "a failed processor, a firmware update or a "
                    "hypervisor crash stops all 104 workloads. It is "
                    "acceptable for test and batch work and rarely for "
                    "anything else."
                ),
            ),
            CatalogOption(
                id="n-plus-one",
                name="A second server for failover",
                summary="Two R9825s, either able to carry the whole load: 13 to 2.",
                details=(
                    "The design most sites would buy. Each server alone "
                    "can hold the 416 committed cores, so one can be "
                    "patched or can fail while the other runs "
                    "everything. The row then shrinks from 26U to 6U and "
                    "from about 5.2 kW to roughly 2.5 kW with the load "
                    "shared (illustrative). The ratio is 13 to 2, and it "
                    "is the one to take to a budget meeting."
                ),
            ),
        ],
    ),
]
