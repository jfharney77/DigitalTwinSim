"""Full-trace invariants for the PowerEdge R7625 build engine."""

from __future__ import annotations

import pytest

import app.engine
from app.anatomy import ANATOMY
from app.engine import build_model, simulate
from app.rules import DEFAULT_BUILD, RISER_BY_NUMBER, dimm_slots_usable
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["start", "add-gpu", "second-socket", "chassis", "riser", "gpus", "room", "cpu-up"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
STARTS = [DEFAULT_BUILD, DEFAULT_BUILD._replace(sockets=2, riser=2), DEFAULT_BUILD._replace(sockets=2, riser=7, rear=True),
          DEFAULT_BUILD._replace(ashrae="A3", psus=2, dimm_gb=32), DEFAULT_BUILD._replace(cpu="9654")]


@pytest.mark.parametrize("b", STARTS)
def test_trace_invariants(b):
    trace = simulate(b)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: simulate(b))
    assert [s.phase for s in trace] == PHASES


def test_the_engine_is_pure():
    assert_engine_is_pure(app.engine)


def test_the_default_is_dells_starting_build_and_wires_only_processor_1():
    s = simulate()[0]
    assert (s.slots_cpu1, s.slots_cpu2, s.lanes_cpu1, s.lanes_cpu2) == (3, 0, 32, 0)
    assert s.dimm_slots_usable == 12 and s.memory_bandwidth_gbps == 460.8
    assert s.configs_selectable == 1 and s.dw_gpus_allowed == s.a2_gpus_allowed == 0
    assert not s.build.refused
    assert set(s.absent_regions) == {"cpu2", "dimms-cpu2", "riser3", "riser4"}


def test_two_gpus_on_the_default_are_blocked_by_two_rows():
    s = simulate()[1]
    assert s.build.refused
    assert {f.rule for f in s.build.findings if f.verdict == "blocks"} == {"gpu-per-config", "gpu-12x35"}


def test_the_second_socket_brings_its_channels_slots_and_configurations():
    before, after = simulate()[0], simulate()[2]
    assert after.dimm_slots_usable == 2 * before.dimm_slots_usable == 24
    assert after.memory_bandwidth_gbps == 921.6
    assert after.configs_selectable == 15 and after.slots_cpu2 > 0
    assert after.absent_regions == []


def test_the_journey_admits_the_gpus_and_the_room_takes_them_back():
    t = simulate()
    assert t[4].dw_gpus_allowed == 2 and not t[5].build.refused
    room = {f.rule for f in t[6].build.findings if f.verdict == "blocks"}
    assert room == {"hot-gpu", "hot-dimm", "hot-psu"}
    assert t[6].processors_allowed_in_room == 2 and t[6].dw_gpus_allowed == 0
    assert "hot-cpu" in {f.rule for f in t[7].build.findings if f.verdict == "blocks"}


def test_the_counters_are_arithmetic_on_the_rows():
    for b in STARTS:
        for s in simulate(b):
            cfg = RISER_BY_NUMBER[s.build.riser]
            assert s.lanes_cpu1 == 8 * cfg.x8_cpu1 + 16 * cfg.x16_cpu1
            assert s.memory_gb == s.dimm_slots_usable * s.build.dimm_gb
            assert s.blocking_rules == sum(f.verdict == "blocks" for f in s.build.findings)


def test_build_model_of_the_default():
    m = build_model()
    assert m.sockets == 1 and m.riser == 9 and m.chassis == "12x35" and m.dimm_gb == 64
    assert dimm_slots_usable(DEFAULT_BUILD) == 12
