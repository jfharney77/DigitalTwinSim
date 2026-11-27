"""Full-trace invariants for the PowerScale Cybersecurity Suite incident
engine (house style: assert over the whole simulate() trace, no HTTP layer)."""

from __future__ import annotations

from typing import get_args

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    ACCESS,
    AUDIT,
    CLUSTER,
    COMPROMISED,
    DETECTOR,
    ENCRYPT_FILES_PER_SECOND,
    GAP,
    PHASES,
    SHARES,
    SNAPSHOTS,
    T,
    T_FIRST_ENCRYPTED,
    USERS,
    VAULT,
    bystanders_interrupted,
    clean_in_event_snapshot,
    files_encrypted_at,
    from_scheduled_snapshot,
    simulate,
)
from app.models import IncidentPhase, IncidentState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = list(PHASES)
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
BYSTANDERS = [u for u in USERS if u != COMPROMISED]


def _by_phase(phase: str) -> IncidentState:
    found = [s for s in simulate() if s.phase == phase]
    assert len(found) == 1, phase
    return found[0]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_phases_match_the_model_and_each_is_one_step():
    assert PHASE_ORDER == list(get_args(IncidentPhase))
    assert [s.phase for s in simulate()] == PHASE_ORDER


def test_the_estate_matches_the_map():
    """The engine's identities and shares are the map's, so the counters are
    about things that are drawn."""
    assert set(USERS) == {r.id for r in ANATOMY.regions if r.kind == "user"}
    assert set(SHARES) == {r.id for r in ANATOMY.regions if r.kind == "share"}
    assert set(ACCESS) == set(USERS)
    for shares in ACCESS.values():
        assert shares and set(shares) <= set(SHARES)


# --- the hero counter --------------------------------------------------------


def test_no_bystander_is_ever_interrupted():
    """unaffectedUsersInterrupted exists to be 0, and is recomputed here from
    the denied list on every step, not read back."""
    for s in simulate():
        recomputed = len([u for u in s.denied_users if u != COMPROMISED])
        assert s.unaffected_users_interrupted == recomputed == 0, s.step
        assert bystanders_interrupted(s.denied_users) == 0
        assert s.users_with_access == len(USERS) - len(s.denied_users), s.step
        assert s.users_total == len(USERS)


def test_the_counter_would_move_if_a_bystander_were_denied():
    """The zero is computed: the function counts when given something to
    count, and the model refuses the result."""
    assert bystanders_interrupted([COMPROMISED, "user-3"]) == 1
    assert bystanders_interrupted(list(USERS)) == len(USERS) - 1
    base = _by_phase("lockout").model_dump()
    with pytest.raises(ValidationError):
        IncidentState(**{**base, "unaffected_users_interrupted": 1})


def test_every_bystander_is_working_on_every_step():
    for s in simulate():
        for user in BYSTANDERS:
            assert user in s.active_regions, (s.step, user)
            assert user not in s.denied_users, (s.step, user)


def test_the_cluster_and_every_share_serve_on_every_step():
    """The account is cut off, not the cluster: there is no step on which the
    namespace or any share is dark."""
    for s in simulate():
        assert s.cluster_serving, s.step
        assert CLUSTER in s.active_regions, s.step
        assert set(SHARES) <= set(s.active_regions), s.step


def test_the_lock_is_on_the_identity_not_the_share():
    """Another identity with exactly the compromised one's reach keeps
    working on exactly those shares while it is denied."""
    twins = [u for u in BYSTANDERS if set(ACCESS[u]) == set(ACCESS[COMPROMISED])]
    assert twins, "the estate needs a bystander with the same reach"
    lock = _by_phase("lockout")
    assert lock.denied_users == [COMPROMISED]
    assert COMPROMISED not in lock.active_regions
    for user in twins:
        assert user in lock.active_regions
    for share in ACCESS[COMPROMISED]:
        assert share in lock.active_regions


def test_exactly_one_account_is_denied_and_only_while_the_event_needs_it():
    trace = simulate()
    for s in trace:
        assert s.denied_users in ([], [COMPROMISED]), s.step
        assert (COMPROMISED in s.active_regions) == (not s.denied_users), s.step
        if s.denied_users:
            assert s.event_open and s.severity == "critical", s.step
    first = next(s for s in trace if s.denied_users)
    assert first.phase == "lockout"
    assert trace[-1].denied_users == [] and trace[0].denied_users == []


# --- the honest cost ---------------------------------------------------------


def test_files_are_encrypted_before_the_lockout_and_the_number_is_computed():
    lock = _by_phase("lockout")
    lag = T["lockout"] - T_FIRST_ENCRYPTED
    assert lag > 0
    assert lock.files_encrypted == ENCRYPT_FILES_PER_SECOND * lag > 0
    for s in simulate():
        assert s.files_encrypted == files_encrypted_at(s.elapsed_seconds), s.step


def test_nothing_is_encrypted_before_the_attack_and_nothing_after_the_lock():
    trace = simulate()
    assert _by_phase("steady").files_encrypted == 0
    assert _by_phase("intrusion").files_encrypted == 0
    rising = [s.files_encrypted for s in trace if s.phase in ("intrusion", "encrypt", "signal", "snapshot", "lockout")]
    assert rising == sorted(set(rising)), "strictly rising until the deny"
    frozen = {s.files_encrypted for s in trace if s.step >= _by_phase("lockout").step}
    assert len(frozen) == 1, "the deny stops the encryption"


def test_detection_lags_the_damage():
    """Out of band means after the fact: files are lost before the first
    signal, more before the snapshot, more before the deny."""
    trace = simulate()
    first_damage = next(s.step for s in trace if s.files_encrypted)
    first_signal = next(s.step for s in trace if s.severity != "none")
    first_deny = next(s.step for s in trace if s.denied_users)
    assert first_damage < first_signal < first_deny
    assert _by_phase("encrypt").severity == "none"
    assert _by_phase("encrypt").files_encrypted > 0


def test_severity_climbs_and_the_detector_reads_the_audit_stream_to_get_there():
    order = ["none", "warning", "major", "critical"]
    trace = simulate()
    climb = [order.index(s.severity) for s in trace if s.step <= _by_phase("lockout").step]
    assert climb == sorted(climb) and climb[-1] == 3
    for phase in ("signal", "snapshot", "lockout"):
        s = _by_phase(phase)
        assert {AUDIT, DETECTOR} <= set(s.active_regions), phase
    for s in trace:
        assert s.event_open == (s.severity != "none"), s.step
        assert DETECTOR in s.active_regions, s.step


# --- snapshots and the ledger ------------------------------------------------


def test_protective_snapshots_follow_the_accounts_reach_and_precede_the_lock():
    trace = simulate()
    snap = _by_phase("snapshot")
    assert snap.protective_snapshots == len(ACCESS[COMPROMISED]) < len(SHARES)
    assert SNAPSHOTS in snap.active_regions
    assert not snap.denied_users, "snapshots first, then the deny"
    for s in trace:
        expected = len(ACCESS[COMPROMISED]) if s.step >= snap.step else 0
        assert s.protective_snapshots == expected, s.step


def test_the_restore_ledger_closes_exactly():
    """Every encrypted file comes back from one of two snapshots, and the
    two lines add up with no tolerance."""
    total = files_encrypted_at(T["lockout"])
    assert clean_in_event_snapshot() + from_scheduled_snapshot() == total
    assert clean_in_event_snapshot() == ENCRYPT_FILES_PER_SECOND * (T["lockout"] - T["snapshot"])
    assert from_scheduled_snapshot() == _by_phase("snapshot").files_encrypted > 0
    for s in simulate():
        restored = (
            s.files_restored_from_event_snapshot
            + s.files_restored_from_scheduled_snapshot
        )
        assert s.files_awaiting_restore == s.files_encrypted - restored, s.step
        if s.step < _by_phase("restore").step:
            assert restored == 0, s.step
        else:
            assert restored == total and s.files_awaiting_restore == 0, s.step


def test_the_protective_snapshot_is_not_a_clean_copy():
    """The honest part of the ledger: most of the damage predates the
    protective snapshots and has to come from an older one."""
    last = simulate()[-1]
    assert last.files_restored_from_scheduled_snapshot > 0
    assert last.files_restored_from_scheduled_snapshot > last.files_restored_from_event_snapshot


def test_the_restore_is_the_longest_stage():
    """The lock takes seconds; the cleanup takes hours."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "restore"
    assert costs.count(max(costs)) == 1
    deltas = {b.phase: b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])}
    assert max(deltas, key=deltas.get) == "restore"
    assert deltas["lockout"] < 60 < 3_600 < deltas["restore"]
    assert SNAPSHOTS in _by_phase("restore").active_regions


def test_the_account_is_reinstated_only_after_the_files_are_back():
    restore, reinstate = _by_phase("restore"), _by_phase("reinstate")
    assert restore.denied_users == [COMPROMISED]
    assert restore.files_awaiting_restore == 0
    assert reinstate.denied_users == [] and not reinstate.event_open
    assert reinstate.users_with_access == len(USERS)


# --- the vault ---------------------------------------------------------------


def test_the_gap_opens_exactly_once_and_never_during_an_event():
    trace = simulate()
    opened = [s.phase for s in trace if s.vault_link_open]
    assert opened == ["vaultsync"]
    for s in trace:
        lit = {GAP, VAULT} & set(s.active_regions)
        assert lit == ({GAP, VAULT} if s.vault_link_open else set()), s.step
        assert s.vault_replication_held == s.event_open, s.step
        assert not (s.vault_link_open and s.event_open), s.step


def test_a_sync_window_during_the_event_is_skipped():
    hold = _by_phase("vaulthold")
    assert hold.event_open and hold.vault_replication_held
    assert not hold.vault_link_open
    assert GAP not in hold.active_regions and VAULT not in hold.active_regions
    assert _by_phase("vaultsync").step > _by_phase("reinstate").step


def test_the_recovery_never_fails_over_and_never_uses_the_vault():
    """This incident is recovered in place. DR and the vault answer other
    questions, and the trace does not pretend otherwise."""
    for s in simulate():
        if s.event_open:
            assert "dr-cluster" not in s.active_regions, s.step
            assert VAULT not in s.active_regions, s.step


def test_the_siem_hears_about_it():
    assert "siem" in _by_phase("triage").active_regions


# --- labelling ---------------------------------------------------------------


def test_illustrative_numbers_and_the_contrast_are_labelled():
    last = simulate()[-1].description
    assert "illustrative" in last and "Dell publishes no" in last
    signal = _by_phase("signal").description
    assert "DellCyberDetect" in signal and "not announced for" in signal
    assert "Superna" in _by_phase("snapshot").description
    assert "this twin's ordering" in _by_phase("snapshot").description
