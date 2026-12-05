"""Use cases: three PowerScale clusters, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. The narratives are
written for a reader who understands file storage but has always had to
carve it into volumes.

All three lean on the same property from different angles: one namespace
that grows by addition. What differs is which consequence is being bought
— an archive that never pauses, one dataset behind four protocols, or the
file tier under an AI rack.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

USE_CASES: list[UseCase] = [
    UseCase(
        id="media-archive",
        title="A media archive that grows unpredictably and can never pause",
        summary=(
            "Decades of footage in one namespace, where growth is a node "
            "joining the cluster rather than a migration project."
        ),
        narrative=[
            L(
                standard=(
                    "Media archives have the least forgiving growth pattern in "
                    "storage: nobody can say which acquisition, remaster, or news "
                    "cycle will add half a petabyte, and the archive can never be "
                    "taken offline, because the point of keeping footage is that "
                    "an editor might ask for any of it tomorrow. On volume-based "
                    "NAS this becomes a permanent planning burden — capacity "
                    "carved against guesses, volumes filling unevenly, and every "
                    "correction a migration negotiated around production "
                    "schedules."
                ),
                novice=(
                    "A media archive grows in the most awkward way of any kind of "
                    "storage. Nobody can say which purchase of a film library, "
                    "which restored version, or which news event will add half a "
                    "petabyte. And the archive can never be switched off, because "
                    "the whole reason to keep footage is that an editor might ask "
                    "for any of it tomorrow. With network storage that is divided "
                    "into fixed-size volumes, this turns into a planning chore that "
                    "never ends. Space is divided up according to guesses. Some "
                    "volumes fill faster than others. And every correction means "
                    "moving data, which has to be arranged around production "
                    "schedules."
                ),
                expert=(
                    "Media archives grow unpredictably by the half petabyte and can "
                    "never go offline. On volume-based NAS that means capacity "
                    "carved against guesses, uneven fill, and every correction a "
                    "migration scheduled around production."
                ),
            ),
            L(
                standard=(
                    "One namespace removes the object the planning attaches to. "
                    "There is no volume to outgrow: when the cluster runs short, "
                    "an archive-tier node joins it, the single file system "
                    "becomes larger, and AutoBalance spreads data onto the new "
                    "hardware while editors keep pulling footage. The trace in "
                    "this twin is exactly this story — usage climbing past 80%, "
                    "two nodes joining, and the migrations-required counter "
                    "sitting at zero throughout."
                ),
                novice=(
                    "Having one file system takes away the thing all that planning "
                    "was about. There is no volume to outgrow. When the cluster is "
                    "running short of space, a node of the archive kind joins it. "
                    "The one file system becomes larger, and a background job "
                    "called AutoBalance spreads data onto the new hardware while "
                    "editors carry on pulling footage. The trace in this twin tells "
                    "exactly this story. Usage climbs past 80%, two nodes join, "
                    "and the counter of data moves that had to be done by hand "
                    "stays at zero the whole time."
                ),
                expert=(
                    "With one namespace there is no volume to outgrow: an archive "
                    "node joins, the file system grows, and AutoBalance rebalances "
                    "under live reads. The trace is this story: usage past 80%, two "
                    "nodes joining, migrations required at zero throughout."
                ),
            ),
            L(
                standard=(
                    "Tiering does the second half of the work. New ingest lands "
                    "on flash-cached hybrid nodes; footage ages onto high-density "
                    "archive nodes by policy, without changing path, so a "
                    "twenty-year-old asset is still exactly where its catalog "
                    "entry says it is. The alternative — a separate archive "
                    "system with its own namespace — is a second guess to "
                    "maintain and a retrieval ceremony this design never asks "
                    "for."
                ),
                novice=(
                    "Moving files between kinds of hardware, called tiering, does "
                    "the other half of the job. New footage arrives on hybrid "
                    "nodes, which pair hard disks with some flash for speed. As "
                    "footage gets older it moves onto archive nodes that pack in a "
                    "great deal of storage. This happens by rules you set, and the "
                    "file's place in the folders does not change. So a piece of "
                    "footage twenty years old is still exactly where its catalogue "
                    "entry says it is. The alternative would be a separate archive "
                    "system with its own set of folders. That means a second guess "
                    "about size to keep up, and a routine for getting files back "
                    "out that this design never asks of anyone."
                ),
                expert=(
                    "Tiering does the rest. Ingest lands on hybrid nodes and ages "
                    "to archive nodes by policy with no path change, so a "
                    "twenty-year-old asset is where its catalog entry says. A "
                    "separate archive system would add a second namespace to size "
                    "and a retrieval step."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="node-tiers", option_id="hybrid", qty=4,
                rationale=(
                    "Ingest and active editing stream large files; "
                    "flash-cached disk is the right price for that shape."
                ),
            ),
            UseCaseItem(
                category_id="node-tiers", option_id="archive", qty=8,
                rationale=(
                    "The bulk of the archive is cold but must stay "
                    "online at its original path."
                ),
            ),
            UseCaseItem(
                category_id="onefs", option_id="single-namespace", qty=1,
                rationale=(
                    "The property being purchased: growth without a "
                    "migration, forever."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="file-protocols", qty=1,
                rationale=(
                    "Edit bays mount over SMB; render farms read the "
                    "same assets over NFS."
                ),
            ),
            UseCaseItem(
                category_id="tiering", option_id="smartpools", qty=1,
                rationale=(
                    "Footage ages from hybrid to archive nodes by rule, "
                    "without changing path."
                ),
            ),
            UseCaseItem(
                category_id="protection", option_id="protection-levels", qty=1,
                rationale=(
                    "An archive this size holds masters; higher "
                    "protection is a policy change, not a rebuild."
                ),
            ),
            UseCaseItem(
                category_id="replication", option_id="synciq", qty=1,
                rationale=(
                    "The catalog is replaceable; the footage is not — a "
                    "second cluster at a second site."
                ),
            ),
            UseCaseItem(
                category_id="management", option_id="cluster-mgmt", qty=1,
                rationale=(
                    "Growth events should be minutes of work, because "
                    "they will happen often and unpredictably."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Namespaces", value="One, at every size"),
            Stat(label="Growth increment", value="A pair of archive nodes"),
            Stat(label="Migrations to expand", value="Zero"),
            Stat(label="Archive downtime", value="None — expansion is a background task"),
        ],
    ),
    UseCase(
        id="genomics-multiprotocol",
        title="Genomics data written, read, and published — one copy, four doors",
        summary=(
            "Sequencers write over SMB, pipelines read over NFS, results "
            "publish over S3 — the same files, never copied between silos."
        ),
        narrative=[
            L(
                standard=(
                    "A sequencing lab's data takes a fixed journey: an instrument "
                    "on a Windows workstation writes raw output, a Linux compute "
                    "cluster runs the analysis pipeline, and results are shared "
                    "with collaborators over the web. On conventional "
                    "infrastructure each leg has its own storage — an SMB share "
                    "by the instrument, an NFS scratch system by the cluster, an "
                    "object store for publication — and the data is copied "
                    "between them, which costs time, capacity, and eventually the "
                    "certainty about which copy is authoritative."
                ),
                novice=(
                    "The data in a DNA sequencing laboratory always makes the same "
                    "journey. A sequencing instrument attached to a Windows "
                    "computer writes the raw output. A group of Linux computers "
                    "runs the analysis on it, step by step. Then the results are "
                    "shared with outside colleagues over the web. With ordinary "
                    "equipment, each stage has its own storage: a Windows shared "
                    "folder beside the instrument, a working area for the Linux "
                    "machines, and an object store for publishing. The data is "
                    "copied from one to the next. That costs time and storage "
                    "space. In the end it also costs the certainty about which copy "
                    "is the real one."
                ),
                expert=(
                    "A sequencing lab's data goes from a Windows instrument to a "
                    "Linux pipeline to web publication. Conventionally each leg has "
                    "its own storage (SMB share, NFS scratch, object store) and "
                    "the data is copied between them, costing time, capacity and "
                    "certainty about the authoritative copy."
                ),
            ),
            L(
                standard=(
                    "Multi-protocol access to one namespace collapses the "
                    "journey. The instrument writes over SMB (Server Message "
                    "Block, the Windows file protocol); the pipeline reads the "
                    "same files over NFS (the Network File System Linux mounts); "
                    "an analytics platform can read them again over HDFS; and "
                    "the results directory is published over S3 without anything "
                    "being copied anywhere. There is one copy of the genome, and "
                    "the protocols are doors into it rather than rooms of their "
                    "own."
                ),
                novice=(
                    "When several protocols can reach one file system, that journey "
                    "shrinks to nothing. The instrument writes using SMB, which "
                    "stands for Server Message Block and is how Windows shares "
                    "files. The analysis reads the very same files using NFS, the "
                    "Network File System that Linux machines attach. A data "
                    "analysis platform can read them again using HDFS. And the "
                    "folder of results is published using S3, the web-style "
                    "protocol for objects, without anything being copied anywhere. "
                    "There is one copy of the genome. The protocols are doors into "
                    "it. They are not separate rooms."
                ),
                expert=(
                    "The instrument writes over SMB, the pipeline reads the same "
                    "files over NFS, analytics reads over HDFS, and results publish "
                    "over S3 with nothing copied. One copy; the protocols are "
                    "doors into it."
                ),
            ),
            L(
                standard=(
                    "The practical consequence is provenance. When a result is "
                    "questioned two years later, the raw data is at the path the "
                    "pipeline log recorded, on the archive tier it aged to by "
                    "policy, still behind all four doors. Nobody has to "
                    "reconstruct which of three silos held the true version, "
                    "because there was never more than one."
                ),
                novice=(
                    "What this buys in practice is a clear record of where data "
                    "came from, which scientists call provenance. Suppose a result "
                    "is questioned two years later. The raw data is at the location "
                    "the analysis log recorded. It has moved, by the rules that "
                    "were set, to the archive level of hardware, and it can still "
                    "be reached through all four protocols. Nobody has to work out "
                    "which of three separate stores held the true version, because "
                    "there was never more than one."
                ),
                expert=(
                    "The consequence is provenance: two years on, the raw data is "
                    "at the path the pipeline log recorded, on the archive tier, "
                    "behind all four protocols. There was never more than one copy "
                    "to reconcile."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="node-tiers", option_id="all-flash", qty=4,
                rationale=(
                    "Pipeline runs hammer the active flowcells; flash "
                    "keeps analysis wall-clock short."
                ),
            ),
            UseCaseItem(
                category_id="node-tiers", option_id="archive", qty=4,
                rationale=(
                    "Completed runs are kept for years and rarely "
                    "reread — until they must be, at the same path."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="file-protocols", qty=1,
                rationale=(
                    "The instrument writes SMB; the pipeline reads NFS; "
                    "one namespace serves both."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="object-analytics", qty=1,
                rationale=(
                    "Results publish over S3 and feed analytics over "
                    "HDFS without an export step."
                ),
            ),
            UseCaseItem(
                category_id="tiering", option_id="smartpools", qty=1,
                rationale=(
                    "Runs age from flash to archive automatically at "
                    "the pace sequencers dictate."
                ),
            ),
            UseCaseItem(
                category_id="security", option_id="smartlock", qty=1,
                rationale=(
                    "Regulated studies need retention the storage "
                    "enforces, per directory, inside the same namespace."
                ),
            ),
            UseCaseItem(
                category_id="replication", option_id="snapshots", qty=1,
                rationale=(
                    "Per-directory snapshots protect active runs "
                    "without snapshotting the whole estate."
                ),
            ),
            UseCaseItem(
                category_id="scale", option_id="node-pools", qty=1,
                rationale=(
                    "Flash and archive hardware organized as pools, "
                    "with the namespace still undivided."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Copies of the data", value="One"),
            Stat(label="Protocols reaching it", value="SMB, NFS, S3, HDFS"),
            Stat(label="Export steps between stages", value="None"),
            Stat(label="Authoritative version disputes", value="Nothing to dispute"),
        ],
    ),
    UseCase(
        id="ai-corpus",
        title="The file tier under an AI factory's training corpus",
        summary=(
            "The namespace beside the Exascale rack's parallel scratch "
            "tier — a corpus that grows for years without ever being "
            "reorganized."
        ),
        narrative=[
            L(
                standard=(
                    "A training corpus is an archive with a violent read "
                    "pattern. It accumulates for years — crawls, licensed "
                    "datasets, generated data — and then, during a training run, "
                    "must be streamed to GPUs at rates that would saturate any "
                    "single controller. This repo splits the problem across two "
                    "twins: DellExascale covers the throughput half, where the "
                    "Lightning File System hands clients a layout and lets them "
                    "read from every data server at once. This twin covers the "
                    "other half. Lightning is a separate file system, not OneFS: "
                    "Dell positions it as Tier 0 scratch for the run itself, and "
                    "PowerScale as the home for the rest of the data's life — "
                    "ingest, curation, archive. The corpus lives in the single "
                    "namespace described here and is staged to the scratch tier "
                    "when a run needs it. OneFS also serves parallel NFS (pNFS) "
                    "itself, announced in November 2025, for clients that read "
                    "the corpus in place."
                ),
                novice=(
                    "A training corpus is the collection of data an AI model learns "
                    "from. It behaves like an archive that is sometimes read with "
                    "great violence. It builds up over years, from sweeps of the "
                    "web (crawls), licensed datasets and generated data. Then, "
                    "during a training run, it has to be sent to GPUs faster than "
                    "any single controller could manage. This collection divides "
                    "that problem between two twins. DellExascale covers the speed "
                    "half. There, the Lightning File System hands each reading "
                    "computer a map of where the pieces of a file are, called a "
                    "layout, and lets it read from every data server at once. This "
                    "twin covers the other half. Lightning is a separate file "
                    "system and is not OneFS. Dell presents it as the fastest "
                    "level, called Tier 0, a working area for the run itself. Dell "
                    "presents PowerScale as the home for the rest of the data's "
                    "life: bringing it in, sorting it and keeping it. The corpus "
                    "lives in the single file system described here and is copied "
                    "to the fast working area when a run needs it. OneFS can also "
                    "serve parallel NFS, or pNFS, itself. That was announced in "
                    "November 2025, and it is for computers that read the corpus "
                    "where it sits."
                ),
                expert=(
                    "A corpus accumulates for years, then must stream to GPUs "
                    "faster than any single controller allows. DellExascale covers "
                    "throughput: Lightning hands clients a layout and they read "
                    "every data server at once. Lightning is not OneFS; Dell "
                    "positions it as Tier 0 scratch for the run and PowerScale as "
                    "home for ingest, curation and archive. The corpus lives in "
                    "this namespace and is staged to scratch per run. OneFS also "
                    "serves pNFS itself, announced November 2025, for in-place "
                    "reads."
                ),
            ),
            L(
                standard=(
                    "The namespace half matters because a corpus's enemy is "
                    "reorganization. Datasets that move break the manifests, "
                    "loaders, and provenance records that point at them; a "
                    "corpus partitioned into volumes gets reorganized every time "
                    "a volume fills. One namespace that grows by node addition "
                    "never forces that: the path a manifest recorded in year one "
                    "is the path in year five, with the cluster several times "
                    "larger and the data rebalanced underneath — while training "
                    "reads continue, as this twin's rebalance step insists."
                ),
                novice=(
                    "The file system half matters because the worst thing that can "
                    "happen to a corpus is being reorganised. When datasets move, "
                    "the things that point to them break: the lists of files "
                    "(manifests), the programs that load the data, and the records "
                    "of where it came from. A corpus split across volumes gets "
                    "reorganised every time a volume fills up. One file system that "
                    "grows by adding nodes never forces that. The location a "
                    "manifest recorded in the first year is still the location in "
                    "the fifth year, even though the cluster is several times "
                    "bigger and the data has been spread out again underneath. "
                    "Training jobs keep reading the whole time, as the rebalance "
                    "step in this twin insists."
                ),
                expert=(
                    "A corpus's enemy is reorganization: moved datasets break "
                    "manifests, loaders and provenance, and volumes force a move "
                    "each time one fills. A namespace grown by node addition keeps "
                    "year-one paths valid in year five, rebalanced underneath while "
                    "training reads continue."
                ),
            ),
            L(
                standard=(
                    "The fan-out matters even at this layer. Every node serves "
                    "the whole namespace, so preprocessing jobs, tokenizers, and "
                    "the staging jobs that feed the scratch tier are never "
                    "queued behind one "
                    "head — the same refusal of a choke point that DellPowerFlex "
                    "makes for block storage and the SN6000 twin's fabric makes "
                    "for the network between them."
                ),
                novice=(
                    "Spreading work across many machines matters at this level too. "
                    "Every node serves the whole file system. So the jobs that "
                    "prepare the data, the tokenizers that cut text into pieces, "
                    "and the jobs that copy data to the fast working area never "
                    "have to queue behind one machine at the front. It is the same "
                    "refusal to have a single choke point that DellPowerFlex makes "
                    "for block storage, and that the network in the SN6000 twin "
                    "makes for the links between them."
                ),
                expert=(
                    "Every node serves the whole namespace, so preprocessing, "
                    "tokenizers and staging jobs never queue behind one head. The "
                    "same refusal of a choke point as DellPowerFlex for block and "
                    "the SN6000 fabric for the network."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="node-tiers", option_id="all-flash", qty=12,
                rationale=(
                    "Training streams are read-heavy and merciless; the "
                    "corpus's hot tier is flash end to end."
                ),
            ),
            UseCaseItem(
                category_id="onefs", option_id="onefs-os", qty=1,
                rationale=(
                    "The corpus's system of record: Lightning is the "
                    "scratch tier beside it, and OneFS is where the data "
                    "lives between runs."
                ),
            ),
            UseCaseItem(
                category_id="onefs", option_id="single-namespace", qty=1,
                rationale=(
                    "Manifests recorded in year one must resolve in "
                    "year five; the namespace never reorganizes."
                ),
            ),
            UseCaseItem(
                category_id="networking", option_id="backend-fabric", qty=1,
                rationale=(
                    "Restriping a growing corpus is interconnect work; "
                    "undersizing it slows every expansion."
                ),
            ),
            UseCaseItem(
                category_id="networking", option_id="frontend-pools", qty=1,
                rationale=(
                    "Hundreds of loader clients spread across every "
                    "node with no per-client configuration."
                ),
            ),
            UseCaseItem(
                category_id="scale", option_id="cluster-scale", qty=1,
                rationale=(
                    "The corpus will grow for the model program's "
                    "lifetime; the ceiling should be far away."
                ),
            ),
            UseCaseItem(
                category_id="protection", option_id="erasure-coding", qty=1,
                rationale=(
                    "Re-crawling a corpus is possible and miserable; "
                    "per-file parity makes it unnecessary."
                ),
            ),
            UseCaseItem(
                category_id="management", option_id="aiops", qty=1,
                rationale=(
                    "Capacity trajectory is the decision input for the "
                    "next node purchase; CloudIQ watches it."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Corpus reorganizations", value="Zero, by construction"),
            Stat(label="Where the corpus lives between runs", value="This namespace"),
            Stat(label="Growth during training", value="Non-disruptive"),
            Stat(label="Paths broken by expansion", value="None"),
        ],
    ),
]
