"""Component catalog for the MetadataIQ twin — backend data, not frontend
code, exactly like the other twins. Categories map onto the metadata-path
map's regions via ``region_ids`` so the UI can light up where an option
lives. Copy is written for a technically skilled reader new to OneFS:
snapshot, changelist, Job Engine, LIN, shard and API key are spelled out on
first use. Facts come from Dell's Info Hub paper on MetadataIQ and its OneFS
9.10 article; what Dell has not published is said to be unpublished, and the
twin's own readings are labelled as such."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_C = (1, 2, 3)
_FS = [f"fs-c{i}" for i in _C]
_SNAPS = [f"snap-c{i}" for i in _C]
_CHANGELISTS = [f"changelist-c{i}" for i in _C]
_TRANSFERS = [f"transfer-c{i}" for i in _C]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="release",
        name="OneFS release",
        blurb=L(
            standard=(
                "MetadataIQ is part of OneFS, the PowerScale operating system. "
                "It is switched on and configured, not installed, and which "
                "release a cluster runs decides how it behaves."
            ),
            novice=(
                "MetadataIQ is not a separate product to install. It is a "
                "feature of OneFS, the operating system that runs on every "
                "PowerScale storage cluster, and it is switched on and "
                "configured. How it behaves depends on which release of OneFS "
                "the cluster is running."
            ),
            expert=(
                "A OneFS feature: enabled and configured, not installed. "
                "Behaviour is release-dependent."
            ),
        ),
        limits="Introduced in OneFS 9.10 (December 2024); configured from the CLI or the platform API in that release, with no WebUI page",
        region_ids=[*_FS],
        options=[
            CatalogOption(
                id="onefs-910",
                name="OneFS 9.10: first release",
                summary=(
                    "The release that introduced MetadataIQ, shipped on 10 "
                    "December 2024."
                ),
                details=L(
                    standard=(
                        "Dell's release article calls MetadataIQ a new global "
                        "metadata namespace solution and an off-cluster "
                        "metadata indexing and discovery solution. In this "
                        "first version one path per cluster can be indexed, "
                        "Elasticsearch is the only supported store, and "
                        "settings are managed with the isi metadataiq command "
                        "or the platform API. One behaviour matters when "
                        "people reorganize: if a directory is renamed, the "
                        "documents for everything beneath it keep their old "
                        "paths until a full resync."
                    ),
                    novice=(
                        "Dell's release article describes MetadataIQ in two phrases: a "
                        "new global metadata namespace solution, and an off-cluster "
                        "metadata indexing and discovery solution. In plainer terms, "
                        "it keeps a searchable catalog of facts about files (metadata) "
                        "on a machine outside the storage cluster. This first version "
                        "has limits. Each cluster can index one directory path. The "
                        "catalog can only be stored in Elasticsearch, a search "
                        "database. Settings are changed with the isi metadataiq "
                        "command or through the platform API. One behaviour matters "
                        "when people reorganize their folders. If a directory is "
                        "renamed, the catalog entries for everything inside it keep "
                        "their old paths until the whole index is rebuilt, which is "
                        "called a full resync."
                    ),
                    expert=(
                        "Dell: a global metadata namespace and off-cluster metadata "
                        "indexing and discovery solution. First version: one path per "
                        "cluster, Elasticsearch only, managed by isi metadataiq or the "
                        "platform API. A directory rename leaves descendants' "
                        "documents on old paths until a full resync."
                    ),
                ),
            ),
            CatalogOption(
                id="onefs-915",
                name="OneFS 9.15: rename propagation",
                summary=(
                    "A later release that carries a directory rename "
                    "through to the documents beneath it."
                ),
                details=L(
                    standard=(
                        "Dell's paper, updated for OneFS 9.15, says that in "
                        "9.14 and earlier a parent rename necessitated a "
                        "costly full resync, and that 9.15 propagates the "
                        "rename automatically. The change alters how documents "
                        "are keyed, so an index built by an older release is "
                        "not compatible: when the upgrade is committed, "
                        "MetadataIQ starts a full resync by itself. That "
                        "resync is the trace's longest stage over again, so "
                        "the upgrade is worth scheduling with that in mind."
                    ),
                    novice=(
                        "Dell's paper, updated for OneFS 9.15, says that in 9.14 and "
                        "earlier, renaming a parent directory made a costly full "
                        "resync necessary, and that 9.15 carries the rename through "
                        "automatically. To do that, 9.15 changes how each catalog "
                        "entry (document) is identified. An index built by an older "
                        "release therefore no longer matches. When the upgrade is "
                        "committed, MetadataIQ starts a full resync by itself. A full "
                        "resync is the longest stage of the trace all over again, so "
                        "it is worth choosing the time of the upgrade with that in "
                        "mind."
                    ),
                    expert=(
                        "9.14 and earlier needed a full resync after a parent rename; "
                        "9.15 propagates it. Document keying changes, so older indexes "
                        "are incompatible and committing the upgrade triggers an "
                        "automatic full resync, the trace's longest stage again. "
                        "Schedule accordingly."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="path",
        name="What is indexed",
        blurb=L(
            standard=(
                "One directory tree per cluster, described but never read. The "
                "index holds metadata: facts about each file and directory, "
                "not what is inside them."
            ),
            novice=(
                "Each cluster indexes one tree of directories. The files in it "
                "are described and never opened. What goes into the index is "
                "metadata, which means facts about each file and directory, "
                "such as its name, size and dates. What is inside the files is "
                "not included."
            ),
            expert=(
                "One tree per cluster. Metadata only; contents are never read."
            ),
        ),
        limits="One path per cluster in the initial version; the path must be under /ifs and defaults to /ifs",
        region_ids=[*_FS],
        options=[
            CatalogOption(
                id="single-path",
                name="A single path under /ifs",
                summary=(
                    "Each cluster indexes one directory tree; leave it "
                    "unset and that tree is the whole file system."
                ),
                details=L(
                    standard=(
                        "/ifs is "
                        + term("/ifs", "the root of every OneFS file system")
                        + ". Dell's "
                        "paper says only a single path may be configured in "
                        "the initial version of MetadataIQ. Two project trees "
                        "that share no parent other than /ifs therefore mean "
                        "indexing /ifs. A wider path makes the first build "
                        "longer and every changelist larger, which is the "
                        "cost side of this choice. The paper also notes that "
                        "MetadataIQ cannot run while /ifs is read-only."
                    ),
                    novice=(
                        "/ifs is the top folder of every OneFS file system, the one "
                        "that contains everything else. Dell's paper says the initial "
                        "version of MetadataIQ lets only a single path be configured. "
                        "So if two project folders have nothing above them in common "
                        "except /ifs, the only way to index both is to index /ifs, the "
                        "whole cluster. That choice has a cost. A wider path makes the "
                        "first build take longer and makes every later list of changes "
                        "larger. The paper also notes that MetadataIQ cannot run while "
                        "/ifs is read-only."
                    ),
                    expert=(
                        "/ifs is the OneFS root. One path only in the initial version, "
                        "so two trees sharing only /ifs mean indexing /ifs: a longer "
                        "first build and larger changelists. MetadataIQ cannot run "
                        "while /ifs is read-only."
                    ),
                ),
            ),
            CatalogOption(
                id="metadata-fields",
                name="The fields in each document",
                summary=(
                    "Path, size, timestamps, numeric owner and group, "
                    "storage placement, and the cluster the entry came "
                    "from."
                ),
                details=L(
                    standard=(
                        "Dell's schema table lists, per document: path, LIN "
                        "("
                        + term("LIN", "logical inode number, OneFS's identifier for a file")
                        + ") "
                        "and parent LIN, file type, size and physical size, "
                        "access, birth, change and modify times, uid and gid, "
                        "the node pool and disk pool holding the data, and "
                        "the cluster's name and GUID. A directory's document "
                        "also carries totals for the tree beneath it: size, "
                        "file count and directory count, each with and "
                        "without subdirectories. Two things are absent. File "
                        "contents are never indexed, so this is not content "
                        "search. And owners are numbers; resolving a uid to a "
                        "person is a separate lookup."
                    ),
                    novice=(
                        "Each file and each directory gets one entry in the index, "
                        "called a document. Dell's schema table lists what a document "
                        "holds. There is the path, and the LIN (logical inode number), "
                        "which is the number OneFS uses to identify a file, along with "
                        "the LIN of the directory it sits in. There is the file type, "
                        "the size, and the physical size, which is the space it really "
                        "takes on disk. There are four times: last access, creation "
                        "(birth), last change and last modification. There are the uid "
                        "and gid, numbers that stand for the owning user and group. "
                        "There are the node pool and disk pool that hold the data, and "
                        "the name and GUID (a unique identifier) of the cluster. A "
                        "directory's document also carries totals for the tree beneath "
                        "it: size, number of files and number of directories, each "
                        "counted with and without subdirectories. Two things are "
                        "missing. File contents are never indexed, so this cannot "
                        "search for what a file says. And owners are numbers. Turning "
                        "a uid into a person's name is a separate lookup."
                    ),
                    expert=(
                        "Per document: path, LIN and parent LIN, type, logical and "
                        "physical size, atime, btime, ctime and mtime, uid and gid, "
                        "node pool and disk pool, cluster name and GUID. Directory "
                        "documents add subtree size, file count and directory count, "
                        "each with and without subdirectories. No content indexing; "
                        "owners are numeric."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="snapshots",
        name="Snapshots",
        blurb=L(
            standard=(
                "Each cycle is bracketed by two snapshots. The newer one is "
                "the moment the index will describe."
            ),
            novice=(
                "A snapshot is a frozen picture of a set of files at one "
                "moment. Every cycle of MetadataIQ works between two of them, "
                "an older one and a newer one. The newer one marks the moment "
                "in time that the index will describe once the cycle is "
                "finished."
            ),
            expert=(
                "Two snapshots bracket each cycle; the newer is the index's "
                "as-of time."
            ),
        ),
        limits="Requires a SnapshotIQ licence and the snapshot service enabled; the account needs the snapshot privilege",
        region_ids=[*_SNAPS],
        options=[
            CatalogOption(
                id="cycle-snapshots",
                name="MetadataIQ cycle snapshots",
                summary=(
                    "A snapshot named MetadataIQ_ and a timestamp, taken "
                    "by the producer at the start of every cycle."
                ),
                details=L(
                    standard=(
                        "A snapshot is "
                        + term("snapshot", "a point-in-time view of a directory tree that stays fixed while the live files change")
                        + ". "
                        "MetadataIQ takes one per cycle and keeps the "
                        "previous one only long enough to compare against. "
                        "Dell's paper gives the snapshots a one-year expiry "
                        "as a backstop, and describes removal as two-phase: "
                        "the producer asks for the old snapshot to be "
                        "removed, and the SnapshotDelete job does it later, "
                        "so space held by the old snapshot is not returned "
                        "at once."
                    ),
                    novice=(
                        "A snapshot is a view of a directory tree as it was at one "
                        "moment. It stays fixed while people go on changing the live "
                        "files. MetadataIQ takes one at the start of each cycle and "
                        "keeps the previous one only long enough to compare the two. "
                        "Dell's paper gives these snapshots an expiry of one year as a "
                        "safety net, in case one is never cleaned up. Removing a "
                        "snapshot happens in two stages. The producer asks for the old "
                        "snapshot to be removed, and a job called SnapshotDelete "
                        "actually does it later. So the disk space the old snapshot "
                        "was holding does not come back straight away."
                    ),
                    expert=(
                        "One snapshot per cycle; the previous is kept only for the "
                        "comparison. One-year expiry as a backstop. Removal is "
                        "two-phase: the producer requests it and SnapshotDelete does "
                        "it later, so space is not returned at once."
                    ),
                ),
            ),
            CatalogOption(
                id="snapshot-delete-issue",
                name="Known issue: slow SnapshotDelete on 9.10",
                summary=(
                    "A Dell knowledge-base article ties a rare "
                    "SnapshotDelete slowdown to bookkeeping added for "
                    "MetadataIQ."
                ),
                details=L(
                    standard=(
                        "Dell KB 000337012, as summarized in search results "
                        "(the twin did not open the article itself), says "
                        "OneFS 9.10 added extra entries to snapshot tracking "
                        "files to support MetadataIQ, and that on clusters "
                        "with two or more node pools this can slow "
                        "SnapshotDelete jobs. The workaround it gives is a "
                        "cluster-wide setting that turns those entries off, "
                        "at the price of MetadataIQ's node-pool information "
                        "going stale until a manual resync. It is listed "
                        "here because it is the kind of cost the index puts "
                        "on a cluster that a diagram would not show."
                    ),
                    novice=(
                        "This comes from Dell knowledge-base article 000337012 as "
                        "summarized in search results. The twin did not open the "
                        "article itself. It says that OneFS 9.10 added extra entries "
                        "to the files that track snapshots, to support MetadataIQ, and "
                        "that on clusters with two or more node pools (groups of "
                        "similar nodes) this can make SnapshotDelete jobs slow. The "
                        "workaround it gives is a cluster-wide setting that turns "
                        "those entries off. The price is that MetadataIQ's information "
                        "about node pools goes out of date until someone runs a manual "
                        "resync. It is listed here because it is the kind of cost the "
                        "index puts on a cluster that a diagram would not show."
                    ),
                    expert=(
                        "Dell KB 000337012 (from search-result summaries; article not "
                        "opened): 9.10 added snapshot-tracking entries for MetadataIQ, "
                        "which can slow SnapshotDelete on clusters with two or more "
                        "node pools. Workaround: a cluster-wide setting disabling "
                        "them, leaving node-pool data stale until a manual resync. A "
                        "cost a diagram would not show."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="changelist",
        name="Change detection",
        blurb=L(
            standard=(
                "The cluster works out what changed so that no question has "
                "to. This is where the tree walk went."
            ),
            novice=(
                "This is the step that saves the work. The old way to answer a "
                "question about files was to walk the tree: open every "
                "directory and look at every entry. Here the cluster works out "
                "for itself what has changed since last time, once per cycle, "
                "so that no question ever has to make that walk."
            ),
            expert=(
                "The cluster computes the delta once per cycle; queries never "
                "walk."
            ),
        ),
        limits="One changelist job per cycle per cluster; Dell's text says a failed job is retried four times, while its API example shows a retry setting of 2",
        region_ids=[*_CHANGELISTS],
        options=[
            CatalogOption(
                id="changelist-create",
                name="ChangelistCreate job",
                summary=(
                    "The OneFS Job Engine job that lists the differences "
                    "between two snapshots."
                ),
                details=L(
                    standard=(
                        "The Job Engine is "
                        + term("Job Engine", "OneFS's scheduler for cluster-wide background work, with its own priorities and impact controls")
                        + ". ChangelistCreate is one of its jobs: given "
                        "an older and a newer snapshot, it writes a "
                        "changelist with one entry per file or directory that "
                        "differs. SyncIQ replication and FSAnalyze use the "
                        "same job. Its default schedule is manual; MetadataIQ "
                        "starts it once per cycle. If it fails repeatedly, "
                        "MetadataIQ gives up until the next cycle."
                    ),
                    novice=(
                        "OneFS has a scheduler called the Job Engine for background "
                        "work that spans the whole cluster. It has its own priorities "
                        "and controls on how much such work may slow the cluster down. "
                        "ChangelistCreate is one of its jobs. It is given an older "
                        "snapshot and a newer one, and it writes a changelist: a list "
                        "with one entry for every file or directory that differs "
                        "between them. Two other OneFS features use the same job, "
                        "SyncIQ replication and FSAnalyze. By default the job runs "
                        "only when started by hand. MetadataIQ starts it once in each "
                        "cycle. If it fails repeatedly, MetadataIQ gives up and waits "
                        "for the next cycle."
                    ),
                    expert=(
                        "A Job Engine job: given an older and a newer snapshot it "
                        "writes one changelist entry per differing file or directory. "
                        "Shared with SyncIQ and FSAnalyze. Default schedule manual; "
                        "MetadataIQ starts it once per cycle and gives up until the "
                        "next cycle on repeated failure."
                    ),
                ),
            ),
            CatalogOption(
                id="first-cycle",
                name="The first cycle: everything is a change",
                summary=(
                    "With no earlier snapshot, the changelist lists every "
                    "entry under the path."
                ),
                details=L(
                    standard=(
                        "Dell's paper says that when a prior cycle has not "
                        "completed, the old snapshot ID is set to HEAD, ID 0, "
                        "and only the new snapshot is used. The paper does "
                        "not use the word baseline. The twin reads this as a "
                        "full listing of the path, and its trace counts one "
                        "full pass per cluster there and none afterwards. The "
                        "paper's example job report shows millions of entries "
                        "found and added in the job's first two phases, which "
                        "fits that reading. How long a full pass takes on a "
                        "given cluster is not published."
                    ),
                    novice=(
                        "The first time MetadataIQ runs there is no earlier snapshot "
                        "to compare with. Dell's paper says that when a prior cycle "
                        "has not completed, the old snapshot ID is set to HEAD, which "
                        "is ID 0, and only the new snapshot is used. The paper does "
                        "not use the word baseline. The twin reads this as a full "
                        "listing of everything under the path. Its trace counts one "
                        "full pass over each cluster at this point and none "
                        "afterwards. The paper's example job report shows millions of "
                        "entries found and added in the job's first two phases, which "
                        "fits that reading. Dell does not publish how long a full pass "
                        "takes on a given cluster."
                    ),
                    expert=(
                        "With no completed prior cycle the old snapshot ID is HEAD (0) "
                        "and only the new snapshot is used; the paper does not say "
                        "baseline. The twin reads this as a full listing: one full "
                        "pass per cluster, none after. The paper's example job report "
                        "(millions of entries in the first two phases) fits. Full-pass "
                        "duration is unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Cluster services",
        blurb=(
            "Three small programs on each cluster carry a cycle from "
            "snapshot to index."
        ),
        limits="The consumer runs only on nodes with front-end network connectivity; nodes can be excluded by number",
        region_ids=[*_TRANSFERS],
        options=[
            CatalogOption(
                id="producer",
                name="Producer service",
                summary=(
                    "Runs on the schedule: snapshot, changelist job, "
                    "checkpoint file."
                ),
                details=L(
                    standard=(
                        "isi_metadataiq_producer_d wakes on the schedule, "
                        "takes the snapshot, runs ChangelistCreate against "
                        "the previous snapshot and monitors it, then writes a "
                        "consumer checkpoint: a small JSON file under the "
                        "cluster's internal /ifs/.ifsvar area that says which "
                        "changelist is ready. It then asks for the old "
                        "snapshot to be removed. During a OneFS upgrade the "
                        "producer is disabled while nodes run mixed versions."
                    ),
                    novice=(
                        "The producer is a small program on the cluster named "
                        "isi_metadataiq_producer_d. It wakes up when the schedule says "
                        "so. It takes the snapshot, starts the ChangelistCreate job to "
                        "compare it with the previous snapshot, and watches the job. "
                        "Then it writes a consumer checkpoint. That is a small file in "
                        "JSON format, kept in an internal area of the cluster under "
                        "/ifs/.ifsvar, which says which changelist is ready to be "
                        "sent. Last, it asks for the old snapshot to be removed. While "
                        "a OneFS upgrade is under way and the nodes are running a mix "
                        "of versions, the producer is switched off."
                    ),
                    expert=(
                        "isi_metadataiq_producer_d: on schedule, takes the snapshot, "
                        "runs and monitors ChangelistCreate against the previous one, "
                        "writes a consumer checkpoint (JSON under /ifs/.ifsvar) naming "
                        "the ready changelist, then requests removal of the old "
                        "snapshot. Disabled while nodes run mixed versions during an "
                        "upgrade."
                    ),
                ),
            ),
            CatalogOption(
                id="consumer-transfer",
                name="Consumer service and transfer agent",
                summary=(
                    "Watches for checkpoints and sends each changelist to "
                    "the index in batches."
                ),
                details=L(
                    standard=(
                        "isi_metadataiq_consumer_d watches for checkpoint "
                        "files and handles the oldest first. For each it "
                        "starts isi_metadataiq_transfer, a short-lived "
                        "program that locks the checkpoint, checks the "
                        "connection and the index's field mappings, and "
                        "drains the changelist. Dell's example settings show "
                        "a fetch size of 2,048 entries, 8 threads and a work "
                        "queue of 16. The checkpoint records progress, so a "
                        "restarted transfer resumes. When it finishes, the "
                        "checkpoint and the changelist are deleted."
                    ),
                    novice=(
                        "The consumer is a second program, isi_metadataiq_consumer_d. "
                        "It watches for checkpoint files and deals with the oldest "
                        "first. For each one it starts a third, short-lived program, "
                        "isi_metadataiq_transfer. The transfer program locks the "
                        "checkpoint so nothing else works on it, checks the connection "
                        "to the index and that the index's fields are set up as "
                        "expected, and then sends the changelist until it is empty. "
                        "Dell's example settings show it fetching 2,048 entries at a "
                        "time, with 8 threads working in parallel and a work queue of "
                        "16. The checkpoint records how far it has got, so a transfer "
                        "that is restarted carries on from where it stopped. When it "
                        "finishes, the checkpoint and the changelist are deleted."
                    ),
                    expert=(
                        "isi_metadataiq_consumer_d handles checkpoints oldest first, "
                        "starting isi_metadataiq_transfer for each: lock the "
                        "checkpoint, check the connection and field mappings, drain "
                        "the changelist. Example settings: fetch size 2,048, 8 "
                        "threads, work queue 16. Progress is checkpointed, so "
                        "transfers resume. Checkpoint and changelist are deleted on "
                        "completion."
                    ),
                ),
            ),
            CatalogOption(
                id="excluded-nodes",
                name="Excluded nodes",
                summary=(
                    "A list of node numbers that must not run the "
                    "consumer."
                ),
                details=L(
                    standard=(
                        "The transfer needs a route to the index host, so it "
                        "can only run on nodes with front-end networking. "
                        "The excluded-LNNs setting (LNN is a logical node "
                        "number) keeps it off particular nodes, for example "
                        "ones reserved for a latency-sensitive workload. The "
                        "export is real work on the cluster, and this is the "
                        "control for where that work lands."
                    ),
                    novice=(
                        "The transfer program has to reach the machine that holds the "
                        "index, so it can only run on nodes that have front-end "
                        "networking, the network side that faces users. A setting "
                        "called excluded LNNs (an LNN is a logical node number) keeps "
                        "it off particular nodes. A team might use it for nodes "
                        "reserved for work that cannot tolerate delays. Sending "
                        "metadata is real work for the cluster, and this setting "
                        "controls where that work lands."
                    ),
                    expert=(
                        "The transfer needs a route to the index host, so only "
                        "front-end-connected nodes run it. Excluded LNNs keep it off "
                        "chosen nodes, such as those reserved for latency-sensitive "
                        "work: the control for where export load lands."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="schedule",
        name="Schedule and freshness",
        blurb=(
            "How often a cycle runs sets how old the index can get. There "
            "is no setting that makes it current."
        ),
        limits="A schedule is mandatory; Dell publishes no minimum interval and no freshness figure",
        region_ids=[*_SNAPS, *_TRANSFERS],
        options=[
            CatalogOption(
                id="every-30-minutes",
                name="Every 30 minutes",
                summary=(
                    "The example in Dell's paper, and the schedule this "
                    "twin's trace runs."
                ),
                details=L(
                    standard=(
                        "Schedules use OneFS's phrase form, such as every day "
                        "every 30 minutes. Dell's paper says that without a "
                        "schedule the feature is not available, and that the "
                        "first cycle begins as soon as a valid schedule is "
                        "saved. In the twin's example a cycle takes 4 "
                        "minutes, so the index's age runs between 4 and 34 "
                        "minutes. Those two numbers are illustrative; the "
                        "shape (cycle time as the floor, schedule plus cycle "
                        "time as the ceiling) follows from the mechanism."
                    ),
                    novice=(
                        "A schedule is written as a phrase in OneFS's own form, such "
                        "as every day every 30 minutes. Dell's paper says that without "
                        "a schedule the feature is not available, and that the first "
                        "cycle starts as soon as a valid schedule is saved. In the "
                        "twin's example one cycle takes 4 minutes. Just after a cycle "
                        "finishes, the index is 4 minutes behind the cluster. Just "
                        "before the next one finishes, it is 34 minutes behind. Those "
                        "two numbers are illustrative. The pattern is not: the "
                        "youngest the index can be is one cycle time, and the oldest "
                        "is the schedule interval plus one cycle time. That follows "
                        "from how the mechanism works."
                    ),
                    expert=(
                        "OneFS phrase-form schedules, e.g. every day every 30 minutes. "
                        "No schedule, no feature; the first cycle starts when a valid "
                        "schedule is saved. With a 4-minute cycle, index age runs 4 to "
                        "34 minutes (illustrative numbers; floor of cycle time and "
                        "ceiling of interval plus cycle time follow from the "
                        "mechanism)."
                    ),
                ),
            ),
            CatalogOption(
                id="every-2-hours",
                name="Every 2 hours",
                summary=(
                    "The interval in Dell's platform API example: fewer "
                    "cycles, an older index."
                ),
                details=L(
                    standard=(
                        "A longer interval means fewer snapshots and "
                        "changelist jobs on the cluster and a larger delta "
                        "each time. For an archive that changes little and is "
                        "asked about data that is years old, an index up to "
                        "two hours behind costs nothing that matters. Dell's "
                        "paper recommends choosing a schedule to suit the "
                        "data set and gives no rule beyond that."
                    ),
                    novice=(
                        "With a longer gap between cycles the cluster takes fewer "
                        "snapshots and runs fewer changelist jobs, and each cycle has "
                        "more changes to send. Think of an archive that changes "
                        "little, where the questions are about data that is years old. "
                        "An index up to two hours behind loses nothing that matters "
                        "there. Dell's paper recommends choosing a schedule to suit "
                        "the data set and gives no rule beyond that."
                    ),
                    expert=(
                        "Fewer snapshots and changelist jobs, a larger delta per "
                        "cycle. Harmless for a slow-changing archive queried about "
                        "years-old data. Dell's only guidance: suit the schedule to "
                        "the data set."
                    ),
                ),
            ),
            CatalogOption(
                id="resync",
                name="Full resync",
                summary=(
                    "Rebuilds the index for a cluster from its initial "
                    "state."
                ),
                details=L(
                    standard=(
                        "isi metadataiq resync is described in Dell's paper "
                        "as rebuilding the metadata index from initial state. "
                        "It is the first cycle again: every entry listed and "
                        "sent. It is needed after a directory rename on "
                        "releases before 9.15 if paths must be right, and it "
                        "happens automatically when an upgrade leaves the "
                        "index incompatible. A separate reset command clears "
                        "the configuration."
                    ),
                    novice=(
                        "The command isi metadataiq resync is described in Dell's "
                        "paper as rebuilding the metadata index from its initial "
                        "state. It is the first cycle all over again: every entry "
                        "under the path is listed and sent. There are two occasions "
                        "for it. On releases before 9.15 it is needed after a "
                        "directory is renamed, if the paths in the index have to be "
                        "right. And it happens automatically when an upgrade leaves "
                        "the existing index incompatible. A different command, reset, "
                        "clears the configuration."
                    ),
                    expert=(
                        "isi metadataiq resync rebuilds the index from initial state: "
                        "the first cycle again. Needed after a directory rename before "
                        "9.15 if paths must be right; automatic when an upgrade leaves "
                        "the index incompatible. A separate reset command clears the "
                        "configuration."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="Network link",
        blurb=L(
            standard=(
                "Clusters push metadata to the index host. Nothing on the "
                "index side calls into a cluster."
            ),
            novice=(
                "The connection runs one way. Each cluster sends its metadata "
                "out to the machine that holds the index. Nothing on the index "
                "side ever calls into a cluster."
            ),
            expert=(
                "Push only: clusters to index host, never the reverse."
            ),
        ),
        limits="HTTPS to the Elasticsearch port (9200 by default); bandwidth needs are not published",
        region_ids=["wan"],
        options=[
            CatalogOption(
                id="https-api-key",
                name="HTTPS with an API key and CA certificate",
                summary=(
                    "Each cluster authenticates to Elasticsearch with a "
                    "key and verifies the host's certificate."
                ),
                details=L(
                    standard=(
                        "The cluster's settings hold the index host's name "
                        "and port, an Elasticsearch API key (a credential "
                        "issued by Elasticsearch for programs to use), the "
                        "path to a CA certificate, and a switch for verifying "
                        "the host's certificate. For clusters in other cities "
                        "this connection crosses a wide-area link, and the "
                        "first build sends a record for every entry over it. "
                        "What crosses is metadata only. Path names are "
                        "included, and path names can be sensitive."
                    ),
                    novice=(
                        "Each cluster's settings hold four things: the name and port "
                        "of the machine holding the index, an Elasticsearch API key (a "
                        "credential that Elasticsearch issues for programs to use), "
                        "the path to a CA certificate, which tells the cluster whose "
                        "certificates to trust, and a switch for verifying the host's "
                        "certificate. For clusters in other cities this connection "
                        "runs over a wide-area link, and during the first build a "
                        "record for every single entry crosses it. Only metadata "
                        "crosses. Bear in mind that metadata includes path names, and "
                        "path names can be sensitive."
                    ),
                    expert=(
                        "Per-cluster settings: index host and port, an Elasticsearch "
                        "API key, CA certificate path, certificate verification "
                        "switch. Remote clusters cross a WAN, and the first build "
                        "sends every entry over it. Metadata only, but that includes "
                        "path names, which can be sensitive."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="index",
        name="The index",
        blurb=L(
            standard=(
                "One Elasticsearch index, on a host that is not a cluster, "
                "holding every participating cluster's metadata."
            ),
            novice=(
                "The catalog itself. It is a single index in Elasticsearch, a "
                "search database, running on a machine that is not part of any "
                "storage cluster. It holds the metadata of every cluster that "
                "takes part."
            ),
            expert=(
                "One off-cluster Elasticsearch index for all participating "
                "clusters."
            ),
        ),
        limits="Elasticsearch is the only supported store; sizing, document limits and query performance are not published by Dell",
        region_ids=["index"],
        options=[
            CatalogOption(
                id="elasticsearch",
                name="Elasticsearch on a Linux host",
                summary=(
                    "The search database that stores one document per "
                    "file and directory."
                ),
                details=L(
                    standard=(
                        "Dell's paper runs Elasticsearch in a Docker "
                        "container on a physical or virtual Linux machine "
                        "and lists the versions it verified: Elasticsearch "
                        "and Kibana 8.12.2 on CentOS 7.9 with Docker 25. Its "
                        "example settings create the index with 8 shards (a "
                        "shard is "
                        + term("shard", "one of the pieces an index is split into so work can be spread out")
                        + "). The paper recommends 20 "
                        "GB or more of disk for the host, which is a starting "
                        "point, not a sizing rule for hundreds of millions of "
                        "documents. Running, securing and backing up this "
                        "host is the customer's job; it is not part of the "
                        "cluster. On a single host a replica has nowhere to go, "
                        "because Elasticsearch never places one beside its "
                        "primary, so a lost disk loses the index unless it was "
                        "backed up elsewhere."
                    ),
                    novice=(
                        "Dell's paper runs Elasticsearch in a Docker container, a "
                        "packaged way of running software, on a Linux machine that can "
                        "be physical or virtual. It lists the versions it verified: "
                        "Elasticsearch and Kibana 8.12.2 on CentOS 7.9 with Docker 25. "
                        "Its example settings create the index with 8 shards. A shard "
                        "is one of the pieces an index is split into so that work can "
                        "be spread out. The paper recommends 20 GB or more of disk for "
                        "the machine. That is a starting point. It is not a rule for "
                        "sizing an index of hundreds of millions of documents. Running "
                        "this machine, securing it and backing it up is the customer's "
                        "job. It is not part of the cluster. The database will not keep "
                        "a spare copy on the same machine as the original. With one "
                        "machine there is no spare, so if its disk fails the index is "
                        "gone unless a backup was kept somewhere else."
                    ),
                    expert=(
                        "Elasticsearch in Docker on a physical or virtual Linux host; "
                        "verified with Elasticsearch and Kibana 8.12.2, CentOS 7.9, "
                        "Docker 25. Example index has 8 shards. The 20 GB disk "
                        "recommendation is a starting point, not sizing for hundreds "
                        "of millions of documents. The host is the customer's to run, "
                        "secure and back up. One node means no allocated replica."
                    ),
                ),
            ),
            CatalogOption(
                id="multi-cluster",
                name="Several clusters, one index",
                summary=(
                    "Every document carries its cluster's name and GUID, "
                    "so one index can hold many clusters."
                ),
                details=L(
                    standard=(
                        "Dell's release article says the index can store "
                        "metadata from multiple PowerScale clusters, "
                        "providing a global catalog of an organization's "
                        "unstructured data. The mechanism is plain: each "
                        "cluster is configured with the same index host, and "
                        "each document has cluster_name and cluster_guid "
                        "fields to filter or group on. Dell does not publish "
                        "a maximum number of clusters. Each cluster keeps its "
                        "own schedule, so parts of the index are older than "
                        "others at any moment."
                    ),
                    novice=(
                        "Dell's release article says the index can store metadata from "
                        "multiple PowerScale clusters, providing a global catalog of "
                        "an organization's unstructured data. The way it works is "
                        "plain. Every cluster is given the same index host in its "
                        "settings. Every document carries two fields, cluster_name and "
                        "cluster_guid, that say which cluster it came from, and a "
                        "search can filter or group on them. Dell does not publish a "
                        "maximum number of clusters. Each cluster keeps its own "
                        "schedule, so at any moment some parts of the index are older "
                        "than others."
                    ),
                    expert=(
                        "Multiple clusters in one index, per Dell's release article: "
                        "same index host on each, with cluster_name and cluster_guid "
                        "on every document to filter or group on. No published cluster "
                        "maximum. Per-cluster schedules mean uneven freshness across "
                        "the index."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="discovery",
        name="Asking",
        blurb=(
            "Questions go to the index. Whoever asks needs access to the "
            "index, not to any cluster."
        ),
        limits="Dell's paper shows example charts; it does not list ready-made dashboards",
        region_ids=["kibana", "client"],
        options=[
            CatalogOption(
                id="kibana-discover",
                name="Kibana Discover and visualizations",
                summary=(
                    "A browser front end for searching the index and "
                    "charting what comes back."
                ),
                details=L(
                    standard=(
                        "Kibana's Discover page filters documents by field "
                        "values; its visualizations aggregate them. Dell's "
                        "paper shows bar charts of logical and physical size "
                        "distribution, pie charts of file type and of source "
                        "cluster, and a chart of change types. Kibana logs in "
                        "with an Elasticsearch user, which is separate from "
                        "the API key the clusters use to write."
                    ),
                    novice=(
                        "Kibana is the browser front end for the index, and it has two "
                        "main tools. Its Discover page filters documents by the values "
                        "in their fields, for example every file above a certain size. "
                        "Its visualizations add documents up and chart the totals. "
                        "Dell's paper shows bar charts of how files are distributed by "
                        "logical and physical size, pie charts of file type and of "
                        "which cluster documents came from, and a chart of change "
                        "types. A person logs in to Kibana as an Elasticsearch user. "
                        "That login is separate from the API key the clusters use to "
                        "write to the index."
                    ),
                    expert=(
                        "Discover filters by field values; visualizations aggregate. "
                        "Dell's paper shows size-distribution bar charts, file-type "
                        "and source-cluster pie charts, and a change-type chart. "
                        "Kibana logs in with an Elasticsearch user, separate from the "
                        "clusters' write API key."
                    ),
                ),
            ),
            CatalogOption(
                id="api-consumers",
                name="Scripts and workflow tools",
                summary=(
                    "Anything that can call the Elasticsearch API can "
                    "query the catalog directly."
                ),
                details=L(
                    standard=(
                        "Dell names queries, data visualization and data "
                        "lifecycle management as uses of the catalog. A "
                        "lifecycle tool might ask for files past a retention "
                        "date and then act on the list. The acting still "
                        "happens on the cluster; the index only says where "
                        "to look. Because the list is as old as the last "
                        "cycle, a careful tool checks each file on the "
                        "cluster before changing it."
                    ),
                    novice=(
                        "Dell names three uses of the catalog: queries, data "
                        "visualization and data lifecycle management. A lifecycle "
                        "tool, for instance, might ask the index for every file past "
                        "its retention date and then act on that list. The acting "
                        "still happens on the cluster. The index only says where to "
                        "look. And the list is only as fresh as the last cycle, so a "
                        "careful tool checks each file on the cluster before changing "
                        "it."
                    ),
                    expert=(
                        "Dell's named uses: queries, visualization, data lifecycle "
                        "management. A lifecycle tool queries the index, then acts on "
                        "the cluster. The list is as old as the last cycle, so a "
                        "careful tool verifies each file on the cluster first."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="alternatives",
        name="What it replaces, and what it does not",
        blurb=(
            "The index stands in for walking the tree to answer attribute "
            "questions. It is not a search of file contents and not a "
            "live view."
        ),
        limits="The comparisons here are the twin's framing, not Dell's",
        region_ids=["tree-walk"],
        options=[
            CatalogOption(
                id="tree-walk",
                name="A tree walk (find, du)",
                summary=(
                    "Mount the cluster, open every directory, read every "
                    "entry: current, complete, and paid for per question."
                ),
                details=L(
                    standard=(
                        "A walk sees the file system as it is this second, "
                        "which the index never does. Its cost grows with the "
                        "number of directories, falls on the cluster and the "
                        "network while users are working, and is paid again "
                        "for the next question. With several clusters it is "
                        "also several walks whose results someone must "
                        "combine. For one question about one small tree, a "
                        "walk is still the right tool."
                    ),
                    novice=(
                        "A tree walk opens every directory and reads every entry, as "
                        "the find and du commands do. It has one thing the index never "
                        "has: it sees the file system exactly as it is this second. "
                        "Its costs are these. It takes longer the more directories "
                        "there are. The work falls on the cluster and the network "
                        "while people are using them. The whole cost is paid again for "
                        "the next question. And with several clusters there are "
                        "several walks, whose results someone has to combine. For a "
                        "single question about one small tree, a walk is still the "
                        "right tool."
                    ),
                    expert=(
                        "Current to the second, which the index is not. Cost scales "
                        "with directory count, lands on the cluster and network in "
                        "working hours, and repeats per question; several clusters "
                        "mean several walks to merge. Still right for one question "
                        "about one small tree."
                    ),
                ),
            ),
            CatalogOption(
                id="on-cluster-analytics",
                name="On-cluster analytics (FSAnalyze and InsightIQ)",
                summary=(
                    "OneFS's older answer: a job that summarizes the file "
                    "system for a reporting tool, one cluster at a time."
                ),
                details=L(
                    standard=(
                        "FSAnalyze is a Job Engine job that gathers file "
                        "system statistics for Dell's InsightIQ reporting "
                        "tool, and Dell's documentation names it as another "
                        "user of the changelist mechanism. It answers "
                        "capacity and usage questions about a cluster. "
                        "MetadataIQ differs in keeping a record per entry "
                        "outside the cluster and in pooling several clusters "
                        "into one queryable index. The twin has not compared "
                        "the two in detail."
                    ),
                    novice=(
                        "FSAnalyze is a job run by OneFS's Job Engine. It gathers "
                        "statistics about the file system for InsightIQ, Dell's "
                        "reporting tool, and Dell's documentation names it as another "
                        "user of the changelist mechanism. It answers questions about "
                        "one cluster's capacity and usage. MetadataIQ differs in two "
                        "ways. It keeps a record for every entry, and keeps it outside "
                        "the cluster. And it pools several clusters into one index "
                        "that can be queried. The twin has not compared the two in "
                        "detail."
                    ),
                    expert=(
                        "FSAnalyze: a Job Engine job feeding InsightIQ, and another "
                        "changelist user, answering per-cluster capacity and usage "
                        "questions. MetadataIQ instead keeps a per-entry record "
                        "off-cluster and pools clusters into one index. Not compared "
                        "in detail here."
                    ),
                ),
            ),
            CatalogOption(
                id="not-content-search",
                name="Not a search by meaning",
                summary=(
                    "The index knows a file's name, size, dates and owner "
                    "ID. It does not know what the file says."
                ),
                details=L(
                    standard=(
                        "MetadataIQ can find every PDF over 10 MB under a "
                        "project path that nobody has modified since 2022. It "
                        "cannot find the contract that mentions a particular "
                        "supplier. Answering by meaning takes reading file "
                        "contents and building a different kind of index, "
                        "which is the territory of Dell's AI Data Platform "
                        "(specified in this repo as DellAIDataPlatform, whose "
                        "idea is retrieval by meaning with citations). The "
                        "two fit together: an attribute index is a cheap way "
                        "to choose which files are worth the expensive kind "
                        "of indexing."
                    ),
                    novice=(
                        "An example shows the limit. MetadataIQ can find every PDF "
                        "over 10 MB under a project path that nobody has modified "
                        "since 2022, because type, size, path and dates are all in the "
                        "index. It cannot find the contract that mentions a particular "
                        "supplier, because that depends on what the file says. "
                        "Answering by meaning takes reading the contents of files and "
                        "building a different kind of index. That is the territory of "
                        "Dell's AI Data Platform, specified in this repo as "
                        "DellAIDataPlatform, whose idea is retrieval by meaning with "
                        "citations. The two fit together. An index of attributes is a "
                        "cheap way to choose which files are worth the expensive kind "
                        "of indexing."
                    ),
                    expert=(
                        "Attribute queries yes (every PDF over 10 MB under a path, "
                        "unmodified since 2022); content queries no. Retrieval by "
                        "meaning needs content indexing, the territory of Dell's AI "
                        "Data Platform (DellAIDataPlatform in this repo). An attribute "
                        "index is a cheap pre-filter for that."
                    ),
                ),
            ),
        ],
    ),
]
