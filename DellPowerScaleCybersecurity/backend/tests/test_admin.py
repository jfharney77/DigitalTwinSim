"""The stolen-administrator variant (TI-088)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import admin
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app
from app.viz import ADMIN_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

BOTH = pytest.mark.parametrize("mpa", admin.MPA_SETTINGS)
client = TestClient(app)


def last(mpa: str, age: int = admin.VAULT_AGE_HOURS_DEFAULT):
    return admin.simulate_admin(mpa, age)[-1]


@BOTH
def test_trace_invariants(mpa):
    trace = admin.simulate_admin(mpa)
    assert_trace_invariants(trace, TraceProfile(phases=list(admin.PHASES), anatomy=ANATOMY))
    assert [s.phase for s in trace] == list(admin.PHASES)
    assert_deterministic(lambda: admin.simulate_admin(mpa))
    assert_engine_is_pure(admin)


def test_approval_off_restores_nothing_from_a_snapshot():
    end = last("off")
    assert end.files_restored_from_event_snapshot == 0
    assert end.files_restored_from_scheduled_snapshot == 0
    assert end.files_restored_from_vault == end.files_encrypted == 640
    assert end.recovery_point_age_hours == admin.VAULT_AGE_HOURS_DEFAULT
    assert last("off", 72).recovery_point_age_hours == 72


def test_approval_on_restores_exactly_what_the_base_incident_does():
    base = next(s for s in simulate() if s.phase == "restore")
    end = last("on")
    assert end.files_restored_from_scheduled_snapshot == base.files_restored_from_scheduled_snapshot == 480
    assert end.files_restored_from_event_snapshot == base.files_restored_from_event_snapshot == 160
    assert end.files_restored_from_vault == 0
    assert admin.summary().scheduled_holds_all == end.files_encrypted


@BOTH
def test_no_file_comes_from_a_source_that_was_deleted(mpa):
    for s in admin.simulate_admin(mpa):
        if s.files_restored_from_scheduled_snapshot:
            assert "scheduled-snapshot" in s.restore_sources
        if s.files_restored_from_event_snapshot:
            assert "protective-snapshots" in s.restore_sources
        if s.files_restored_from_vault:
            assert "vault" in s.restore_sources
        assert bool(s.protective_snapshots) == ("protective-snapshots" in s.restore_sources)


def test_approval_off_loses_both_snapshot_sources():
    sources = {s.phase: s.restore_sources for s in admin.simulate_admin("off")}
    assert sources["intrusion"] == ["scheduled-snapshot", "vault"]
    assert sources["delete-snapshots"] == ["vault"]
    assert sources["lockout"] == ["protective-snapshots", "vault"]
    assert sources["triage"] == ["vault"]


@BOTH
def test_the_vault_is_never_open_while_a_threat_is_active(mpa):
    for s in admin.simulate_admin(mpa):
        assert not (s.vault_link_open and s.event_open), s.phase
        assert not (s.vault_link_open and not s.account_disabled), s.phase


@BOTH
def test_nobody_else_is_interrupted_and_the_ledger_closes(mpa):
    for s in admin.simulate_admin(mpa):
        assert s.unaffected_users_interrupted == 0
        assert s.files_encrypted == (
            s.files_restored_from_event_snapshot
            + s.files_restored_from_scheduled_snapshot
            + s.files_restored_from_vault
            + s.files_awaiting_restore
        )
        data = s.model_dump(by_alias=True)
        rows = ADMIN_VIZ.ledgers[0].rows
        assert sum(data[r.field] for r in rows) == s.files_encrypted
        # A locked-out identity is never drawn as working.
        assert not set(s.denied_users) & set(s.active_regions)


def test_the_route_serves_the_variant_at_every_level():
    for mpa in admin.MPA_SETTINGS:
        for level in range(1, 6):
            r = client.get(f"/api/incident?scenario=stolen-admin&mpa={mpa}&level={level}")
            assert r.status_code == 200
            body = r.json()
            assert body["mpa"] == mpa
            assert body["trace"][-1]["filesRestoredFromVault"] == (640 if mpa == "off" else 0)
    assert client.get("/api/incident?scenario=stolen-admin").json()["mpa"] == "off"
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["stolen-admin"]


def test_bad_requests_are_404_and_default_answers_carry_no_new_field():
    for query in (
        "scenario=nope", "scenario=stolen-admin&mpa=maybe",
        "scenario=stolen-admin&attacker=slow", "mpa=on", "vaultAgeHours=48",
    ):
        assert client.get(f"/api/incident?{query}").status_code == 404, query
    assert client.get("/api/incident?scenario=stolen-admin&vaultAgeHours=1").status_code == 422
    for query in ("", "?attacker=slow"):
        body = client.get(f"/api/incident{query}").json()
        assert "scenario" not in body and "admin" not in body
        assert "filesRestoredFromVault" not in body["trace"][0]
