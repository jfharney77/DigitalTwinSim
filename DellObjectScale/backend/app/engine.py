"""Pure engine for the Dell ObjectScale twin.

``simulate()`` returns the deterministic trace of one object's life: written
to an empty bucket, resolved by one hash, journaled, erasure coded; then the
bucket grows to 120 million objects, is asked one question by listing and
again by search, the cluster doubles, and the object is read back by the
same key. Same purity rule as every other twin in this repo: no FastAPI, no
IO, no timers. The frontend owns the playback clock, and each
``ObjectState`` is plain data.

The one idea is that the namespace has no tree, so the claim is computed
and not typed in:

* ``flat_namespace(keys)`` builds the table the product keeps: one entry per
  whole key. ``tree_namespace(keys)`` builds what a file system would keep
  from the same names: nested directories, split on the slashes.
* ``depth()`` and ``directories()`` measure either one. The flat table has
  depth 1 and no directories however many slashes the keys carry; the tree
  built from the same keys does not.
* ``lookups()`` counts the table lookups needed to resolve one key: 1 in the
  flat table, one per component in the tree.

The honest costs are arithmetic too:

* a listing enumerates the object table, so it reads every key:
  ``list_requests = ceil(objects / PAGE_KEYS)``;
* a search follows a different hop on the map and never reaches the object
  table, so it reads only what matches: ``ceil(matches / PAGE_KEYS)``;
* ``keys_read(kind, ...)`` decides which by following the map's links.

Protection is counted, not asserted: three copies of an open chunk tolerate
two losses; ``DATA_FRAGMENTS + CODING_FRAGMENTS`` fragments tolerate
``CODING_FRAGMENTS``; node tolerance follows from how ``placement()``
spreads the fragments. A rebalance changes ``chunk_table`` entries and no
``object_table`` entry.

Object size, object count, node counts, the partition count, the number of
matches and every timing are illustrative. The mechanism (128 MB chunks,
triple mirroring then 12+4, partitioned key-value tables, a journal entry
before the acknowledgement) is Dell's documented one. The rule that picks a
partition is not in the Dell papers opened for this twin; hashing the whole
key is this twin's reading of "a hash function is used to do fast lookups".
"""

from __future__ import annotations

from .anatomy import INITIAL_NODES, LINKS, NODE_COUNT
from .leveling import L
from .models import KeyRow, ObjectState, SampleChunk

# --- the object, the bucket, the question ------------------------------------

#: The key the trace follows. Five components if you read the slashes as a
#: path; one string to the object table.
KEY = "corpus/2026-11/cam-07/clip-0412/frame-000123.jpg"
#: The key written after the bucket has grown.
NEXT_KEY = "corpus/2027-05/cam-07/clip-9001/frame-000001.jpg"

#: Keys served to the UI to show that slashes change nothing.
SAMPLE_KEYS: tuple[str, ...] = (
    KEY,
    "corpus/2026-11/cam-07/clip-0412/frame-000124.jpg",
    "corpus/2026-11/cam-08/clip-0001/frame-000001.jpg",
    "manifest.json",
    "logs/2026/11/25/14/ingest/node-3/part-00017.gz",
    NEXT_KEY,
)

QUESTION = """\
Which frames from camera 07 are labelled pedestrian?

by listing:  GET /frames?list-type=2        every key, 1,000 per request
by search:   camera == "07" and label == "pedestrian"
             (two user metadata fields, indexed when the bucket was made)"""

#: Illustrative: every object is one 4 MB camera frame.
OBJECT_MB = 4
#: Dell: a chunk is a 128 MB container.
CHUNK_MB = 128
#: Dell: objects under 128 MB are triple mirrored while their chunk is open.
MIRROR_COPIES = 3
#: Dell's default erasure coding scheme: 12 data and 4 coding fragments.
DATA_FRAGMENTS = 12
CODING_FRAGMENTS = 4
#: Illustrative: partitions of the object table. Dell's papers say tables are
#: partitioned across nodes; the count is not in the ones opened.
PARTITIONS = 128
#: Illustrative: the bucket's size once grown, and objects matching the
#: question.
GROWN_OBJECTS = 120_000_000
MATCHES = 42_000
#: Keys per page. 1,000 is the S3 listing interface's page limit, assumed
#: here for ObjectScale as an S3-compatible store.
PAGE_KEYS = 1_000
#: Illustrative: milliseconds per page of a listing or a search result.
PAGE_MS = 40

GHOST = "tree"
NAMESPACE = "namespace"

#: Illustrative clock, seconds from the start of the trace.
DAY = 86_400
T_PUT, T_SHARD, T_INDEX, T_ENCODE = 1, 2, 3, 90
T_GROWN = 180 * DAY
T_REBALANCE = 365 * DAY
T_GET = T_PUT + 3 * 365 * DAY


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def _n(x: int) -> str:
    return f"{x:,}"


# --- the namespace -----------------------------------------------------------


def key_hash(key: str) -> int:
    """FNV-1a, 64 bit, over the whole key. Slashes are bytes like any other."""
    h = 0xCBF29CE484222325
    for byte in key.encode("utf-8"):
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def partition_of(key: str) -> int:
    return key_hash(key) % PARTITIONS


def components(key: str) -> list[str]:
    """The key read as a path: what a file system would make of it."""
    return key.split("/")


def flat_namespace(keys: tuple[str, ...]) -> dict:
    """What the product keeps: one entry per whole key."""
    return {key: partition_of(key) for key in keys}


def tree_namespace(keys: tuple[str, ...]) -> dict:
    """The counterfactual: the same names as nested directories."""
    root: dict = {}
    for key in keys:
        parts = components(key)
        here = root
        for name in parts[:-1]:
            here = here.setdefault(name, {})
        here[parts[-1]] = partition_of(key)
    return root


def depth(namespace: dict) -> int:
    """Levels in a namespace: 1 for a table with nothing nested in it."""
    inner = [depth(v) for v in namespace.values() if isinstance(v, dict)]
    return 1 + max(inner, default=0)


def directories(namespace: dict) -> int:
    """Containers nested anywhere inside a namespace."""
    return sum(1 + directories(v) for v in namespace.values() if isinstance(v, dict))


def lookups(namespace: dict, key: str) -> int:
    """Table lookups to resolve ``key``: one if the whole key is an entry,
    otherwise one per component walked."""
    if key in namespace:
        return 1
    here, count = namespace, 0
    for name in components(key):
        count += 1
        here = here[name]
    return count


def key_rows() -> list[KeyRow]:
    flat, tree = flat_namespace(SAMPLE_KEYS), tree_namespace(SAMPLE_KEYS)
    return [
        KeyRow(
            key=key,
            slashes=key.count("/"),
            partition=partition_of(key),
            flat_lookups=lookups(flat, key),
            tree_lookups=lookups(tree, key),
        )
        for key in SAMPLE_KEYS
    ]


KEY_ROWS = key_rows()


# --- chunks, fragments, nodes ------------------------------------------------


def objects_per_chunk() -> int:
    return CHUNK_MB // OBJECT_MB


def sealed_chunks(objects: int) -> int:
    """Chunks that have filled; the remainder sits in one open chunk."""
    return objects // objects_per_chunk()


def open_chunk_objects(objects: int) -> int:
    return objects % objects_per_chunk()


def fragments_per_chunk() -> int:
    return DATA_FRAGMENTS + CODING_FRAGMENTS


def logical_tb(chunks: int) -> int:
    return chunks * CHUNK_MB // 1_000_000


def raw_tb(chunks: int) -> int:
    """Raw space of erasure-coded chunks: 16 fragments for every 12 of data."""
    return chunks * CHUNK_MB * fragments_per_chunk() // DATA_FRAGMENTS // 1_000_000


def mirror_nodes(chunk: int, nodes: int) -> list[int]:
    """Nodes (1-based) holding the three copies of an open chunk."""
    return [(chunk + i) % nodes + 1 for i in range(MIRROR_COPIES)]


def placement(chunk: int, nodes: int) -> list[int]:
    """Node (1-based) of each of a sealed chunk's 16 fragments, data
    fragments first, dealt round the cluster."""
    return [(chunk + i) % nodes + 1 for i in range(fragments_per_chunk())]


def max_fragments_on_a_node(nodes: int) -> int:
    spread = placement(0, nodes)
    return max(spread.count(n) for n in set(spread))


def node_losses_tolerated(nodes: int) -> int:
    """Whole nodes that can fail with every sealed chunk still readable."""
    return CODING_FRAGMENTS // max_fragments_on_a_node(nodes)


def fragments_moved(chunk: int, before: int, after: int) -> int:
    """Fragments of one chunk that sit on a different node after a
    rebalance from ``before`` nodes to ``after``."""
    return sum(a != b for a, b in zip(placement(chunk, before), placement(chunk, after)))


#: The chunk the map draws: the trace's first.
SAMPLE_CHUNK = 0


def sample_chunk(nodes: int, chunks_sealed: int, mirror_copies: int,
                 grown_from: int | None = None) -> SampleChunk:
    """Where the trace's first chunk sits: three whole copies while it is
    open, sixteen fragments once it is sealed, and, on the step that grows
    the cluster from ``grown_from`` nodes, which fragments left which node.
    Everything comes from ``mirror_nodes()`` and ``placement()``."""
    sealed = chunks_sealed > 0
    now = placement(SAMPLE_CHUNK, nodes) if sealed else []
    was = placement(SAMPLE_CHUNK, grown_from) if sealed and grown_from else now
    moved = [i for i, (a, b) in enumerate(zip(was, now)) if a != b]
    return SampleChunk(
        mirror_nodes=(mirror_nodes(SAMPLE_CHUNK, nodes)
                      if mirror_copies > 0 and not sealed else []),
        fragment_nodes=now,
        moved_fragments=[i + 1 for i in moved],
        moved_from=[was[i] for i in moved],
    )


def object_table(keys: tuple[str, ...]) -> dict[str, int]:
    """Key to chunk id. Nothing about a node is in it."""
    return {key: i for i, key in enumerate(keys)}


def chunk_table(chunks: list[int], nodes: int) -> dict[int, list[int]]:
    """Chunk id to the nodes its fragments are on."""
    return {c: placement(c, nodes) for c in chunks}


def location_addressed(keys: tuple[str, ...], nodes: int) -> dict[str, list[int]]:
    """The counterfactual: a name bound straight to where the bytes are."""
    return {key: placement(i, nodes) for i, key in enumerate(keys)}


def changed(before: dict, after: dict) -> int:
    return sum(before[k] != after[k] for k in before)


def keys_changed_by_rebalance(before: int, after: int) -> int:
    """Object-table entries a rebalance alters. The table is built without
    reference to a node, so growing the cluster cannot touch it."""
    del before, after  # the object table does not depend on either
    return changed(object_table(SAMPLE_KEYS), object_table(SAMPLE_KEYS))


# --- listing and search ------------------------------------------------------


def reach(kind: str, start: str = "client") -> set[str]:
    """Every region a request of ``kind`` can reach from the client: it
    comes in along ``request`` hops and continues along its own."""
    seen: set[str] = set()
    frontier = [start]
    while frontier:
        here = frontier.pop()
        for link in LINKS:
            if link.kind in ("request", kind) and link.a == here and link.b not in seen:
                seen.add(link.b)
                frontier.append(link.b)
    return seen


def keys_read(kind: str, objects: int, matches: int) -> int:
    """Keys a question has to read: all of them if its path enumerates the
    object table, only the matches otherwise."""
    return objects if NAMESPACE in reach(kind) else matches


def pages(keys: int) -> int:
    return _ceil_div(keys, PAGE_KEYS)


def list_requests(objects: int) -> int:
    return pages(keys_read("list", objects, MATCHES))


def search_requests(objects: int, matches: int = MATCHES) -> int:
    return pages(keys_read("search", objects, matches))


def list_seconds(objects: int) -> int:
    return _ceil_div(list_requests(objects) * PAGE_MS, 1000)


def search_ms(objects: int, matches: int = MATCHES) -> int:
    return search_requests(objects, matches) * PAGE_MS


# --- which regions a step lights ---------------------------------------------


def _dn(nodes: list[int]) -> list[str]:
    return [f"dn-{n}" for n in sorted(set(nodes))]


def write_regions(objects_before: int, nodes: int) -> dict[str, list[str]]:
    """The regions each part of a PUT lights, for the object written into a
    bucket already holding ``objects_before`` objects."""
    chunk = sealed_chunks(objects_before)
    return {
        "put": ["client", "api", "router", "chunks", *_dn(mirror_nodes(chunk, nodes))],
        "shard": ["router", NAMESPACE],
        "index": ["client", "api", "router", NAMESPACE, "search"],
    }


def write_path(objects_before: int, nodes: int) -> list[str]:
    """All of a PUT's regions at once, in map order."""
    parts = write_regions(objects_before, nodes)
    seen: list[str] = []
    for phase in ("put", "shard", "index"):
        for region in parts[phase]:
            if region not in seen:
                seen.append(region)
    return seen


# --- the trace ---------------------------------------------------------------


def simulate() -> list[ObjectState]:
    """The whole life of the object, as data."""
    flat = flat_namespace(SAMPLE_KEYS)
    tree = tree_namespace(SAMPLE_KEYS)
    ns_depth = depth(flat)
    ns_dirs = directories(flat)
    key_lookups = lookups(flat, KEY)
    key_tree = lookups(tree, KEY)
    next_lookups = lookups(flat, NEXT_KEY)
    next_tree = lookups(tree, NEXT_KEY)
    part = partition_of(KEY)
    next_part = partition_of(NEXT_KEY)

    n0, n1 = INITIAL_NODES, NODE_COUNT
    per_chunk = objects_per_chunk()
    frags = fragments_per_chunk()
    first = write_regions(0, n0)

    grown = GROWN_OBJECTS
    after = grown + 1
    grown_chunks = sealed_chunks(grown)
    asked_list = list_requests(after)
    asked_keys = keys_read("list", after, MATCHES)
    asked_seconds = list_seconds(after)
    found_requests = search_requests(after)
    found_keys = keys_read("search", after, MATCHES)
    found_ms = search_ms(after)
    moved_per_chunk = fragments_moved(0, n0, n1)
    moved = grown_chunks * moved_per_chunk
    renamed = keys_changed_by_rebalance(n0, n1)
    t_list = T_GROWN + 1 + asked_seconds
    # The rebalance as a job (DCI-124). Imported here because rebalance.py
    # is built on this module's placement and chunk arithmetic.
    from .rebalance import plan as rebalance_plan

    job = rebalance_plan(grown_chunks, n0, n1)
    job_exposure = next(o.exposure_hours for o in job.orders if o.id == job.order)
    # The two reads (DCI-138). Imported here: readtail.py is built on this
    # module's chunk arithmetic.
    from .readtail import (
        SLOW_FACTOR, T_S_MS, TRACE_LOAD, frame_read, fragments_touched, read_stat, wide_read,
    )

    frame_plan = frame_read()
    frame_nodes = _dn(placement(0, n1)[:fragments_touched(0, OBJECT_MB)])
    wide = wide_read()
    wide_stat = read_stat(wide)
    wide_opt = next(o for o in wide.options if o.id == wide.choice)
    one_more = next(o for o in wide.options if o.id == "eager-1")
    wide_nodes = _dn(placement(0, n1)[:wide_opt.issued])
    disk_ms = T_S_MS["disk"]

    def state(step: int, phase: str, t: int, *, objects: int, nodes: int,
              chunks: int, mirrors: int, frag_tol: int, node_tol: int,
              key: tuple[int, int, int | None] = (0, 0, None),
              asked: bool = False, found: bool = False,
              rebalanced: bool = False, **kw) -> ObjectState:
        return ObjectState(
            step=step,
            phase=phase,
            elapsed_seconds=t,
            objects=objects,
            namespace_depth=ns_depth,
            directories=ns_dirs,
            lookups_per_key=key[0],
            tree_lookups_per_key=key[1],
            partition=key[2],
            nodes=nodes,
            chunks_sealed=chunks,
            fragments_stored=chunks * frags,
            mirror_copies=mirrors,
            fragment_losses_tolerated=frag_tol,
            node_losses_tolerated=node_tol,
            logical_tb=logical_tb(chunks),
            raw_tb=raw_tb(chunks),
            list_requests=asked_list if asked else 0,
            keys_enumerated=asked_keys if asked else 0,
            list_seconds=asked_seconds if asked else 0,
            search_requests=found_requests if found else 0,
            keys_returned=found_keys if found else 0,
            search_ms=found_ms if found else 0,
            fragments_moved=moved if rebalanced else 0,
            keys_changed=renamed,
            moved_tb=job.moved_tb if rebalanced else 0,
            rebalance_hours=job.hours if rebalanced else 0.0,
            rebalance_order=job.order if rebalanced else "",
            exposure_hours=job_exposure if rebalanced else 0.0,
            sample_chunk=sample_chunk(
                nodes, chunks, mirrors,
                grown_from=n0 if phase == "rebalance" else None,
            ),
            **kw,
        )

    mirrored = MIRROR_COPIES - 1
    coded = CODING_FRAGMENTS
    tol0, tol1 = node_losses_tolerated(n0), node_losses_tolerated(n1)

    return [
        state(
            0, "idle", 0, objects=0, nodes=n0, chunks=0, mirrors=0,
            frag_tol=0, node_tol=0,
            label="An empty bucket: one flat table of keys, and no directories",
            description=L(
                novice=(
                    "This is a storage system made of eight computers, "
                    "called nodes, drawn along the bottom. Eight more are "
                    "drawn beside them and will join later. On it, someone "
                    "has made a bucket named frames. A bucket is a "
                    "container for stored things, called objects, and each "
                    "object will have one name, called a key. The wide band "
                    "across the middle of the map is the list of those "
                    "keys. Right now it is empty. Notice what the band is "
                    "not: it is not a set of folders. The dashed column on "
                    "the right is what folders would look like, a tree "
                    "with levels to climb down. This system does not have "
                    "one. Two counters on the right say so in numbers: the "
                    "namespace is 1 level deep and holds 0 directories. "
                    "Watch them. They do not change."
                ),
                plain=(
                    "An ObjectScale cluster of eight nodes holds one empty "
                    "bucket, frames. A bucket is a flat namespace: a table "
                    "of keys with no directories in it. The wide band on "
                    "the map is that table. The dashed column on the right "
                    "is the directory tree a file system would have in its "
                    "place, and no step of this trace uses it. The "
                    "namespace depth is 1 and the directory count is 0, "
                    "and both are computed by the engine at every step, "
                    "not written in."
                ),
                standard=(
                    "Eight ObjectScale nodes and one empty bucket, frames. "
                    "A bucket is a flat namespace: the object table maps "
                    "whole keys to where their bytes are, and it has no "
                    "directories. The twin measures that. It builds the "
                    "table the product keeps from a handful of sample "
                    "keys, some with seven slashes in them and some with "
                    "none, and counts its levels: 1, with 0 directories. "
                    "It builds a directory tree from the same names for "
                    "comparison, and that one is eight levels deep. The "
                    "tree is drawn dashed on the right of the map and is "
                    "never lit. Eight further nodes are drawn and join the "
                    "cluster late in the trace. Sizes and counts here are "
                    "illustrative."
                ),
                technical=(
                    "8 nodes, bucket frames, 0 objects. namespaceDepth = "
                    "depth(flat_namespace(sample keys)) = 1; directories "
                    "= 0. Counterfactual tree_namespace of the same six "
                    "keys: depth 8. Object table partitioned across the "
                    "nodes; 128 partitions here (illustrative; Dell does "
                    "not publish the count in the papers opened). Nodes 9 "
                    "to 16 drawn, not yet members."
                ),
                expert=(
                    "Empty bucket on 8 nodes. Flat key table: depth 1, 0 "
                    "directories, computed."
                ),
            ),
            active_regions=[],
            cycle_cost=1,
        ),
        state(
            1, "put", T_PUT, objects=0, nodes=n0, chunks=0,
            mirrors=MIRROR_COPIES, frag_tol=mirrored, node_tol=mirrored,
            label=f"PUT one object: its {OBJECT_MB} MB land in an open chunk, three copies on three nodes",
            description=L(
                novice=(
                    "An application sends the system one picture, a 4 MB "
                    "frame from a camera, and asks it to store the picture "
                    "under the name corpus/2026-11/cam-07/clip-0412/"
                    "frame-000123.jpg. The request can go to any of the "
                    "eight nodes; they all do the same job. The first "
                    "thing that happens is about the picture's contents, "
                    "not its name. The system does not make a file. It "
                    "adds the picture to the end of a large container "
                    "called a chunk, which will hold many objects, and it "
                    "writes that chunk in three places at once, on three "
                    "different nodes. If two of those nodes broke right "
                    "now, the third would still have the picture. The name "
                    "has not been dealt with yet. That is next."
                ),
                plain=(
                    "A client sends PUT for a 4 MB object with the key "
                    "corpus/2026-11/cam-07/clip-0412/frame-000123.jpg. Any "
                    "node can receive it. The object's bytes are appended "
                    "to an open chunk, a 128 MB container shared by many "
                    "objects of the bucket. Because the object is smaller "
                    "than 128 MB, the chunk is written as three full "
                    "copies on three nodes, here nodes 1, 2 and 3. Two of "
                    "the three can be lost. The key has not been recorded "
                    "yet."
                ),
                standard=(
                    "A client PUTs a 4 MB object under the key "
                    "corpus/2026-11/cam-07/clip-0412/frame-000123.jpg. "
                    "Every node runs the S3 endpoint, so any of them can "
                    "take the request. Data comes first: the bytes are "
                    "appended to an open chunk, a 128 MB container that "
                    "holds data from many objects of one bucket. Dell's "
                    "documents say an object under 128 MB is protected by "
                    "triple mirroring while its chunk fills, so the chunk "
                    "exists as three copies on three nodes and survives "
                    "the loss of two. Nothing about the key has been "
                    "consulted to decide where the bytes went. Which nodes "
                    "hold the copies is this twin's illustration."
                ),
                technical=(
                    "PUT /frames/corpus/2026-11/cam-07/clip-0412/"
                    "frame-000123.jpg, 4 MB. Handled by the receiving "
                    "node. Appended to open chunk 0 (128 MB repo chunk); "
                    "object < 128 MB so triple mirror: copies on nodes 1, "
                    "2, 3 (placement illustrative). mirrorCopies = 3, "
                    "fragmentLossesTolerated = 2. Object table not yet "
                    "written; objects still 0."
                ),
                expert=(
                    "PUT 4 MB: appended to open chunk 0, three copies. "
                    "Key not yet journaled."
                ),
            ),
            active_regions=first["put"],
            cycle_cost=1,
        ),
        state(
            2, "shard", T_SHARD, objects=0, nodes=n0, chunks=0,
            mirrors=MIRROR_COPIES, frag_tol=mirrored, node_tol=mirrored,
            key=(key_lookups, key_tree, part),
            label=f"The whole key is hashed once: partition {part} of {PARTITIONS}, and no directory is opened",
            description=L(
                novice=(
                    "Now the name. It looks like a path: a folder called "
                    "corpus, inside it a folder for November 2026, inside "
                    "that one for camera 07, then one for the clip, then "
                    "the file. A file system would open each of those "
                    "folders in turn, five steps, to reach the last one. "
                    "This system does none of that. It treats the name as "
                    "one string of characters, slashes included, and runs "
                    "it through a calculation called a hash that turns any "
                    "string into a number. The number picks one of 128 "
                    "sections of the big list of names: section 76. That "
                    "is the only step, and it would be the only step if "
                    "the name had no slashes or twenty. Look at the "
                    "dashed column on the right. It stayed dark. There "
                    "were no folders to open because there are no folders."
                ),
                plain=(
                    "The key is resolved. The handling node hashes the "
                    "whole string, slashes included, and the result names "
                    "one partition of the object table: 76 of 128 in this "
                    "example. That is one lookup. A directory tree would "
                    "need five for the same name, one per component. "
                    "Nothing is parsed and no directory is opened, because "
                    "the namespace has none. The next frame in the same "
                    "clip, frame-000124.jpg, hashes to partition 53: "
                    "neighbours by name are not neighbours in the table."
                ),
                standard=(
                    "The key is not a path, and this step is where that "
                    "shows. The handling node hashes the bucket's key as "
                    "one string and the hash selects the partition of the "
                    "object table that owns it, 76 of 128 here, and so the "
                    "node to ask. One lookup. The twin counts it against a "
                    "directory tree built from the same names, which needs "
                    "five, one per component, and would take a lock on a "
                    "parent to add the entry. The frame beside it, "
                    "frame-000124.jpg, lands in partition 53: the slashes "
                    "group nothing. Dell's paper says tables are key-value "
                    "pairs found through a hash function and divided into "
                    "partitions across the nodes; choosing the partition "
                    "by hashing the key, and the count of 128, are this "
                    "twin's reading. The tree on the right is not lit."
                ),
                technical=(
                    "partition = FNV-1a-64(key) mod 128 = 76 (hash "
                    "function and partition count illustrative; Dell "
                    "documents hash lookup into partitioned tables, with "
                    "vnest mapping partitions to owner nodes). "
                    "lookupsPerKey = 1; treeLookupsPerKey = 5 = "
                    "components(key). Sibling key frame-000124.jpg: "
                    "partition 53. No parent entry read or locked. "
                    "namespaceDepth = 1."
                ),
                expert=(
                    "hash(key) mod 128 = 76. One lookup; a tree needs 5. "
                    "No directory consulted."
                ),
            ),
            active_regions=first["shard"],
            cycle_cost=2,
        ),
        state(
            3, "index", T_INDEX, objects=1, nodes=n0, chunks=0,
            mirrors=MIRROR_COPIES, frag_tol=mirrored, node_tol=mirrored,
            key=(key_lookups, key_tree, part),
            label="One journal entry maps the key to its chunk, and the write is acknowledged",
            description=L(
                novice=(
                    "The node in charge of section 76 writes one line in "
                    "its logbook: this name is in that chunk, starting "
                    "here, this many bytes long. The line is copied to "
                    "three nodes so that it cannot be lost. Only then "
                    "does the application get its answer: stored. One more "
                    "thing happens at the same moment. The application "
                    "attached two notes to the picture, saying it came "
                    "from camera 07 and shows a pedestrian. Those notes go "
                    "into a separate search index, top right, because "
                    "when the bucket was made someone asked for those two "
                    "notes to be searchable. The bucket now holds one "
                    "object. The list of names has one line in it, and it "
                    "is still one level deep."
                ),
                plain=(
                    "The node that owns partition 76 logs the key and its "
                    "chunk id to the object table's journal. The journal "
                    "entry is replicated to three nodes, and then the "
                    "client is acknowledged. The object's two indexed "
                    "metadata fields, camera and label, are added to the "
                    "metadata search index as part of the same write. The "
                    "bucket holds 1 object. The in-memory table and the "
                    "sorted on-disk tree are brought up to date "
                    "afterwards, in the background."
                ),
                standard=(
                    "The partition's owner writes the object name and "
                    "chunk id to the object table's journal and sends "
                    "replica copies of that entry to three nodes. Per "
                    "Dell's high-availability paper, the client is "
                    "acknowledged after that journal step; the memory "
                    "table and the B+ tree on disk are updated later in "
                    "the background. So a write is one append to a chunk, "
                    "one hash and one journal entry. No parent directory "
                    "was read or modified, because the entry has no "
                    "parent. The same write adds this object's indexed "
                    "metadata, camera 07 and label pedestrian, to the "
                    "search index: that is extra work on every PUT, and it "
                    "is what makes the search step later in the trace "
                    "possible. The bucket holds 1 object."
                ),
                technical=(
                    "Partition 76 owner journals (key -> chunk 0, offset, "
                    "length); journal chunk is triple mirrored; ack to "
                    "client after the journal write. Memory table and B+ "
                    "tree updated asynchronously. Metadata search entry "
                    "written for x-amz-meta-camera and x-amz-meta-label "
                    "(field names illustrative; up to 30 indexed fields "
                    "per bucket, set at bucket creation). objects = 1; "
                    "lookupsPerKey = 1."
                ),
                expert=(
                    "Journal entry key -> chunk, three replicas, ack. "
                    "Search index updated. objects = 1."
                ),
            ),
            active_regions=first["index"],
            cycle_cost=2,
        ),
        state(
            4, "encode", T_ENCODE, objects=per_chunk, nodes=n0, chunks=1,
            mirrors=0, frag_tol=coded, node_tol=tol0,
            label=f"The chunk fills and is sealed: {DATA_FRAGMENTS} data and {CODING_FRAGMENTS} coding fragments replace the three copies",
            description=L(
                novice=(
                    "More pictures arrive, and each is added to the same "
                    "chunk. After 32 of them the chunk is full: 32 "
                    "pictures of 4 MB make 128 MB. Keeping three whole "
                    "copies of everything for ever would triple the cost "
                    "of the storage, so now the system changes how the "
                    "chunk is protected. It cuts the chunk into 12 equal "
                    "pieces and calculates 4 extra pieces from them, "
                    "using arithmetic chosen so that any 12 of the 16 are "
                    "enough to rebuild the whole chunk. The 16 pieces are "
                    "spread over the eight nodes, two on each, and the "
                    "three full copies are thrown away. The chunk now "
                    "survives losing any four pieces, or any two nodes, "
                    "and takes a third more space than the data itself "
                    "where it used to take three times as much."
                ),
                plain=(
                    "The chunk reaches 128 MB after 32 objects and is "
                    "sealed. It is then erasure coded in place: split into "
                    "12 data fragments, with 4 coding fragments computed "
                    "from them, and any 12 of the 16 can rebuild it. The "
                    "fragments are spread across the eight nodes, two per "
                    "node here, and the three mirror copies are removed. "
                    "The chunk now tolerates four lost fragments or two "
                    "lost nodes, and raw space falls from three times the "
                    "data to 16/12 of it."
                ),
                standard=(
                    "Thirty-one more frames follow the first into the "
                    "chunk, and at 128 MB it is sealed. For objects under "
                    "128 MB Dell describes triple mirroring plus in-place "
                    "erasure coding: once sealed, the chunk is divided "
                    "into 12 data fragments, 4 coding fragments are "
                    "computed, and the mirror copies are dropped. Any 12 "
                    "of the 16 fragments reconstruct the chunk. On eight "
                    "nodes the twin deals two fragments to each, so two "
                    "whole nodes can fail. Raw space per chunk goes from "
                    "3 times the data to 16/12, about 1.33 times. This "
                    "happens after the client was acknowledged, in the "
                    "background, and the key written in the last step "
                    "does not change: it points at a chunk id, not at "
                    "fragments. Objects of 128 MB or more are erasure "
                    "coded inline and skip the copies."
                ),
                technical=(
                    "Chunk 0 sealed at 32 x 4 MB = 128 MB. In-place EC "
                    "12+4: fragmentsStored = 16, mirrorCopies 3 -> 0. "
                    "fragmentLossesTolerated = 4. placement(0, 8) puts 2 "
                    "fragments per node, so nodeLossesTolerated = 4 // 2 "
                    "= 2 (illustrative spread). Raw/logical 3.0 -> 16/12. "
                    "Object-table entries untouched. Dell also offers "
                    "10+2, and 24+4 and 24+2 from 4.3; objects >= 128 MB "
                    "use inline EC."
                ),
                expert=(
                    "Chunk sealed, EC 12+4 in place, mirrors dropped. "
                    "Tolerates 4 fragments, 2 of 8 nodes."
                ),
            ),
            active_regions=["chunks", *_dn(placement(0, n0))],
            cycle_cost=3,
        ),
        state(
            5, "grow", T_GROWN, objects=grown, nodes=n0, chunks=grown_chunks,
            mirrors=0, frag_tol=coded, node_tol=tol0,
            label=f"The bucket grows to {_n(grown // 1_000_000)} million objects: the table is longer, not deeper",
            description=L(
                novice=(
                    "Six months pass and the cameras keep sending. The "
                    "bucket now holds 120 million pictures. That is "
                    "3,750,000 full chunks, cut into 60 million pieces, "
                    "holding 480 terabytes of pictures in 640 terabytes "
                    "of disk. The list of names has 120 million lines. "
                    "Now look at the two counters that matter. Namespace "
                    "depth: still 1. Directories: still 0. The names "
                    "contain millions of different month, camera and clip "
                    "parts, and in a file system each of those would be a "
                    "folder that had to be created, kept and searched. "
                    "Here they are just letters inside names. The list "
                    "got longer. It did not get deeper, because it has no "
                    "depth to gain."
                ),
                plain=(
                    "The bucket grows to 120 million objects: 3,750,000 "
                    "sealed chunks, 60 million fragments, 480 TB of data "
                    "in 640 TB of raw space. The object table has 120 "
                    "million entries spread over its partitions. Its "
                    "depth is still 1 and it still holds 0 directories. "
                    "A file system given the same names would by now be "
                    "maintaining millions of directories; here the "
                    "month, camera and clip parts of each key are only "
                    "characters."
                ),
                standard=(
                    "Six months on the bucket holds 120 million objects. "
                    "The ledger is exact: 120,000,000 objects at 32 per "
                    "chunk is 3,750,000 sealed chunks, 60,000,000 "
                    "fragments, 480 TB logical in 640 TB raw, and raw "
                    "times 12 equals logical times 16. What did not "
                    "change is the shape of the namespace. Depth 1, "
                    "directories 0: the table has more entries in each "
                    "partition and no new level. Dell's FAQ states there "
                    "is no limit on objects per bucket, and this is why "
                    "it can say so. Nothing has to be rebalanced, split "
                    "or migrated for the namespace to hold more keys, and "
                    "no directory has grown too large to list quickly, "
                    "because there is no directory. Counts are "
                    "illustrative."
                ),
                technical=(
                    "objects = 120,000,000; chunksSealed = 3,750,000; "
                    "fragmentsStored = 60,000,000; logicalTb = 480; rawTb "
                    "= 640 (x 16/12). About 937,500 keys per partition at "
                    "128 partitions (illustrative). namespaceDepth = 1, "
                    "directories = 0. No structural change to the table; "
                    "per-partition B+ trees are deeper by a level or two "
                    "internally, which is index height on one node, not "
                    "namespace depth."
                ),
                expert=(
                    "120 M objects, 3.75 M chunks, 480 TB in 640 TB raw. "
                    "Depth 1, 0 directories."
                ),
            ),
            active_regions=[NAMESPACE, "chunks", *_dn(placement(0, n0))],
            cycle_cost=3,
        ),
        state(
            6, "grow", T_GROWN + 1, objects=after, nodes=n0,
            chunks=grown_chunks, mirrors=MIRROR_COPIES, frag_tol=coded,
            node_tol=tol0, key=(next_lookups, next_tree, next_part),
            label=f"Object {_n(after)} is written exactly as the first was: one hash, one lookup",
            description=L(
                novice=(
                    "Here is the test of the whole idea. One more picture "
                    "arrives, number 120,000,001. Compare what lights up "
                    "with what lit up for the very first picture. It is "
                    "the same set of blocks. The picture goes into an "
                    "open chunk, three copies on three nodes. Its name is "
                    "hashed once and lands in section 24. One line goes "
                    "in the logbook, its notes go in the search index, "
                    "and the application is told it is stored. The count "
                    "of lookups is 1, the same as when the bucket was "
                    "empty. A folder with 120 million things in it would "
                    "be slow to add to. This is not slower, because "
                    "adding a name does not involve the other names."
                ),
                plain=(
                    "The next PUT, into a bucket of 120 million objects, "
                    "takes the same path as the first: append to an open "
                    "chunk with three copies, hash the whole key to a "
                    "partition (24 this time), write one journal entry, "
                    "update the search index, acknowledge. Lookups per "
                    "key: 1, as before. The regions lit on this step are "
                    "the same kinds, in the same number, as the first "
                    "write lit across its three steps."
                ),
                standard=(
                    "Object 120,000,001 is written. The twin runs the "
                    "same write-path function it ran for the first object "
                    "and compares: the same kinds of region in the same "
                    "numbers, one hash, one lookup, one journal entry. "
                    "The key, corpus/2027-05/cam-07/clip-9001/"
                    "frame-000001.jpg, hashes to partition 24. A tree "
                    "would again need five lookups, and would be adding "
                    "an entry under directories that have grown with the "
                    "bucket. Here the cost of a write does not depend on "
                    "how many keys exist, only on the one being written. "
                    "The new object sits in a fresh open chunk as three "
                    "copies; the earlier 3,750,000 chunks stay erasure "
                    "coded."
                ),
                technical=(
                    "PUT #120,000,001. write_path(120,000,000, 8) lights "
                    "the same region kinds as write_path(0, 8). "
                    "partition_of(next key) = 24; lookupsPerKey = 1; "
                    "treeLookupsPerKey = 5. Open chunk 3,750,000, "
                    "mirrorCopies = 3 on nodes 1, 2, 3 (3,750,000 mod 8 "
                    "= 0). chunksSealed unchanged at 3,750,000."
                ),
                expert=(
                    "PUT #120,000,001: same path as #1. One hash, one "
                    "lookup, partition 24."
                ),
            ),
            active_regions=write_path(grown, n0),
            cycle_cost=2,
        ),
        state(
            7, "list", t_list, objects=after, nodes=n0, chunks=grown_chunks,
            mirrors=MIRROR_COPIES, frag_tol=coded, node_tol=tol0, asked=True,
            label=f"The honest cost: listing the bucket takes {_n(asked_list)} requests of {_n(PAGE_KEYS)} keys, one after another",
            description=L(
                novice=(
                    "Now someone asks a question: which pictures from "
                    "camera 07 show a pedestrian? In a folder tree you "
                    "might open the camera 07 folder and look. There is "
                    "no folder to open. The only way to browse is to ask "
                    "for the list of names, and the system hands it over "
                    "a thousand names at a time. Each answer ends with a "
                    "bookmark that must be sent back to get the next "
                    "thousand, so the requests cannot be made side by "
                    "side. For 120,000,001 names that is 120,001 requests "
                    "in a row, about 80 minutes in this example, and the "
                    "playback stays here longest because this is the real "
                    "price of giving up folders. Worse, the names do not "
                    "even say what is in the pictures. This list tells "
                    "you which ones are from camera 07, and nothing about "
                    "pedestrians."
                ),
                plain=(
                    "A question is asked of the bucket: which frames from "
                    "camera 07 are labelled pedestrian? With no directory "
                    "to open, browsing means listing. The S3 listing "
                    "returns at most 1,000 keys per request, each response "
                    "carrying a token for the next, so the pages are "
                    "fetched in sequence: 120,001 requests for "
                    "120,000,001 keys, about 80 minutes at this twin's "
                    "illustrative 40 ms a page. This is the longest stage. "
                    "A key prefix cannot narrow it, because the keys "
                    "start with the month, not the camera; and the label "
                    "is not in the key at all."
                ),
                standard=(
                    "The question: which frames from camera 07 are "
                    "labelled pedestrian? A flat namespace offers one way "
                    "to navigate, and it is enumeration. A listing "
                    "returns up to 1,000 keys per request with a "
                    "continuation token for the next, so reading "
                    "120,000,001 keys is 120,001 sequential requests, "
                    "4,801 seconds at an illustrative 40 ms each. This is "
                    "the trade being paid for. A prefix would narrow the "
                    "listing only if the question matched the way the "
                    "keys were composed, left to right; these keys begin "
                    "with the month, so a camera is scattered across all "
                    "of them. And the label was never in the key, so the "
                    "listing is a lower bound: each candidate would still "
                    "need its metadata fetched. Dell has worked on this "
                    "cost directly. Its release notes credit 4.1 with "
                    "faster listing and 4.4 with listing prefetch, and "
                    "Dell claims up to three times faster listing in 4.4 "
                    "than in 4.3. Faster pages are still pages."
                ),
                technical=(
                    "GET /frames?list-type=2, max-keys 1,000, sequential "
                    "continuation tokens. reach(list) includes the object "
                    "table, so keysEnumerated = objects = 120,000,001; "
                    "listRequests = ceil(120,000,001 / 1,000) = 120,001; "
                    "listSeconds = ceil(120,001 x 40 ms) = 4,801 "
                    "(illustrative page time). Unique max cycleCost. "
                    "Prefix corpus/2026-11/ would cut it; no prefix "
                    "selects cam-07 across months. Label is user "
                    "metadata, absent from keys. Dell: listing 3x faster "
                    "in 4.4 vs 4.3 (internal test, July 2026)."
                ),
                expert=(
                    "LIST: 120,001 sequential pages for 120,000,001 keys, "
                    "~80 min. The price of no tree."
                ),
            ),
            active_regions=["client", "api", "router", NAMESPACE],
            cycle_cost=9,
        ),
        state(
            8, "search", t_list + 2, objects=after, nodes=n0,
            chunks=grown_chunks, mirrors=MIRROR_COPIES, frag_tol=coded,
            node_tol=tol0, asked=True, found=True,
            label=f"The same question to the metadata search index: {_n(found_requests)} requests, sized by the answer",
            description=L(
                novice=(
                    "Now the same question is asked the other way. "
                    "Remember the two notes attached to every picture "
                    "when it was stored, the camera number and what the "
                    "picture shows. They went into the search index, top "
                    "right. The question goes there, and the index "
                    "already knows which pictures have camera 07 and "
                    "pedestrian written on them: 42,000 of them. It "
                    "hands back their names a thousand at a time, 42 "
                    "requests, under two seconds. Look at the wide band "
                    "in the middle. It is dark. The big list of 120 "
                    "million names was not read at all. If the bucket "
                    "held ten times as many pictures and the same 42,000 "
                    "matched, this would still take 42 requests. That is "
                    "the other half of the bargain: with no folders to "
                    "browse, you ask for what you want."
                ),
                plain=(
                    "The same question is put to the metadata search "
                    "index as a query on two indexed fields, camera and "
                    "label. The index returns the 42,000 matching keys in "
                    "42 pages, 1,680 ms here. The object table is not "
                    "enumerated: the namespace band is dark on this step. "
                    "The cost follows the size of the answer, not the "
                    "size of the bucket. It works only because those two "
                    "fields were named for indexing when the bucket was "
                    "created."
                ),
                standard=(
                    "The same question, as a metadata search: camera "
                    "equals 07 and label equals pedestrian. The twin "
                    "follows the search hop on the map from the request "
                    "handler; it reaches the search index and never the "
                    "object table, so the keys read are the matches, "
                    "42,000, in 42 requests against the listing's "
                    "120,001. Run the same function for a bucket of one "
                    "million objects or 1.2 billion with the same "
                    "matches and the answer is still 42. That is the "
                    "resolution of the trade: navigation was given up, "
                    "and search by attribute replaces it. The conditions "
                    "are real ones. ObjectScale indexes up to 30 metadata "
                    "fields per bucket and they are chosen at bucket "
                    "creation, so an unplanned question falls back to "
                    "listing. Dell's AI-Optimized Search extends the idea "
                    "with S3 Tables, generally available in 4.4, and S3 "
                    "Vector, announced for the second half of 2026 and "
                    "not confirmed as shipped by any source found here."
                ),
                technical=(
                    "Metadata search on two indexed user fields (query "
                    "syntax illustrative). reach(search) = {api, router, "
                    "search}: no object-table enumeration. keysReturned = "
                    "42,000; searchRequests = 42; searchMs = 42 x 40 = "
                    "1,680 (illustrative). search_requests(n, 42,000) = "
                    "42 for any n. Limits: 30 indexed fields per bucket, "
                    "fixed at creation; index maintained on the write "
                    "path. S3 Tables (Iceberg) GA in 4.4; S3 Vector "
                    "status unconfirmed."
                ),
                expert=(
                    "Indexed metadata query: 42 pages for 42,000 hits vs "
                    "120,001 for LIST. Cost follows matches."
                ),
            ),
            active_regions=["client", "api", "router", "search"],
            cycle_cost=2,
        ),
        state(
            9, "rebalance", T_REBALANCE, objects=after, nodes=n1,
            chunks=grown_chunks, mirrors=MIRROR_COPIES, frag_tol=coded,
            node_tol=tol1, asked=True, found=True, rebalanced=True,
            label=f"Eight nodes are added: {_n(moved // 1_000_000)} million fragments move, and no key changes",
            description=L(
                novice=(
                    "A year in, the system is filling up, so eight more "
                    "nodes are added. All sixteen columns along the "
                    "bottom are now lit. The system spreads the load onto "
                    "the new nodes by moving pieces of chunks across: 30 "
                    "million of the 60 million pieces, exactly half. "
                    "That is a lot of data on the move. Now look at the "
                    "counter for keys changed. It reads 0. Not one of the "
                    "120 million names was touched, because a name does "
                    "not say where its data is. A name points to a chunk "
                    "number, and a second list says where each chunk's "
                    "pieces are. Only that second list changed. Every "
                    "application that knew a name yesterday can use the "
                    "same name today. Each chunk now has one piece per "
                    "node, so the system can lose four nodes."
                ),
                plain=(
                    "Eight nodes are added and the cluster rebalances. "
                    "Half of each chunk's fragments move to the new "
                    "nodes, 30 million fragments in all, and every chunk "
                    "ends with one fragment per node, so four node "
                    "failures can now be tolerated. The object table is "
                    "untouched: a key maps to a chunk id, and only the "
                    "chunk table, which maps chunk ids to nodes, was "
                    "rewritten. Keys changed: 0. Nothing was migrated "
                    "from the client's point of view."
                ),
                standard=(
                    "The cluster doubles from 8 nodes to 16 and "
                    "redistributes; Dell added Smart Rebalance for this "
                    "in ObjectScale 4.0. In the twin's placement, 8 of "
                    "each chunk's 16 fragments move, 30 million fragments "
                    "across 3,750,000 chunks, and each chunk ends with "
                    "one fragment on every node, so tolerance rises from "
                    "two node failures to four. The point is what did not "
                    "move. The object table maps a key to a chunk id; the "
                    "chunk table maps a chunk id to places. The rebalance "
                    "rewrote every chunk-table entry and no object-table "
                    "entry, so keys changed is 0, and the twin checks "
                    "that against a scheme that binds names straight to "
                    "locations, where every name would have changed. "
                    "This step stands in for the spec's tiering step. No "
                    "Dell source opened for this twin describes a "
                    "lifecycle policy that moves ObjectScale objects "
                    "between media, so the twin shows data moving under "
                    "a key with a mechanism Dell does document."
                ),
                technical=(
                    "nodes 8 -> 16. fragments_moved(chunk, 8, 16) = 8 for "
                    "every chunk; fragmentsMoved = 3,750,000 x 8 = "
                    "30,000,000 of 60,000,000. max fragments per node 2 "
                    "-> 1; nodeLossesTolerated = 4 // 1 = 4. chunk_table "
                    "entries all change; object_table entries: 0 change; "
                    "keysChanged = 0. Counterfactual location-addressed "
                    "names: all change. Placement rule illustrative; "
                    "Smart Rebalance is Dell's (4.0)."
                ),
                expert=(
                    "8 to 16 nodes: 30 M of 60 M fragments move, chunk "
                    "table rewritten, 0 keys change."
                ),
            ),
            active_regions=["mgmt", "chunks", *_dn(placement(0, n1))],
            cycle_cost=3,
        ),
        state(
            10, "get", T_GET, objects=after, nodes=n1, chunks=grown_chunks,
            mirrors=MIRROR_COPIES, frag_tol=coded, node_tol=tol1,
            key=(key_lookups, key_tree, part), asked=True, found=True,
            rebalanced=True,
            label="Three years on, GET by the same key: one lookup, one fragment",
            description=L(
                novice=(
                    "Three years after it was stored, an application asks "
                    "for the first picture again, using exactly the name "
                    "it was given at the start. Everything underneath has "
                    "changed since then. The picture went from three "
                    "copies to sixteen pieces. The pieces moved when the "
                    "cluster doubled. The bucket is 120 million times "
                    "bigger. The name is the same, and finding it works "
                    "the same way: hash the whole name, section 76, one "
                    "lookup, which says which chunk. The second list says "
                    "where that chunk's pieces are, the system reads the "
                    "one data piece the picture sits in, on node 1, and "
                    "the picture comes back. The depth counter still reads 1. The sizes, "
                    "counts and times in this example are made-up round "
                    "numbers; the way it works is Dell's."
                ),
                plain=(
                    "Three years after the PUT, the client sends GET for "
                    "the same key. The key hashes to partition 76 as it "
                    "did then; one lookup in the object table gives the "
                    "chunk id; the chunk table gives the fragments' "
                    "current nodes; the one data fragment holding the "
                    "object's 4 MB is read and the object returned. The data has been re-protected "
                    "and moved since it was written and the key never "
                    "changed. Namespace depth is 1 and directories 0, as "
                    "at the start. All figures are illustrative."
                ),
                standard=(
                    "The object is read back three years later by the key "
                    "it was written with. Hash, partition 76, one lookup: "
                    "the object table returns chunk 0 with an offset and "
                    "a length, the chunk table returns where that chunk's "
                    "fragments are now, and the frame's 4 MB is read "
                    "from the one data fragment it sits in, on node 1. "
                    "The 4 coding fragments are needed only if that "
                    "fragment is missing. Between PUT "
                    "and GET the bytes were mirrored, erasure coded and "
                    "moved, the bucket grew by eight orders of magnitude "
                    "and the cluster doubled, and none of it reached the "
                    "name. That is what the flat namespace bought: depth "
                    "1 and 0 directories on every step, one lookup per "
                    "key at any size. What it cost is in step 7. Object "
                    "size and count, node counts, the partition count "
                    "and all timings are illustrative; the mechanism is "
                    "the one Dell documents."
                ),
                technical=(
                    "GET same key at t + 3 years. partition 76 (owner "
                    "moved with the cluster; the partition did not). "
                    "lookupsPerKey = 1 -> chunk 0; chunk_table(16 nodes) "
                    "-> 4 MB at offset 0 lies in data fragment 1 (node "
                    "1); fragmentsTouched = 1, plain read, coding "
                    "fragments unread. namespaceDepth = 1, directories = 0, "
                    "keysChanged = 0 on every step. Illustrative figures."
                ),
                expert=(
                    "GET, same key, 3 years on: one lookup, one "
                    "fragment. Depth 1. Illustrative."
                ),
            ),
            active_regions=["client", "api", "router", NAMESPACE, "chunks", *frame_nodes],
            cycle_cost=1,
            read=read_stat(frame_plan),
        ),
        state(
            11, "get-wide", T_GET + 1, objects=after, nodes=n1, chunks=grown_chunks,
            mirrors=MIRROR_COPIES, frag_tol=coded, node_tol=tol1,
            key=(key_lookups, key_tree, part), asked=True, found=True,
            rebalanced=True,
            label="A 128 MB read waits for its slowest fragment",
            description=L(
                novice=(
                    f"Now a much bigger read: a 128 MB file used to train "
                    f"an AI model, spread over all 12 data pieces on 12 "
                    f"different nodes. The read is finished only when the "
                    f"last piece arrives, so the slowest node decides how "
                    f"long it takes. Here node {wide_stat.slow_node} is "
                    f"{SLOW_FACTOR:g} times slower than the rest, perhaps "
                    f"because a disk is retrying. One read in a hundred "
                    f"then takes {wide.plain_p99:g} units of time or "
                    f"more, where a unit is how long one piece takes to "
                    f"read. Any 12 of the 16 pieces can rebuild the "
                    f"data, so the system could also ask for spare "
                    f"pieces and finish with the first 12 that arrive. "
                    f"One spare brings the slow reads down to "
                    f"{one_more.p99:g} units; {wide_opt.extra} spares "
                    f"to {wide_opt.p99:g}. The spares are extra work for "
                    f"every node, and for the small picture in the last "
                    f"step they would mean reading 13 pieces to get one, "
                    f"so it is read plainly. Dell does not say "
                    f"ObjectScale does this; it is an option the coding "
                    f"allows, and the numbers are made up."
                ),
                standard=(
                    f"A 128 MB shard touches all 12 data fragments, so "
                    f"the GET waits for the slowest node. Node "
                    f"{wide_stat.slow_node} is {SLOW_FACTOR:g} times slow "
                    f"at load {TRACE_LOAD:g}: p99 is {wide.plain_p99:g} "
                    f"fragment times. Any 12 of 16 rebuild the chunk, so "
                    f"one parity read cuts it to {one_more.p99:g} and "
                    f"{wide_opt.extra} to {wide_opt.p99:g}, at load "
                    f"{wide_opt.load:.2f}. The 4 MB frame touches one "
                    f"fragment and is read plainly. Hedging is a design "
                    f"option, not documented ObjectScale behaviour; "
                    f"figures are illustrative."
                ),
                technical=(
                    f"w = 12, rho = {TRACE_LOAD:g}, node "
                    f"{wide_stat.slow_node} reads x{SLOW_FACTOR:g}. Plain "
                    f"p99 = {wide.plain_p99:g} T_s (max of 12; M/M/1 per "
                    f"node). Eager 12 + r, finish on the 12th: r = 1 "
                    f"{one_more.p99:g}, r = {wide_opt.extra} "
                    f"{wide_opt.p99:g} T_s at rho' = rho (12 + r) / 12 = "
                    f"{wide_opt.load:.3f}. About "
                    f"{wide.plain_p99 * disk_ms / 1000:.1f} s against "
                    f"{wide_opt.p99 * disk_ms / 1000:.1f} s at an "
                    f"estimated {disk_ms:g} ms T_s on disk. Frame: w = 1, "
                    f"hedge load factor 13, plain. Not documented "
                    f"ObjectScale behaviour."
                ),
                expert=(
                    f"12-wide GET, one node x{SLOW_FACTOR:g}: p99 "
                    f"{wide.plain_p99:g} T_s plain, {wide_opt.p99:g} "
                    f"with {wide_opt.extra} parity reads. Design option; "
                    f"illustrative."
                ),
            ),
            active_regions=["client", "api", "router", NAMESPACE, "chunks", *wide_nodes],
            cycle_cost=2,
            read=wide_stat,
        ),
    ]
