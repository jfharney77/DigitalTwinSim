"""Pure sizing planner for the Elasticsearch index (TI-138).

``plan(inputs)`` turns a document count into disk, primary shards and the
fewest data nodes. No FastAPI, no IO, no clock. These are estimates for a
reader to argue with, not a Dell sizing rule: Dell publishes none.

The document count is the engine's first build, read from its cluster list.
The arithmetic (decimal units, 1 GB = 1e9 bytes):

* primary bytes = documents x bytes per indexed document
* total disk    = primary x (1 + replicas) / (1 - headroom)
* primary shards = ceil(primary / target shard size)

What each constant rests on is in ``ASSUMPTIONS`` below and in the README.
The prose here carries no input-dependent numbers, so asking for many
different plans never grows the reading-level registry.
"""

from __future__ import annotations

from .engine import fleet_baseline_minutes, fleet_entries_k
from .leveling import L
from .models import (
    ShardLayout,
    SizingAssumption,
    SizingInputs,
    SizingPlan,
    SizingRange,
)

GB = 1_000_000_000

#: Documents: one per entry in the first build, from the engine's clusters.
DEFAULT_DOCUMENTS = fleet_entries_k() * 1000
#: Assumed. Bytes of primary index per document, and the range always shown.
DEFAULT_BYTES_PER_DOCUMENT = 500
BYTES_PER_DOCUMENT_LOW = 200
BYTES_PER_DOCUMENT_HIGH = 1_500
#: Assumed: one replica (Elasticsearch's own default).
DEFAULT_REPLICAS = 1
#: GB. The top of the 10 to 50 GB range Elastic's shard sizing page gives.
DEFAULT_TARGET_SHARD_GB = 50
#: Assumed: share of the disk left free, percent.
DEFAULT_HEADROOM_PERCENT = 25
#: Elastic's shard sizing page: keep a shard below this many documents.
DOCUMENT_GUIDE_PER_SHARD = 200_000_000
#: Elastic's shard sizing page: Lucene's hard limit, 2^31 - 129 documents.
SHARD_DOCUMENT_CAP = 2**31 - 129
#: Shards in the example settings of Dell's MetadataIQ paper.
EXAMPLE_SHARDS = 8
#: GB. The paper's "20+GB is recommended" for the Elasticsearch host.
PAPER_DISK_GB = 20


def default_inputs() -> SizingInputs:
    return SizingInputs(
        documents=DEFAULT_DOCUMENTS,
        bytes_per_document=DEFAULT_BYTES_PER_DOCUMENT,
        replicas=DEFAULT_REPLICAS,
        target_shard_gb=DEFAULT_TARGET_SHARD_GB,
        headroom_percent=DEFAULT_HEADROOM_PERCENT,
    )


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def primary_bytes(documents: int, bytes_per_document: int) -> int:
    return documents * bytes_per_document


def total_disk_bytes(primary: int, replicas: int, headroom_percent: int) -> int:
    """Every copy, on disks that keep ``headroom_percent`` free."""
    return _ceil_div(primary * (1 + replicas) * 100, 100 - headroom_percent)


def shards_for_size(primary: int, target_shard_gb: int) -> int:
    return max(1, _ceil_div(primary, target_shard_gb * GB))


def shards_for_documents(documents: int) -> int:
    return max(1, _ceil_div(documents, DOCUMENT_GUIDE_PER_SHARD))


def _layout(label: str, shards: int, inputs: SizingInputs) -> ShardLayout:
    primary = primary_bytes(inputs.documents, inputs.bytes_per_document)
    docs = _ceil_div(inputs.documents, shards)
    size = _ceil_div(primary, shards)
    return ShardLayout(
        label=label,
        shards=shards,
        documents_per_shard=docs,
        bytes_per_shard=size,
        over_document_guide=docs > DOCUMENT_GUIDE_PER_SHARD,
        over_target_size=size > inputs.target_shard_gb * GB,
    )


def _range_row(bytes_per_document: int, inputs: SizingInputs) -> SizingRange:
    primary = primary_bytes(inputs.documents, bytes_per_document)
    return SizingRange(
        bytes_per_document=bytes_per_document,
        primary_bytes=primary,
        total_disk_bytes=total_disk_bytes(
            primary, inputs.replicas, inputs.headroom_percent
        ),
        primary_shards=shards_for_size(primary, inputs.target_shard_gb),
    )


INTRO = L(
    standard=(
        "The index host is a sizing job. One document is stored for every "
        "file and directory, and the number of primary shards is a setting "
        "made when the index is created, before the first document arrives. "
        "Move the inputs to see what the disk and the shard count would have "
        "to be."
    ),
    novice=(
        "The search database keeps one small record, called a document, for "
        "every file and folder. All those records need disk space. The "
        "database also cuts the index into pieces called shards, and how many "
        "pieces is decided when the index is first created, before any record "
        "arrives. So the computer that holds the index has to be planned "
        "ahead. Move the sliders to see how much disk and how many pieces "
        "that plan would need."
    ),
    expert=(
        "One document per entry; primary shard count fixed at index creation. "
        "Disk and shard estimate below."
    ),
)

ESTIMATE_NOTE = L(
    standard=(
        "Every output is an estimate, not a Dell recommendation. Dell "
        "publishes no size per document and no host sizing for MetadataIQ. "
        "The bytes per document figure is the weakest number here: measure "
        "it on a small real index before buying anything."
    ),
    novice=(
        "Treat every result as a rough guess. It is not advice from Dell. Dell "
        "does not say how much space one record takes, or how big the "
        "computer holding the index should be. The space per record is the "
        "least certain number on this panel. The honest way to get it is to "
        "build a small index from real files and measure it."
    ),
    expert=(
        "Estimates only; no Dell sizing figure exists. Measure bytes per "
        "document on a sample index."
    ),
)

CAP_NOTE = L(
    standard=(
        "A shard has a hard ceiling. It is one Lucene index, and Lucene "
        "stops at 2,147,483,519 documents. The one-shard figure above is "
        "how much of that ceiling a single shard would use on the day the "
        "first build lands."
    ),
    novice=(
        "Each piece of the index has a limit that cannot be raised. The "
        "search library underneath, called Lucene, can hold 2,147,483,519 "
        "records in one piece and no more. The one-shard figure above "
        "shows how full one piece would already be on the first day if the index were not "
        "cut up at all."
    ),
    expert=(
        "Per-shard Lucene MAX_DOC is 2,147,483,519; single-shard fill on day "
        "one shown."
    ),
)

GUIDE_NOTE = L(
    standard=(
        "Elastic's guidance is to aim for shards of 10 to 50 GB and to keep "
        "each below 200 million documents. Small documents can meet the size "
        "target and still break the document one, so both counts are shown."
    ),
    novice=(
        "Elastic, the company behind the search database, advises two limits "
        "for each piece of the index: between 10 and 50 gigabytes of data, "
        "and fewer than 200 million records. When records are small, a piece "
        "can be within the size limit and still hold too many records. That "
        "is why both numbers of pieces are shown."
    ),
    expert=(
        "Elastic: 10-50 GB per shard, under 200 M documents. Both counts "
        "shown."
    ),
)

HOSTS_NOTE = L(
    standard=(
        "Elasticsearch never puts a replica on the same node as its primary, "
        "so one replica needs at least two data nodes; on a single host the "
        "replica stays unassigned. Disk per node assumes an even split. "
        "Memory and processors are not modelled."
    ),
    novice=(
        "A replica is a spare copy of the index. The database will not keep a "
        "spare copy on the same server as the original, because one broken "
        "server would then lose both. So keeping one spare copy takes at "
        "least two servers. The disk figure per server assumes the data is "
        "shared out evenly. How much memory and computing power the servers "
        "need is not worked out here."
    ),
    expert=(
        "Replica never co-located with its primary: nodes >= 1 + replicas. "
        "Even split; no heap or CPU model."
    ),
)

REBUILD_NOTE = L(
    standard=(
        "The shard count of an existing index cannot be edited in place. "
        "Elasticsearch can split an index, but only into a multiple of the "
        "old count, or reindex it into a new one of any count; either way the "
        "result is a second index to build and switch to. Dell's command line lists an --nshards "
        "option without describing it. If the index were instead rebuilt "
        "from the clusters, the first build in this trace would run again, "
        "assuming the index host keeps up; an undersized host would be slower "
        "and this planner does not model how much."
    ),
    novice=(
        "Once the index exists, the number of pieces cannot simply be "
        "changed. The database can cut each existing piece into several, so "
        "the new number has to be a multiple of the old one, or it can copy "
        "every record into a brand new index with any number of pieces. Both "
        "ways end with a second index that has to be built and switched to. Dell's command list shows "
        "an option called --nshards but does not explain it. The other way is "
        "to have the storage clusters send everything again, which repeats "
        "the long first build in this example. That time assumes the computer "
        "holding the index can keep up, and a computer that is too small "
        "would take longer."
    ),
    expert=(
        "Primary count is immutable: split (multiple of source) or reindex. "
        "A rebuild from the clusters repeats the baseline, host permitting."
    ),
)

ASSUMPTIONS = [
    SizingAssumption(
        name="Documents",
        value="one per entry in the first build (count)",
        basis=L(
            standard="Read from the three illustrative clusters in the trace.",
            novice=(
                "Counted from the three made-up clusters that the rest of this "
                "example uses."
            ),
            expert="Engine cluster list; illustrative.",
        ),
    ),
    SizingAssumption(
        name="Bytes per indexed document",
        value="500 bytes, range 200 to 1,500",
        basis=L(
            standard="Assumed. No Dell figure and no measurement.",
            novice=(
                "A guess. Dell gives no figure and nobody has measured it for "
                "this example."
            ),
            expert="Assumption; unmeasured.",
        ),
    ),
    SizingAssumption(
        name="Replicas",
        value="1 (copies besides the primary)",
        basis=L(
            standard="Assumed; it is also Elasticsearch's default.",
            novice=(
                "Chosen for this example. It is also what the database does "
                "if nobody says otherwise."
            ),
            expert="Assumed; Elasticsearch default.",
        ),
    ),
    SizingAssumption(
        name="Target shard size",
        value="50 GB, range 10 to 50",
        basis=L(
            standard="Elastic's shard sizing guidance, taken at its top end.",
            novice=(
                "Elastic advises 10 to 50 gigabytes for each piece. The "
                "largest of those is used here."
            ),
            expert="Elastic guidance, upper bound.",
        ),
    ),
    SizingAssumption(
        name="Disk headroom",
        value="25 percent of the disk left free",
        basis=L(
            standard="Assumed, to leave room for merges and growth.",
            novice=(
                "A guess. Some disk is left empty so the database has room to "
                "tidy its files and so the index can grow."
            ),
            expert="Assumption: merge and growth room.",
        ),
    ),
]


def plan(inputs: SizingInputs | None = None) -> SizingPlan:
    """Disk, shards and nodes for one set of inputs."""
    inputs = inputs or default_inputs()
    primary = primary_bytes(inputs.documents, inputs.bytes_per_document)
    total = total_disk_bytes(primary, inputs.replicas, inputs.headroom_percent)
    shards = shards_for_size(primary, inputs.target_shard_gb)
    nodes = 1 + inputs.replicas
    figures = sorted(
        {BYTES_PER_DOCUMENT_LOW, inputs.bytes_per_document, BYTES_PER_DOCUMENT_HIGH}
    )
    return SizingPlan(
        inputs=inputs,
        primary_bytes=primary,
        total_disk_bytes=total,
        primary_shards=shards,
        shards_for_document_guide=shards_for_documents(inputs.documents),
        document_guide_per_shard=DOCUMENT_GUIDE_PER_SHARD,
        layouts=[
            _layout("Dell's example", EXAMPLE_SHARDS, inputs),
            _layout("Computed from size", shards, inputs),
        ],
        ranges=[_range_row(b, inputs) for b in figures],
        data_nodes_min=nodes,
        disk_per_node_bytes=_ceil_div(total, nodes),
        shard_document_cap=SHARD_DOCUMENT_CAP,
        single_shard_cap_percent=round(inputs.documents / SHARD_DOCUMENT_CAP * 100, 1),
        paper_disk_bytes=PAPER_DISK_GB * GB,
        paper_disk_bytes_per_document=round(PAPER_DISK_GB * GB / inputs.documents, 1),
        rebuild_minutes=fleet_baseline_minutes(),
        intro=INTRO,
        estimate_note=ESTIMATE_NOTE,
        cap_note=CAP_NOTE,
        guide_note=GUIDE_NOTE,
        hosts_note=HOSTS_NOTE,
        rebuild_note=REBUILD_NOTE,
        assumptions=ASSUMPTIONS,
    )
