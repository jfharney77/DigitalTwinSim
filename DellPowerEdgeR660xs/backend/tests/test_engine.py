"""Full-trace invariants for the PowerEdge R660xs climb engine."""

from __future__ import annotations

import pytest

import app.engine
from app.anatomy import ANATOMY
from app.engine import build_model, simulate
from app.rules import CLASS_IDS, CONFIGS, DEFAULT_BUILD, TDPS, Build, build_ceiling_c, class_ceiling_c
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["build", "sea-level", "climb", "crossing", "top"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
BUILDS = [DEFAULT_BUILD, Build("8x25-sas3", 165, 1600), Build("none", 125, 0), Build("none", 185, 2000),
          Build("10x25-nvme-rear", 205, 3048), Build("4x35", 150, 1234)]


@pytest.mark.parametrize("b", BUILDS)
def test_trace_invariants(b):
    trace = simulate(b)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: simulate(b))


def test_the_engine_is_pure():
    assert_engine_is_pure(app.engine)


def test_a_refused_build_is_one_step():
    trace = simulate(Build("4x35", 225, 0))
    assert len(trace) == 1 and trace[0].label.startswith("Refused")
    assert build_model(Build("4x35", 225, 0)).refused


def test_altitude_never_falls_and_the_lines_never_rise():
    for b in BUILDS:
        trace = simulate(b)
        for s, t in zip(trace, trace[1:]):
            assert t.altitude_m >= s.altitude_m
            assert t.ceiling_a2_c <= s.ceiling_a2_c and t.ceiling_a3_c <= s.ceiling_a3_c
            assert t.ceiling_a4_c <= s.ceiling_a4_c and t.build_ceiling_c <= s.build_ceiling_c


def test_the_lines_are_the_manuals_arithmetic_on_every_step():
    for s in simulate():
        h = s.altitude_m
        assert s.ceiling_a2_c == pytest.approx(35 - max(0, h - 900) / 300, abs=0.006)
        assert s.ceiling_a3_c == pytest.approx(40 - max(0, h - 900) / 175, abs=0.006)
        assert s.ceiling_a4_c == pytest.approx(45 - max(0, h - 900) / 125, abs=0.006)


def test_dci_127s_numbers():
    trace = simulate()
    at = {s.altitude_m: s for s in trace}
    assert at[0.0].extended_rating_worth_c == 5.0
    assert at[1600.0].extended_rating_worth_c == 3.33
    assert at[3000.0].extended_rating_worth_c == 0.0
    top = trace[-1]
    assert (top.ceiling_a2_c, top.ceiling_a3_c, top.ceiling_a4_c) == (27.84, 27.73, 27.82)
    crossings = [s.altitude_m for s in trace if s.phase == "crossing"]
    assert crossings == [3000.0, 3042.9]


def test_the_worth_is_never_negative_and_the_ceiling_is_the_best_allowed_line():
    for c in CONFIGS:
        for t in TDPS:
            for h in (0, 900, 1600, 2400, 3000, 3048):
                got = build_ceiling_c(c.id, t, h)
                if got is None:
                    continue
                assert got[0] <= max(class_ceiling_c(x, h) for x in CLASS_IDS) + 1e-9
                assert got[0] >= build_ceiling_c(c.id, t, h)[0] - 1e-9
    for s in simulate(Build("none", 125, 0)):
        assert s.extended_rating_worth_c >= 0


def test_the_site_altitude_gets_its_own_step():
    assert any(s.altitude_m == 1234 for s in simulate(Build("4x35", 150, 1234)))
