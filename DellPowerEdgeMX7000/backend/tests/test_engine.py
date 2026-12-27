"""Full-trace invariants for the MX7000 narrative engine: assert over the
whole simulate() trace, no HTTP layer. The three hero counters are zero on
every step, and each is shown to count when handed something to count."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    LINKED_STATES,
    ORIGINAL_TAGS,
    REPLACED_SLOT,
    REPLACEMENT_TAG,
    REQUIRED_SETTINGS,
    SLOTS,
    SUPPLIED_BY,
    count_disturbed,
    count_identities_changed,
    count_settings_re_entered,
    factory_identities,
    pool_identities,
    presented_identities,
    regions_for,
    reserved_identities,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "attached", "fault", "pulled", "inserted", "inventory",
    "deploy", "fabric", "boot", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

NEIGHBOURS = [s for s in SLOTS if s != REPLACED_SLOT]
R = REPLACED_SLOT - 1


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _slot_regions(active, slot):
    return {r for r in active if r.endswith(f"-s{slot}")}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- hero counter one: identities changed ------------------------------------


def test_no_identity_changes_on_any_step():
    for s in simulate():
        assert s.identities_changed == 0, f"step {s.step} ({s.phase})"


def test_the_new_sled_presents_exactly_what_the_old_one_did():
    """The claim, checked directly: slot 3's addresses on the wire at the end
    are the addresses on the wire at the start, from different hardware."""
    trace = simulate()
    first, last = trace[0], trace[-1]
    assert first.sled_tags[R] == ORIGINAL_TAGS[REPLACED_SLOT]
    assert last.sled_tags[R] == REPLACEMENT_TAG != first.sled_tags[R]
    assert last.slot_identities[R] == first.slot_identities[R]
    assert last.slot_identities[R] == pool_identities(REPLACED_SLOT)
    assert len(last.slot_identities[R]) == 4


def test_the_identity_counter_would_count_a_sled_without_the_profile():
    """Not a vacuous zero: the replacement's own factory addresses differ
    from the slot's, and a sled that came up with them would score four."""
    baseline = simulate()[0].slot_identities
    naked = [list(ids) for ids in baseline]
    naked[R] = presented_identities(REPLACED_SLOT, "running", REPLACEMENT_TAG, False)
    assert naked[R] == factory_identities(REPLACEMENT_TAG)
    assert not set(naked[R]) & set(baseline[R])
    assert count_identities_changed(baseline, naked) == 4
    down = [list(ids) for ids in baseline]
    down[R] = []
    assert count_identities_changed(baseline, down) == 0
    assert count_identities_changed(baseline, baseline) == 0


def test_two_sleds_never_share_factory_addresses():
    tags = [*ORIGINAL_TAGS.values(), REPLACEMENT_TAG]
    seen: set[str] = set()
    for tag in tags:
        ids = set(factory_identities(tag))
        assert len(ids) == 4 and not ids & seen, tag
        seen |= ids
    assert not seen & reserved_identities(SLOTS)


def test_slot_3_presents_nothing_while_its_links_are_down():
    for s in simulate():
        linked = s.slot_states[R] in LINKED_STATES
        assert bool(s.slot_identities[R]) == linked, s.step


def test_the_profile_is_on_the_sled_before_it_logs_in():
    """Deployment strictly precedes the first login of the new hardware, so
    the factory addresses never reach the fabric."""
    trace = simulate()
    deploy = _first(trace, "deploy")
    first_login = next(
        i for i, s in enumerate(trace)
        if s.sled_tags[R] == REPLACEMENT_TAG and s.slot_identities[R]
    )
    assert deploy < first_login
    factory = set(factory_identities(REPLACEMENT_TAG))
    for s in trace:
        assert not factory & {i for ids in s.slot_identities for i in ids}, s.step


# --- the slot owns the identity ---------------------------------------------


def test_reservations_hold_through_the_pull():
    """Sixteen identities reserved on every step, including the steps where
    slot 3 has no sled; and the number is counted, with no overlap between
    slots."""
    counted = len(reserved_identities(SLOTS))
    assert counted == 16 == sum(len(pool_identities(s)) for s in SLOTS)
    trace = simulate()
    assert any(s.slot_states[R] == "empty" for s in trace)
    for s in trace:
        assert s.identities_reserved == counted, s.step
        assert s.profiles_attached == len(SLOTS), s.step


def test_every_profile_is_lit_on_every_step_even_beside_an_empty_bay():
    trace = simulate()
    for s in trace:
        for slot in SLOTS:
            assert f"profile-s{slot}" in s.active_regions, (s.step, slot)
    empty = trace[_first(trace, "pulled")]
    assert empty.sled_tags[R] is None
    assert _slot_regions(empty.active_regions, REPLACED_SLOT) == {
        f"profile-s{REPLACED_SLOT}"
    }


def test_only_the_service_tag_differs_between_the_first_and_last_step():
    first = simulate()[0].model_dump()
    last = simulate()[-1].model_dump()
    story = {
        "step", "phase", "label", "description", "elapsed_seconds",
        "hands_on_actions", "active_regions", "cycle_cost",
    }
    differing = {k for k in first if k not in story and first[k] != last[k]}
    assert differing == {"sled_tags"}
    # The lit regions differ only by the pool, consulted at the start.
    assert set(first["active_regions"]) - set(last["active_regions"]) == {
        "identity-pool"
    }


# --- hero counter two: settings re-entered -----------------------------------


def test_no_setting_is_re_entered_on_any_step():
    counted = count_settings_re_entered()
    assert counted == 0
    for s in simulate():
        assert s.settings_re_entered == counted, s.step


def test_the_settings_counter_would_count_a_gap():
    """Every required setting has a named supplier; take one away and the
    counter says so."""
    assert set(REQUIRED_SETTINGS) == set(SUPPLIED_BY)
    assert set(SUPPLIED_BY.values()) == {"slot-profile", "quick-deploy"}
    without_ids = {
        k: v for k, v in SUPPLIED_BY.items()
        if k not in ("ethernet-addresses", "fibre-channel-names")
    }
    assert count_settings_re_entered(supplied=without_ids) == 2
    assert count_settings_re_entered(supplied={}) == len(REQUIRED_SETTINGS)


# --- hero counter three: neighbours disturbed --------------------------------


def test_no_neighbour_is_ever_disturbed():
    for s in simulate():
        assert s.neighbours_disturbed == 0, f"step {s.step} ({s.phase})"


def test_the_disturbed_counter_would_count_a_disturbance():
    states = ["running"] * 4
    ids = [pool_identities(s) for s in SLOTS]
    failed = ["running", "running", "failed", "running"]
    ids_failed = [ids[0], ids[1], [], ids[3]]
    assert count_disturbed(states, ids, failed, ids_failed) == 0
    rebooted = ["post", "running", "failed", "running"]
    assert count_disturbed(states, ids, rebooted, ids_failed) == 1
    flapped = [ids[0], [], [], ids[3]]
    assert count_disturbed(states, ids, failed, flapped) == 1


def test_the_neighbours_do_not_change_at_all():
    trace = simulate()
    base = trace[0]
    for s in trace:
        for slot in NEIGHBOURS:
            i = slot - 1
            assert s.slot_states[i] == "running", (s.step, slot)
            assert s.sled_tags[i] == base.sled_tags[i], (s.step, slot)
            assert s.slot_identities[i] == base.slot_identities[i], (s.step, slot)
            assert _slot_regions(s.active_regions, slot) == _slot_regions(
                base.active_regions, slot
            ), (s.step, slot)


def test_the_fabrics_and_the_plant_never_go_dark():
    """Pulling a sled from a running chassis stops nothing chassis-wide."""
    always = {"mm-1", "mm-2", "fans", "psus", "iom-a1", "iom-a2",
              "main-db", "iom-c1", "iom-c2", "san"}
    for s in simulate():
        assert always <= set(s.active_regions), s.step


def test_fabric_b_is_unpopulated_and_never_lit():
    for s in simulate():
        assert not {"iom-b1", "iom-b2"} & set(s.active_regions), s.step


# --- the shape of the story ---------------------------------------------------


def test_slot_3_walks_through_the_replacement_in_order():
    seen = []
    for s in simulate():
        if not seen or seen[-1] != s.slot_states[R]:
            seen.append(s.slot_states[R])
    assert seen == [
        "running", "failed", "empty", "standby", "deploying", "post",
        "booting", "running",
    ]


def test_two_hands_on_actions_one_pull_one_insert():
    trace = simulate()
    counts = [s.hands_on_actions for s in trace]
    assert counts == sorted(counts)
    assert counts[0] == 0 and counts[-1] == 2
    assert trace[_first(trace, "pulled")].hands_on_actions == 1
    assert trace[_first(trace, "inserted")].hands_on_actions == 2
    assert all(s.hands_on_actions == 2 for s in trace[_first(trace, "inserted"):])


def test_the_hardware_in_slot_3_changes_exactly_once():
    tags = []
    for s in simulate():
        t = s.sled_tags[R]
        if t is not None and (not tags or tags[-1] != t):
            tags.append(t)
    assert tags == [ORIGINAL_TAGS[REPLACED_SLOT], REPLACEMENT_TAG]


def test_profile_deployment_is_the_unique_longest_stage():
    """The honest cost: rip and replace removes the typing, not the wait."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    top = max(costs)
    assert costs.count(top) == 1
    assert trace[costs.index(top)].phase == "deploy"
    assert trace[costs.index(top)].slot_states[R] == "deploying"


def test_running_and_login_counts_are_counted_from_the_slot_states():
    for s in simulate():
        assert s.sleds_running == s.slot_states.count("running")
        assert s.fabric_logins == sum(1 for x in s.slot_states if x in LINKED_STATES)
        assert s.fabric_logins == sum(1 for ids in s.slot_identities if ids)
    trace = simulate()
    assert trace[0].sleds_running == trace[-1].sleds_running == 4
    assert min(s.sleds_running for s in trace) == 3


def test_lit_regions_follow_the_rule():
    for s in simulate():
        assert s.active_regions == regions_for(s.phase, s.slot_states), s.step


def test_a_sled_lights_only_its_own_lane():
    base = regions_for("fault", ["running"] * 4)
    one_down = regions_for("fault", ["running", "running", "failed", "running"])
    assert set(base) - set(one_down) == {"sled-s3", "mezz-s3"}
