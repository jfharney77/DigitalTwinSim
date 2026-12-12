"""DCI-165: the queue as a function of the workgroup's load, and that the
trace is left as it was."""

from __future__ import annotations

from math import inf

import pytest
from fastapi.testclient import TestClient

from app import capacity
from app.capacity import (
    C_VALUES,
    capacity_response,
    colleagues,
    md1_wait,
    ps_batched,
    service_seconds,
)
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

S = service_seconds()


def test_module_is_pure():
    assert_engine_is_pure(capacity)


def test_service_time_is_the_traces_task_less_its_wait():
    assert S == 68.3


def test_one_at_a_time_closed_form():
    assert [round(md1_wait(rate, S), 1) for rate in (20, 30, 40, 45)] == [
        20.9, 45.1, 107.5, 199.4,
    ]
    two_thirds = (2 / 3) * 3600 / S  # about 35 tasks an hour
    assert md1_wait(two_thirds, S) == pytest.approx(S)
    assert md1_wait(60, S) == inf


@pytest.mark.parametrize("rate", [10, 20, 30, 40, 44])
def test_simulation_agrees_with_the_closed_form_at_batch_one(rate):
    assert rate * S / 3600 <= 0.85
    sim = ps_batched(rate, S, batch=1, c=0.0, n=200_000)
    assert sim.mean_wait_s == pytest.approx(md1_wait(rate, S), rel=0.05)
    assert sim.mean_response_s == pytest.approx(S + sim.mean_wait_s)


def test_batched_means_are_pinned_for_the_seed():
    got = [
        (round(s.mean_wait_s, 1), round(s.mean_response_s), round(s.p90_response_s))
        for s in (ps_batched(rate, S, 4, 0.15) for rate in (30, 45, 60))
    ]
    assert got == [(0.2, 75, 85), (0.7, 79, 92), (2.1, 84, 97)]


def test_batched_response_never_beats_one_task_and_grows_with_the_penalty():
    for rate in (5, 30, 60, 90):
        low, high = (ps_batched(rate, S, 4, c) for c in C_VALUES)
        assert S - 1e-6 <= low.mean_response_s < high.mean_response_s


def test_unstable_loads_are_reported_not_simulated():
    assert ps_batched(200, S, 4, 0.15).mean_wait_s == inf
    row = next(r for r in capacity_response().rows if r.tasks_per_hour == 60)
    one, fifteen, thirty = row.modes
    assert not one.keeps_up and one.mean_wait_s is None
    assert fifteen.keeps_up and thirty.keeps_up


def test_workgroup_limits_are_the_last_size_that_fits():
    assert colleagues(1, S, S) == 35
    assert colleagues(3, S, S) == 11
    assert md1_wait(33, S) <= S < md1_wait(36, S)
    for limit in capacity_response().limits:
        assert limit.colleagues > 0
    by = {(x.tasks_per_person_hour, x.c): x.colleagues for x in capacity_response().limits}
    for rate in capacity_response().rate_choices:
        assert by[(rate, 0.0)] < by[(rate, 0.30)] < by[(rate, 0.15)]


def test_every_choice_of_team_and_rate_has_a_row():
    response = capacity_response()
    rows = {r.tasks_per_hour for r in response.rows}
    for people in response.colleague_choices:
        for rate in response.rate_choices:
            assert people * rate in rows


def test_endpoint_is_leveled_and_leaves_the_trace_alone():
    client = TestClient(app)
    before = client.get("/api/agent").json()
    plain = client.get("/api/capacity?level=1").json()
    expert = client.get("/api/capacity?level=5").json()
    assert len(plain["intro"]) > len(expert["intro"])
    assert plain["rows"] == expert["rows"]
    assert plain["serviceSeconds"] == 68.3 and plain["cValues"] == [0.15, 0.3]
    assert client.get("/api/agent").json() == before
    assert (simulate()[-1].queue_wait_seconds, plain["traceTasksAhead"]) == (48.0, 2)
