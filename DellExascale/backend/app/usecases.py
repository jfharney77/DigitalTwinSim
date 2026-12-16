"""Worked use cases: what Exascale + Lightning actually gets deployed for.

Each use case is a narrative plus a build sheet whose category/option ids
must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to parallel storage.
Quantities count the unit named (racks, clusters, engines).
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

USE_CASES: list[UseCase] = [
    UseCase(
        id="feedthefactory",
        title="Feeding an eight-rack AI factory",
        summary=(
            "576 GPUs read their corpus in parallel and checkpoint in "
            "bursts; Lightning's fan-out keeps them fed at up to 6 TB/s "
            "per rack, by Dell's figure, while metadata stays out of the way."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: the eight-rack GB200 NVL72 training cluster "
                        "from the XE9712 twin — 576 GPUs on one job for weeks. "
                        "Storage sees two utterly different patterns from the same "
                        "job. Continuous reads stream the corpus batch after batch, "
                        "and periodically everything stops to write a checkpoint "
                        "measured in terabytes. Both must be fast, for different "
                        "reasons: slow reads starve the GPUs, and slow checkpoints "
                        "either pause the fleet too long or push the team to "
                        "checkpoint less often, which raises the cost of every "
                        "failure."
                    ),
                    novice=(
                        "The job here is the training cluster described in the XE9712 "
                        "twin: eight racks of the GB200 NVL72 system, 576 GPUs in all, "
                        "working on one task for weeks. Training means teaching an AI "
                        "model by showing it a huge collection of examples, which "
                        "engineers call the corpus. That one job asks two very "
                        "different things of the storage. Most of the time it reads the"
                        " corpus steadily, one batch of examples after another. Every "
                        "so often everything stops while the job saves its progress, "
                        "called a checkpoint, and a checkpoint is terabytes in size. "
                        "Both have to be fast, for different reasons. If reading is "
                        "slow, the GPUs sit waiting with nothing to work on. If saving "
                        "is slow, either the whole fleet is paused for too long, or the"
                        " team saves less often, and then every failure throws away "
                        "more work."
                    ),
                    expert=(
                        "The XE9712 twin's eight-rack GB200 NVL72 cluster: 576 GPUs on "
                        "one job for weeks. Storage sees continuous corpus reads and "
                        "periodic terabyte-scale checkpoint writes. Slow reads starve "
                        "GPUs; slow checkpoints lengthen the pause or force a sparser "
                        "cadence, raising the cost of each failure."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why Lightning fits: the read pattern is exactly what "
                        "parallel access is for. Each client fetches a layout once "
                        "and then pulls stripes from every data server at the same "
                        "time, so aggregate bandwidth is the sum of the servers — "
                        "up to 6 TB/s per rack by Dell's claim — rather than any "
                        "controller's ceiling, and metadata never becomes the "
                        "chokepoint no matter how many clients mount. GPUDirect "
                        "puts the bytes in GPU memory without a host-CPU bounce. "
                        "For checkpoints the same striping runs in reverse: "
                        "thousands of writers landing simultaneously across all "
                        "servers, which is why the storage write of a "
                        "checkpoint takes seconds rather than minutes."
                    ),
                    novice=(
                        "Lightning suits this because the job reads in exactly the way "
                        "parallel storage is built for. Each computer asks once for a "
                        "layout, which is a map of where the pieces (stripes) of a file"
                        " are kept. Then it pulls those pieces from every storage "
                        "server at the same time. The total speed is therefore the "
                        "speeds of all the servers added together, up to 6 terabytes "
                        "per second for a rack by Dell's claim, and it is not capped by"
                        " any single controller. The bookkeeping about where files "
                        "live, the metadata, never becomes the place where everything "
                        "queues, however many computers connect. A feature called "
                        "GPUDirect places the data straight into the GPU's memory "
                        "without first passing through the main processor. For "
                        "checkpoints the same thing happens in reverse: thousands of "
                        "writers send their pieces to all the servers at once. That is "
                        "why writing the saved progress to storage takes seconds and "
                        "not minutes."
                    ),
                    expert=(
                        "Clients fetch a layout once and pull stripes from every data "
                        "server concurrently, so aggregate bandwidth is the sum of the "
                        "servers (up to 6 TB/s per rack, Dell's claim) and metadata "
                        "never bottlenecks as clients scale. GPUDirect avoids the "
                        "host-CPU bounce. Checkpoints run the same striping in reverse,"
                        " so the storage write takes seconds, not minutes."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The corpus itself lives on ObjectScale in the same rack "
                        "and ages back to it between epochs, so the pipeline's "
                        "first step stops being a petabyte-scale copy between "
                        "systems. Run this twin with the XE9712, IR7000, and SN6000 "
                        "twins for the complete factory — compute, cooling, data, "
                        "and fabric are four views of the same machine."
                    ),
                    novice=(
                        "The collection of training data itself is kept on ObjectScale,"
                        " the object storage in the same rack, and it moves back there "
                        "when it is not being read, between passes over the data "
                        "(epochs). So the job no longer has to begin by copying "
                        "petabytes from one system into another. To see the whole AI "
                        "factory, run this twin together with the XE9712, IR7000 and "
                        "SN6000 twins. Computing, cooling, data and network are four "
                        "views of one machine."
                    ),
                    expert=(
                        "The corpus lives on ObjectScale in the same rack and tiers "
                        "back between epochs, so the petabyte-scale copy between "
                        "systems disappears. Run with the XE9712, IR7000 and SN6000 "
                        "twins for the full factory."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-exascale", qty=2,
                rationale=(
                    "Two unified racks feed 576 GPUs and hold the corpus "
                    "and checkpoints in one namespace."
                ),
            ),
            UseCaseItem(
                category_id="parallel", option_id="par-lightning", qty=1,
                rationale="Parallel reads are the difference between fed GPUs and idle ones.",
            ),
            UseCaseItem(
                category_id="dataservers", option_id="ds-node", qty=32,
                rationale="Bandwidth scales with data servers — these are the throughput.",
            ),
            UseCaseItem(
                category_id="client", option_id="cli-gpudirect", qty=1,
                rationale="Bytes into GPU memory without a host-CPU bounce.",
            ),
            UseCaseItem(
                category_id="object", option_id="obj-objectscale", qty=1,
                rationale="The corpus arrives and ages here, inside the same rack.",
            ),
            UseCaseItem(
                category_id="fabric", option_id="fab-spectrumx", qty=1,
                rationale="Fan-out reads are incast by design; adaptive routing absorbs it.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-aidataplatform", qty=1,
                rationale="Sized against GPU count and checkpoint cadence, not terabytes.",
            ),
        ],
        outcomes=[
            Stat(label="Read bandwidth", value="Up to 6 TB/s per rack (Dell's claim)"),
            Stat(label="Metadata in path", value="Once per layout — then never"),
            Stat(label="Checkpoint", value="Parallel writes across every server"),
            Stat(label="Corpus staging", value="None — object tier is in the rack"),
        ],
    ),
    UseCase(
        id="hpc",
        title="HPC centre replacing a legacy parallel file system",
        summary=(
            "A research site swaps an aging Lustre-style deployment for "
            "PowerScale with parallel NFS — standards-based pNFS means no "
            "proprietary client module chasing every kernel upgrade."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: a university HPC centre running simulation "
                        "and, increasingly, AI on the same machine. It has operated "
                        "a traditional parallel file system for a decade and knows "
                        "the costs intimately: a proprietary client module pinned "
                        "to specific kernel versions, so every OS upgrade becomes a "
                        "storage project; specialist staff to keep it healthy; and "
                        "a metadata server that has become the system's political "
                        "bottleneck. The arithmetic is harsh: at 500,000 files "
                        "opened a second (an illustrative rate), a job reading "
                        "110 KB files gets 55 GB/s, even from data servers that "
                        "could deliver 6 TB/s, and everyone else queues behind it."
                    ),
                    novice=(
                        "The customer here is a university computing centre. Its big "
                        "shared machine, of the kind called HPC for high-performance "
                        "computing, runs scientific simulations and, more and more, AI."
                        " For ten years it has run a traditional parallel file system, "
                        "and it knows exactly what that costs. Every computer needs a "
                        "special driver from the vendor that only works with particular"
                        " versions of the operating system's core, the kernel, so each "
                        "operating system upgrade turns into a storage project. Keeping"
                        " the system healthy takes specialist staff. And the metadata "
                        "server, the part that tracks where every file is, has become "
                        "the thing people argue about. Every file has to be opened "
                        "there before any of it can be read. Suppose the server can "
                        "open 500,000 files a second, a figure chosen here only as an "
                        "example. A job reading small pictures of 110 KB each then "
                        "gets 55 GB/s, even if the storage behind could deliver "
                        "6 TB/s, about a hundred times more, and everybody else's "
                        "work waits in the same queue."
                    ),
                    expert=(
                        "A university HPC centre running simulation and AI on one "
                        "machine, after a decade on a traditional parallel file system:"
                        " a proprietary client module pinned to kernel versions, "
                        "specialist staff, and a metadata server that caps 110 KB "
                        "reads at 55 GB/s of a possible 6 TB/s (at an illustrative "
                        "500,000 opens/s) and queues everyone else."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why PowerScale's pNFS fits: it delivers parallel performance "
                        "through a standard, so ordinary Linux clients mount "
                        "it with the in-tree NFS client — no module to rebuild, no "
                        "kernel version matrix. The parallel path is the same one "
                        "the AI groups need, and the conventional NFS and SMB "
                        "namespace on the same OneFS foundation serves the "
                        "traditional users who just want a home directory. One "
                        "system, two ways in, and no migration between them "
                        "because it is the same data. The Lightning File System "
                        "would be faster, but it brings back a vendor client, "
                        "the cost this centre is trying to retire."
                    ),
                    novice=(
                        "PowerScale's parallel NFS suits this centre because it gets "
                        "parallel speed from a published standard. Ordinary Linux "
                        "computers connect using the NFS software already built into "
                        "Linux. There is no driver to rebuild and no table of which "
                        "kernel versions are supported. The AI groups get the parallel "
                        "path they need. The traditional users, who only want a home "
                        "directory, use the usual NFS and SMB file shares, which run on"
                        " the same OneFS software. It is one system with two ways in, "
                        "and nothing has to be copied between them, because both ways "
                        "lead to the same data. The Lightning File System would be "
                        "faster. But it needs a vendor's client software on every "
                        "computer, and that is the very cost this centre wants to be "
                        "rid of."
                    ),
                    expert=(
                        "pNFS is a standard, so Linux clients mount with the in-tree "
                        "NFS client: no module rebuilds, no kernel matrix. AI groups "
                        "take the parallel path; traditional users keep NFS and SMB on "
                        "the same OneFS namespace, with no migration between them. "
                        "Lightning would be faster but reintroduces a vendor client."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The operational argument closed it: the centre's staff "
                        "already know OneFS from an existing PowerScale cluster, so "
                        "the parallel capability arrives as a capability rather "
                        "than a new product to learn. Adding data servers adds "
                        "bandwidth, which gives the centre a growth path measured "
                        "in nodes instead of forklifts."
                    ),
                    novice=(
                        "What settled the decision was the day-to-day running. The "
                        "centre already has a PowerScale cluster, so its staff already "
                        "know OneFS, the software it runs. For them, reading in "
                        "parallel is a new ability on a system they understand, not a "
                        "new product to learn. And when the centre needs more speed it "
                        "adds storage servers, one at a time. It can grow in small "
                        "steps and never has to replace the whole system in one go."
                    ),
                    expert=(
                        "Staff already run OneFS on an existing PowerScale cluster, so "
                        "pNFS arrives as a capability, not a new product. Growth is "
                        "node by node, since each data server adds bandwidth."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-powerscale", qty=1,
                rationale=(
                    "Start from the familiar OneFS cluster; the parallel "
                    "path is added, not migrated to."
                ),
            ),
            UseCaseItem(
                category_id="parallel", option_id="par-pnfs", qty=1,
                rationale="Parallel throughput for simulation and AI on the same data.",
            ),
            UseCaseItem(
                category_id="client", option_id="cli-pnfs", qty=1,
                rationale=(
                    "Standards-based clients end the kernel-version chase "
                    "that defined the old system."
                ),
            ),
            UseCaseItem(
                category_id="parallel", option_id="par-mds", qty=1,
                rationale="Metadata off the data path — one bad job no longer stalls everyone.",
            ),
            UseCaseItem(
                category_id="dataservers", option_id="ds-node", qty=16,
                rationale="Growth path measured in nodes; each one adds bandwidth.",
            ),
            UseCaseItem(
                category_id="fabric", option_id="fab-infiniband", qty=1,
                rationale="The centre already runs InfiniBand for compute; extend it.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-unified", qty=1,
                rationale="Existing OneFS skills transfer; no new product to staff.",
            ),
        ],
        outcomes=[
            Stat(label="Client software", value="In-tree NFS — no proprietary module"),
            Stat(label="Access modes", value="Parallel pNFS + conventional NFS/SMB"),
            Stat(label="Migration", value="None — same data, added capability"),
            Stat(label="Scaling", value="Add nodes for bandwidth, not forklifts"),
        ],
    ),
    UseCase(
        id="consolidate",
        title="Consolidating three storage silos into one rack",
        summary=(
            "An enterprise collapses a NAS and an object store into a "
            "single Exascale rack, with block to follow when Dell ships "
            "PowerFlex on it — and stops copying "
            "petabytes between them to start any AI project."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: an enterprise with the usual archaeology — a "
                        "block array under the databases, a NAS for shared files, "
                        "and an object store bolted on when the data-science team "
                        "arrived. Three products, three consoles, three support "
                        "contracts, three capacity forecasts, and a data-science "
                        "pipeline whose first step is always copying a few hundred "
                        "terabytes from the object store into the NAS so a training "
                        "job can read it at a tolerable speed."
                    ),
                    novice=(
                        "The customer is a large company whose storage has built up in "
                        "layers over the years. There is a block array, which provides "
                        "raw disks, under the databases. There is a NAS, a network file"
                        " server, for shared files. And there is an object store, which"
                        " keeps items by name, added when the data-science team "
                        "arrived. That makes three products, each with its own "
                        "management screen, its own support contract and its own "
                        "estimate of when it will fill up. And every data-science job "
                        "starts the same way: by copying a few hundred terabytes out of"
                        " the object store into the NAS, so that a training job can "
                        "read it at a bearable speed."
                    ),
                    expert=(
                        "An enterprise with a block array under the databases, a NAS "
                        "for shared files and an object store added for data science: "
                        "three consoles, contracts and forecasts, and a pipeline that "
                        "starts by copying a few hundred terabytes from object to NAS."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why Exascale fits: it puts PowerScale file, Lightning "
                        "parallel file, and ObjectScale object in one rack under "
                        "one license, and Dell targets PowerFlex block as a "
                        "fourth personality in the first half of 2027. Until then "
                        "the databases keep their block volumes on PowerFlex "
                        "beside the rack; the shared "
                        "namespace keeps working, and the corpus becomes readable "
                        "at parallel speed where it already sits. That deleted "
                        "copy step is usually the single biggest schedule win, "
                        "because it was measured in days and repeated for every "
                        "experiment."
                    ),
                    novice=(
                        "Exascale suits this company because it puts three kinds of "
                        "storage in one rack under one license: PowerScale for shared "
                        "files, Lightning for files read in parallel, and ObjectScale "
                        "for objects. Dell targets PowerFlex, which provides the raw "
                        "disks databases use (block storage), as a fourth kind in the "
                        "first half of 2027. Until then the databases keep their disks "
                        "on a PowerFlex system standing beside the rack. The shared "
                        "folders carry on working as before. And the training data can "
                        "be read at parallel speed in the place where it already sits. "
                        "Removing that copy step is usually the biggest saving in the "
                        "schedule, because the copy took days and was repeated for "
                        "every experiment."
                    ),
                    expert=(
                        "PowerScale file, Lightning parallel file and ObjectScale "
                        "object in one rack under one license, with PowerFlex block "
                        "targeted for 1H 2027; until then the databases stay on "
                        "PowerFlex beside the rack. The corpus is read in parallel in "
                        "place. The deleted copy step, days per experiment, is usually "
                        "the largest schedule win."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Floor space and power made the finance case — a "
                        "consolidated rack replaces three partly-empty ones — but "
                        "the operational case was the capacity question. Across "
                        "three silos, 'how much room do we have?' had three answers "
                        "and no way to move space between them. In one rack with "
                        "AIOps telemetry, it has one answer and a forecast."
                    ),
                    novice=(
                        "The money argument was about floor space and electricity: one "
                        "combined rack replaces three that were each partly empty. The "
                        "argument for the people running it was about a simpler "
                        "question. With three separate systems, asking how much room is"
                        " left gave three different answers, and spare space in one "
                        "could not be given to another. In one rack that reports its "
                        "measurements to Dell's AIOps monitoring service, the question "
                        "has one answer, along with a prediction of when the space will"
                        " run out."
                    ),
                    expert=(
                        "Floor space and power made the finance case. Operationally, "
                        "three silos meant three capacity answers and no way to move "
                        "space; one rack with AIOps telemetry gives one answer and a "
                        "forecast."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-exascale", qty=1,
                rationale="One rack and one control plane: file and object now, block once PowerFlex joins.",
            ),
            UseCaseItem(
                category_id="block", option_id="blk-powerflex", qty=1,
                rationale="Block for the databases: standalone PowerFlex now, an Exascale personality once Dell ships it (targeted 1H 2027).",
            ),
            UseCaseItem(
                category_id="object", option_id="obj-objectscale", qty=1,
                rationale="The corpus stays put and becomes readable in place.",
            ),
            UseCaseItem(
                category_id="parallel", option_id="par-lightning", qty=1,
                rationale="Parallel reads on the existing data — no staging copy.",
            ),
            UseCaseItem(
                category_id="media", option_id="media-nvme", qty=1,
                rationale="All-NVMe sized for concurrency across every workload at once.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-aiops", qty=1,
                rationale="One capacity forecast instead of three that cannot lend to each other.",
            ),
            UseCaseItem(
                category_id="services", option_id="svc-residency", qty=1,
                rationale="Pipeline and tiering policy work so the data is genuinely ready.",
            ),
        ],
        outcomes=[
            Stat(label="Silos replaced", value="NAS + object now; block when PowerFlex joins (planned 2027)"),
            Stat(label="Pipeline staging copy", value="Eliminated"),
            Stat(label="Capacity view", value="One forecast across all engines"),
            Stat(label="Footprint", value="Three partly-empty racks → one, once block joins (illustrative)"),
        ],
    ),
]
