"""Metadata-path map data: Dell PowerScale MetadataIQ, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: three clusters stand for however many an organization has, and
each row shows one cluster's MetadataIQ pipeline, not its nodes (project
scope guardrail: a correct mental model over real counts).

Left to right, the map reads as the direction the metadata travels:

* on each **cluster**, the configured **path** (the file system tree), the
  **snapshot pair** that brackets one cycle, the **changelist** the
  ChangelistCreate job computes between them, and the **transfer** services
  that send it out;
* a narrow **network** strip, the one boundary in the picture. Everything to
  its left is a PowerScale cluster; everything to its right is not;
* the **Elasticsearch index**, off the cluster, holding one document per file
  and directory from every cluster;
* **Kibana** and the **client** that asks, on the far side of the index from
  the clusters.

Along the bottom, crossing the boundary, is the **tree walk** a question
would otherwise need: a client mounting each cluster and opening every
directory. It is drawn dashed and no step of the trace ever lights it.

``LINKS`` is the path as a directed graph. Metadata travels along ``export``
hops, a question along ``ask`` hops. The engine computes what a question can
reach by following the ``ask`` hops, and the tests pin that it reaches the
index and stops there.
"""

from __future__ import annotations

from .leveling import L
from .models import IndexAnatomy, IndexRegion, PathLink, Photo, SourceLink, Stat

CLUSTER_COUNT = 3
CLUSTER_NAMES = {1: "ams-prod", 2: "aus-media", 3: "sgp-archive"}

PATH_ILLO = Photo(
    url="/metadataiq-index-path.svg",
    caption=(
        "Two ways to answer a question about files, schematically: on the "
        "left, a client walks every directory of three clusters; on the "
        "right, each cluster exports its metadata on a schedule to one "
        "index, and the question is put to the index."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_FS_DESC = (
    "The part of one cluster's file system that MetadataIQ indexes: a single "
    "path under /ifs, the root of every OneFS file system. Dell's paper says "
    "only one path may be configured in the initial version, and that it "
    "defaults to /ifs, the whole cluster. This is where the files are and "
    "where users keep changing them. Nothing in MetadataIQ reads file "
    "contents; what leaves is metadata, the description of each file and "
    "directory: path, size, timestamps, numeric owner and group, and which "
    "node pool holds the data. The cluster drawn here stands for one of "
    "three in different cities (illustrative). The DellPowerScale twin in "
    "this repo is about what this box is inside one cluster: a single "
    "namespace with no volumes. Each cluster is still its own namespace; "
    "MetadataIQ does not merge them, it catalogs them side by side."
)

_SNAP_DESC = (
    "The snapshots that bracket one cycle. A snapshot is a frozen, "
    "point-in-time view of a directory tree, made by OneFS's SnapshotIQ "
    "feature, which must be licensed for MetadataIQ to run. On each cycle "
    "the producer service takes a new snapshot of the configured path, "
    "named MetadataIQ_ plus a timestamp, and the previous one becomes the "
    "thing to compare against. Once the changelist exists the old snapshot "
    "is released; deletion is done later by the SnapshotDelete job, so it "
    "can linger. The index always describes the cluster as of the newest "
    "snapshot that has finished transferring, never as of now."
)

_CL_DESC = (
    "ChangelistCreate is a OneFS Job Engine job that compares two snapshots "
    "and writes the difference, the changelist: one entry per file or "
    "directory that was created, changed, moved or deleted between them. "
    "This is where the cluster does the work so that no question has to. On "
    "a normal cycle the changelist is small. On the first cycle there is no "
    "earlier snapshot, so the list covers everything under the path; Dell's "
    "paper says that when a prior cycle has not completed the old snapshot "
    "is set to HEAD, snapshot ID 0. The same job is used by SyncIQ "
    "replication and by FSAnalyze."
)

_XFER_DESC = (
    "Three small programs on the cluster. The producer service runs on the "
    "schedule: it takes the snapshot, starts the changelist job, and writes "
    "a checkpoint file. The consumer service watches for checkpoint files, "
    "oldest first. For each one it starts the transfer agent, a short-lived "
    "program that reads the changelist in batches of up to 2,048 entries, "
    "hands them to a pool of worker threads, and sends them over HTTPS to "
    "Elasticsearch, authenticating with an API key. If it fails, the "
    "checkpoint lets it resume. Nodes can be excluded from running the "
    "consumer; it needs a node with front-end network access."
)


def _cluster(i: int) -> list[IndexRegion]:
    y = 4 + 16 * (i - 1)
    name = CLUSTER_NAMES[i]
    return [
        IndexRegion(
            id=f"fs-c{i}", kind="namespace", label=f"{name} · /ifs path",
            x=3, y=y, w=17, h=13, description=_FS_DESC,
        ),
        IndexRegion(
            id=f"snap-c{i}", kind="snapshot", label="Snapshot pair",
            x=22, y=y, w=11, h=13, description=_SNAP_DESC,
        ),
        IndexRegion(
            id=f"changelist-c{i}", kind="changelist", label="Changelist job",
            x=35, y=y, w=12, h=13, description=_CL_DESC,
        ),
        IndexRegion(
            id=f"transfer-c{i}", kind="transfer", label="Transfer",
            x=49, y=y, w=10, h=13, description=_XFER_DESC,
        ),
    ]


def _cluster_links(i: int) -> list[PathLink]:
    return [
        PathLink(a=f"fs-c{i}", b=f"snap-c{i}", kind="export"),
        PathLink(a=f"snap-c{i}", b=f"changelist-c{i}", kind="export"),
        PathLink(a=f"changelist-c{i}", b=f"transfer-c{i}", kind="export"),
        PathLink(a=f"transfer-c{i}", b="wan", kind="export"),
    ]


LINKS: list[PathLink] = [
    *[link for i in range(1, CLUSTER_COUNT + 1) for link in _cluster_links(i)],
    PathLink(a="wan", b="index", kind="export"),
    PathLink(a="client", b="kibana", kind="ask"),
    PathLink(a="kibana", b="index", kind="ask"),
    PathLink(a="client", b="index", kind="ask"),
]


ANATOMY = IndexAnatomy(
    id="powerscale-metadataiq",
    name="Dell PowerScale MetadataIQ · metadata index path",
    vendor="Dell Technologies (index and dashboard: Elasticsearch and Kibana, by Elastic)",
    form_factor=(
        "A OneFS feature on each PowerScale cluster plus an Elasticsearch "
        "and Kibana instance on a separate Linux host"
    ),
    generation="Introduced in OneFS 9.10 (December 2024); updated through OneFS 9.15",
    year=2024,
    width=100,
    height=64,
    overview=L(
        novice=(
            "A large file system holds hundreds of millions of files in "
            "millions of folders. To find out something simple about them, "
            "such as which files nobody has changed in three years, the "
            "usual method is to open every folder and look at every file. "
            "That is called a tree walk, and on a big system it takes hours "
            "and slows down everyone else. MetadataIQ is a feature of "
            "OneFS, the operating system of Dell's PowerScale file storage, "
            "that avoids the walk. Each storage cluster keeps a list of what "
            "changed since last time and sends that list to a separate "
            "computer, where a search database called Elasticsearch keeps "
            "one small record per file: its name, size, dates and owner, "
            "but never its contents. Questions go to that database. Several "
            "clusters in different cities can send to the same one, so a "
            "single question covers all of them. The map shows three "
            "clusters on the left, a thin strip for the network, and the "
            "database on the right with the person asking beyond it. The "
            "dashed bar along the bottom is the tree walk that is never "
            "made. The price is that the records are only as fresh as the "
            "last list each cluster sent."
        ),
        plain=(
            "MetadataIQ is a OneFS feature, introduced in release 9.10, "
            "that copies file system metadata from PowerScale clusters into "
            "an Elasticsearch index running on a separate host, with Kibana "
            "as the dashboard. Each cluster works on a schedule: take a "
            "snapshot of one path, compute what changed since the previous "
            "snapshot, and send those changes to the index in batches. One "
            "index can hold several clusters, so a question about files "
            "(which, where, how old, which owner ID) is answered across all "
            "of them from the index, and no directory is opened on any "
            "cluster to answer it. The map draws three clusters on the "
            "left, the network as the one boundary, and the index, Kibana "
            "and the client on the right. The dashed bar is the tree walk "
            "the index replaces. The index is as old as the last completed "
            "cycle, and the first cycle has to send everything."
        ),
        standard=(
            "MetadataIQ, introduced in OneFS 9.10, indexes file system "
            "metadata off the cluster. On each PowerScale cluster a "
            "producer service runs on a schedule: it snapshots one "
            "configured path, runs the Job Engine's ChangelistCreate job "
            "against the previous snapshot, and leaves a checkpoint for a "
            "consumer service, whose transfer agent sends the changelist in "
            "batches to an Elasticsearch index on a separate Linux host. "
            "Kibana sits in front of the index. Dell describes the result "
            "as a global metadata catalog: one index can hold several "
            "geographically separate clusters, each document tagged with "
            "its cluster's name. A question is then an index query, and it "
            "walks no directory tree. The map draws that path left to "
            "right, with the network as the one boundary and the tree walk "
            "the design replaces drawn dashed and never used. Two costs are "
            "kept in view: the first cycle has no earlier snapshot and "
            "exports every entry, and between cycles the index describes "
            "the clusters as they were at the last snapshot, not as they "
            "are."
        ),
        technical=(
            "OneFS MetadataIQ (9.10+): isi_metadataiq_producer_d takes a "
            "MetadataIQ_<timestamp> snapshot of one path per cluster on a "
            "mandatory schedule, runs ChangelistCreate against the previous "
            "snapshot (HEAD, ID 0, when none completed), and writes a "
            "consumer checkpoint; isi_metadataiq_consumer_d starts "
            "isi_metadataiq_transfer, which drains the changelist in "
            "fetches of up to 2,048 entries through a thread pool to "
            "Elasticsearch over HTTPS with an API key. Elasticsearch is the "
            "only supported store; Dell verified 8.12.2 in Docker. Schema "
            "per document: path, lin, parent_lin, file_type, size and "
            "physical_size (recursive and not), file and directory counts, "
            "atime/btime/ctime/mtime, uid, gid, data_nodepool, "
            "cluster_name, cluster_guid. Asserted in this twin: "
            "directoriesWalkedByQuery = 0, computed from the ask graph; "
            "indexAgeMinutes > 0 whenever an index exists; one full pass "
            "per cluster, at baseline only. Geometry pinned: clusters left "
            "of the boundary, index between boundary and client."
        ),
        expert=(
            "OneFS 9.10+. Scheduled snapshot, ChangelistCreate delta, "
            "batched transfer to off-cluster Elasticsearch; Kibana in "
            "front. Multi-cluster index keyed by cluster_guid. Queries hit "
            "the index, not /ifs. Freshness = schedule + transfer time."
        ),
    ),
    regions=[
        *[r for i in range(1, CLUSTER_COUNT + 1) for r in _cluster(i)],
        IndexRegion(
            id="wan", kind="boundary", label="Network: metadata only",
            x=62, y=3, w=4, h=47,
            description=(
                "The one boundary in the picture. To the left, PowerScale "
                "clusters, which may be in different cities. To the right, "
                "a host that is not a cluster. What crosses is metadata "
                "records in batches, sent by each cluster over HTTPS to the "
                "Elasticsearch port (9200 by default). The cluster is "
                "given the index host's name, an API key and the "
                "certificate authority to trust. Traffic is one-way in the "
                "sense that matters here: clusters push to the index, and "
                "the index never calls back into a cluster. File contents "
                "do not cross at all. The DellExascale twin also says "
                "that metadata leaves the data path, in a different sense: "
                "there a metadata server steps out of the way of file "
                "reads. Here a copy of the metadata leaves the cluster "
                "altogether."
            ),
        ),
        IndexRegion(
            id="index", kind="index", label="Elasticsearch index",
            x=68, y=8, w=15, h=37,
            description=(
                "The metadata catalog: an Elasticsearch database holding "
                "one document for each file and directory under the "
                "configured path of every participating cluster. "
                "Elasticsearch is a search engine that stores JSON "
                "documents and answers filters and aggregations over their "
                "fields from its own indexes. Dell's paper runs it in a "
                "Docker container on a physical or virtual Linux host and "
                "names it the only supported store. A directory's document "
                "carries totals for everything beneath it (size, file "
                "count, directory count), so the size of a whole tree is "
                "one lookup. Owners are numeric: the schema has uid and "
                "gid, not names. Dell publishes no capacity or throughput "
                "figure for the index. Compare the DellDataLakehouse twin, "
                "where the query travels to the data at the moment it is "
                "asked and nothing is copied first. Here the opposite "
                "choice is made for metadata: it is copied first, on a "
                "schedule, so that the question need not travel. The "
                "lakehouse answer is current and costs the sources at "
                "query time; this one is minutes old and costs the "
                "clusters nothing at query time."
            ),
        ),
        IndexRegion(
            id="kibana", kind="dashboard", label="Kibana",
            x=86, y=8, w=11, h=15,
            description=(
                "Kibana is the web front end for Elasticsearch: a search "
                "page called Discover, plus charts and dashboards built "
                "from index queries. Dell's paper shows bar charts of file "
                "size distribution and pie charts of file types and of "
                "which cluster documents came from. It describes building "
                "these yourself; it does not list any dashboards shipped "
                "ready-made. Kibana talks only to the index. It has no "
                "connection to a cluster."
            ),
        ),
        IndexRegion(
            id="client", kind="client", label="Whoever asks",
            x=86, y=30, w=11, h=15,
            description=(
                "A storage administrator in a browser, or a script or "
                "workflow tool calling the Elasticsearch API directly. "
                "Dell lists queries, visualization and data lifecycle "
                "management as the uses. The client is drawn on the far "
                "side of the index from the clusters because that is the "
                "point: it does not mount any cluster and needs no access "
                "to one. It needs access to the index, which is a separate "
                "thing to secure, since the index reveals every path name."
            ),
        ),
        IndexRegion(
            id="tree-walk", kind="ghost",
            label="Tree walk across every cluster: never made",
            x=3, y=54, w=94, h=7,
            description=(
                "The walk that is not made. Without an index, a question "
                "such as which files over 1 GB have not been modified in "
                "three years is answered by mounting each cluster and "
                "opening every directory to read every entry, as the find "
                "and du commands do. In this twin's example that is 60 "
                "million directories on three clusters in three cities "
                "(illustrative), read over the same network links users "
                "depend on, and repeated for the next question. The bar is "
                "drawn dashed, crossing the boundary from the client to "
                "the clusters, and no step of the trace lights it. It is "
                "not a claim that walks are obsolete: a walk sees the file "
                "system as it is now, and the index does not."
            ),
        ),
    ],
    links=LINKS,
    stats=[
        Stat(label="Introduced", value="OneFS 9.10, shipped 10 December 2024"),
        Stat(label="On the cluster", value="Producer and consumer services, the ChangelistCreate job, SnapshotIQ snapshots"),
        Stat(label="Off the cluster", value="Elasticsearch and Kibana in Docker on a Linux host (Dell verified 8.12.2)"),
        Stat(label="Paths per cluster", value="One, under /ifs (initial version, per Dell)"),
        Stat(label="Schedule", value="Mandatory; Dell's examples run every 30 minutes and every 2 hours"),
        Stat(label="Batch size", value="Up to 2,048 changelist entries per fetch (default)"),
        Stat(label="Ownership fields", value="Numeric uid and gid; names are not in the schema"),
        Stat(label="Scale and throughput", value="Not published by Dell"),
        Stat(label="This twin's example", value="3 clusters, 1,610 M entries, 60 M directories, 0 walked by the query (illustrative)"),
    ],
    photo=PATH_ILLO,
    sources=[
        SourceLink(
            label="Dell Info Hub — PowerScale OneFS 9.10 (Nick Trimbee, December 2024): MetadataIQ introduced, ChangelistCreate, off-cluster index",
            url="https://www.dell.com/en-us/infohub/articles/powerscale-onefs-9-10",
        ),
        SourceLink(
            label="Dell Info Hub — Data Indexing and Discovery with PowerScale OneFS MetadataIQ (H04497, updated for OneFS 9.15): services, cycle, schema, settings",
            url="https://www.dell.com/en-us/infohub/articles/data-indexing-and-discovery-with-powerscale-onefs-metadataiq",
        ),
        SourceLink(
            label="Dell KB 000337012 — OneFS 9.10: rare performance issues running SnapshotDelete, tied to MetadataIQ's snapshot tracking (read as a search excerpt)",
            url="https://www.dell.com/support/kbdoc/en-bb/000337012/powerscale-onefs-9-10-rare-performance-issues-while-running-snapshotdelete-job",
        ),
        SourceLink(
            label="Dell Info Hub — Data Protection with PowerScale SnapshotIQ: the changelist job and snapshots (read as a search excerpt)",
            url="https://infohub.delltechnologies.com/en-au/l/data-protection-with-dell-powerscale-snapshotiq/changelist-job-and-snapshots",
        ),
        SourceLink(
            label="Dell Info Hub — PowerScale OneFS Job Engine: job list and default schedules (read as a search excerpt)",
            url="https://infohub.delltechnologies.com/l/powerscale-onefs-job-engine-1/job-engine-jobs",
        ),
        SourceLink(
            label="Dell — PowerScale OneFS 9.11 CLI Administration Guide: modify MetadataIQ settings (page opened; the section itself was beyond what could be read)",
            url="https://www.dell.com/support/manuals/en-us/isilon-onefs/ifs-pub-91100-administration-guide-cli/modify-metadataiq-settings?guid=guid-7432bd22-ee22-40ee-8749-2fd73e0f1cbc&lang=en-us",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
INDEX_INTRO_TITLE = L(
    novice="How a question about a billion files gets answered without opening a folder",
    plain="How file metadata reaches an index, and what a question costs after that",
    standard="The question never walks the file system",
    technical="Snapshot, changelist, batched transfer, index query",
    expert="Off-cluster metadata index: build, cycle, query",
)

INDEX_INTRO = L(
    novice=(
        "Watch an index being built and then used. Three storage clusters "
        "in three cities each send a description of their files to one "
        "search database on a separate computer. The first time, each "
        "cluster has to send a record for every file it has, and the "
        "playback stays on that step the longest. After that, each cluster "
        "sends only what changed, every half hour. Then someone asks a "
        "question, and the counters on the right show what it cost: the "
        "number of folders opened on the clusters to answer it is zero. "
        "Keep an eye on the index age as well. It says how old the "
        "database's picture of the clusters is, and it never reaches zero."
    ),
    plain=(
        "The trace builds a MetadataIQ index for three PowerScale clusters "
        "and then asks it one question. Each cluster snapshots its path, "
        "computes a changelist, and sends it in batches to Elasticsearch. "
        "The first cycle sends every entry and is the longest stage; later "
        "cycles send only the difference. The question is answered from "
        "the index with no directory opened on any cluster. The counters "
        "also show the index's age, which grows between cycles and drops "
        "after each one, but never to 0."
    ),
    standard=(
        "An index built, kept current, and asked one question. Each of "
        "three clusters takes a snapshot, runs ChangelistCreate, and "
        "transfers the result in batches of up to 2,048 entries to one "
        "Elasticsearch index. The first changelist has nothing to compare "
        "against and lists all 1,610 million entries; later ones list what "
        "changed in 30 minutes. The question is then put to the index. "
        "Every step carries the ledger: documents in the index, entries on "
        "the clusters, directories walked by the query, which exists to be "
        "0, and the index's age, which is never 0. Cluster sizes, change "
        "rates and timings are illustrative; the mechanism is the one "
        "Dell documents."
    ),
    technical=(
        "Steps 0-1: no index; ELK host and per-cluster settings. Steps "
        "2-4: first cycle, old snapshot = HEAD, 1,610,000 K entries in "
        "786,135 batches (max dwell). Steps 5-6: 30-minute cycle, 4,950 K "
        "changes. Step 7: drift. Steps 8-9: index query, 0 directories "
        "walked of 60,000 K, answer as of a snapshot 28 minutes old. Step "
        "10: next cycle, age back to 4 minutes."
    ),
    expert=(
        "Baseline export, delta cycles, one query. 0 directories walked; "
        "index age 4 to 34 min."
    ),
)
