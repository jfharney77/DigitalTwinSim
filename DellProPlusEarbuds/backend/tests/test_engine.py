"""Full-trace invariants for the EB525 day engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The counts on a state are computed by the engine's state machine, so every
test here recomputes them from the per-host list (``state.hosts``) or from
the arbitration function, never from the count it is checking.
"""

from __future__ import annotations

import hashlib
import itertools
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CONNECTION_LIMIT,
    HEARD_LIMIT,
    HOSTS,
    PAIRING_LIMIT,
    PATH_REGIONS,
    PRIORITY,
    arbitrate,
    arbitration_table,
    can_connect,
    can_pair,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "case-closed", "paired", "connected", "media", "switch", "call",
    "resume", "docked",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ACTIVE_PHASES = {"media", "switch", "call", "resume"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the default day, as a digest. Prose is left out
    so a copy edit does not move it; a change to any count, host state or lit
    region does."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        rows.append(d)
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "d8e43cffbd52c1ae21cc8557e48daec1e9549ac53c224dbe92dc2feea095773e"


# --- the one idea ---------------------------------------------------------


def test_no_state_renders_two_hosts():
    """The hero claim, derived from the per-host list: at most one host has
    ``heard`` set on any step, and the counter says the same."""
    for s in simulate():
        heard = [h.id for h in s.hosts if h.heard]
        assert len(heard) <= HEARD_LIMIT, (s.step, heard)
        assert s.hosts_heard == len(heard)
        assert s.hosts_heard_beyond_one == 0


def test_hosts_heard_is_one_in_every_active_state_and_zero_elsewhere():
    for s in simulate():
        assert s.hosts_heard == (1 if s.phase in ACTIVE_PHASES else 0), s.step


def test_the_chain_heard_connected_paired_holds_on_every_step():
    """heard <= 1, heard <= connected <= 2 (Dell), connected <= paired <= 8
    (Dell), each count recomputed from the host list."""
    for s in simulate():
        paired = sum(h.paired for h in s.hosts)
        connected = sum(h.connected for h in s.hosts)
        heard = sum(h.heard for h in s.hosts)
        assert (s.hosts_paired, s.hosts_connected, s.hosts_heard) == (paired, connected, heard)
        assert heard <= HEARD_LIMIT
        assert heard <= connected <= CONNECTION_LIMIT
        assert connected <= paired <= PAIRING_LIMIT
        for h in s.hosts:
            assert h.paired, "every host in the list is paired"
            assert not h.heard or h.connected, "a host is heard only over a live link"


def test_in_every_active_state_the_full_chain_reads_one_two_five():
    """The spec's chain with the 1 in it: while anything plays,
    heard <= 1 <= connected <= paired <= 8."""
    for s in simulate():
        if s.phase in ACTIVE_PHASES:
            assert s.hosts_heard <= 1 <= s.hosts_connected <= s.hosts_paired <= PAIRING_LIMIT


def test_dells_two_limits_are_eight_and_two():
    assert PAIRING_LIMIT == 8 and CONNECTION_LIMIT == 2
    assert len(HOSTS) <= PAIRING_LIMIT


def test_the_day_uses_both_connections_and_leaves_a_paired_host_unlinked():
    """Paired, connected and heard are three different numbers on the same
    step, which is the reason the twin exists."""
    trace = simulate()
    assert max(s.hosts_connected for s in trace) == CONNECTION_LIMIT
    full = [s for s in trace if s.hosts_heard == 1]
    assert full
    for s in full:
        assert s.hosts_paired > s.hosts_connected > s.hosts_heard
    desk = [next(h for h in s.hosts if h.id == "desk-pc") for s in trace]
    assert all(h.paired and not h.connected for h in desk)


def test_the_pairing_list_never_changes_during_the_day():
    assert {s.hosts_paired for s in simulate()} == {len(HOSTS)}


def test_the_pairing_list_ledger_closes_on_every_step():
    for s in simulate():
        assert s.hosts_heard + s.hosts_waiting + s.hosts_not_linked == s.hosts_paired
        assert s.hosts_waiting == sum(h.connected and not h.heard for h in s.hosts)
        assert s.hosts_not_linked == sum(not h.connected for h in s.hosts)


# --- the switch -------------------------------------------------------------


def _switch():
    trace = simulate()
    (i,) = [s.step for s in trace if s.phase == "switch"]
    return trace[i - 1], trace[i]


def test_the_switch_beat_gives_the_call_the_audio_and_pauses_the_media_host():
    before, at = _switch()
    assert (before.active_host, before.stream, before.active_path) == ("phone", "media", "bluetooth")
    assert (at.active_host, at.stream, at.active_path) == ("laptop", "call", "receiver")
    assert at.paused_host == "phone"
    status = {h.id: h.status for h in at.hosts}
    assert status["phone"] == "paused" and status["laptop"] == "ringing"
    assert before.hosts_heard == at.hosts_heard == 1
    assert at.hosts_wanting == 2


def test_the_switch_beat_says_the_arbitration_order_is_the_twins_model():
    _, at = _switch()
    assert "twin's own model" in at.description
    assert "publishes no arbitration order" in at.description


def test_more_hosts_can_want_the_ears_than_are_heard():
    trace = simulate()
    assert max(s.hosts_wanting for s in trace) == 2
    for s in trace:
        assert s.hosts_heard == min(1, s.hosts_wanting)
        assert s.hosts_wanting <= s.hosts_connected


def test_the_paused_media_resumes_when_the_call_ends():
    trace = simulate()
    (resume,) = [s for s in trace if s.phase == "resume"]
    assert (resume.active_host, resume.stream) == ("phone", "media")
    assert resume.paused_host is None
    assert trace[resume.step - 1].active_host == "laptop"


def test_the_switch_is_the_unique_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == top] == ["switch"]


# --- the arbitration rule (the twin's model) --------------------------------


def test_arbitrate_never_returns_more_than_one_host_and_only_one_that_asked():
    hosts = ["laptop", "phone"]
    kinds = list(PRIORITY)
    for n in (1, 2):
        for chosen in itertools.permutations(hosts, n):
            for ks in itertools.product(kinds, repeat=n):
                wants = list(zip(chosen, ks))
                for incumbent in [None, *hosts]:
                    winner = arbitrate(wants, incumbent)
                    assert winner in chosen


def test_nobody_asking_means_nobody_heard():
    assert arbitrate([], None) is None
    assert arbitrate([], "phone") is None


def test_a_call_outranks_media_whoever_was_first():
    assert arbitrate([("phone", "media"), ("laptop", "call")], "phone") == "laptop"
    assert arbitrate([("laptop", "call"), ("phone", "media")], "laptop") == "laptop"
    assert arbitrate([("laptop", "call"), ("phone", "media")], None) == "laptop"


def test_between_equals_the_host_already_heard_keeps_the_audio():
    for kind in PRIORITY:
        wants = [("phone", kind), ("laptop", kind)]
        assert arbitrate(wants, "phone") == "phone"
        assert arbitrate(wants, "laptop") == "laptop"
        assert arbitrate(wants, None) == "phone"  # first to ask


def test_an_unknown_stream_kind_is_rejected():
    with pytest.raises(ValueError):
        arbitrate([("phone", "alarm")], None)


def test_the_arbitration_table_is_computed_and_labelled_as_the_twins():
    rows = arbitration_table()
    assert [r.id for r in rows] == [
        "call-over-media", "media-under-call", "media-over-media", "call-over-call",
    ]
    assert [r.winner for r in rows] == ["challenger", "incumbent", "incumbent", "incumbent"]
    assert rows[0].outcome == "Laptop"
    for r in rows:
        assert "twin's model, not Dell's" in r.basis


def test_the_limits_refuse_a_ninth_pairing_and_a_third_connection():
    assert can_pair(["h"] * 7) and not can_pair(["h"] * 8)
    assert can_connect(["a"]) and not can_connect(["a", "b"])


# --- modes, the uplink, and the case ----------------------------------------


def test_the_uplink_is_open_exactly_while_a_call_is_answered():
    for s in simulate():
        in_call = any(h.status == "in-call" for h in s.hosts)
        assert s.mic_open == in_call, s.step
        assert ("mic-model" in s.active_regions) == s.mic_open


def test_the_listening_mode_exists_only_in_the_ears_and_never_moves_the_audio():
    trace = simulate()
    for s in trace:
        assert (s.listening_mode is None) == s.earbuds_in_case
    (i,) = [s.step for s in trace if s.listening_mode == "transparency"]
    a, b = trace[i - 1], trace[i]
    assert a.listening_mode == "anc"
    assert (a.active_host, a.active_path, a.stream) == (b.active_host, b.active_path, b.stream)
    assert [h.status for h in a.hosts] == [h.status for h in b.hosts]


def test_the_day_starts_and_ends_in_the_case_with_the_receiver():
    trace = simulate()
    for s in (trace[0], trace[-1]):
        assert s.earbuds_in_case and s.receiver_in_case and not s.case_open
        assert s.hosts_connected == 0 and s.hosts_heard == 0
        assert s.active_regions == ["case"]
    assert trace[0].hosts_paired == trace[-1].hosts_paired


def test_no_link_while_the_earbuds_are_in_the_case():
    for s in simulate():
        if s.earbuds_in_case:
            assert s.hosts_connected == 0


def test_the_laptop_reaches_the_earbuds_only_through_the_receiver():
    for s in simulate():
        laptop = next(h for h in s.hosts if h.id == "laptop")
        assert laptop.path == "receiver"
        if laptop.connected:
            assert not s.receiver_in_case
            assert {"receiver", "receiver-link"} <= set(s.active_regions)


# --- the map follows the counts ---------------------------------------------


def test_lit_regions_follow_the_host_states():
    for s in simulate():
        lit = set(s.active_regions)
        for h in s.hosts:
            if h.id in PATH_REGIONS:
                assert (h.id in lit) == h.connected, (s.step, h.id)
        assert ("speakers" in lit) == (s.hosts_heard == 1)
        assert "elsewhere" not in lit and "desk-pc" not in lit


def test_the_heard_path_is_one_path_from_the_heard_host_to_the_speakers():
    for s in simulate():
        heard = set(s.heard_regions)
        assert heard <= set(s.active_regions)
        if s.active_host is None:
            assert not heard
            continue
        assert set(PATH_REGIONS[s.active_host]) | {"speakers"} <= heard
        other = "phone" if s.active_host == "laptop" else "laptop"
        assert other not in heard
        radio = {"receiver-link", "bluetooth-link"} & heard
        assert len(radio) == 1


def test_management_is_lit_once_and_changes_no_count():
    trace = simulate()
    (i,) = [s.step for s in trace if "ddpm" in s.active_regions]
    a, b = trace[i - 1], trace[i]
    assert (a.hosts_paired, a.hosts_connected, a.hosts_heard) == (
        b.hosts_paired, b.hosts_connected, b.hosts_heard)


def test_no_battery_or_codec_figure_is_in_the_trace():
    """The twin models no battery, and Dell publishes no codec."""
    for s in simulate():
        fields = set(s.model_dump())
        assert not {f for f in fields if "battery" in f or "codec" in f or "charge" in f}
        text = (s.label + " " + s.description).lower()
        for word in ("mah", "codec", "aptx", "aac", "lc3", "sbc", "decibel"):
            assert word not in text, (s.step, word)
