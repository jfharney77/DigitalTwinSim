"""Component catalog for the MetadataIQ twin — backend data, not frontend
code, exactly like the other twins. Categories map onto the metadata-path
map's regions via ``region_ids`` so the UI can light up where an option
lives. Copy is written for a technically skilled reader new to OneFS:
snapshot, changelist, Job Engine, LIN, shard and API key are spelled out on
first use. Facts come from Dell's Info Hub paper on MetadataIQ and its OneFS
9.10 article; what Dell has not published is said to be unpublished, and the
twin's own readings are labelled as such."""

from __future__ import annotations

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
        blurb=(
            "MetadataIQ is part of OneFS, the PowerScale operating system. "
            "It is switched on and configured, not installed, and which "
            "release a cluster runs decides how it behaves."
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
                details=(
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
            ),
            CatalogOption(
                id="onefs-915",
                name="OneFS 9.15: rename propagation",
                summary=(
                    "A later release that carries a directory rename "
                    "through to the documents beneath it."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="path",
        name="What is indexed",
        blurb=(
            "One directory tree per cluster, described but never read. The "
            "index holds metadata: facts about each file and directory, "
            "not what is inside them."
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
                details=(
                    "/ifs is the root of every OneFS file system. Dell's "
                    "paper says only a single path may be configured in "
                    "the initial version of MetadataIQ. Two project trees "
                    "that share no parent other than /ifs therefore mean "
                    "indexing /ifs. A wider path makes the first build "
                    "longer and every changelist larger, which is the "
                    "cost side of this choice. The paper also notes that "
                    "MetadataIQ cannot run while /ifs is read-only."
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
                details=(
                    "Dell's schema table lists, per document: path, LIN "
                    "(logical inode number, OneFS's identifier for a file) "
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
            ),
        ],
    ),
    CatalogCategory(
        id="snapshots",
        name="Snapshots",
        blurb=(
            "Each cycle is bracketed by two snapshots. The newer one is "
            "the moment the index will describe."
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
                details=(
                    "A snapshot is a point-in-time view of a directory "
                    "tree that stays fixed while the live files change. "
                    "MetadataIQ takes one per cycle and keeps the "
                    "previous one only long enough to compare against. "
                    "Dell's paper gives the snapshots a one-year expiry "
                    "as a backstop, and describes removal as two-phase: "
                    "the producer asks for the old snapshot to be "
                    "removed, and the SnapshotDelete job does it later, "
                    "so space held by the old snapshot is not returned "
                    "at once."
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
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="changelist",
        name="Change detection",
        blurb=(
            "The cluster works out what changed so that no question has "
            "to. This is where the tree walk went."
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
                details=(
                    "The Job Engine is OneFS's scheduler for cluster-wide "
                    "background work, with its own priorities and impact "
                    "controls. ChangelistCreate is one of its jobs: given "
                    "an older and a newer snapshot, it writes a "
                    "changelist with one entry per file or directory that "
                    "differs. SyncIQ replication and FSAnalyze use the "
                    "same job. Its default schedule is manual; MetadataIQ "
                    "starts it once per cycle. If it fails repeatedly, "
                    "MetadataIQ gives up until the next cycle."
                ),
            ),
            CatalogOption(
                id="first-cycle",
                name="The first cycle: everything is a change",
                summary=(
                    "With no earlier snapshot, the changelist lists every "
                    "entry under the path."
                ),
                details=(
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
                details=(
                    "isi_metadataiq_producer_d wakes on the schedule, "
                    "takes the snapshot, runs ChangelistCreate against "
                    "the previous snapshot and monitors it, then writes a "
                    "consumer checkpoint: a small JSON file under the "
                    "cluster's internal /ifs/.ifsvar area that says which "
                    "changelist is ready. It then asks for the old "
                    "snapshot to be removed. During a OneFS upgrade the "
                    "producer is disabled while nodes run mixed versions."
                ),
            ),
            CatalogOption(
                id="consumer-transfer",
                name="Consumer service and transfer agent",
                summary=(
                    "Watches for checkpoints and sends each changelist to "
                    "the index in batches."
                ),
                details=(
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
            ),
            CatalogOption(
                id="excluded-nodes",
                name="Excluded nodes",
                summary=(
                    "A list of node numbers that must not run the "
                    "consumer."
                ),
                details=(
                    "The transfer needs a route to the index host, so it "
                    "can only run on nodes with front-end networking. "
                    "The excluded-LNNs setting (LNN is a logical node "
                    "number) keeps it off particular nodes, for example "
                    "ones reserved for a latency-sensitive workload. The "
                    "export is real work on the cluster, and this is the "
                    "control for where that work lands."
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
                details=(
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
            ),
            CatalogOption(
                id="every-2-hours",
                name="Every 2 hours",
                summary=(
                    "The interval in Dell's platform API example: fewer "
                    "cycles, an older index."
                ),
                details=(
                    "A longer interval means fewer snapshots and "
                    "changelist jobs on the cluster and a larger delta "
                    "each time. For an archive that changes little and is "
                    "asked about data that is years old, an index up to "
                    "two hours behind costs nothing that matters. Dell's "
                    "paper recommends choosing a schedule to suit the "
                    "data set and gives no rule beyond that."
                ),
            ),
            CatalogOption(
                id="resync",
                name="Full resync",
                summary=(
                    "Rebuilds the index for a cluster from its initial "
                    "state."
                ),
                details=(
                    "isi metadataiq resync is described in Dell's paper "
                    "as rebuilding the metadata index from initial state. "
                    "It is the first cycle again: every entry listed and "
                    "sent. It is needed after a directory rename on "
                    "releases before 9.15 if paths must be right, and it "
                    "happens automatically when an upgrade leaves the "
                    "index incompatible. A separate reset command clears "
                    "the configuration."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="Network link",
        blurb=(
            "Clusters push metadata to the index host. Nothing on the "
            "index side calls into a cluster."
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
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="index",
        name="The index",
        blurb=(
            "One Elasticsearch index, on a host that is not a cluster, "
            "holding every participating cluster's metadata."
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
                details=(
                    "Dell's paper runs Elasticsearch in a Docker "
                    "container on a physical or virtual Linux machine "
                    "and lists the versions it verified: Elasticsearch "
                    "and Kibana 8.12.2 on CentOS 7.9 with Docker 25. Its "
                    "example settings create the index with 8 shards (a "
                    "shard is one of the pieces an index is split into "
                    "so work can be spread out). The paper recommends 20 "
                    "GB or more of disk for the host, which is a starting "
                    "point, not a sizing rule for hundreds of millions of "
                    "documents. Running, securing and backing up this "
                    "host is the customer's job; it is not part of the "
                    "cluster."
                ),
            ),
            CatalogOption(
                id="multi-cluster",
                name="Several clusters, one index",
                summary=(
                    "Every document carries its cluster's name and GUID, "
                    "so one index can hold many clusters."
                ),
                details=(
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
                details=(
                    "Kibana's Discover page filters documents by field "
                    "values; its visualizations aggregate them. Dell's "
                    "paper shows bar charts of logical and physical size "
                    "distribution, pie charts of file type and of source "
                    "cluster, and a chart of change types. Kibana logs in "
                    "with an Elasticsearch user, which is separate from "
                    "the API key the clusters use to write."
                ),
            ),
            CatalogOption(
                id="api-consumers",
                name="Scripts and workflow tools",
                summary=(
                    "Anything that can call the Elasticsearch API can "
                    "query the catalog directly."
                ),
                details=(
                    "Dell names queries, data visualization and data "
                    "lifecycle management as uses of the catalog. A "
                    "lifecycle tool might ask for files past a retention "
                    "date and then act on the list. The acting still "
                    "happens on the cluster; the index only says where "
                    "to look. Because the list is as old as the last "
                    "cycle, a careful tool checks each file on the "
                    "cluster before changing it."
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
                details=(
                    "A walk sees the file system as it is this second, "
                    "which the index never does. Its cost grows with the "
                    "number of directories, falls on the cluster and the "
                    "network while users are working, and is paid again "
                    "for the next question. With several clusters it is "
                    "also several walks whose results someone must "
                    "combine. For one question about one small tree, a "
                    "walk is still the right tool."
                ),
            ),
            CatalogOption(
                id="on-cluster-analytics",
                name="On-cluster analytics (FSAnalyze and InsightIQ)",
                summary=(
                    "OneFS's older answer: a job that summarizes the file "
                    "system for a reporting tool, one cluster at a time."
                ),
                details=(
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
            ),
            CatalogOption(
                id="not-content-search",
                name="Not a search by meaning",
                summary=(
                    "The index knows a file's name, size, dates and owner "
                    "ID. It does not know what the file says."
                ),
                details=(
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
            ),
        ],
    ),
]
