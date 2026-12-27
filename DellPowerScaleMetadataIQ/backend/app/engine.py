"""Pure engine for the Dell PowerScale MetadataIQ twin.

``simulate()`` returns the deterministic trace of one metadata index: stood
up beside three PowerScale clusters, filled by a first cycle that has to
export everything, kept current by scheduled cycles that export only what
changed, and then asked one question. Same purity rule as every other twin
in this repo: no FastAPI, no IO, no timers. The frontend owns the playback
clock, and each ``IndexState`` is plain data.

The one idea is that the question never walks the file system, so the claim
is computed and not typed in:

* ``query_reach()`` follows the map's ``ask`` hops from the client. It
  reaches Kibana and the index and nothing else.
* ``directories_walked_k(reach)`` adds up the directories of every cluster
  whose file system the question can reach. With the real graph that is 0;
  hand it a reach that includes a cluster and it is that cluster's whole
  directory count, which is what ``tree_walk_dirs_k()`` reports as the walk
  avoided.

The honest costs are arithmetic too:

* the first cycle has no earlier snapshot, so its changelist is every entry:
  ``baseline_minutes(c) = ceil(entries / EXPORT_RATE)``, and the slowest
  cluster sets the stage's length;
* the index reflects a snapshot, never the present:
  ``index_age = now - time of the snapshot last fully transferred``, which is
  at least one cycle's duration and so never 0;
* ``changes_not_in_index = change rate x index_age``.

Cluster sizes, change rates, the export rate and every timing are
illustrative; Dell publishes no throughput for MetadataIQ. The mechanism
(scheduled snapshot, ChangelistCreate against the previous snapshot, batches
of up to 2,048 entries to an off-cluster Elasticsearch index) is Dell's
documented one. The three clusters are drawn cycling together so the trace
can be read; in reality each runs its own schedule.
"""

from __future__ import annotations

from dataclasses import dataclass

from .anatomy import CLUSTER_NAMES, LINKS
from .leveling import L
from .models import ClusterLedger, IndexState

# --- the question ------------------------------------------------------------

#: Field names are from the schema table in Dell's MetadataIQ paper. The
#: exact syntax and the date format are illustrative.
QUESTION = """\
Which files over 1 GiB have not been modified in three years,
per cluster and per owner?

file_type : "regular"
  and size  >= 1073741824
  and mtime <  2023-11-01
group by cluster_name, uid"""

#: The schedule every cluster is given, in the form OneFS accepts. Thirty
#: minutes is the example in Dell's paper.
SCHEDULE = "every day every 30 minutes"
SCHEDULE_MINUTES = 30

# --- the clusters ------------------------------------------------------------


@dataclass(frozen=True)
class Cluster:
    """One PowerScale cluster and the path MetadataIQ indexes on it."""

    index: int
    site: str
    workload: str
    path: str
    files_k: int               # files under the path, thousands
    dirs_k: int                # directories under the path, thousands
    changes_per_minute_k: int  # entries created, changed or deleted per minute

    @property
    def id(self) -> str:
        return f"c{self.index}"

    @property
    def name(self) -> str:
        return CLUSTER_NAMES[self.index]

    def region(self, part: str) -> str:
        return f"{part}-{self.id}"


CLUSTERS: tuple[Cluster, ...] = (
    Cluster(1, "Amsterdam", "home directories and project shares", "/ifs/data",
            files_k=400_000, dirs_k=20_000, changes_per_minute_k=5),
    Cluster(2, "Austin", "media production and render output", "/ifs/media",
            files_k=250_000, dirs_k=10_000, changes_per_minute_k=8),
    Cluster(3, "Singapore", "long-term archive", "/ifs",
            files_k=900_000, dirs_k=30_000, changes_per_minute_k=2),
)

#: Default fetch size in Dell's paper: entries per batch.
BATCH_ENTRIES = 2_048
#: Illustrative: thousands of entries a cluster lists and transfers per
#: minute, end to end. Dell publishes no figure.
EXPORT_RATE_K_PER_MIN = 3_000
#: Illustrative fixed cost of a cycle: snapshot, job start, checkpoint.
CYCLE_OVERHEAD_MINUTES = 3
#: Illustrative: one change in five is a new entry; the rest modify or
#: replace entries that already have a document.
NET_NEW_NUM, NET_NEW_DEN = 1, 5
#: Illustrative: files the question matches, thousands, and the index's
#: response time.
DOCS_MATCHED_K = 2_300
QUERY_MS = 900

#: Illustrative clock, in minutes from the start of the trace.
CONFIGURED_AT = 29
FIRST_SNAPSHOT_AT = 30

GHOST = "tree-walk"
OFF_CLUSTER = ["index", "kibana", "client"]


def _all(part: str) -> list[str]:
    return [c.region(part) for c in CLUSTERS]


FS = _all("fs")
SNAPS = _all("snap")
CHANGELISTS = _all("changelist")
TRANSFERS = _all("transfer")
ON_CLUSTER = [*FS, *SNAPS, *CHANGELISTS, *TRANSFERS]


# --- the arithmetic ----------------------------------------------------------


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def entries_k(c: Cluster) -> int:
    """Files plus directories: one index document each."""
    return c.files_k + c.dirs_k


def fleet_entries_k() -> int:
    return sum(entries_k(c) for c in CLUSTERS)


def fleet_dirs_k() -> int:
    return sum(c.dirs_k for c in CLUSTERS)


def batches_for(entries_thousands: int) -> int:
    """Batches of up to ``BATCH_ENTRIES`` needed to send that many entries."""
    return _ceil_div(entries_thousands * 1000, BATCH_ENTRIES)


def baseline_minutes(c: Cluster) -> int:
    """The first cycle lists and sends every entry under the path."""
    return _ceil_div(entries_k(c), EXPORT_RATE_K_PER_MIN)


def baseline_batches(c: Cluster) -> int:
    return batches_for(entries_k(c))


def fleet_baseline_minutes() -> int:
    """Clusters export independently; the slowest one ends the stage."""
    return max(baseline_minutes(c) for c in CLUSTERS)


def changes_k(c: Cluster, minutes: int) -> int:
    """Entries a cluster's changelist holds after ``minutes`` of activity."""
    return c.changes_per_minute_k * minutes


def fleet_changes_per_minute_k() -> int:
    return sum(c.changes_per_minute_k for c in CLUSTERS)


def fleet_changes_k(minutes: int) -> int:
    return sum(changes_k(c, minutes) for c in CLUSTERS)


def unseen_by_cluster_k(age_minutes: int | None) -> dict[str, int]:
    """Changes the index cannot see yet, split by cluster, thousands (DCI-370).

    ``changes_not_in_index_k`` is the fleet's rate times the index age. This is
    the same product per cluster, so its values add up to that counter. All
    three clusters share one age because the trace cycles them together. The
    rates are the twin's illustrative values. No index, nothing to be behind.
    """
    if age_minutes is None:
        return {c.id: 0 for c in CLUSTERS}
    return {c.id: changes_k(c, age_minutes) for c in CLUSTERS}


def delta_batches(minutes: int) -> int:
    return sum(batches_for(changes_k(c, minutes)) for c in CLUSTERS)


def cycle_minutes(span: int) -> int:
    """How long a cycle takes when it covers ``span`` minutes of changes."""
    slowest = max(
        _ceil_div(changes_k(c, span), EXPORT_RATE_K_PER_MIN) for c in CLUSTERS
    )
    return CYCLE_OVERHEAD_MINUTES + slowest


def next_tick(t: int) -> int:
    """The next time the schedule fires strictly after minute ``t``."""
    return (t // SCHEDULE_MINUTES + 1) * SCHEDULE_MINUTES


def entries_on_clusters_k(t: int) -> int:
    """Entries under the three paths at minute ``t``: the count at the first
    snapshot plus the net new entries since."""
    since = max(0, t - FIRST_SNAPSHOT_AT)
    net_new = fleet_changes_per_minute_k() * since * NET_NEW_NUM // NET_NEW_DEN
    return fleet_entries_k() + net_new


def index_age(now: int, snapshot_at: int) -> int:
    """Minutes between now and the snapshot the index reflects."""
    return now - snapshot_at


def query_reach(start: str = "client") -> set[str]:
    """Every region a question can reach from ``start`` along ``ask`` hops."""
    reach: set[str] = set()
    frontier = [start]
    while frontier:
        here = frontier.pop()
        for link in LINKS:
            if link.kind == "ask" and link.a == here and link.b not in reach:
                reach.add(link.b)
                frontier.append(link.b)
    return reach


def directories_walked_k(reach: set[str]) -> int:
    """Directories a question opens, given what it can reach: all of them on
    any cluster whose file system is in reach, none otherwise."""
    return sum(c.dirs_k for c in CLUSTERS if c.region("fs") in reach)


def tree_walk_dirs_k() -> int:
    """The counterfactual: a walk reaches every cluster's file system."""
    return directories_walked_k(set(FS))


def ledger() -> list[ClusterLedger]:
    return [
        ClusterLedger(
            id=c.id,
            name=c.name,
            site=c.site,
            workload=c.workload,
            path=c.path,
            namespace_region_id=c.region("fs"),
            files_k=c.files_k,
            dirs_k=c.dirs_k,
            entries_k=entries_k(c),
            baseline_minutes=baseline_minutes(c),
            baseline_batches=baseline_batches(c),
            changes_per_minute_k=c.changes_per_minute_k,
        )
        for c in CLUSTERS
    ]


LEDGER = ledger()


@dataclass(frozen=True)
class Timeline:
    """Every time in the trace, derived from the constants above."""

    s0: int             # first snapshot
    baseline_done: int  # first cycle fully transferred
    s1: int             # second snapshot
    cycle1_done: int
    drift_at: int
    query_at: int
    answer_at: int
    s2: int             # third snapshot
    cycle2_done: int


def timeline() -> Timeline:
    s0 = FIRST_SNAPSHOT_AT
    baseline_done = s0 + fleet_baseline_minutes()
    s1 = next_tick(baseline_done)
    cycle1_done = s1 + cycle_minutes(s1 - s0)
    s2 = next_tick(cycle1_done)
    answer_at = s2 - 2
    return Timeline(
        s0=s0,
        baseline_done=baseline_done,
        s1=s1,
        cycle1_done=cycle1_done,
        drift_at=answer_at - 2,
        query_at=answer_at - 1,
        answer_at=answer_at,
        s2=s2,
        cycle2_done=s2 + cycle_minutes(s2 - s1),
    )


def _n(x: int) -> str:
    return f"{x:,}"


# --- the trace ---------------------------------------------------------------


def simulate() -> list[IndexState]:
    """The whole life of the index, as data."""
    tl = timeline()
    n = len(CLUSTERS)
    rate = fleet_changes_per_minute_k()
    base = fleet_entries_k()
    base_batches = sum(baseline_batches(c) for c in CLUSTERS)
    delta1 = fleet_changes_k(tl.s1 - tl.s0)
    delta1_batches = delta_batches(tl.s1 - tl.s0)
    delta2 = fleet_changes_k(tl.s2 - tl.s1)
    delta2_batches = delta_batches(tl.s2 - tl.s1)
    walked = directories_walked_k(query_reach())
    avoided = tree_walk_dirs_k()
    docs0 = entries_on_clusters_k(tl.s0)
    docs1 = entries_on_clusters_k(tl.s1)
    docs2 = entries_on_clusters_k(tl.s2)

    def state(step: int, phase: str, t: int, *, snapshot_at: int | None,
              docs: int, **kw) -> IndexState:
        age = None if snapshot_at is None else index_age(t, snapshot_at)
        return IndexState(
            step=step,
            phase=phase,
            elapsed_minutes=t,
            entries_on_clusters_k=entries_on_clusters_k(t),
            docs_in_index_k=docs,
            index_age_minutes=age,
            changes_not_in_index_k=0 if age is None else rate * age,
            directories_walked_by_query=walked,
            **kw,
        )

    age_base = index_age(tl.baseline_done, tl.s0)
    age_cycle = index_age(tl.cycle1_done, tl.s1)
    age_drift = index_age(tl.drift_at, tl.s1)
    age_query = index_age(tl.query_at, tl.s1)
    age_answer = index_age(tl.answer_at, tl.s1)
    age_steady = index_age(tl.cycle2_done, tl.s2)

    return [
        state(
            0, "unindexed", 0, snapshot_at=None, docs=0,
            label="Three clusters, no index: a question means a tree walk",
            description=L(
                novice=(
                    "A company keeps its files on three large storage "
                    "systems, called clusters, in Amsterdam, Austin and "
                    "Singapore. Together they hold about 1.55 billion files "
                    "in 60 million folders. Someone wants to know which "
                    "large files nobody has touched in three years, so the "
                    "space can be reclaimed. Today the only way to find out "
                    "is to connect to each cluster and open every one of "
                    "those 60 million folders in turn, reading the details "
                    "of each file inside. That is a tree walk. It takes "
                    "hours, it competes with everyone using the storage, "
                    "and the next question means doing it again. The dashed "
                    "bar at the bottom of the map is that walk. In this "
                    "twin it is never made."
                ),
                plain=(
                    "Three PowerScale clusters in three cities hold 1,550 "
                    "million files and 60 million directories under the "
                    "paths that matter. There is no index yet. Any question "
                    "about the files (which are large, which are old, which "
                    "owner has the most) means walking the directory tree "
                    "of each cluster, the way the find and du commands do, "
                    "once per question. The dashed bar on the map is that "
                    "walk. No step of this trace uses it."
                ),
                standard=(
                    "Three PowerScale clusters, each a OneFS file system "
                    "rooted at /ifs: Amsterdam (home directories, 420 "
                    "million entries), Austin (media, 260 million) and "
                    "Singapore (archive, 930 million). An entry is a file "
                    "or a directory; there are 1,610 million in all, 60 "
                    "million of them directories. With no index, a question "
                    "about file attributes is answered by a tree walk: a "
                    "client mounts each cluster and opens every directory "
                    "to read its entries. The walk is drawn dashed along "
                    "the bottom of the map and is never made here. Counts "
                    "are illustrative."
                ),
                technical=(
                    "No index. Three OneFS clusters: ams-prod /ifs/data "
                    "(400,000 K files, 20,000 K directories), aus-media "
                    "/ifs/media (250,000 K, 10,000 K), sgp-archive /ifs "
                    "(900,000 K, 30,000 K). 1,610,000 K entries. An "
                    "attribute question costs a readdir and stat pass over "
                    "60,000 K directories across three sites, per "
                    "question. Illustrative counts."
                ),
                expert=(
                    "No index. 1,610 M entries, 60 M directories on three "
                    "clusters. Questions cost a walk."
                ),
            ),
            active_regions=[],
            clusters_indexed=0,
            changelist_entries_k=0,
            batches_sent=0,
            snapshots_held=0,
            cluster_full_passes=0,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=1,
        ),
        state(
            1, "configure", CONFIGURED_AT, snapshot_at=None, docs=0,
            label="An index host is stood up and each cluster is pointed at it",
            description=L(
                novice=(
                    "First, somewhere for the answers to live. An "
                    "administrator sets up an ordinary Linux computer, "
                    "separate from all three clusters, and starts two "
                    "programs on it. Elasticsearch is a search database: it "
                    "will hold one small record for every file. Kibana is "
                    "the web page people use to search it and draw charts. "
                    "Then each cluster is told four things: the name of "
                    "that computer, a secret key that proves the cluster is "
                    "allowed to write to it, which part of its file system "
                    "to describe, and how often to send updates. Here the "
                    "answer to the last one is every 30 minutes. Nothing "
                    "has been sent yet. The index is empty."
                ),
                plain=(
                    "Elasticsearch and Kibana are started on a Linux host "
                    "that is not part of any cluster; Dell's paper runs "
                    "them as Docker containers. Each cluster is then given "
                    "its MetadataIQ settings: the index host and port, an "
                    "API key, the certificate authority to trust, one path "
                    "to index, and a schedule. The schedule is required, "
                    "and here it is every 30 minutes. The index exists but "
                    "holds no documents."
                ),
                standard=(
                    "The index is built first, off the cluster. "
                    "Elasticsearch, a search database, and Kibana, its "
                    "dashboard, run in containers on a separate Linux host. "
                    "On each cluster an administrator sets the MetadataIQ "
                    "settings: the host name and port of Elasticsearch, an "
                    "API key and a CA certificate so the connection is "
                    "authenticated and encrypted, the single path to index, "
                    "and a schedule. Dell's paper says that without a "
                    "schedule the feature is not available, and that the "
                    "first cycle starts as soon as a valid one is saved. "
                    "All three clusters point at the same index. It is "
                    "empty."
                ),
                technical=(
                    "ELK host up (Dell verified Elasticsearch and Kibana "
                    "8.12.2 under Docker; ports 9200 and 5601). Per "
                    "cluster: isi metadataiq settings modify with "
                    "--hostname, --host-port, --api-key, "
                    "--ca-certificate-path, --verify-certificate, --path, "
                    "--schedule \"every day every 30 minutes\"; producer "
                    "and consumer services enabled; SnapshotIQ licensed. "
                    "Three clusters, one index, 0 documents."
                ),
                expert=(
                    "ELK host up; three clusters configured with host, API "
                    "key, CA, path, 30-minute schedule. Index empty."
                ),
            ),
            active_regions=["index", "kibana", "wan", *TRANSFERS],
            clusters_indexed=0,
            changelist_entries_k=0,
            batches_sent=0,
            snapshots_held=0,
            cluster_full_passes=0,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=2,
        ),
        state(
            2, "snapshot", tl.s0, snapshot_at=None, docs=0,
            label="The first cycle starts: one snapshot on each cluster",
            description=L(
                novice=(
                    "The schedule is saved, so each cluster starts its "
                    "first cycle straight away. The first thing a cluster "
                    "does is take a snapshot. A snapshot is like a "
                    "photograph of the whole folder tree at one instant: "
                    "people carry on creating and changing files, but the "
                    "photograph stays as it was. This matters because "
                    "describing 900 million files takes hours, and without "
                    "a fixed picture the description would be of a moving "
                    "target. Remember the time on this photograph. "
                    "Everything the index will say about these clusters is "
                    "true as of this moment, not as of whenever someone "
                    "asks."
                ),
                plain=(
                    "On each cluster the producer service takes a snapshot "
                    "of the configured path, named MetadataIQ_ and a "
                    "timestamp. A snapshot is a point-in-time view that "
                    "stays fixed while the live file system keeps changing. "
                    "The export that follows describes the snapshot, so "
                    "the index will be consistent as of this instant and "
                    "already out of date by the time it arrives. Three "
                    "snapshots now exist, one per cluster."
                ),
                standard=(
                    "With the producer service enabled and a schedule "
                    "saved, the first cycle begins. Each cluster takes a "
                    "SnapshotIQ snapshot of its configured path, named "
                    "MetadataIQ_<timestamp>. Everything exported in this "
                    "cycle describes that frozen view, which is what makes "
                    "the result self-consistent across hours of transfer. "
                    "It also fixes the index's point of view: once this "
                    "cycle lands, the index is true as of this minute and "
                    "says nothing about what happened after it. Three "
                    "snapshots are held, one per cluster."
                ),
                technical=(
                    "Cycle 1. isi_metadataiq_producer_d on each cluster "
                    "creates MetadataIQ_<timestamp> on the configured path "
                    "(one-year expiry, per Dell). snapshotsHeld = 3. The "
                    "snapshot time is the index's as-of time for this "
                    "cycle. Needs ISI_PRIV_SNAPSHOT and a SnapshotIQ "
                    "licence. No changelist yet."
                ),
                expert=(
                    "Cycle 1: MetadataIQ_<timestamp> snapshot per cluster. "
                    "This is the as-of time."
                ),
            ),
            active_regions=[*FS, *SNAPS],
            clusters_indexed=0,
            changelist_entries_k=0,
            batches_sent=0,
            snapshots_held=n,
            cluster_full_passes=0,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=1,
        ),
        state(
            3, "baseline", tl.s0 + fleet_baseline_minutes() // 3,
            snapshot_at=None, docs=0,
            label=f"Nothing to compare against: the first changelist is all {_n(base // 1000)} million entries",
            description=L(
                novice=(
                    "Normally a cluster compares its new snapshot with the "
                    "previous one and writes down only what changed. That "
                    "list is called a changelist. But this is the first "
                    "cycle, and there is no previous snapshot. Compared "
                    "with nothing, everything is new, so the list has a "
                    "line for every file and every folder: 1,610 million "
                    "lines across the three clusters. This is the one time "
                    "each cluster has to go through its entire file "
                    "system. Notice who is doing it, though. It is the "
                    "cluster's own background job system, working from the "
                    "snapshot at a pace the cluster controls. It is not a "
                    "person's question waiting for an answer."
                ),
                plain=(
                    "Each cluster runs ChangelistCreate, a OneFS background "
                    "job that lists the differences between two snapshots. "
                    "On the first cycle there is no earlier snapshot, so "
                    "the changelist contains every entry under the path: "
                    "1,610 million across the three clusters. This is a "
                    "full pass over each file system, done once, by the "
                    "cluster's Job Engine and against the snapshot. No "
                    "query is waiting on it. Nothing has reached the index "
                    "yet."
                ),
                standard=(
                    "The producer starts ChangelistCreate, the Job Engine "
                    "job that computes the delta between two snapshots. "
                    "This cycle has no earlier snapshot, so the delta is "
                    "everything: 420, 260 and 930 million entries, 1,610 "
                    "million in all. Dell's paper does not call this a "
                    "baseline; it says that when no prior cycle has "
                    "completed the old snapshot is set to HEAD, ID 0. The "
                    "twin reads that as a full listing, and counts it: one "
                    "full pass per cluster, three in total, and the counter "
                    "does not rise again in this trace. The pass is the "
                    "cluster's own scheduled work, not part of answering "
                    "anyone's question."
                ),
                technical=(
                    "ChangelistCreate, older snapshot = HEAD (ID 0), newer "
                    "= MetadataIQ_<timestamp>. Changelist is a system "
                    "B-tree: 420,000 K + 260,000 K + 930,000 K = 1,610,000 "
                    "K entries. clusterFullPasses 0 -> 3. Job is retried "
                    "on failure. Illustrative: listing is a third of the "
                    "baseline's 310 minutes. docsInIndexK still 0."
                ),
                expert=(
                    "ChangelistCreate vs HEAD: 1,610 M entries, one full "
                    "pass per cluster. Index still empty."
                ),
            ),
            active_regions=[*FS, *SNAPS, *CHANGELISTS],
            clusters_indexed=0,
            changelist_entries_k=base,
            batches_sent=0,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=4,
        ),
        state(
            4, "baseline", tl.baseline_done, snapshot_at=tl.s0, docs=docs0,
            label=f"The honest cost: {_n(base_batches)} batches cross before the index can answer anything",
            description=L(
                novice=(
                    "Now the list has to travel. On each cluster a small "
                    "program reads the list a couple of thousand lines at a "
                    "time and sends each handful across the network to the "
                    "search database, which stores one record per file or "
                    "folder. With 1,610 million records to send, that is "
                    "786,135 handfuls. The biggest cluster, the archive in "
                    "Singapore, takes a little over five hours in this "
                    "example, and the playback stays here longest because "
                    "this is the real price of the whole design. Until it "
                    "finishes there is no index to ask. And look at the "
                    "index age when it does finish: 310 minutes. The "
                    "records describe the clusters as they were when the "
                    "snapshot was taken, five hours ago."
                ),
                plain=(
                    "On each cluster the consumer service starts the "
                    "transfer agent, which reads the changelist in batches "
                    "of up to 2,048 entries and sends them over HTTPS to "
                    "Elasticsearch. The first build is 786,135 batches. "
                    "The clusters work independently and the largest "
                    "finishes last, after 310 minutes in this example. "
                    "This is the longest stage, and until it ends the "
                    "index cannot answer. When it ends, the index holds "
                    "1,610 million documents and is already 310 minutes "
                    "old, with 4.65 million changes it has not seen."
                ),
                standard=(
                    "The consumer service finds the checkpoint the producer "
                    "left and starts the transfer agent, which drains the "
                    "changelist in fetches of up to 2,048 entries through a "
                    "pool of worker threads into Elasticsearch. Each entry "
                    "becomes one document tagged with its cluster's name. "
                    "The first build is 786,135 batches, and at an "
                    "illustrative 3 million entries a minute per cluster "
                    "the archive takes 310 minutes. That is the cost of "
                    "the design, paid once per cluster and again on any "
                    "full resync. The index now holds 1,610 million "
                    "documents from three clusters. It reflects a snapshot "
                    "taken 310 minutes ago, and 4.65 million entries have "
                    "changed since."
                ),
                technical=(
                    "isi_metadataiq_consumer_d picks up the checkpoint; "
                    "isi_metadataiq_transfer locks it, validates the "
                    "connection and mappings, and drains the changelist: "
                    "205,079 + 126,954 + 454,102 = 786,135 fetches of up "
                    "to 2,048. Baseline minutes 140 / 87 / 310 at 3,000 K "
                    "entries per minute (illustrative; Dell publishes no "
                    "rate). docsInIndexK = 1,610,000; indexAgeMinutes = "
                    "310; changesNotInIndexK = 15 x 310 = 4,650. Unique "
                    "max cycleCost."
                ),
                expert=(
                    "Baseline transfer: 786,135 batches, 310 min for the "
                    "largest cluster. 1,610 M docs, already 310 min stale."
                ),
            ),
            active_regions=[*CHANGELISTS, *TRANSFERS, "wan", "index"],
            clusters_indexed=n,
            changelist_entries_k=base,
            batches_sent=base_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=9,
        ),
        state(
            5, "cycle", tl.s1 + 2, snapshot_at=tl.s0, docs=docs0,
            label=f"The schedule fires: a second snapshot, and a changelist of {_n(delta1)} thousand changes",
            description=L(
                novice=(
                    "Half-hour marks come round on the clock, and at the "
                    "next one each cluster starts a second cycle. It takes "
                    "a new snapshot, and this time there is an older one to "
                    "compare with. The cluster's job lists only the files "
                    "and folders that differ between the two photographs: "
                    "new ones, changed ones, deleted ones. Across the "
                    "three clusters that is about 4.95 million lines, "
                    "which is everything that happened during the long "
                    "first build. It is three thousandths of what the "
                    "first list held. Each cluster briefly keeps two "
                    "snapshots, the old and the new, so six exist for the "
                    "moment."
                ),
                plain=(
                    "At the next 30-minute mark the producer on each "
                    "cluster takes a new snapshot and runs ChangelistCreate "
                    "between it and the previous one. The changelist now "
                    "holds only what changed in between: 4.95 million "
                    "entries across the three clusters, because the first "
                    "build took five and a half hours. Each cluster holds "
                    "two snapshots for the moment. The index has not been "
                    "updated yet and is 332 minutes old."
                ),
                standard=(
                    "The schedule's next tick arrives. Each producer takes "
                    "a new snapshot and runs ChangelistCreate between the "
                    "previous snapshot and the new one. This is the normal "
                    "case, and the changelist is a real delta: 4,950 "
                    "thousand created, modified, renamed or deleted "
                    "entries, 330 minutes of activity at 15 thousand "
                    "changes a minute. That is 0.3% of the first "
                    "changelist. No full pass is needed, and the full-pass "
                    "counter stays at three. Six snapshots are held, two "
                    "per cluster, until the old ones are released. The "
                    "index still reflects the first snapshot."
                ),
                technical=(
                    "Cycle 2 at the next schedule tick. New "
                    "MetadataIQ_<timestamp>; ChangelistCreate older = "
                    "previous cycle's snapshot. Delta = 330 min x (5 + 8 + "
                    "2) K/min = 4,950 K entries. snapshotsHeld = 6. "
                    "clusterFullPasses stays 3. Index as-of time unchanged: "
                    "indexAgeMinutes = 332."
                ),
                expert=(
                    "Cycle 2: snapshot, changelist vs previous. 4,950 K "
                    "changes; no full pass."
                ),
            ),
            active_regions=[*FS, *SNAPS, *CHANGELISTS],
            clusters_indexed=n,
            changelist_entries_k=delta1,
            batches_sent=base_batches,
            snapshots_held=2 * n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=2,
        ),
        state(
            6, "cycle", tl.cycle1_done, snapshot_at=tl.s1, docs=docs1,
            label=f"Only the difference crosses: the index is now {age_cycle} minutes old",
            description=L(
                novice=(
                    "The short list crosses the network the same way the "
                    "long one did, a couple of thousand lines at a time, "
                    "but there are only 2,419 handfuls now and it is over "
                    "in a few minutes. The search database adds records "
                    "for new files, updates the ones that changed, and "
                    "removes the ones that were deleted. Each cluster then "
                    "lets go of its older snapshot, since the new one is "
                    "now the thing to compare against next time. The index "
                    "has caught up, but look closely at its age: 4 "
                    "minutes, not zero. The snapshot was taken four "
                    "minutes ago and files have been changing ever since. "
                    "The index is never a live view."
                ),
                plain=(
                    "The transfer agents send the delta: 2,419 batches "
                    "instead of 786,135. Elasticsearch adds, updates and "
                    "removes documents to match, and each cluster releases "
                    "its older snapshot. The whole cycle took 4 minutes "
                    "in this example. The index now reflects the second "
                    "snapshot, so its age falls from 334 minutes to 4. It "
                    "does not fall to 0, because the snapshot is 4 minutes "
                    "old by the time its changes have landed."
                ),
                standard=(
                    "The transfer agents drain the delta into the index in "
                    "2,419 batches and delete their checkpoints; the "
                    "producers request removal of the older snapshots, "
                    "which the SnapshotDelete job carries out later. The "
                    "index now holds 1,610.99 million documents and "
                    "reflects the second snapshot. Its age drops to 4 "
                    "minutes, the time the cycle itself took, and 60 "
                    "thousand changes are already unseen. That floor is "
                    "structural: the index is built from a snapshot, so "
                    "it can be minutes behind but not level. A shorter "
                    "schedule narrows the gap between cycles; it does not "
                    "remove the floor."
                ),
                technical=(
                    "Delta transfer: 806 + 1,290 + 323 = 2,419 fetches. "
                    "Cycle = 3 min overhead + 1 min transfer "
                    "(illustrative). docsInIndexK = 1,610,000 + 3 x 330 = "
                    "1,610,990 (one change in five is a net new entry). "
                    "Old snapshots released; deletion is two-phase through "
                    "SnapshotDelete. indexAgeMinutes = 4; "
                    "changesNotInIndexK = 60."
                ),
                expert=(
                    "Delta lands: 2,419 batches, 4 min. Index age 4 min; "
                    "never 0."
                ),
            ),
            active_regions=[*CHANGELISTS, *TRANSFERS, "wan", "index"],
            clusters_indexed=n,
            changelist_entries_k=delta1,
            batches_sent=base_batches + delta1_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=2,
        ),
        state(
            7, "drift", tl.drift_at, snapshot_at=tl.s1, docs=docs1,
            label=f"Between cycles the clusters change and the index does not: {age_drift} minutes old",
            description=L(
                novice=(
                    "Nothing is being sent now. The clusters are busy with "
                    "their real work: editors in Austin are saving video, "
                    "people in Amsterdam are opening and closing "
                    "documents. Every minute about 15 thousand files or "
                    "folders are created, changed or removed. The index "
                    "knows about none of it. It still shows the clusters "
                    "as they were at the last snapshot, 26 minutes ago, "
                    "and 390 thousand changes have piled up since. This is "
                    "the second cost of the design, and unlike the first "
                    "build it never goes away. A file made a minute ago "
                    "is not in the index. A file deleted a minute ago "
                    "still is."
                ),
                plain=(
                    "Between cycles only the file systems are active. The "
                    "clusters take about 15 thousand changes a minute "
                    "between them and none reach the index until the next "
                    "cycle. At this point the index is 26 minutes old and "
                    "390 thousand changes behind. A file created since the "
                    "last snapshot is missing from it, and a file deleted "
                    "since then is still listed."
                ),
                standard=(
                    "Between ticks the pipeline is idle and the file "
                    "systems are not. The index's age grows by a minute "
                    "every minute: 26 minutes now, with 390 thousand "
                    "changes it has not seen. Staleness has a shape worth "
                    "knowing. New files are absent, deleted files are "
                    "still present, and a directory's recursive size is "
                    "whatever it was at the snapshot. With a 30-minute "
                    "schedule and a 4-minute cycle, the age runs between 4 "
                    "and 34 minutes for ever. Dell publishes no freshness "
                    "figure; its paper says only that periodic "
                    "synchronizations are needed to keep the database "
                    "updated."
                ),
                technical=(
                    "Idle between ticks. indexAgeMinutes = 26; "
                    "changesNotInIndexK = 15 x 26 = 390. Steady-state age "
                    "range = [cycle duration, schedule + cycle duration] = "
                    "[4, 34] min (illustrative). Stale forms: missing "
                    "creates, lingering deletes, old recursive totals. "
                    "Before OneFS 9.15, a renamed directory also left "
                    "child paths stale until a resync."
                ),
                expert=(
                    "Drift: age 26 min, 390 K unseen changes. Bounded by "
                    "schedule plus cycle time."
                ),
            ),
            active_regions=[*FS],
            clusters_indexed=n,
            changelist_entries_k=0,
            batches_sent=base_batches + delta1_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=0,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=3,
        ),
        state(
            8, "query", tl.query_at, snapshot_at=tl.s1, docs=docs1,
            label="A question is asked of the index, and no cluster hears it",
            description=L(
                novice=(
                    "Now the question from the beginning. Which files "
                    "bigger than a gigabyte has nobody modified in three "
                    "years, on which cluster, belonging to whom? The "
                    "person types it into Kibana, the search page. Kibana "
                    "passes it to the search database. And that is as far "
                    "as it goes. Look at the left side of the map: all "
                    "three clusters are dark, and so is the network strip. "
                    "The question does not travel to Amsterdam, Austin or "
                    "Singapore. The counter for folders opened by the "
                    "question reads zero, against 60 million that a tree "
                    "walk would have opened. The clusters do not know "
                    "anyone asked."
                ),
                plain=(
                    "The question is entered in Kibana as a filter on file "
                    "type, size and modification time, grouped by cluster "
                    "name and owner ID. Kibana sends it to Elasticsearch, "
                    "which answers from the documents it already holds. No "
                    "request goes to any cluster: the cluster regions and "
                    "the network strip stay dark. Directories walked by "
                    "the query: 0. A tree walk for the same question "
                    "would open 60 million."
                ),
                standard=(
                    "The question goes to the index. In Kibana it is a "
                    "filter over three fields (file_type, size, mtime) "
                    "with an aggregation on cluster_name and uid. "
                    "Elasticsearch evaluates it against 1,610.99 million "
                    "documents using its own index structures. The twin "
                    "computes what the question can reach by following the "
                    "map's ask hops from the client: Kibana and the index, "
                    "and nothing on the cluster side of the boundary. So "
                    "the directories it walks number 0, where a tree walk "
                    "reaches all three file systems and opens 60 million. "
                    "No cluster region and no part of the boundary is lit "
                    "on this step."
                ),
                technical=(
                    "Kibana Discover: file_type, size >= 2^30, mtime "
                    "before a cutoff; terms aggregation on cluster_name "
                    "and uid (field names from Dell's schema table; syntax "
                    "illustrative). query_reach(client) = {kibana, index}. "
                    "directoriesWalkedByQuery = sum of dirs for clusters "
                    "in reach = 0; treeWalkAvoidedDirsK = 60,000. Cluster "
                    "load from the query: none."
                ),
                expert=(
                    "Index query; reach = {kibana, index}. 0 of 60 M "
                    "directories walked."
                ),
            ),
            active_regions=["client", "kibana", "index"],
            clusters_indexed=n,
            changelist_entries_k=0,
            batches_sent=base_batches + delta1_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=avoided,
            docs_matched_k=0,
            query_ms=0,
            cycle_cost=1,
        ),
        state(
            9, "answer", tl.answer_at, snapshot_at=tl.s1, docs=docs1,
            label=f"The answer, in under a second, as of {age_answer} minutes ago",
            description=L(
                novice=(
                    "The answer comes back in under a second: about 2.3 "
                    "million files match, listed by cluster and by owner. "
                    "Three things about it are worth reading carefully. "
                    "First, it covers all three cities at once, because "
                    "every record carries the name of the cluster it came "
                    "from. Second, the owners are numbers, not names: the "
                    "index stores each file's numeric user ID, and turning "
                    "5012 into a person is a separate lookup. Third, the "
                    "answer is true as of the last snapshot, which is now "
                    "28 minutes old. For a question about files untouched "
                    "for three years, half an hour does not matter. For a "
                    "question about what was saved this morning, it "
                    "might."
                ),
                plain=(
                    "Elasticsearch returns about 2.3 million matching "
                    "files in roughly 0.9 seconds, grouped by cluster and "
                    "by numeric owner ID. The result spans all three "
                    "clusters because each document carries its cluster's "
                    "name. It is correct as of the last indexed snapshot, "
                    "28 minutes ago; 420 thousand changes since then are "
                    "not in it. The schema holds uid and gid numbers, so "
                    "mapping them to people is a separate step."
                ),
                standard=(
                    "The index answers in about 0.9 seconds: 2.3 million "
                    "regular files over 1 GiB with a modification time "
                    "more than three years back, bucketed by cluster_name "
                    "and uid. One query covered three sites because the "
                    "cluster's identity is a field on every document. Two "
                    "limits belong with the result. Owners are numeric uid "
                    "and gid; names are not in Dell's schema. And the "
                    "answer is as of the snapshot the index reflects, 28 "
                    "minutes old here, with 420 thousand later changes "
                    "unseen. For cold-data questions that is immaterial. "
                    "For anything about the last half hour, the file "
                    "system is the authority and the index is not."
                ),
                technical=(
                    "Hits: 2,300 K of 1,610,990 K documents; ~900 ms "
                    "(illustrative; Dell publishes no query figures). "
                    "Buckets on cluster_name x uid. As-of = second "
                    "snapshot; indexAgeMinutes = 28; changesNotInIndexK = "
                    "420. uid and gid are numeric; SID or name resolution "
                    "is outside the schema. directoriesWalkedByQuery = 0."
                ),
                expert=(
                    "2,300 K hits in ~0.9 s, three clusters, numeric uid. "
                    "As of 28 min ago."
                ),
            ),
            active_regions=["client", "kibana", "index"],
            clusters_indexed=n,
            changelist_entries_k=0,
            batches_sent=base_batches + delta1_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=avoided,
            docs_matched_k=DOCS_MATCHED_K,
            query_ms=QUERY_MS,
            cycle_cost=1,
        ),
        state(
            10, "steady", tl.cycle2_done, snapshot_at=tl.s2, docs=docs2,
            label=f"The next cycle narrows the gap to {age_steady} minutes, not to zero",
            description=L(
                novice=(
                    "Two minutes later the half-hour mark comes round "
                    "again and the whole routine repeats: a new snapshot "
                    "on each cluster, a short list of what changed in the "
                    "last 30 minutes, a few minutes of sending, and the "
                    "index is 4 minutes old again. This is how it goes on "
                    "from here, cycle after cycle. Each cluster went "
                    "through its whole file system exactly once, at the "
                    "start, and has not needed to since. Every question "
                    "asked in the meantime costs the clusters nothing. "
                    "What you give up is the present moment: the index is "
                    "always a few minutes to half an hour behind. The "
                    "sizes, speeds and times in this example are made-up "
                    "round numbers; the way it works is Dell's."
                ),
                plain=(
                    "The next tick starts a third cycle: 450 thousand "
                    "changes in 222 batches, done in 4 minutes. The index "
                    "is 4 minutes old again and will age to 34 before the "
                    "cycle after that lands. The pattern holds from here: "
                    "one full pass per cluster at the start and none "
                    "since, questions answered from the index at no cost "
                    "to the clusters, and an index that trails the file "
                    "systems by minutes. All the numbers are illustrative."
                ),
                standard=(
                    "The schedule fires again. Thirty minutes of changes, "
                    "450 thousand entries, cross in 222 batches, and the "
                    "index reflects the third snapshot 4 minutes after it "
                    "was taken. This is the steady state. Each cluster has "
                    "made one full pass, at baseline, and none since; "
                    "queries walk no directory on any cluster; and the "
                    "index's age cycles between 4 and 34 minutes without "
                    "reaching 0. The trade is a fixed, scheduled cost on "
                    "the clusters and a bounded staleness, in exchange for "
                    "questions that cost the clusters nothing. Sizes, "
                    "rates and timings here are illustrative; the "
                    "mechanism is Dell's documented one."
                ),
                technical=(
                    "Cycle 3: delta = 30 min x 15 K/min = 450 K entries, "
                    "74 + 118 + 30 = 222 fetches, 4 min. docsInIndexK = "
                    "1,611,080. indexAgeMinutes = 4; changesNotInIndexK = "
                    "60. clusterFullPasses = 3 since baseline; "
                    "directoriesWalkedByQuery = 0 throughout. Illustrative "
                    "figures."
                ),
                expert=(
                    "Cycle 3: 450 K changes, 222 batches. Age 4 min. "
                    "Steady state. Illustrative."
                ),
            ),
            active_regions=[*SNAPS, *CHANGELISTS, *TRANSFERS, "wan", "index"],
            clusters_indexed=n,
            changelist_entries_k=delta2,
            batches_sent=base_batches + delta1_batches + delta2_batches,
            snapshots_held=n,
            cluster_full_passes=n,
            tree_walk_avoided_dirs_k=avoided,
            docs_matched_k=DOCS_MATCHED_K,
            query_ms=QUERY_MS,
            cycle_cost=1,
        ),
    ]
