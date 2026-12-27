"""Full-trace invariants for the PowerProtect One policy engine, plus the
seam count the one idea rests on, pinned directly (house style: assert over
the whole simulate() trace, no HTTP layer)."""

from __future__ import annotations

from typing import get_args

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    ASSET_REGIONS,
    ASSETS,
    CONTROL,
    GHOST,
    ORCHESTRATION,
    PHASES,
    SEAMS,
    cf_crosses,
    cf_handoffs_at,
    simulate,
)
from app.models import PolicyPhase, PolicyState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = list(PHASES)
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
STORAGE_KINDS = {"storage", "lock", "storageunit", "boost"}


def _by_phase(phase: str) -> PolicyState:
    found = [s for s in simulate() if s.phase == phase]
    assert len(found) == 1, phase
    return found[0]


def _kinds(state: PolicyState) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_phases_match_the_model_and_each_is_one_step():
    assert PHASE_ORDER == list(get_args(PolicyPhase))
    assert [s.phase for s in simulate()] == PHASE_ORDER


# --- the hero counters -------------------------------------------------------


def test_there_is_exactly_one_control_plane_once_anything_is_up():
    """controlPlanes exists to be 1: 0 while dark, 1 on every step after."""
    trace = simulate()
    assert trace[0].control_planes == 0
    for s in trace[1:]:
        assert s.control_planes == 1, s.step
        assert s.consoles_touched == 1, s.step


def test_no_manual_handoff_ever():
    for s in simulate():
        assert s.manual_handoffs == 0, s.step


def test_the_model_refuses_a_second_control_plane_or_a_handoff():
    """The claim is in the type, not only in the data."""
    base = simulate()[5].model_dump()
    with pytest.raises(ValidationError):
        PolicyState(**{**base, "control_planes": 2})
    with pytest.raises(ValidationError):
        PolicyState(**{**base, "manual_handoffs": 1})
    with pytest.raises(ValidationError):
        PolicyState(**{**base, "consoles_touched": 2})


def test_the_control_plane_is_on_every_powered_step():
    """Nothing is configured by another route: every step after power-on
    passes through the one console."""
    trace = simulate()
    assert trace[0].active_regions == []
    for s in trace[1:]:
        assert CONTROL in s.active_regions, s.step


# --- the counterfactual ------------------------------------------------------


def test_seams_are_well_formed():
    ids = [seam.id for seam in SEAMS]
    assert len(ids) == len(set(ids)) == 6
    order = [PHASE_ORDER.index(seam.phase) for seam in SEAMS]
    assert order == sorted(order)
    assert len({seam.phase for seam in SEAMS}) == len(SEAMS), "one seam per phase"
    for seam in SEAMS:
        assert seam.title and seam.separately and seam.here


def test_cf_handoffs_is_the_seam_count_recomputed():
    """The counterfactual counter is computed from the seam list, and the
    test recomputes it independently for every step."""
    for s in simulate():
        i = PHASE_ORDER.index(s.phase)
        expected = sum(1 for seam in SEAMS if PHASE_ORDER.index(seam.phase) <= i)
        assert s.cf_handoffs == expected == cf_handoffs_at(s.phase), s.step


def test_the_counterfactual_only_ever_falls_behind():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.cf_handoffs - a.cf_handoffs in (0, 1), b.step
    assert trace[0].cf_handoffs == 0
    assert trace[-1].cf_handoffs == len(SEAMS) == 6
    for s in trace[1:]:
        assert s.cf_consoles == 2 > s.consoles_touched, s.step
    assert trace[0].cf_consoles == 0


def test_the_contrast_is_genuine_at_the_end():
    last = simulate()[-1]
    assert (last.control_planes, last.manual_handoffs) == (1, 0)
    assert (last.cf_consoles, last.cf_handoffs) == (2, 6)


def test_the_ghost_console_lights_exactly_when_a_seam_is_crossed():
    """The dashed second console is lit on the steps where the two-product
    deployment would cross over, and on no others."""
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        crossed = s.cf_handoffs > prev.cf_handoffs
        assert (GHOST in s.active_regions) == crossed == cf_crosses(s.phase), s.step
    assert GHOST not in trace[0].active_regions


def test_some_steps_cross_no_seam():
    """Honesty check: the counterfactual is not made to look worse on every
    step. Adding assets, writing the policy and the first full backup happen
    in one console in both worlds."""
    for phase in ("assets", "policy", "protect"):
        assert not cf_crosses(phase), phase


# --- the policy lifecycle ----------------------------------------------------


def test_assets_are_found_before_any_policy_and_protected_only_after_one_runs():
    trace = simulate()
    first_found = next(s.step for s in trace if s.assets_discovered)
    first_policy = next(s.step for s in trace if s.policies_defined)
    first_protected = next(s.step for s in trace if s.assets_protected)
    assert first_found < first_policy < first_protected
    assert _by_phase("assets").assets_protected == 0
    for s in trace:
        assert s.assets_protected <= s.assets_discovered, s.step
        if s.assets_protected:
            assert s.policies_defined >= 1 and s.storage_units >= 1, s.step


def test_no_storage_exists_before_a_policy_asks_for_it():
    for s in simulate():
        if s.policies_defined == 0:
            assert s.storage_units == 0, s.step


def test_the_policy_provisions_its_storage_in_one_step():
    """The signature step: the storage unit appears in the step after the
    policy is written, with both engines lit under the control plane and no
    hand-off."""
    before, at = _by_phase("policy"), _by_phase("provision")
    assert (before.storage_units, at.storage_units) == (0, 1)
    assert at.step == before.step + 1
    assert at.manual_handoffs == 0
    kinds = _kinds(at)
    assert "orchestration" in kinds and "storageunit" in kinds and "storage" in kinds
    assert "control" in kinds
    assert "policy-engine" in at.active_regions and "su-policy" in at.active_regions
    # The counterfactual meets its best-known seam exactly here.
    assert at.cf_handoffs == before.cf_handoffs + 1
    assert next(seam for seam in SEAMS if seam.phase == "provision").id == "register-storage"


def test_the_first_full_backup_is_the_longest_stage():
    """One control plane shortens configuration, not data movement."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "protect"
    assert costs.count(max(costs)) == 1
    protect = _by_phase("protect")
    prev = trace[protect.step - 1]
    assert protect.elapsed_minutes - prev.elapsed_minutes == max(
        b.elapsed_minutes - a.elapsed_minutes
        for a, b in zip(trace[: protect.step], trace[1 : protect.step + 1])
    )
    assert not cf_crosses("protect")


def test_assets_light_as_a_set():
    for s in simulate():
        lit = set(ASSET_REGIONS) & set(s.active_regions)
        assert not lit or lit == set(ASSET_REGIONS), s.step


def test_protection_is_never_lost():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.assets_protected >= a.assets_protected, b.step
        assert b.assets_discovered >= a.assets_discovered, b.step
        assert b.storage_units >= a.storage_units, b.step
        assert b.policy_revision >= a.policy_revision, b.step
    assert trace[-1].assets_protected == ASSETS == trace[-1].assets_discovered


def test_a_third_party_tool_writes_without_dells_orchestration():
    """Open storage: the tool reaches a storage unit through DD Boost, the
    orchestration engine is dark, and the control plane is still the one
    place the storage is managed."""
    s = _by_phase("open")
    kinds = _kinds(s)
    assert "orchestration" not in kinds
    assert {"thirdparty", "boost", "storageunit", "storage", "control"} <= kinds
    assert "su-open" in s.active_regions and "su-policy" not in s.active_regions
    prev = simulate()[s.step - 1]
    assert (prev.third_party_writers, s.third_party_writers) == (0, 1)
    assert s.storage_units == prev.storage_units + 1
    assert s.control_planes == 1 and s.manual_handoffs == 0
    # It adds nothing to, and takes nothing from, the native policy.
    assert s.assets_protected == prev.assets_protected
    assert s.policies_defined == prev.policies_defined


def test_every_write_goes_through_dd_boost():
    for s in simulate():
        writers = {"asset", "thirdparty"} & _kinds(s)
        if writers and "storageunit" in _kinds(s):
            assert "boost" in _kinds(s), s.step


def test_the_dashboard_shows_jobs_and_storage_together():
    s = _by_phase("watch")
    assert "dashboard" in s.active_regions
    kinds = _kinds(s)
    assert "orchestration" in kinds and "storage" in kinds
    assert s.anomalies_flagged == 1
    assert simulate()[s.step - 1].anomalies_flagged == 0


def test_a_policy_change_is_one_edit_and_reprovisions_nothing():
    trace = simulate()
    s = _by_phase("change")
    prev = trace[s.step - 1]
    assert (prev.policy_revision, s.policy_revision) == (1, 2)
    assert s.storage_units == prev.storage_units
    assert s.assets_protected == prev.assets_protected == ASSETS
    assert s.policies_defined == 1
    assert {"policy-engine", "su-policy", "retention-lock"} <= set(s.active_regions)
    # The revision changes exactly once in the whole trace after creation.
    revisions = [x.policy_revision for x in trace]
    assert sorted(set(revisions)) == [0, 1, 2]


def test_one_update_covers_both_halves_and_changes_nothing_the_policy_built():
    trace = simulate()
    s = _by_phase("update")
    prev = trace[s.step - 1]
    assert "updater" in s.active_regions
    assert set(ORCHESTRATION) <= set(s.active_regions)
    assert "storage" in _kinds(s)
    for field in ("policy_revision", "storage_units", "assets_protected",
                  "policies_defined", "third_party_writers"):
        assert getattr(s, field) == getattr(prev, field), field


def test_steady_state_runs_both_writers_under_one_control_plane():
    s = simulate()[-1]
    kinds = _kinds(s)
    assert {"asset", "thirdparty", "boost", "storage", "lock", "control"} <= kinds
    assert {"su-policy", "su-open"} <= set(s.active_regions)
    assert GHOST not in s.active_regions


def test_claims_in_the_trace_are_labelled():
    """Dell's 50% is Dell's, and the six is the twin's, wherever they appear."""
    for s in simulate():
        if "50%" in s.description:
            assert "Dell" in s.description, s.step
    last = simulate()[-1].description
    assert "twin's reading" in last and "not a Dell figure" in last


def test_every_seam_joins_two_real_regions_on_both_maps():
    """DCI-371: the map draws each seam as a stitch between two regions, so
    both ids must exist on the PowerProtect One map and on the two-product map
    the compare view draws, and must be two different parts."""
    from app.counterfactual import COUNTERFACTUAL

    ours = {r.id for r in ANATOMY.regions}
    theirs = {r.id for r in COUNTERFACTUAL.anatomy.regions}
    for seam in SEAMS:
        a, b = seam.regions
        assert a != b, seam.id
        assert {a, b} <= ours, seam.id
        assert {a, b} <= theirs, seam.id
        # A stitch never ends on either console: it joins the parts that
        # have to agree, and the consoles are where somebody types.
        assert not {a, b} & {CONTROL, GHOST}, seam.id
    assert {seam.id: seam.regions for seam in SEAMS} == {
        "identity-twice": ("access", "protection-store"),
        "register-storage": ("policy-engine", "su-policy"),
        "third-party-target": ("third-party", "su-open"),
        "two-dashboards": ("dashboard", "protection-store"),
        "lock-and-retention": ("policy-engine", "retention-lock"),
        "two-updates": ("updater", "appliance"),
    }


def test_the_seam_field_changes_no_step_of_the_trace():
    """The stitches accumulate as cfHandoffs counts, and that count is what
    it was before the seams gained their regions."""
    assert [s.cf_handoffs for s in simulate()] == [0, 0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 6]
    assert all(s.manual_handoffs == 0 for s in simulate())
