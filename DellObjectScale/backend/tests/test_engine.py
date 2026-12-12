"""Full-trace invariants for the ObjectScale engine, plus the arithmetic the
one idea rests on, pinned directly (house style: assert over the whole
simulate() trace, no HTTP layer)."""

from __future__ import annotations

from collections import Counter

from app.anatomy import ANATOMY, INITIAL_NODES, NODE_COUNT, NODE_IDS
from app.engine import (
    CHUNK_MB,
    CODING_FRAGMENTS,
    DATA_FRAGMENTS,
    GHOST,
    GROWN_OBJECTS,
    KEY,
    KEY_ROWS,
    MATCHES,
    MIRROR_COPIES,
    NEXT_KEY,
    OBJECT_MB,
    PAGE_KEYS,
    PAGE_MS,
    PARTITIONS,
    SAMPLE_KEYS,
    changed,
    chunk_table,
    components,
    depth,
    directories,
    flat_namespace,
    fragments_moved,
    fragments_per_chunk,
    key_hash,
    keys_changed_by_rebalance,
    keys_read,
    list_requests,
    list_seconds,
    location_addressed,
    logical_tb,
    lookups,
    max_fragments_on_a_node,
    mirror_nodes,
    node_losses_tolerated,
    object_table,
    objects_per_chunk,
    open_chunk_objects,
    pages,
    partition_of,
    placement,
    raw_tb,
    reach,
    sealed_chunks,
    search_ms,
    search_requests,
    simulate,
    tree_namespace,
    write_path,
    write_regions,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "put", "shard", "index", "encode", "grow", "list", "search",
    "rebalance", "get", "get-wide",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
TRACE = simulate()

# sha256 of the trace with ``sampleChunk`` removed from every step (camelCase,
# sorted keys, compact separators): the fields that predate DCI-121.
TRACE_WITHOUT_SAMPLE_CHUNK_SHA256 = "dd936b4d508a7abcb6c8d5fc08b7ecb1c17f5b3d9421b6e8a773723ae5f3ce3e"
# The trace fields DCI-124 added, left out of that digest as well.
REBALANCE_FIELDS = ("movedTb", "rebalanceHours", "rebalanceOrder", "exposureHours")
AFTER = GROWN_OBJECTS + 1
# The GET step's level-3 prose before DCI-138 corrected it (a 4 MB frame
# reads one data fragment, not twelve).
PRE_DCI138_GET_DESCRIPTION = (
    "The object is read back three years later by the key it was written "
    "with. Hash, partition 76, one lookup: the object table returns chunk 0 "
    "with an offset and a length, the chunk table returns where that chunk's "
    "fragments are now, and the 12 data fragments are read from nodes 1 to "
    "12. The 4 coding fragments are needed only if one of those is missing. "
    "Between PUT and GET the bytes were mirrored, erasure coded and moved, "
    "the bucket grew by eight orders of magnitude and the cluster doubled, "
    "and none of it reached the name. That is what the flat namespace "
    "bought: depth 1 and 0 directories on every step, one lookup per key at "
    "any size. What it cost is in step 7. Object size and count, node "
    "counts, the partition count and all timings are illustrative; the "
    "mechanism is the one Dell documents."
)


def _phase(name: str):
    return [s for s in TRACE if s.phase == name]


def _kinds(regions) -> Counter:
    return Counter(KIND[r] for r in regions)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=["random"])


# --- the one idea: the namespace has no tree ---------------------------------


def test_the_namespace_never_gains_depth():
    """Depth 1 and no directories on every step, at 0 objects and at 120
    million. Keys with slashes in them are not directories."""
    assert all(s.namespace_depth == 1 for s in TRACE)
    assert all(s.directories == 0 for s in TRACE)
    assert max(s.objects for s in TRACE) == AFTER > 100_000_000


def test_the_depth_is_measured_on_keys_that_look_like_paths():
    """The hero counter is not a typed-in constant. It is the depth of the
    table the engine builds from keys that carry up to seven slashes."""
    flat = flat_namespace(SAMPLE_KEYS)
    assert max(k.count("/") for k in SAMPLE_KEYS) == 7
    assert min(k.count("/") for k in SAMPLE_KEYS) == 0
    assert depth(flat) == 1 and directories(flat) == 0
    assert set(flat) == set(SAMPLE_KEYS)
    assert not any(isinstance(v, dict) for v in flat.values())


def test_the_same_names_as_a_tree_are_deep():
    """The other half: the same measuring functions, handed the same names
    arranged as directories, report depth and directories. So the 1 and the
    0 are findings, not copies."""
    tree = tree_namespace(SAMPLE_KEYS)
    assert depth(tree) == 8
    assert directories(tree) == 16
    assert depth({"a": {"b": {"c": 1}}}) == 3 and directories({"a": {"b": {}}}) == 2
    assert depth({}) == 1 and directories({}) == 0


def test_every_key_is_one_lookup_whatever_it_looks_like():
    flat, tree = flat_namespace(SAMPLE_KEYS), tree_namespace(SAMPLE_KEYS)
    for key in SAMPLE_KEYS:
        assert lookups(flat, key) == 1
        assert lookups(tree, key) == len(components(key)) == key.count("/") + 1
    assert lookups(tree, KEY) == 5
    assert [r.flat_lookups for r in KEY_ROWS] == [1] * len(SAMPLE_KEYS)
    assert [r.tree_lookups for r in KEY_ROWS] == [5, 5, 5, 1, 8, 5]
    assert [r.key for r in KEY_ROWS] == list(SAMPLE_KEYS)


def test_the_hash_takes_the_whole_key():
    """Slashes are bytes like any other: sibling names land in unrelated
    partitions, and the partition is a pure function of the string."""
    assert key_hash("") == 0xCBF29CE484222325
    assert partition_of(KEY) == 76 and partition_of(NEXT_KEY) == 24
    sibling = KEY.replace("000123", "000124")
    assert sibling in SAMPLE_KEYS and partition_of(sibling) == 53
    assert all(0 <= partition_of(k) < PARTITIONS for k in SAMPLE_KEYS)
    assert len({partition_of(k) for k in SAMPLE_KEYS}) == len(SAMPLE_KEYS)
    assert [r.partition for r in KEY_ROWS] == [partition_of(k) for k in SAMPLE_KEYS]


def test_lookup_counters_appear_only_where_a_key_is_resolved():
    resolving = {2: KEY, 3: KEY, 6: NEXT_KEY, 10: KEY, 11: KEY}
    for s in TRACE:
        if s.step in resolving:
            key = resolving[s.step]
            assert s.lookups_per_key == 1
            assert s.tree_lookups_per_key == len(components(key)) == 5
            assert s.partition == partition_of(key)
            assert "namespace" in s.active_regions
        else:
            assert s.lookups_per_key == 0 and s.tree_lookups_per_key == 0
            assert s.partition is None


def test_the_tree_is_never_lit():
    assert GHOST == "tree" and KIND[GHOST] == "ghost"
    assert all(GHOST not in s.active_regions for s in TRACE)


# --- growth does not change the write path -----------------------------------


def test_growth_does_not_change_the_write_path():
    """The 120,000,001st PUT lights the same kinds of region, in the same
    numbers, as the first one did, and resolves its key in the same one
    lookup. A tree would be adding to directories that had grown."""
    first = [r for s in TRACE if s.step in (1, 2, 3) for r in s.active_regions]
    first_set = list(dict.fromkeys(first))
    later = _phase("grow")[-1]
    assert later.objects == AFTER
    assert _kinds(later.active_regions) == _kinds(first_set)
    assert set(later.active_regions) == set(write_path(GROWN_OBJECTS, INITIAL_NODES))
    assert set(first_set) == set(write_path(0, INITIAL_NODES))
    assert later.lookups_per_key == TRACE[2].lookups_per_key == 1
    for size in (0, 31, 32, 1_000_000, GROWN_OBJECTS, 10 * GROWN_OBJECTS):
        assert _kinds(write_path(size, INITIAL_NODES)) == _kinds(write_path(0, INITIAL_NODES))


def test_a_put_is_bytes_then_hash_then_one_journal_entry():
    put, shard, index = TRACE[1], TRACE[2], TRACE[3]
    assert (put.phase, shard.phase, index.phase) == ("put", "shard", "index")
    parts = write_regions(0, INITIAL_NODES)
    assert put.active_regions == parts["put"]
    assert shard.active_regions == parts["shard"] == ["router", "namespace"]
    assert index.active_regions == parts["index"]
    # Data lands before the key is recorded, and the object counts only
    # once it is journaled.
    assert "namespace" not in put.active_regions
    assert _kinds(put.active_regions)["datanode"] == MIRROR_COPIES == 3
    assert (put.objects, shard.objects, index.objects) == (0, 0, 1)
    # The search index is written on the PUT, which is what search costs.
    assert "search" in index.active_regions


# --- protection is counted ---------------------------------------------------


def test_chunk_arithmetic():
    assert (OBJECT_MB, CHUNK_MB, objects_per_chunk()) == (4, 128, 32)
    assert (DATA_FRAGMENTS, CODING_FRAGMENTS, fragments_per_chunk()) == (12, 4, 16)
    assert sealed_chunks(31) == 0 and sealed_chunks(32) == 1
    assert sealed_chunks(GROWN_OBJECTS) == 3_750_000
    assert open_chunk_objects(GROWN_OBJECTS) == 0 and open_chunk_objects(AFTER) == 1
    assert logical_tb(3_750_000) == 480 and raw_tb(3_750_000) == 640


def test_the_capacity_ledger_is_exact():
    """Sixteen fragments for every twelve of data, with no tolerance."""
    for s in TRACE:
        assert s.chunks_sealed == sealed_chunks(s.objects)
        assert s.fragments_stored == s.chunks_sealed * 16
        assert s.fragments_stored * DATA_FRAGMENTS == s.chunks_sealed * DATA_FRAGMENTS * 16
        assert s.raw_tb * DATA_FRAGMENTS == s.logical_tb * fragments_per_chunk()
        assert s.logical_tb == s.chunks_sealed * CHUNK_MB // 1_000_000
    grown = _phase("grow")[0]
    assert (grown.objects, grown.chunks_sealed, grown.fragments_stored) == (
        120_000_000, 3_750_000, 60_000_000)
    assert (grown.logical_tb, grown.raw_tb) == (480, 640)
    assert grown.objects * OBJECT_MB == grown.logical_tb * 1_000_000


def test_mirror_copies_exist_exactly_while_a_chunk_is_open():
    for s in TRACE:
        open_chunk = s.step in (1, 2) or open_chunk_objects(s.objects) > 0
        assert s.mirror_copies == (MIRROR_COPIES if open_chunk else 0), s.step
    assert [s.mirror_copies for s in TRACE] == [0, 3, 3, 3, 0, 0, 3, 3, 3, 3, 3, 3]


def test_durability_never_regresses():
    """Fragment and node tolerance never fall once data is stored, and the
    numbers follow from the scheme and the placement, not from a table."""
    frag = [s.fragment_losses_tolerated for s in TRACE]
    node = [s.node_losses_tolerated for s in TRACE]
    assert frag == sorted(frag) and node == sorted(node)
    assert frag == [0, 2, 2, 2, 4, 4, 4, 4, 4, 4, 4, 4]
    assert node == [0, 2, 2, 2, 2, 2, 2, 2, 2, 4, 4, 4]
    assert MIRROR_COPIES - 1 == 2 and CODING_FRAGMENTS == 4
    assert max_fragments_on_a_node(8) == 2 and max_fragments_on_a_node(16) == 1
    assert node_losses_tolerated(8) == 2 and node_losses_tolerated(16) == 4
    # A cluster too small to spread sixteen fragments tolerates fewer nodes.
    assert node_losses_tolerated(4) == 1 and node_losses_tolerated(5) == 1


def test_any_twelve_of_sixteen_is_what_the_placement_protects():
    for nodes in (8, 16):
        for chunk in (0, 1, 7, 3_750_000):
            spread = placement(chunk, nodes)
            assert len(spread) == 16 and set(spread) <= set(range(1, nodes + 1))
            worst = sorted(Counter(spread).values(), reverse=True)
            lost = sum(worst[:node_losses_tolerated(nodes)])
            assert 16 - lost >= DATA_FRAGMENTS
            assert 16 - sum(worst[:node_losses_tolerated(nodes) + 1]) < DATA_FRAGMENTS
    assert mirror_nodes(0, 8) == [1, 2, 3] == mirror_nodes(3_750_000, 8)


def test_encode_replaces_copies_with_fragments_on_every_node():
    encode = _phase("encode")[0]
    assert encode.objects == 32 and encode.chunks_sealed == 1
    assert encode.fragments_stored == 16 and encode.mirror_copies == 0
    assert set(encode.active_regions) == {"chunks", *NODE_IDS[:INITIAL_NODES]}
    assert TRACE[encode.step - 1].mirror_copies == 3
    # The client was acknowledged before this happened.
    assert encode.step > _phase("index")[0].step


# --- the honest cost: listing ------------------------------------------------


def test_listing_is_honestly_expensive():
    """A listing reads every key, so its cost rises with the bucket."""
    assert PAGE_KEYS == 1_000
    sizes = [1, 1_000, 1_001, 1_000_000, GROWN_OBJECTS, AFTER]
    costs = [list_requests(n) for n in sizes]
    assert costs == [1, 1, 2, 1_000, 120_000, 120_001]
    assert costs == sorted(costs)
    for n in sizes:
        assert keys_read("list", n, MATCHES) == n
        assert (list_requests(n) - 1) * PAGE_KEYS < n <= list_requests(n) * PAGE_KEYS
    listed = _phase("list")[0]
    assert listed.list_requests == 120_001
    assert listed.keys_enumerated == listed.objects == AFTER
    assert listed.list_seconds == list_seconds(AFTER) == 4_801
    assert listed.list_seconds == -(-120_001 * PAGE_MS // 1000)


def test_listing_is_the_longest_stage():
    """Unique max cycleCost on the listing: the honest cost of having no
    tree is that navigation is enumeration. (The spec proposed erasure
    coding as the longest stage; see the README for why this changed.)"""
    costs = [s.cycle_cost for s in TRACE]
    longest = costs.index(max(costs))
    assert costs.count(max(costs)) == 1
    assert TRACE[longest].phase == "list"
    assert TRACE[longest].list_seconds > 60 * 60
    assert set(TRACE[longest].active_regions) == {"client", "api", "router", "namespace"}
    # The clock agrees: the listing step ends list_seconds after the PUT
    # before it.
    assert TRACE[longest].elapsed_seconds - TRACE[longest - 1].elapsed_seconds == 4_801


def test_nothing_is_listed_or_searched_before_it_is_asked():
    first_list = _phase("list")[0].step
    first_search = _phase("search")[0].step
    assert first_list < first_search
    for s in TRACE:
        if s.step < first_list:
            assert (s.list_requests, s.keys_enumerated, s.list_seconds) == (0, 0, 0)
        if s.step < first_search:
            assert (s.search_requests, s.keys_returned, s.search_ms) == (0, 0, 0)


# --- the payoff: search ------------------------------------------------------


def test_the_question_paths_are_read_off_the_map():
    """What a listing and a search have to read is decided by following
    the map's hops, not by a constant."""
    assert reach("list") == {"api", "router", "namespace"}
    assert reach("search") == {"api", "router", "search"}
    assert "namespace" not in reach("search")
    assert keys_read("search", AFTER, MATCHES) == MATCHES
    assert keys_read("list", AFTER, MATCHES) == AFTER


def test_search_beats_listing_at_scale():
    listed, found = _phase("list")[0], _phase("search")[0]
    assert found.search_requests == 42 and found.keys_returned == 42_000
    assert found.search_ms == 42 * PAGE_MS == 1_680
    assert listed.list_requests > 2_000 * found.search_requests
    assert listed.list_seconds * 1000 > 2_000 * found.search_ms
    assert "namespace" not in found.active_regions
    assert set(found.active_regions) == {"client", *reach("search")}
    assert "search" not in listed.active_regions


def test_search_cost_follows_the_answer_not_the_bucket():
    """The same matches cost the same at any bucket size; more matches cost
    more. The claim is not that search is free."""
    for n in (1_000_000, GROWN_OBJECTS, AFTER, 10 * GROWN_OBJECTS):
        assert search_requests(n) == 42 and search_ms(n) == 1_680
    assert search_requests(AFTER, 1) == 1
    assert search_requests(AFTER, 420_000) == 420
    assert pages(0) == 0 and pages(1) == 1 and pages(1_000) == 1


def test_a_search_that_enumerated_the_table_would_cost_a_listing():
    """The counterfactual for the 42: the same function, asked about the
    request kind that does reach the object table, returns the listing's
    count."""
    assert pages(keys_read("list", AFTER, MATCHES)) == 120_001
    assert pages(keys_read("search", AFTER, MATCHES)) == 42


# --- data moves, keys do not -------------------------------------------------


def test_a_key_never_changes():
    """keysChanged is 0 on every step, and the GET uses the PUT's key, its
    partition and its one lookup."""
    assert all(s.keys_changed == 0 for s in TRACE)
    put_key, got = TRACE[2], _phase("get")[0]
    assert got.partition == put_key.partition == partition_of(KEY)
    assert got.lookups_per_key == put_key.lookups_per_key == 1
    assert got.step > _phase("rebalance")[0].step
    assert "search" not in got.active_regions


def test_the_rebalance_rewrites_the_chunk_table_and_no_key():
    """Both halves: every chunk's placement changes, no object-table entry
    does, and a scheme that bound names to locations would change them all."""
    chunks = list(range(len(SAMPLE_KEYS)))
    assert keys_changed_by_rebalance(INITIAL_NODES, NODE_COUNT) == 0
    assert changed(object_table(SAMPLE_KEYS), object_table(SAMPLE_KEYS)) == 0
    assert changed(chunk_table(chunks, 8), chunk_table(chunks, 16)) == len(chunks)
    assert changed(
        location_addressed(SAMPLE_KEYS, 8), location_addressed(SAMPLE_KEYS, 16)
    ) == len(SAMPLE_KEYS)
    assert changed(chunk_table(chunks, 8), chunk_table(chunks, 8)) == 0


def test_half_the_fragments_move_when_the_cluster_doubles():
    for chunk in (0, 1, 5, 9, 3_749_999):
        assert fragments_moved(chunk, 8, 16) == 8
        assert fragments_moved(chunk, 8, 8) == 0
    reb = _phase("rebalance")[0]
    assert reb.fragments_moved == 3_750_000 * 8 == 30_000_000
    assert reb.fragments_moved * 2 == reb.fragments_stored
    assert reb.fragments_stored == _phase("search")[0].fragments_stored
    assert reb.objects == _phase("search")[0].objects
    assert all(s.fragments_moved == 0 for s in TRACE if s.step < reb.step)


def test_nodes_join_once_and_all_together():
    counts = [s.nodes for s in TRACE]
    assert counts == [8] * 9 + [16] * 3
    reb = _phase("rebalance")[0]
    assert set(reb.active_regions) == {"mgmt", "chunks", *NODE_IDS}
    late = set(NODE_IDS[INITIAL_NODES:])
    for s in TRACE:
        if s.step < reb.step:
            assert not late & set(s.active_regions), s.step
    assert "mgmt" not in {r for s in TRACE if s is not reb for r in s.active_regions}


def test_the_get_reads_the_data_fragments_where_they_are_now():
    """The 4 MB frame sits in data fragment 1 of chunk 0 (DCI-138), so its
    GET lights that fragment's node only; the 12-wide read after it lights
    the twelve data nodes and the parity nodes its hedge reads."""
    got = _phase("get")[0]
    frame_node = {f"dn-{placement(0, NODE_COUNT)[0]}"}
    assert set(got.active_regions) == {"client", "api", "router", "namespace", "chunks", *frame_node}
    assert got.read.fragments_touched == got.read.fragments_issued == 1
    assert got.elapsed_seconds - TRACE[1].elapsed_seconds == 3 * 365 * 86_400
    wide = _phase("get-wide")[0]
    issued = {f"dn-{n}" for n in placement(0, NODE_COUNT)[:wide.read.fragments_issued]}
    assert len(issued) == wide.read.fragments_issued >= DATA_FRAGMENTS
    assert set(wide.active_regions) == {"client", "api", "router", "namespace", "chunks", *issued}
    assert wide.step == got.step + 1 == len(TRACE) - 1


# --- structure and prose -----------------------------------------------------


def test_the_namespace_is_lit_only_to_resolve_or_enumerate():
    for s in TRACE:
        if "namespace" in s.active_regions:
            assert s.lookups_per_key == 1 or s.phase in ("list", "grow"), s.step


def test_objects_never_decrease_and_end_at_the_grown_size():
    objs = [s.objects for s in TRACE]
    assert objs == sorted(objs)
    assert objs == [0, 0, 0, 1, 32, 120_000_000] + [AFTER] * 6


def test_labels_carry_the_numbers_the_engine_computes():
    labels = {s.step: s.label for s in TRACE}
    assert "partition 76 of 128" in labels[2]
    assert "12 data and 4 coding" in labels[4]
    assert "120 million" in labels[5]
    assert "120,000,001" in labels[6]
    assert "120,001 requests of 1,000 keys" in labels[7]
    assert "42 requests" in labels[8]
    assert "30 million fragments" in labels[9]
    assert "one fragment" in labels[10]
    assert "slowest fragment" in labels[11]


def test_the_prose_quotes_the_computed_numbers():
    by_step = {s.step: s.description for s in TRACE}
    assert "76 of 128" in by_step[2] and "partition 53" in by_step[2]
    assert "3,750,000" in by_step[5] and "480 TB" in by_step[5] and "640 TB" in by_step[5]
    assert "partition 24" in by_step[6]
    assert "120,001" in by_step[7] and "4,801 seconds" in by_step[7]
    assert "42,000" in by_step[8] and "120,001" in by_step[8]
    assert "30 million" in by_step[9]
    assert "illustrative" in by_step[10]
    assert "illustrative" in by_step[11] and "not documented ObjectScale" in by_step[11]
    wide = TRACE[11].read
    assert f"{wide.read_p99_plain_ts:g}" in by_step[11] and f"{wide.read_p99_ts:g}" in by_step[11]


def test_the_twins_readings_and_dells_claims_are_labelled():
    by_step = {s.step: s.description for s in TRACE}
    assert "this twin's reading" in by_step[2]
    assert "this twin's illustration" in by_step[1]
    assert "Dell claims" in by_step[7]
    assert "not confirmed as shipped" in by_step[8]
    # The spec's tiering step was replaced; the step that replaced it says so.
    assert "stands in for the spec's tiering step" in by_step[9]
    assert "No Dell source opened" in by_step[9]


# --- the sample chunk the map draws (DCI-121) --------------------------------


def test_the_sample_chunk_is_three_copies_while_open():
    """Unsealed, the drawn chunk is mirror_nodes(0, nodes) and nothing else."""
    for s in TRACE:
        if s.chunks_sealed == 0:
            assert len(s.sample_chunk.mirror_nodes) == s.mirror_copies, s.step
            assert s.sample_chunk.fragment_nodes == [], s.step
            if s.mirror_copies:
                assert s.sample_chunk.mirror_nodes == mirror_nodes(0, s.nodes)
    assert [s.step for s in TRACE if s.sample_chunk.mirror_nodes] == [1, 2, 3]
    assert TRACE[1].sample_chunk.mirror_nodes == [1, 2, 3]


def test_the_sample_chunk_is_the_placement_once_sealed():
    """Sealed, it is placement(0, nodes): sixteen fragments, and the copies
    drawn on later steps belong to another chunk, so none are listed."""
    sealed = [s for s in TRACE if s.chunks_sealed > 0]
    assert [s.step for s in sealed] == [4, 5, 6, 7, 8, 9, 10, 11]
    for s in sealed:
        chunk = s.sample_chunk
        assert chunk.fragment_nodes == placement(0, s.nodes), s.step
        assert len(chunk.fragment_nodes) == fragments_per_chunk() == 16
        assert chunk.mirror_nodes == [], s.step
        assert set(chunk.fragment_nodes) <= set(range(1, s.nodes + 1))
        worst = max(Counter(chunk.fragment_nodes).values())
        assert CODING_FRAGMENTS // worst == s.node_losses_tolerated, s.step
        assert s.fragments_stored // s.chunks_sealed == len(chunk.fragment_nodes)


def test_the_sample_chunk_moves_half_its_fragments_on_the_rebalance_step_only():
    rebalance = _phase("rebalance")[0]
    chunk = rebalance.sample_chunk
    assert len(chunk.moved_from) == fragments_moved(0, INITIAL_NODES, NODE_COUNT) == 8
    assert chunk.moved_fragments == list(range(9, 17))
    assert chunk.moved_from == list(range(1, 9))
    before, after = placement(0, INITIAL_NODES), placement(0, NODE_COUNT)
    for fragment, old in zip(chunk.moved_fragments, chunk.moved_from):
        assert before[fragment - 1] == old
        assert after[fragment - 1] == old + INITIAL_NODES
    # The trace's total is this chunk's count times the sealed chunks.
    assert rebalance.fragments_moved == len(chunk.moved_from) * rebalance.chunks_sealed
    for s in TRACE:
        if s.phase != "rebalance":
            assert s.sample_chunk.moved_from == [] == s.sample_chunk.moved_fragments, s.step


def test_the_sample_chunk_is_the_only_field_the_drawing_added():
    """Every other field of the trace is what it was before DCI-121, except
    what DCI-138 changed on purpose: the GET step's ``read`` and the three
    fields that said a 4 MB frame reads 12 fragments (put back here as they
    were), and the get-wide step it appended (left out)."""
    import hashlib
    import json

    rows = [s.model_dump(by_alias=True) for s in TRACE][:11]
    get = rows[10]
    get["label"] = "Three years on, GET by the same key: one lookup, 12 data fragments"
    get["description"] = PRE_DCI138_GET_DESCRIPTION
    get["activeRegions"] = ["client", "api", "router", "namespace", "chunks",
                            *(f"dn-{n}" for n in range(1, 13))]
    for row in rows:
        row.pop("read", None)
        del row["sampleChunk"]
        # DCI-124 added four fields after it; they are checked in
        # tests/test_rebalance.py and left out of this digest the same way.
        for added in REBALANCE_FIELDS:
            del row[added]
    digest = hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert digest == TRACE_WITHOUT_SAMPLE_CHUNK_SHA256
