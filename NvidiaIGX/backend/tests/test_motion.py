"""What the machine does after torque is removed (TI-039). The test names
state the claims."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.motion as motion_module
from app.engine import STOP_LATENCY_MS, simulate
from app.main import app
from app.models import MachineSpec
from app.motion import AT_REST, DEFAULT_MACHINE, GRAVITY_MM_S2, MACHINES, motion
from app.smcusilent import simulate_smcu_silent
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(app)
BY_ID = {m.id: m for m in MACHINES}


def test_the_module_is_as_pure_as_the_engine():
    assert_engine_is_pure(motion_module, also_ban=("random",))


@pytest.mark.parametrize(
    "machine_id, torque_removed, standstill, coast",
    [
        ("servo-brake", 42, 242, 120),  # 40 mm while the brake engages + 80
        ("servo-coast", 42, 542, 250),
        ("servo-ss1", 242, 242, 100),  # ramped under torque, then torque off
        ("lift-brake", 42, 261, 108),  # gravity adds speed while it waits
        ("at-rest", 42, 42, 0),
    ],
)
def test_each_preset(machine_id, torque_removed, standstill, coast):
    m = motion(BY_ID[machine_id], STOP_LATENCY_MS)
    assert (m.torque_removed_ms, m.standstill_ms, m.coast_mm) == (torque_removed, standstill, coast)


def test_standstill_is_never_before_torque_removal_and_the_curve_ends_at_rest():
    for machine in MACHINES:
        m = motion(machine, STOP_LATENCY_MS)
        assert m.standstill_ms >= m.torque_removed_ms >= STOP_LATENCY_MS
        times = [p.ms for p in m.curve]
        assert times == sorted(times) and times[-1] == m.standstill_ms
        assert m.curve[-1].speed_mm_s == 0 or machine.speed_mm_s == 0


def test_gravity_speeds_up_a_lift_while_its_brake_engages():
    m = motion(BY_ID["lift-brake"], STOP_LATENCY_MS)
    assert m.curve[2].speed_mm_s == 500 + GRAVITY_MM_S2 * 40 // 1000 + 1  # rounded up


def test_a_zero_speed_machine_gives_today_s_42_ms():
    last = simulate(machine=AT_REST)[-1]
    assert last.standstill_ms == last.torque_removed_ms == last.stop_latency_ms == 42
    assert not last.machine_moving and last.coast_mm == 0


def test_a_vertical_axis_cannot_coast():
    with pytest.raises(ValidationError, match="gravity"):
        MachineSpec(
            id="x", name="x", axis="vertical", stop_type="sto-coast",
            speed_mm_s=100, decel_mm_s2=1_000,
        )


def test_the_trace_pins_the_default_machine():
    for trace, torque_off in ((simulate(), 42), (simulate_smcu_silent(), 40)):
        m = motion(DEFAULT_MACHINE, torque_off)
        for state in trace:
            if state.standstill_ms is None:
                continue
            assert (state.torque_removed_ms, state.standstill_ms, state.coast_mm) == (
                m.torque_removed_ms, m.standstill_ms, m.coast_mm,
            )
            assert state.machine_moving == (state.stop_latency_ms < m.standstill_ms)


#: Claims that the machine is at rest. "Still moving" is not one.
AT_REST_CLAIMS = re.compile(
    r"machine is (now )?still(?! moving)|stillness|machine is stopped|machine stopped"
    r"|machine has stopped|is in its safe state|machine stops (with|40 ms|at)"
    r"|safe (state )?at 4[02] ms",
    re.IGNORECASE,
)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def test_nothing_served_says_the_machine_is_at_rest_before_standstill():
    paths = [
        "/api/anatomy", "/api/frame", "/api/frame?scenario=safety-mcu-heartbeat-lost",
        "/api/scenarios", "/api/tour", "/api/catalog", "/api/usecases",
        "/api/heartbeat", "/api/machines",
    ]
    for path in paths:
        for level in range(1, 6):
            sep = "&" if "?" in path else "?"
            body = CLIENT.get(f"{path}{sep}level={level}").json()
            for text in _strings(body):
                assert not AT_REST_CLAIMS.search(text), (path, level, text)


def test_the_machines_route_and_the_frame_response_agree():
    machines = CLIENT.get("/api/machines").json()
    default = next(m for m in machines["machines"] if m["machine"]["id"] == machines["defaultId"])
    assert CLIENT.get("/api/frame").json()["motion"] == default
    assert machines["sources"] and "estimate" in machines["note"]
