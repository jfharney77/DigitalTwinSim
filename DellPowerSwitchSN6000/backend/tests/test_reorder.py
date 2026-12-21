"""DCI-293: the reorder wait on this fabric's own numbers.

``twinkit/tests/test_spray.py`` holds the model against its second
implementation. These tests hold the twin's use of it: which loads each step
feeds it, that the default case is the gray trace exactly, and the figures
the panel shows. Where the catalog spec's number differs from the real one,
both are here.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.reorder as reorder_module
from app.leveling import leveled
from app.main import app
from app.reorder import (
    FRAME_S,
    MAX_PAUSE_US,
    PAUSES_US,
    RTT_S,
    WINDOW,
    WINDOW_CAPS,
    fixed_timeout_s,
    spray,
)
from app.scenarios import (
    GRAY_LINK,
    HEALTHY,
    MARGIN_GRAY_DB,
    PAUSE_STORM,
    SICK_LINK,
    TRACES,
    _health,
)
from twinkit import spray as sp
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "spray_check.py"
_spec = importlib.util.spec_from_file_location("spray_check", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

client = TestClient(app)
HEALTHY_RUN = spray(HEALTHY)
GRAY_RUN = spray(GRAY_LINK)
P = _health(MARGIN_GRAY_DB).flr


def pick(step, policy, timeout, window_max=0, pause_us=0.0):
    cap = window_max if policy == "sr" else 0
    found = [
        c for c in step.cases
        if (c.policy, c.timeout, c.window_max, c.pause_us) == (policy, timeout, cap, pause_us)
    ]
    assert len(found) == 1
    return found[0]


def by_phase(run, phase):
    return next(s for s in run.steps if s.phase == phase)


def test_the_module_is_pure():
    assert_engine_is_pure(reorder_module)


def test_the_twins_constants_are_the_tools():
    assert FRAME_S == pytest.approx(tool.TAU_S) and FRAME_S * 1e9 == pytest.approx(41.58)
    assert WINDOW == tool.WINDOW == 122
    assert RTT_S * 1e6 == pytest.approx(5.07, abs=0.005)
    assert MAX_PAUSE_US == pytest.approx(41.94, abs=0.01)
    # The spec rounds the gray member's frame loss to 5.6e-3; the engine's is 5.56e-3.
    assert P == pytest.approx(5.561e-3, rel=1e-3)
    assert tool.LOSS == pytest.approx(P, rel=0.01)


# --- Which paths each step feeds the model --------------------------------------

def test_healthy_steps_use_the_leaf_2_pair_from_the_link_loads():
    loads = {
        s.phase: (s.slow_load_percent, s.fast_load_percent)
        for s in HEALTHY_RUN.steps if s.sprayed
    }
    assert loads == {
        "collective": (62, 34), "congestion": (98, 44),
        "reroute": (71, 71), "steady": (68, 64),
    }
    for s in HEALTHY_RUN.steps:
        if s.sprayed:
            assert s.slow_link == SICK_LINK      # leaf 2 to spine 1 on every step
            assert s.loss_ratio < 1e-20          # a clean optic
        else:
            assert s.cases == [] and s.reason
    assert by_phase(HEALTHY_RUN, "congestion").pause_rate_hz == 40
    assert by_phase(HEALTHY_RUN, "reroute").pause_rate_hz == 0


def test_gray_steps_blind_on_the_peak_and_nothing_to_reorder_once_steered():
    trace = TRACES[GRAY_LINK]()
    for state, s in zip(trace, GRAY_RUN.steps):
        if state.traffic_steered:
            assert not s.sprayed and "one uplink" in s.reason
        elif state.retransmits_per_sec:
            assert (s.slow_load_percent, s.fast_load_percent) == (41, 41)
            assert s.loss_ratio == pytest.approx(P, rel=1e-3)
            assert len(s.curve) == 25
        else:
            assert (s.slow_load_percent, s.fast_load_percent) == (68, 64)
            assert s.curve == []


def test_the_pause_storm_is_not_modelled():
    run = spray(PAUSE_STORM)
    assert all(not s.sprayed and s.reason.startswith("Not modelled") for s in run.steps)


# --- The timeouts ----------------------------------------------------------------

def test_the_fabrics_congestion_sets_the_timeout():
    strict = {s.phase: s.skew[0].strict_us for s in HEALTHY_RUN.steps if s.sprayed}
    loose = {s.phase: s.skew[0].loose_us for s in HEALTHY_RUN.steps if s.sprayed}
    print("1e-5 timeouts, µs:", strict)
    assert strict["congestion"] == pytest.approx(11.86, abs=0.01)
    assert loose["congestion"] == pytest.approx(7.10, abs=0.01)
    assert strict["reroute"] == pytest.approx(0.691, abs=0.001)
    assert strict["steady"] == pytest.approx(0.621, abs=0.001)
    assert strict["collective"] == pytest.approx(0.516, abs=0.001)
    assert by_phase(GRAY_RUN, "blind").skew[0].strict_us == pytest.approx(0.282, abs=0.001)
    # About seventeen times longer under congestion than after the reroute.
    assert strict["congestion"] / strict["reroute"] == pytest.approx(17.2, abs=0.2)


def test_the_specs_heavy_traffic_figures_are_served_beside_the_real_ones():
    heavy = {s.phase: s.heavy_strict_us for s in HEALTHY_RUN.steps if s.sprayed}
    assert heavy["congestion"] == pytest.approx(11.93, abs=0.01)     # spec 11.93
    assert heavy["reroute"] == pytest.approx(0.77, abs=0.005)        # spec 0.77
    assert heavy["steady"] == pytest.approx(0.70, abs=0.005)         # spec 0.70
    blind = by_phase(GRAY_RUN, "blind")
    assert blind.heavy_strict_us == pytest.approx(0.37, abs=0.005)   # spec 0.37
    assert blind.heavy_strict_us / blind.skew[0].strict_us == pytest.approx(1.30, abs=0.01)


def test_each_step_agrees_with_the_independent_convolution():
    for run in (HEALTHY_RUN, GRAY_RUN):
        for s in run.steps:
            if not s.sprayed:
                continue
            theirs = tool.skew_quantile_s(s.slow_load_percent / 100, s.fast_load_percent / 100, 1e-5)
            assert s.skew[0].strict_us == pytest.approx(theirs * 1e6, rel=0.02), s.phase


def test_a_pause_shows_only_where_it_outlasts_the_queue():
    hot = by_phase(HEALTHY_RUN, "congestion")
    rows = {r.pause_us: r.strict_us for r in hot.skew}
    assert rows[5.0] == rows[0.0] >= 5.0          # the spec's acceptance line
    assert rows[MAX_PAUSE_US] == pytest.approx(MAX_PAUSE_US - 1e-5 / 40 * 1e6, abs=0.01)
    calm = by_phase(HEALTHY_RUN, "reroute")
    assert len({r.strict_us for r in calm.skew}) == 1     # no pauses, no effect
    assert [r.pause_us for r in HEALTHY_RUN.fixed_timeout_us] == list(PAUSES_US)
    assert HEALTHY_RUN.fixed_timeout_us[0].strict_us == rows[0.0]
    assert fixed_timeout_s(0.0) * 1e6 == pytest.approx(11.858, abs=0.001)


def test_best_timeouts():
    blind = by_phase(GRAY_RUN, "blind")
    # Lossy and lightly loaded: wait a quarter of a microsecond or less.
    assert blind.best_timeout_gbn_us == pytest.approx(0.254, abs=0.002)
    assert blind.best_timeout_sr_us == pytest.approx(0.127, abs=0.002)
    assert blind.best_timeout_sr_us < blind.best_timeout_gbn_us
    # A clean link gives nothing to weigh against waiting: T* runs long.
    hot = by_phase(HEALTHY_RUN, "congestion")
    assert hot.best_timeout_gbn_us > 5 * hot.skew[0].strict_us


# --- What a loss then costs --------------------------------------------------------

def test_the_default_case_is_the_gray_trace_exactly():
    """Go-back-N with no wait is the trace's own assumption: every step's
    fabric rate and all-reduce time come back unchanged."""
    for scenario, run in ((HEALTHY, HEALTHY_RUN), (GRAY_LINK, GRAY_RUN)):
        for state, s in zip(TRACES[scenario](), run.steps):
            if not s.sprayed:
                continue
            c = pick(s, "gbn", "none")
            assert c.timeout_us == 0 and c.spurious_retx_per_sec is None
            assert c.fabric_tbps == state.fabric_tbps, (scenario, state.step)
            assert c.collective_ms == state.collective_ms, (scenario, state.step)
    blind = pick(by_phase(GRAY_RUN, "blind"), "gbn", "none")
    assert (blind.fabric_tbps, blind.collective_ms) == (17, 205)
    assert blind.goodput == pytest.approx(_health(MARGIN_GRAY_DB).goodput_gbn, rel=1e-4)


def test_go_back_n_with_the_congestion_timeout_halves_again():
    """The spec's second result: 0.59 becomes about 0.30 (0.305 at the
    engine's own loss ratio; the spec's 0.301 is at 5.6e-3 and 12.0 µs)."""
    blind = by_phase(GRAY_RUN, "blind")
    c = pick(blind, "gbn", "fixed")
    assert c.timeout_us == pytest.approx(11.858, abs=0.001)
    assert c.goodput == pytest.approx(0.305, abs=0.002)
    assert sp.goodput_gbn(5.6e-3, 122, 12e-6, FRAME_S) == pytest.approx(0.301, abs=0.005)
    assert (c.fabric_tbps, c.collective_ms) == (9, 387)
    assert c.dominant == "recovery"
    assert c.recovery_us > 2 * c.bandwidth_us
    # With the longest pause as the timeout it is about an eighth of the link.
    worst = pick(blind, "gbn", "fixed", pause_us=MAX_PAUSE_US)
    assert worst.goodput == pytest.approx(0.136, abs=0.003)
    # Tuned to the blind steps' own skew it costs almost nothing extra.
    tuned = pick(blind, "gbn", "auto")
    assert tuned.goodput == pytest.approx(0.581, abs=0.002)
    assert tuned.fabric_tbps == 17


def test_selective_repeat_needs_the_window_to_cover_the_wait():
    blind = by_phase(GRAY_RUN, "blind")
    got = {cap: pick(blind, "sr", "fixed", cap).goodput for cap in WINDOW_CAPS}
    print("SR at the congestion timeout, by window cap:", got)
    # Real figures (losses share stalls). The spec's 0.38 / 0.89 / 0.994 are
    # pinned in twinkit/tests/test_spray.py against goodput_sr_sparse.
    assert got[244] == pytest.approx(0.596, abs=0.003)
    assert got[512] == pytest.approx(0.970, abs=0.003)
    assert got[1024] == pytest.approx(1 - P, abs=1e-4)
    c = pick(blind, "sr", "fixed", 244)
    assert (c.window_needed, c.bitmap_bytes) == (530, 67)
    assert pick(blind, "sr", "none", 244).window_needed == 244
    # With no wait the window is enough and only the lost frames are resent.
    assert pick(blind, "sr", "none", 244).goodput == pytest.approx(1 - P, abs=1e-5)


def test_bandwidth_and_recovery_add_up_to_the_goodput():
    blind = by_phase(GRAY_RUN, "blind")
    clean_us = GRAY_RUN.message_frames * FRAME_S * 1e6
    for kind in ("none", "auto", "fixed"):
        c = pick(blind, "gbn", kind)
        assert c.bandwidth_us + c.recovery_us == pytest.approx(clean_us * (1 / c.goodput - 1), rel=1e-3)
    # Selective repeat: bandwidth is the resent frames alone.
    c = pick(blind, "sr", "none", 244)
    assert c.bandwidth_us == pytest.approx(clean_us * P / (1 - P), rel=1e-3)
    assert c.recovery_us == pytest.approx(sp.loss_in_message(P, 256) * RTT_S * 1e6, rel=1e-3)


def test_selective_repeat_keeps_the_rate_and_still_pays_in_latency():
    """0.6 % of the bandwidth, and 36 % on a 256-frame message's time: three
    messages in four lose a frame and wait a round trip for it."""
    c = pick(by_phase(GRAY_RUN, "blind"), "sr", "none", 244)
    assert c.fabric_tbps == 29 and c.dominant == "recovery"
    assert c.collective_ms == 163
    assert c.recovery_us / (256 * FRAME_S * 1e6) == pytest.approx(0.362, abs=0.005)


def test_spurious_resends_fall_with_the_timeout_and_never_exist_at_none():
    hot = by_phase(HEALTHY_RUN, "congestion")
    fixed = pick(hot, "gbn", "fixed")
    slow, fast = sp.PathLoad(0.98, 40.0, 0.0), sp.PathLoad(0.44)
    expect = 0.5 * sp.skew_tail(fixed_timeout_s(0.0), slow, fast, FRAME_S) * 1.42 / FRAME_S
    assert fixed.spurious_retx_per_sec == round(expect) == 171
    assert fixed.goodput_all == pytest.approx(0.998, abs=0.001) and fixed.fabric_tbps == 24
    assert pick(hot, "gbn", "auto").spurious_retx_per_sec == 0
    assert pick(hot, "gbn", "none").spurious_retx_per_sec is None


def test_the_curve_has_a_best_timeout_inside_it():
    """Too short a wait resends late frames; too long a wait stretches every
    loss. Go-back-N's curve peaks near its T*."""
    blind = by_phase(GRAY_RUN, "blind")
    best = max(blind.curve, key=lambda pt: pt.gbn)
    assert blind.curve[0].gbn < 0.25 < best.gbn and blind.curve[-1].gbn < 0.15
    assert best.timeout_us == pytest.approx(blind.best_timeout_gbn_us, rel=0.35)
    for pt in blind.curve:
        assert pt.sr1024 >= pt.sr512 >= pt.sr244 >= pt.gbn - 1e-9


# --- The route ---------------------------------------------------------------------

def test_the_route_and_its_custom_case():
    r = client.get("/api/spray")
    assert r.status_code == 200 and r.json()["scenario"] == HEALTHY
    assert r.json()["steps"][6]["skew"][0]["strictUs"] == pytest.approx(11.858)
    assert r.json()["steps"][6]["custom"] is None
    assert client.get("/api/spray?scenario=nope").status_code == 404
    assert client.get("/api/spray?scenario=pause-storm").status_code == 200
    assert client.get("/api/spray?policy=sr&timeout_us=-1").status_code == 422
    body = client.get(
        "/api/spray?scenario=gray-link&policy=sr&timeout_us=12&window_max=244&frames=64"
    ).json()
    custom = body["steps"][2]["custom"]
    assert body["messageFrames"] == 64
    assert custom["timeout"] == "custom" and custom["timeoutUs"] == 12
    assert custom["goodput"] == pytest.approx(sp.goodput_sr(P, 122, 244, 12e-6, RTT_S, FRAME_S), abs=1e-4)
    assert custom["windowNeeded"] == 533 and custom["bitmapBytes"] == 67


def test_the_prose_is_leveled_and_names_no_product():
    texts = [leveled(spray(HEALTHY), level).intro for level in (1, 2, 3, 4, 5)]
    assert len(set(texts)) == 5 and len(texts[0]) > len(texts[4])
    notes = [leveled(spray(HEALTHY), level).estimate_note for level in (1, 2, 3, 4, 5)]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])
    for text in texts + notes:
        assert "ConnectX" not in text and "BlueField" not in text
    assert len(HEALTHY_RUN.sources) == 5


def test_the_traces_are_untouched():
    for step in client.get("/api/fabric?scenario=gray-link").json()["trace"]:
        assert "reorderTimeoutUs" not in step and "nicPolicy" not in step
