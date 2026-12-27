"""Full-trace invariants for the MetadataIQ engine, plus the arithmetic the
one idea rests on, pinned directly (house style: assert over the whole
simulate() trace, no HTTP layer)."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BATCH_ENTRIES,
    CHANGELISTS,
    CLUSTERS,
    DOCS_MATCHED_K,
    EXPORT_RATE_K_PER_MIN,
    FS,
    GHOST,
    LEDGER,
    NET_NEW_DEN,
    NET_NEW_NUM,
    ON_CLUSTER,
    SCHEDULE,
    SCHEDULE_MINUTES,
    SNAPS,
    TRANSFERS,
    baseline_batches,
    baseline_minutes,
    batches_for,
    changes_k,
    cycle_minutes,
    delta_batches,
    directories_walked_k,
    entries_k,
    entries_on_clusters_k,
    fleet_baseline_minutes,
    fleet_changes_k,
    fleet_changes_per_minute_k,
    fleet_dirs_k,
    fleet_entries_k,
    next_tick,
    query_reach,
    simulate,
    timeline,
    tree_walk_dirs_k,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "unindexed", "configure", "snapshot", "baseline", "cycle", "drift",
    "query", "answer", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
CLUSTER_KINDS = {"namespace", "snapshot", "changelist", "transfer"}
TRACE = simulate()
TL = timeline()
ASKING = ("query", "answer")


def _phase(name: str):
    return [s for s in TRACE if s.phase == name]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=["random"])


# --- the one idea: the question never walks the file system ------------------


def test_the_query_walks_no_directory_on_any_step():
    assert all(s.directories_walked_by_query == 0 for s in TRACE)


def test_the_zero_is_computed_from_what_the_question_can_reach():
    """The hero counter is not a typed-in constant. It is the directory
    count of every cluster the question's path reaches, and that path, read
    off the map's ask hops, reaches no cluster."""
    reach = query_reach()
    assert reach == {"kibana", "index"}
    assert not reach & set(ON_CLUSTER)
    assert directories_walked_k(reach) == 0
    assert all(KIND[r] in {"dashboard", "index"} for r in reach)


def test_the_counter_would_not_be_zero_for_a_walk():
    """The same function, handed a reach that includes a file system, counts
    that cluster's directories. So the 0 is a finding, not a copy."""
    for c in CLUSTERS:
        assert directories_walked_k({c.region("fs")}) == c.dirs_k > 0
    assert directories_walked_k(query_reach() | {"fs-c2"}) == 10_000
    assert tree_walk_dirs_k() == fleet_dirs_k() == 60_000


def test_no_cluster_and_no_boundary_is_lit_while_the_question_is_asked():
    """The trace agrees with the graph: on the query and answer steps the
    lit set is exactly what the question reaches, plus the client."""
    for s in TRACE:
        if s.phase in ASKING:
            assert set(s.active_regions) == query_reach() | {"client"}
            assert not any(KIND[r] in CLUSTER_KINDS for r in s.active_regions)
            assert "wan" not in s.active_regions


def test_the_counter_is_zero_while_real_work_is_in_play():
    """Not a vacuous zero: when the question is asked the index holds every
    cluster, the walk it avoided is 60 million directories, and it matched
    real documents."""
    answer = _phase("answer")[0]
    assert answer.clusters_indexed == len(CLUSTERS) == 3
    assert answer.docs_in_index_k > 1_600_000
    assert answer.tree_walk_avoided_dirs_k == 60_000
    assert answer.docs_matched_k == DOCS_MATCHED_K > 0
    assert answer.query_ms > 0
    assert _phase("query")[0].docs_matched_k == 0


def test_the_tree_walk_is_never_lit():
    assert all(GHOST not in s.active_regions for s in TRACE)


def test_the_avoided_walk_is_named_only_once_a_question_exists():
    for s in TRACE:
        asked = PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("query")
        assert s.tree_walk_avoided_dirs_k == (tree_walk_dirs_k() if asked else 0)


def test_no_question_before_every_cluster_is_indexed():
    first_q = next(s.step for s in TRACE if s.phase == "query")
    first_full = next(s.step for s in TRACE if s.clusters_indexed == 3)
    assert first_full < first_q
    assert all(s.docs_matched_k == 0 for s in TRACE[:first_q + 1])


# --- the honest costs: the first build ---------------------------------------


def test_the_example_clusters_are_what_the_prose_says():
    assert [entries_k(c) for c in CLUSTERS] == [420_000, 260_000, 930_000]
    assert fleet_entries_k() == 1_610_000
    assert sum(c.files_k for c in CLUSTERS) == 1_550_000
    assert [baseline_minutes(c) for c in CLUSTERS] == [140, 87, 310]
    assert fleet_baseline_minutes() == 310
    assert [baseline_batches(c) for c in CLUSTERS] == [205_079, 126_954, 454_102]
    assert fleet_changes_per_minute_k() == 15
    assert SCHEDULE == "every day every 30 minutes" and SCHEDULE_MINUTES == 30


def test_batches_are_entries_over_the_fetch_size():
    assert BATCH_ENTRIES == 2_048
    assert batches_for(0) == 0
    assert batches_for(2) == 1
    assert batches_for(2_048) == 1_000
    for c in CLUSTERS:
        b = baseline_batches(c)
        assert (b - 1) * BATCH_ENTRIES < entries_k(c) * 1000 <= b * BATCH_ENTRIES


def test_the_first_changelist_is_every_entry():
    """Nothing to compare against, so everything is a change: the baseline
    steps carry a changelist exactly the size of the three paths."""
    for s in _phase("baseline"):
        assert s.changelist_entries_k == fleet_entries_k()
    landed = _phase("baseline")[-1]
    assert landed.docs_in_index_k == entries_on_clusters_k(TL.s0) == fleet_entries_k()
    assert landed.batches_sent == sum(baseline_batches(c) for c in CLUSTERS) == 786_135


def test_the_first_build_is_the_longest_stage():
    """Unique max cycleCost, on the step where the whole first changelist
    crosses; and no later cycle costs as much time or as many batches."""
    costs = [s.cycle_cost for s in TRACE]
    longest = costs.index(max(costs))
    assert costs.count(max(costs)) == 1
    assert TRACE[longest].phase == "baseline"
    assert TRACE[longest] is _phase("baseline")[-1]
    assert fleet_baseline_minutes() > 50 * cycle_minutes(TL.s1 - TL.s0)
    assert 786_135 > 300 * delta_batches(TL.s1 - TL.s0)


def test_the_index_is_empty_until_the_first_build_lands():
    landed = _phase("baseline")[-1].step
    for s in TRACE[:landed]:
        assert s.docs_in_index_k == 0 and s.clusters_indexed == 0
        assert s.index_age_minutes is None
        assert s.batches_sent == 0
    for s in TRACE[landed:]:
        assert s.clusters_indexed == 3 and s.docs_in_index_k > 0


def test_each_cluster_makes_one_full_pass_and_no_more():
    """The cluster does go through its whole tree, once, on its own
    schedule. Later cycles do not, and neither does any question."""
    passes = [s.cluster_full_passes for s in TRACE]
    assert passes == sorted(passes)
    assert set(passes) == {0, 3}
    first = passes.index(3)
    assert TRACE[first].phase == "baseline"
    assert all(s.cluster_full_passes == 3 for s in TRACE if s.phase in ("cycle", "steady", *ASKING))


def test_a_snapshot_precedes_every_changelist():
    first_snap = next(s.step for s in TRACE if set(SNAPS) <= set(s.active_regions))
    first_cl = next(s.step for s in TRACE if set(CHANGELISTS) <= set(s.active_regions))
    assert first_snap < first_cl
    for s in TRACE:
        if s.changelist_entries_k > 0:
            assert s.snapshots_held >= 3, s.step


def test_later_cycles_send_only_the_difference():
    cycle = _phase("cycle")
    assert [s.changelist_entries_k for s in cycle] == [4_950, 4_950]
    assert cycle[0].changelist_entries_k == fleet_changes_k(TL.s1 - TL.s0)
    assert cycle[0].changelist_entries_k * 300 < fleet_entries_k()
    assert cycle[-1].batches_sent - cycle[0].batches_sent == delta_batches(TL.s1 - TL.s0) == 2_419
    steady = _phase("steady")[0]
    assert steady.changelist_entries_k == fleet_changes_k(SCHEDULE_MINUTES) == 450
    assert steady.batches_sent - cycle[-1].batches_sent == delta_batches(SCHEDULE_MINUTES) == 222


def test_two_snapshots_are_held_only_while_a_delta_is_computed():
    held = {s.step: s.snapshots_held for s in TRACE}
    assert held[0] == held[1] == 0
    assert max(held.values()) == 6
    assert [s.step for s in TRACE if s.snapshots_held == 6] == [_phase("cycle")[0].step]
    assert all(h in (0, 3, 6) for h in held.values())


# --- the honest costs: staleness ---------------------------------------------


def test_the_index_is_never_current():
    """Whenever an index exists its age is positive: it reflects a snapshot,
    and a snapshot is at least one transfer old by the time it lands."""
    floor = cycle_minutes(SCHEDULE_MINUTES)
    assert floor > 0
    aged = [s for s in TRACE if s.index_age_minutes is not None]
    assert aged and all(s.docs_in_index_k > 0 for s in aged)
    for s in aged:
        assert s.index_age_minutes >= floor > 0, s.step
    assert min(s.index_age_minutes for s in aged) == floor == 4


def test_index_age_is_now_minus_the_indexed_snapshot():
    snapshot_at = {
        "baseline": TL.s0, "cycle": None, "drift": TL.s1, "query": TL.s1,
        "answer": TL.s1, "steady": TL.s2,
    }
    for s in TRACE:
        if s.index_age_minutes is None or s.phase == "cycle":
            continue
        assert s.index_age_minutes == s.elapsed_minutes - snapshot_at[s.phase], s.step
    before, after = _phase("cycle")
    assert before.index_age_minutes == before.elapsed_minutes - TL.s0 == 332
    assert after.index_age_minutes == after.elapsed_minutes - TL.s1 == 4


def test_unseen_changes_are_rate_times_age():
    rate = fleet_changes_per_minute_k()
    for s in TRACE:
        if s.index_age_minutes is None:
            assert s.changes_not_in_index_k == 0
        else:
            assert s.changes_not_in_index_k == rate * s.index_age_minutes > 0, s.step


def test_the_index_trails_the_clusters_by_exactly_the_net_new_entries():
    """The ledger: entries on the clusters now, minus documents in the
    index, is the net new entries since the indexed snapshot. Exact."""
    for s in TRACE:
        if s.index_age_minutes is None:
            continue
        gap = s.entries_on_clusters_k - s.docs_in_index_k
        assert gap == s.changes_not_in_index_k * NET_NEW_NUM // NET_NEW_DEN, s.step
        assert gap > 0


def test_age_grows_between_cycles_and_drops_only_when_one_lands():
    ages = [(s.step, s.phase, s.index_age_minutes) for s in TRACE if s.index_age_minutes is not None]
    for (_, _, a), (step, phase, b) in zip(ages, ages[1:]):
        if b < a:
            landed = set(TRACE[step].active_regions)
            assert set(TRANSFERS) <= landed and "index" in landed, step
            assert phase in ("cycle", "steady")
    drift, query, answer = _phase("drift")[0], _phase("query")[0], _phase("answer")[0]
    assert drift.index_age_minutes < query.index_age_minutes < answer.index_age_minutes
    assert answer.index_age_minutes == 28
    assert answer.index_age_minutes <= SCHEDULE_MINUTES + cycle_minutes(SCHEDULE_MINUTES)


def test_the_answer_is_older_than_the_freshest_the_index_gets():
    """The question lands late in the interval on purpose: the answer step
    shows a stale index, not a just-refreshed one."""
    assert _phase("answer")[0].index_age_minutes > 5 * cycle_minutes(SCHEDULE_MINUTES)
    assert _phase("answer")[0].changes_not_in_index_k == 420


def test_drift_lights_only_the_file_systems():
    drift = _phase("drift")[0]
    assert set(drift.active_regions) == set(FS)
    assert drift.changelist_entries_k == 0
    assert drift.batches_sent == _phase("cycle")[-1].batches_sent


# --- timeline and structure --------------------------------------------------


def test_the_timeline_follows_the_schedule():
    assert next_tick(340) == 360 and next_tick(360) == 390 and next_tick(29) == 30
    assert TL.baseline_done == TL.s0 + fleet_baseline_minutes() == 340
    assert TL.s1 == next_tick(TL.baseline_done) == 360
    assert TL.cycle1_done == TL.s1 + cycle_minutes(TL.s1 - TL.s0) == 364
    assert TL.s2 == next_tick(TL.cycle1_done) == TL.s1 + SCHEDULE_MINUTES
    assert TL.cycle1_done < TL.drift_at < TL.query_at < TL.answer_at < TL.s2
    assert TL.cycle2_done == TL.s2 + cycle_minutes(SCHEDULE_MINUTES) == 394
    assert cycle_minutes(30) == 3 + -(-changes_k(CLUSTERS[1], 30) // EXPORT_RATE_K_PER_MIN)


def test_clusters_are_lit_as_a_set():
    """The three clusters are drawn cycling together: any lit part of one
    cluster is lit on all three."""
    for s in TRACE:
        lit = set(s.active_regions)
        for part in (FS, SNAPS, CHANGELISTS, TRANSFERS):
            hit = lit & set(part)
            assert not hit or hit == set(part), (s.step, part)


def test_metadata_crosses_the_boundary_only_with_a_transfer_and_the_index():
    for s in TRACE:
        if "wan" in s.active_regions:
            assert set(TRANSFERS) <= set(s.active_regions), s.step
            assert "index" in s.active_regions, s.step
    sent = [s.batches_sent for s in TRACE]
    assert sent == sorted(sent)
    for prev, s in zip(TRACE, TRACE[1:]):
        if s.batches_sent > prev.batches_sent:
            assert "wan" in s.active_regions, s.step


def test_documents_only_change_when_a_transfer_lands():
    for prev, s in zip(TRACE, TRACE[1:]):
        if s.docs_in_index_k != prev.docs_in_index_k:
            assert "wan" in s.active_regions and "index" in s.active_regions, s.step
    docs = [s.docs_in_index_k for s in TRACE]
    assert docs == sorted(docs)
    assert docs[-1] == entries_on_clusters_k(TL.s2) == 1_611_080


def test_the_served_ledger_matches_the_arithmetic():
    regions = {r.id for r in ANATOMY.regions}
    assert [row.id for row in LEDGER] == [c.id for c in CLUSTERS]
    for row, c in zip(LEDGER, CLUSTERS):
        assert row.entries_k == row.files_k + row.dirs_k == entries_k(c)
        assert row.baseline_minutes == baseline_minutes(c)
        assert row.baseline_batches == baseline_batches(c)
        assert row.namespace_region_id in regions
        assert KIND[row.namespace_region_id] == "namespace"
        assert row.name in next(r.label for r in ANATOMY.regions if r.id == row.namespace_region_id)


def test_labels_carry_the_numbers_the_engine_computes():
    labels = {s.step: s.label for s in TRACE}
    assert "1,610 million" in labels[3]
    assert "786,135 batches" in labels[4]
    assert "4,950 thousand" in labels[5]
    assert "4 minutes old" in labels[6]
    assert "26 minutes old" in labels[7]
    assert "28 minutes ago" in labels[9]
    assert "4 minutes, not to zero" in labels[10]


def test_the_prose_quotes_the_computed_numbers():
    """Spot checks that the standard-level descriptions say what the
    counters say."""
    by_step = {s.step: s.description for s in TRACE}
    assert "786,135 batches" in by_step[4] and "310 minutes" in by_step[4]
    assert "2,419 batches" in by_step[6]
    assert "390 thousand" in by_step[7]
    assert "60 million" in by_step[8]
    assert "28" in by_step[9] and "420 thousand" in by_step[9]
    assert "222 batches" in by_step[10] and "illustrative" in by_step[10]


def test_the_twins_reading_of_the_first_cycle_is_labelled():
    """Dell's paper does not call the first cycle a baseline. The step that
    counts a full pass says whose reading that is."""
    text = TRACE[3].description
    assert "Dell's paper does not call this a baseline" in text
    assert "twin reads" in text
