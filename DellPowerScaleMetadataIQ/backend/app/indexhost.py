"""What losing the index host costs, and three ways back (DCI-245).

Pure: no FastAPI, no IO, no clock. The index size comes from ``sizing.py``
(TI-138) and the first-build time from ``engine.py``, so this module adds
only the recovery arithmetic and the three ``index-lost`` traces:

* ``rebuild``: one host and no backup. The clusters export everything again,
  which is the engine's first build.
* ``restore``: one host and a snapshot of the index kept elsewhere.
  minutes = ceil(primary bytes / restore rate).
* ``replica``: a second data node already holds a copy, so 0 minutes.

A question needs the directory walk exactly while the index is empty. The
default trace is not touched.
"""

from __future__ import annotations

from typing import Literal, get_args

from .engine import (
    CHANGELISTS,
    CLUSTERS,
    DOCS_MATCHED_K,
    FS,
    QUERY_MS,
    SNAPS,
    TRANSFERS,
    baseline_batches,
    cycle_minutes,
    delta_batches,
    directories_walked_k,
    entries_on_clusters_k,
    fleet_baseline_minutes,
    fleet_changes_k,
    fleet_changes_per_minute_k,
    next_tick,
    query_reach,
    simulate,
    timeline,
    tree_walk_dirs_k,
)
from .leveling import L
from .models import HostRisk, HostRiskRow, RecoveryState, ScenarioInfo
from .sizing import (
    BYTES_PER_DOCUMENT_HIGH,
    BYTES_PER_DOCUMENT_LOW,
    DEFAULT_BYTES_PER_DOCUMENT,
    DEFAULT_DOCUMENTS,
    DEFAULT_HEADROOM_PERCENT,
    DEFAULT_TARGET_SHARD_GB,
    EXAMPLE_SHARDS,
    primary_bytes,
    shards_for_size,
    total_disk_bytes,
)

Mode = Literal["rebuild", "restore", "replica"]
MODES: tuple[str, ...] = get_args(Mode)

#: Assumed: bytes a second an index snapshot is read back at (0.5 GB/s).
RESTORE_BYTES_PER_SECOND = 500_000_000

DEFAULT_ID = "index-built"
SCENARIO_MODE: dict[str, Mode] = {
    "index-lost": "rebuild",
    "index-lost-restore": "restore",
    "index-lost-replica": "replica",
}


def replicas_allocated(data_nodes: int, replicas: int) -> int:
    """Elasticsearch never puts a replica on its primary's node."""
    return max(0, min(replicas, data_nodes - 1))


def recovery_minutes(mode: str, index_bytes: int) -> int:
    """Minutes with no usable index, once a working host is there."""
    if mode == "rebuild":
        return fleet_baseline_minutes()
    if mode == "restore":
        return -(-index_bytes // (RESTORE_BYTES_PER_SECOND * 60))
    if mode == "replica":
        return 0
    raise ValueError(f"unknown recovery mode {mode!r}")


def host_risk() -> HostRisk:
    """The table beside the scenarios: one low-high pair per quantity."""
    low, mid, high = (
        primary_bytes(DEFAULT_DOCUMENTS, b)
        for b in (
            BYTES_PER_DOCUMENT_LOW,
            DEFAULT_BYTES_PER_DOCUMENT,
            BYTES_PER_DOCUMENT_HIGH,
        )
    )

    def row(id: str, label: str, unit: str, basis: str, f) -> HostRiskRow:
        return HostRiskRow(
            id=id, label=label, unit=unit, basis=basis,
            low=f(low), used=f(mid), high=f(high),
        )

    return HostRisk(
        documents=DEFAULT_DOCUMENTS,
        bytes_per_document_low=BYTES_PER_DOCUMENT_LOW,
        bytes_per_document_used=DEFAULT_BYTES_PER_DOCUMENT,
        bytes_per_document_high=BYTES_PER_DOCUMENT_HIGH,
        rows=[
            row("primary", "Index size, one copy", "bytes",
                "documents x assumed bytes per document", lambda p: p),
            row("shard", f"Each shard at Dell's example {EXAMPLE_SHARDS} shards",
                "bytes", "index size / 8", lambda p: -(-p // EXAMPLE_SHARDS)),
            row("shards", f"Shards to stay within {DEFAULT_TARGET_SHARD_GB} GB each",
                "count", "Elastic's guidance, top of its range",
                lambda p: shards_for_size(p, DEFAULT_TARGET_SHARD_GB)),
            row("disk", "Disk on a single host", "bytes",
                f"one copy, with an assumed {DEFAULT_HEADROOM_PERCENT}% left free",
                lambda p: total_disk_bytes(p, 0, DEFAULT_HEADROOM_PERCENT)),
            row("rebuild", "No index while rebuilding", "minutes",
                "the twin's illustrative first build, at least",
                lambda p: recovery_minutes("rebuild", p)),
            row("restore", "No index while restoring a backup", "minutes",
                "index size / an assumed 0.5 GB/s",
                lambda p: recovery_minutes("restore", p)),
            row("replica", "No index with a copy on a second node", "minutes",
                "the surviving copy answers", lambda p: recovery_minutes("replica", p)),
        ],
        note=L(
            standard=(
                "Estimates, not Dell figures. Bytes per document, free disk and "
                "the restore rate are assumed, and the minutes start once a "
                "working host is there. The traces use the middle column."
            ),
            novice=(
                "These are rough guesses, not figures from Dell. Nobody has "
                "measured how big one record is, how much disk to leave free or "
                "how fast a backup is read back in this example. The minutes "
                "also leave out the time it takes to find and set up a "
                "replacement computer. The step-by-step example uses the "
                "middle column."
            ),
            expert="Estimates. Host replacement time excluded. Traces use the middle column.",
        ),
    )


# --- the traces --------------------------------------------------------------


def simulate_index_lost(mode: str) -> list[RecoveryState]:
    """From the default trace's last step: the index host's disk fails."""
    minutes = recovery_minutes(
        mode, primary_bytes(DEFAULT_DOCUMENTS, DEFAULT_BYTES_PER_DOCUMENT)
    )
    replica = mode == "replica"
    tl = timeline()
    last = simulate()[-1]
    rate = fleet_changes_per_minute_k()
    walk_k = tree_walk_dirs_k()
    n = len(CLUSTERS)
    lost_at = tl.cycle2_done + 1
    asked_at = lost_at + 1
    start_at = asked_at + 1
    back_at = start_at + minutes
    # What the recovered index reflects: a rebuild takes new snapshots, while
    # a restored or surviving copy is as old as the last cycle before the loss.
    back_snapshot = start_at if mode == "rebuild" else tl.s2
    tick = next_tick(back_at)
    caught_at = tick + cycle_minutes(tick - back_snapshot)
    full_batches = sum(baseline_batches(c) for c in CLUSTERS)
    batches_back = last.batches_sent + (full_batches if mode == "rebuild" else 0)
    passes_back = n * (2 if mode == "rebuild" else 1)
    copies = 1 + replicas_allocated(2 if replica else 1, 1)
    out: list[RecoveryState] = []

    def add(phase: str, t: int, *, snapshot_at: int | None, copies: int,
            batches: int = last.batches_sent, passes: int = n,
            changelist: int = 0, asked: bool = False, **kw) -> None:
        present = snapshot_at is not None
        age = t - snapshot_at if present else None
        # The question reads the index while there is one, and otherwise has
        # to reach every cluster's file system.
        walked_k = directories_walked_k(query_reach() if present else set(FS))
        out.append(RecoveryState(
            step=len(out), phase=phase, elapsed_minutes=t,
            entries_on_clusters_k=entries_on_clusters_k(t),
            docs_in_index_k=entries_on_clusters_k(snapshot_at) if present else 0,
            clusters_indexed=n if present else 0,
            index_age_minutes=age,
            changes_not_in_index_k=rate * age if present else 0,
            directories_walked_by_query=walked_k * 1000,
            tree_walk_avoided_dirs_k=walk_k - walked_k,
            docs_matched_k=DOCS_MATCHED_K if present and asked else 0,
            query_ms=QUERY_MS if present and asked else 0,
            index_copies=copies, batches_sent=batches,
            cluster_full_passes=passes, changelist_entries_k=changelist,
            snapshots_held=n, **kw,
        ))

    add(
        "whole", tl.cycle2_done, snapshot_at=tl.s2, copies=copies,
        label=(
            "The index is current, with a copy on each of two nodes" if replica
            else "The index is current, and its only copy is on one host"
        ),
        description=L(
            standard=(
                "Two data nodes each hold the whole index: one the primary "
                "shards, the other their replicas. Questions walk no directory."
            ),
            novice=(
                "This time the search index lives on two computers, and each "
                "has a full copy. Questions are still answered from the index, "
                "so nobody has to open folders on the storage clusters."
            ),
            expert="Two data nodes, one replica. Queries walk nothing.",
        ) if replica else L(
            standard=(
                "Elasticsearch runs on one host, as in Dell's paper. It never "
                "puts a replica on the same node as its primary, so a replica "
                "has nowhere to go and the index has no second copy. Questions "
                "walk no directory for as long as this disk works."
            ),
            novice=(
                "The search index lives on one computer, as in Dell's own "
                "example. The database refuses to keep a spare copy on the same "
                "computer as the original, since one fault would destroy both. "
                "With only one computer there is therefore no spare copy at "
                "all. Everything works while its disk works."
            ),
            expert="Single node: replica unassigned, one copy. Queries walk nothing while it lives.",
        ),
        active_regions=["index", "kibana", "client"],
    )

    survives = tl.s2 if replica else None
    left = 1 if replica else 0
    add(
        "host-lost", lost_at, snapshot_at=survives, copies=left,
        label=(
            "One node's disk fails, and the other still has the whole index"
            if replica else "The host's disk fails, and the index is gone"
        ),
        description=L(
            standard=(
                "The surviving node's replicas are promoted to primaries and "
                "nothing is missing. This assumes the survivor can still act as "
                "master: Elastic says a two-node cluster withstands losing one "
                "particular node and not the other, and advises a third, "
                "master-eligible node to break the tie."
            ),
            novice=(
                "One computer is lost, and the spare copy on the other takes "
                "over. There is a catch. Two computers cannot always agree on "
                "who is in charge after one disappears, so Elastic, the maker "
                "of the database, advises adding a small third one that only "
                "casts a vote. This example assumes the survivor can carry on."
            ),
            expert=(
                "Replicas promoted. Assumes the survivor retains a master "
                "quorum; Elastic advises a third, tiebreaker node."
            ),
        ) if replica else L(
            standard=(
                "All the documents are lost. No file is: the clusters still "
                "hold every entry the index described, and they keep serving "
                "their users."
            ),
            novice=(
                "Every record in the index is lost. The real files are safe, "
                "because they were never on this computer. They are still on "
                "the three storage clusters, and people can keep using them. "
                "What has gone is the quick way to ask questions about them."
            ),
            expert="Zero documents. Source data on the clusters is unaffected.",
        ),
        active_regions=["index"],
    )

    add(
        "fallback", asked_at, snapshot_at=survives, copies=left, asked=True,
        label=(
            "The question is asked again and still walks nothing" if replica
            else f"The same question now means opening {walk_k // 1000} million directories"
        ),
        description=L(
            standard=(
                "The surviving copy answers as before. It reflects the last "
                "cycle that finished, so the loss costs no freshness either."
            ),
            novice=(
                "Someone asks about old, large files and gets an answer "
                "straight away, from the copy that survived. It is exactly as "
                "up to date as the lost one was."
            ),
            expert="Survivor answers. Walk stays at 0.",
        ) if replica else L(
            standard=(
                f"With no index, the question falls back to the tree walk: all "
                f"{walk_k // 1000} million directories on three clusters, for each "
                "question. The zero this twin counts depends on a host that is "
                "not part of any cluster."
            ),
            novice=(
                f"With the index gone, the only way to answer is the slow one: "
                f"open all {walk_k // 1000} million folders on the three storage "
                "clusters, one after another, and do it again for the next "
                "question. The quick answers depended on one extra computer "
                "all along."
            ),
            expert=f"Fallback: {walk_k // 1000} M directory opens per question.",
        ),
        active_regions=(
            ["client", "kibana", "index"] if replica
            else ["client", "wan", *FS, "tree-walk"]
        ),
    )

    if not replica:
        restore = mode == "restore"
        add(
            "recover", start_at, snapshot_at=None, copies=0, cycle_cost=6,
            label=(
                f"The index is read back from its backup: about {minutes} minutes"
                if restore else
                f"Every entry is exported again: at least {minutes} minutes"
            ),
            description=L(
                standard=(
                    "A snapshot of the index was kept off this host, so a "
                    "replacement reads back 805 GB at an assumed 0.5 GB/s and "
                    "the clusters do nothing. Until it finishes, questions "
                    "still need the walk."
                ),
                novice=(
                    "Somebody had kept a backup of the index on other storage. "
                    "A replacement computer copies it back, and the storage "
                    "clusters do not have to help. The size and the copying "
                    "speed are guesses. Until the copy finishes, a question "
                    "still means opening every folder."
                ),
                expert="Restore 805 GB at 0.5 GB/s, both assumed. No cluster load.",
            ) if restore else L(
                standard=(
                    "With no backup, the only source is the clusters. Each lists "
                    "everything under its path and sends it, as in the first "
                    f"build, and the largest takes {minutes} minutes. The twin "
                    "assumes a replacement host is ready and that each cluster "
                    "is told to start from nothing; it does not model either job."
                ),
                novice=(
                    "There was no backup, so the index has to be made again from "
                    "the start. Each storage cluster goes through every file and "
                    "folder and sends the details again, just as it did the "
                    f"first time. The largest one needs {minutes} minutes. "
                    "Finding a new computer and telling the clusters to start "
                    "over would come on top of that."
                ),
                expert=(
                    f"Full re-baseline, {minutes} min floor. Host replacement and "
                    "changelist reset not modelled."
                ),
            ),
            active_regions=(
                ["index"] if restore
                else [*FS, *SNAPS, *CHANGELISTS, *TRANSFERS, "wan", "index"]
            ),
            changelist=0 if restore else entries_on_clusters_k(start_at),
        )
        add(
            "back", back_at, snapshot_at=back_snapshot, copies=1, asked=True,
            batches=batches_back, passes=passes_back,
            label=f"The index is back, and {back_at - back_snapshot} minutes old",
            description=L(
                standard=(
                    "Questions walk nothing again. The restored index is as old "
                    "as its backup, which is assumed to have been taken right "
                    "after the last cycle. An older backup could miss cycles "
                    "that the next changelist does not repeat."
                ),
                novice=(
                    "The index works again and nobody has to open folders. It "
                    "only knows what it knew when the backup was made. This "
                    "example assumes that was just after the last update. With "
                    "an older backup, some changes might never be sent again, "
                    "and the index would stay wrong about them."
                ),
                expert=(
                    "Walk back to 0. Assumes the backup follows the last cycle; "
                    "an older one can leave a gap between changelists."
                ),
            ) if restore else L(
                standard=(
                    "Questions walk nothing again. The index reflects the "
                    "snapshots taken when the rebuild began, so it starts out "
                    "hours behind, and each cluster has now made two full passes."
                ),
                novice=(
                    "The index works again and nobody has to open folders. It "
                    "describes the files as they were when the rebuild started, "
                    "hours ago. Each storage cluster has now had to go through "
                    "everything it holds twice."
                ),
                expert="Walk back to 0. Age equals the rebuild. Two full passes per cluster.",
            ),
            active_regions=["index", "kibana", "client"],
        )

    add(
        "caught-up", caught_at, snapshot_at=tick, copies=copies, asked=True,
        batches=batches_back + delta_batches(tick - back_snapshot),
        passes=passes_back,
        changelist=fleet_changes_k(tick - back_snapshot),
        label=f"The next cycle lands and the index is {caught_at - tick} minutes old",
        description=L(
            standard=(
                "A scheduled cycle runs as usual. Once a second node is back, "
                "Elasticsearch copies the shards to it and there are two copies "
                "again; the twin does not model how long that copy takes."
            ),
            novice=(
                "The usual half-hourly update arrives. When a replacement for "
                "the lost computer joins, the database fills it with a fresh "
                "spare copy by itself. How long that takes is not worked out "
                "here."
            ),
            expert="Normal cycle. Replica re-allocated when node two returns; copy time not modelled.",
        ) if replica else L(
            standard=(
                "A scheduled cycle sends what changed and the index is as fresh "
                "as before the failure. It is also back to a single copy on a "
                "single host, so the next lost disk does the same again."
            ),
            novice=(
                "The usual half-hourly update arrives and the index is up to "
                "date, as it was before. But there is still only one copy on "
                "one computer. If that disk fails too, all of this happens "
                "again."
            ),
            expert="Delta applied, normal age. Still one copy.",
        ),
        active_regions=[*SNAPS, *CHANGELISTS, *TRANSFERS, "wan", "index"],
    )
    return out


_BASIS = (
    "Documents, change rates and the first build are the twin's illustrative "
    "figures. Bytes per document and the restore rate are assumed."
)

SCENARIOS: list[ScenarioInfo] = [
    ScenarioInfo(
        id=DEFAULT_ID, name="Index built and queried",
        summary="The main trace: first build, scheduled cycles, one question.",
        hero_metric="Directories walked by the query: 0", basis=_BASIS,
    ),
    ScenarioInfo(
        id="index-lost", name="Host lost, no backup",
        summary="One host, one copy. The clusters have to export everything again.",
        hero_metric="Minutes without an index: the first build again", basis=_BASIS,
    ),
    ScenarioInfo(
        id="index-lost-restore", name="Host lost, with backup",
        summary="One host, with a snapshot of the index kept on other storage.",
        hero_metric="Minutes without an index: one restore", basis=_BASIS,
    ),
    ScenarioInfo(
        id="index-lost-replica", name="One of two nodes lost",
        summary="Two data nodes with one replica, so each holds the whole index.",
        hero_metric="Minutes without an index: 0", basis=_BASIS,
    ),
]
