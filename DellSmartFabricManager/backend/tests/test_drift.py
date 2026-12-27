"""The hand-fix scenario (TI-053): a line typed on a switch, and the next push."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.drift import (
    ADOPT_OWNER, ADOPT_REASON, LEAF, NEW_NTP, POLICIES, TYPED_LINE, simulate_drift,
)
from app.engine import NTP, SWITCHES, derive_config, simulate
from app.leveling import leveled
from app.main import app
from app.models import DriftResponse
from twinkit.testing import assert_engine_is_pure

PHASES = ("operating", "flap", "typed", "read", "decide", "change", "push", "after")
client = TestClient(app)


def by_phase(policy):
    return {s.phase: s for s in simulate_drift(policy)}


def leaf(state):
    return next(s for s in state.switches if s.id == LEAF)


@pytest.mark.parametrize("policy", POLICIES)
def test_trace_shape_and_determinism(policy):
    trace = simulate_drift(policy)
    assert [s.phase for s in trace] == list(PHASES)
    assert [s.step for s in trace] == list(range(len(PHASES)))
    assert trace == simulate_drift(policy)
    ids = {r.id for r in ANATOMY.regions}
    for state in trace:
        assert set(state.active_regions) <= ids


def test_the_module_is_pure():
    import app.drift

    assert_engine_is_pure(app.drift)


def test_it_starts_from_the_default_traces_last_fabric():
    first = simulate_drift("overwrite")[0]
    last = simulate()[-1]
    assert [s.lines_on_switch for s in first.switches] == [s.lines_pushed for s in last.switches]
    assert first.lines_drifted == first.lines_drift_known == 0
    assert first.lines == []


@pytest.mark.parametrize("policy", POLICIES)
def test_lines_on_each_switch_are_pushed_plus_typed(policy):
    for state in simulate_drift(policy):
        for s in state.switches:
            assert s.lines_on_switch == s.lines_pushed + s.lines_typed
        assert state.switches_configured_by_hand == sum(1 for s in state.switches if s.lines_typed)


@pytest.mark.parametrize("policy", POLICIES)
def test_the_manager_does_not_know_until_it_reads(policy):
    t = by_phase(policy)
    assert (t["typed"].lines_drifted, t["typed"].lines_drift_known) == (1, 0)
    assert (t["read"].lines_drifted, t["read"].lines_drift_known) == (1, 1)


def test_overwrite_removes_exactly_the_typed_line():
    t = by_phase("overwrite")
    gone = [l for l in t["push"].lines if l.origin == "removed"]
    assert [(l.switch, l.line) for l in gone] == [(LEAF, TYPED_LINE)]
    assert leaf(t["push"]).lines_on_switch == leaf(t["change"]).lines_on_switch - 1
    assert leaf(t["push"]).lines_typed == 0
    assert t["push"].port_state == "up" and t["after"].port_state == "flapping"
    # The reading is now out of date, and a fresh one finds nothing.
    assert (t["push"].lines_drifted, t["push"].lines_drift_known) == (0, 1)
    assert (t["after"].lines_drifted, t["after"].lines_drift_known) == (0, 0)


def test_adopt_makes_a_later_derive_reproduce_the_line():
    t = by_phase("adopt")
    for phase in ("decide", "change", "push", "after"):
        row = next(l for l in t[phase].lines if l.line == TYPED_LINE)
        assert row.in_intent and row.on_switch and row.origin == "adopted"
        assert (row.owner, row.reason) == (ADOPT_OWNER, ADOPT_REASON)
    # After the later change the line is still derived, beside the new server.
    assert leaf(t["push"]).lines_intent == len(derive_config(LEAF, ntp=NEW_NTP)) + 1
    assert leaf(t["push"]).lines_typed == 0
    assert t["after"].port_state == "shut"
    assert t["after"].lines_drifted == 0
    assert t["after"].leaves_one_failure_from_isolation == 1


def test_flag_holds_one_switch_and_moves_the_others():
    t = by_phase("flag")
    for phase in ("push", "after"):
        state = t[phase]
        assert state.held_switches == [LEAF]
        assert state.intent_revisions_live == 2
        assert leaf(state).intent_revision == 1 and leaf(state).push_held
        for s in state.switches:
            if s.id != LEAF:
                assert s.intent_revision == state.intent_revision
        waiting = {(l.switch, l.line) for l in state.lines if l.origin == "held"}
        assert waiting == {(LEAF, f"ntp server {NTP}"), (LEAF, f"ntp server {NEW_NTP}")}
        assert state.lines_drifted == state.lines_drift_known == 1
        assert LEAF not in t["push"].active_regions


def test_the_ntp_change_does_not_move_the_default_derivation():
    for sw in SWITCHES:
        assert f"ntp server {NTP}" in derive_config(sw)


def test_the_default_answer_is_unchanged_by_the_new_parameters():
    plain = client.get("/api/intent").json()
    assert client.get("/api/intent?scenario=healthy").json() == plain
    assert "scenario" not in plain


def test_routes_and_refusals():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["healthy", "hand-fix-at-night"]
    base = "/api/intent?scenario=hand-fix-at-night"
    assert client.get(base).json() == client.get(base + "&policy=overwrite").json()
    for policy in POLICIES:
        body = client.get(f"{base}&policy={policy}").json()
        assert body["policy"] == policy and len(body["trace"]) == len(PHASES)
    assert client.get("/api/intent?scenario=nope").status_code == 404
    assert client.get(base + "&policy=nope").status_code == 404
    assert client.get("/api/intent?policy=adopt").status_code == 422


@pytest.mark.parametrize("policy", POLICIES)
def test_every_level_resolves_and_the_ends_differ(policy):
    response = DriftResponse(scenario="hand-fix-at-night", policy=policy,
                             trace=simulate_drift(policy))
    one, five = leveled(response, 1), leveled(response, 5)
    for a, b in zip(one.trace, five.trace):
        assert len(a.description) > len(b.description)
