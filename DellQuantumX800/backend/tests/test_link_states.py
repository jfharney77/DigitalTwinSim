"""The credit ledger drawn on the links (DCI-021): ``FabricState.link_states``.

The per-link numbers are illustrative, so what is pinned here is their shape
and their agreement with the counters beside the map: a picture that
disagreed with ``stallMicrosPerSec`` or ``peakLinkPercent`` would teach
something the trace does not say."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import LEDGER_PHASES, simulate
from app.main import app as api
from app.models import FabricState, LinkState

KIND = {r.id: r.kind for r in ANATOMY.regions}
BEFORE_CREDITS = {"off", "power", "discover", "routes"}


def _by_phase() -> dict[str, FabricState]:
    return {s.phase: s for s in simulate()}


def _spine_links(state: FabricState) -> list[LinkState]:
    return [l for l in state.link_states if KIND[l.a] == "spine"]


def _rack_links(state: FabricState) -> list[LinkState]:
    return [l for l in state.link_states if KIND[l.b] == "endpoint"]


def test_rule_1_a_waiting_sender_has_no_credit():
    for s in simulate():
        for l in s.link_states:
            if l.waiting:
                assert l.credit_fill == 0, f"{s.phase}: {l.a}->{l.b} waits with credit"


def test_rule_2_senders_wait_only_in_the_burst_and_exactly_where_stalls_are_counted():
    for s in simulate():
        waiting = any(l.waiting for l in s.link_states)
        assert waiting == (s.stall_micros_per_sec > 0), s.phase
        if waiting:
            assert s.phase == "burst"
    assert any(l.waiting for l in _by_phase()["burst"].link_states)


def test_rule_3_the_busiest_link_is_the_peak_the_counter_prints():
    for s in simulate():
        if s.link_states:
            assert max(l.load_percent for l in s.link_states) == s.peak_link_percent, s.phase


def test_every_end_is_a_real_region_and_links_join_adjacent_tiers_only():
    adjacent = {("spine", "leaf"), ("leaf", "endpoint")}
    for s in simulate():
        for l in s.link_states:
            assert l.a in KIND and l.b in KIND, f"{s.phase}: {l.a}->{l.b}"
            assert (KIND[l.a], KIND[l.b]) in adjacent, f"{s.phase}: {l.a}->{l.b}"


def test_the_ledger_covers_the_mesh_the_map_draws_once_each():
    """Every spine to every leaf, and each leaf to the rack below it."""
    spines = [r for r in ANATOMY.regions if r.kind == "spine"]
    leaves = [r for r in ANATOMY.regions if r.kind == "leaf"]
    racks = [r for r in ANATOMY.regions if r.kind == "endpoint"]
    expected = {(s.id, l.id) for s in spines for l in leaves}
    expected |= {(l.id, e.id) for l, e in zip(leaves, racks)}
    for l, e in zip(leaves, racks):
        assert l.x == e.x, "a leaf's rack is the one drawn under it"
    for s in simulate():
        if s.phase in LEDGER_PHASES:
            pairs = [(l.a, l.b) for l in s.link_states]
            assert len(pairs) == len(set(pairs))
            assert set(pairs) == expected, s.phase


def test_the_ledger_is_empty_before_credits_and_present_from_then_on():
    for s in simulate():
        assert bool(s.link_states) == (s.phase not in BEFORE_CREDITS), s.phase


def test_credit_fill_is_a_fraction_and_load_a_percentage():
    for s in simulate():
        for l in s.link_states:
            assert 0 <= l.credit_fill <= 1
            assert 0 <= l.load_percent <= 100


def test_when_credits_are_granted_every_meter_is_full():
    for phase in ("credits", "ready"):
        assert all(l.credit_fill == 1 for l in _by_phase()[phase].link_states)


def test_the_burst_empties_exactly_one_receiver_and_holds_the_links_that_feed_it():
    burst = _by_phase()["burst"]
    empty_racks = [l for l in _rack_links(burst) if l.credit_fill == 0]
    assert len(empty_racks) == 1, "one incast receiver, not several"
    hot = empty_racks[0]
    assert hot.load_percent == burst.peak_link_percent
    assert not hot.waiting, "the hot link itself is sending as fast as credits return"
    feeding = [l for l in _spine_links(burst) if l.b == hot.a]
    assert feeding and all(l.waiting for l in feeding)
    # Nothing else on the map is empty or waiting.
    others = [l for l in burst.link_states if l is not hot and l not in feeding]
    assert all(l.credit_fill > 0 and not l.waiting for l in others)


def test_nothing_waits_in_steady():
    steady = _by_phase()["steady"]
    assert steady.link_states
    assert not any(l.waiting for l in steady.link_states)
    assert all(l.credit_fill > 0 for l in steady.link_states)


def test_sharp_thins_the_spine_links_while_the_collective_speeds_up():
    by = _by_phase()
    collective, sharp = by["collective"], by["sharp"]
    assert max(l.load_percent for l in _spine_links(sharp)) < min(
        l.load_percent for l in _spine_links(collective)
    )
    assert sharp.allreduce_gbps > collective.allreduce_gbps


def test_no_ledger_row_is_a_packet_sent_without_credit():
    """The ledger is the picture behind the always-zero counter."""
    for s in simulate():
        assert s.packets_sent_without_credit == 0


def test_the_field_is_optional_and_defaults_to_empty():
    fields = FabricState.model_fields
    assert not fields["link_states"].is_required()
    step = simulate()[0].model_dump(exclude={"link_states"})
    assert FabricState(**step).link_states == []
    assert "illustrative" in (LinkState.__doc__ or "").lower()


def test_the_wire_names_are_the_ones_types_ts_mirrors():
    body = TestClient(api).get("/api/fabric").json()
    burst = next(s for s in body["trace"] if s["phase"] == "burst")
    assert set(burst["linkStates"][0]) == {"a", "b", "loadPercent", "creditFill", "waiting"}
    assert body["trace"][0]["linkStates"] == []
    for level in (1, 5):
        other = TestClient(api).get(f"/api/fabric?level={level}").json()
        assert [s["linkStates"] for s in other["trace"]] == [
            s["linkStates"] for s in body["trace"]
        ], "the ledger's numbers are the same at every reading level"
