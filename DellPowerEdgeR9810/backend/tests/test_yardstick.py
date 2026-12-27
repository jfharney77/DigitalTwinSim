"""What the one-socket zero is worth (TI-115): the two-socket yardstick with
the shared and migrated fractions opened up."""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    ACCESSES_PER_THREAD_M,
    THREADS,
    cross_socket_accesses_m,
    initial_placement,
    migrate,
    simulate,
    yardstick,
    yardstick_response,
)
from app.leveling import leveled
from app.main import app
from twinkit.testing import assert_deterministic

GRID = range(0, 1001, 50)


@pytest.mark.parametrize("migrated, percent", [(0, 35), (200, 41)])
def test_the_trace_values(migrated, percent):
    assert yardstick(700, migrated) == (0, Fraction(percent, 100))


def test_the_ends():
    assert yardstick(0, 0) == (0, 0)
    for migrated in GRID:
        assert yardstick(1000, migrated)[1] == Fraction(1, 2)


def test_one_socket_is_zero_and_two_is_the_formula():
    for s in GRID:
        for m in GRID:
            one, two = yardstick(s, m)
            assert one == 0
            assert two == Fraction(s, 2000) + (1 - Fraction(s, 1000)) * Fraction(m, 1000)


def test_pinning_never_removes_the_shared_part():
    for s in GRID:
        assert min(yardstick(s, m)[1] for m in GRID) <= Fraction(s, 2000)
        assert yardstick(s, 0)[1] == Fraction(s, 2000)


@pytest.mark.parametrize("out_of_range", [(-1, 0), (1001, 0), (0, -1), (0, 1001)])
def test_out_of_range_is_refused(out_of_range):
    with pytest.raises(ValueError):
        yardstick(*out_of_range)


@pytest.mark.parametrize("shared", [0, 50, 400, 700, 1000])
def test_the_placement_model_agrees(shared):
    """Counting thread by thread gives the same figure as the formula."""
    total = THREADS * ACCESSES_PER_THREAD_M
    home = initial_placement(THREADS, 2)
    for running_on, migrated in ((home, 0), (migrate(home, 2), 200)):
        counted = cross_socket_accesses_m(running_on, home, 2, shared)
        assert counted == total * yardstick(shared, migrated)[1]


def test_the_trace_sits_on_the_line():
    r = yardstick_response()
    s = r.shared_percents.index(r.default_shared_percent)
    for phase, migrated in (("run", 0), ("steady", r.default_migrated_percent)):
        (state,) = [x for x in simulate() if x.phase == phase]
        value = r.two_socket_percent[r.migrated_percents.index(migrated)][s]
        assert int(value) == state.cf_cross_socket_percent


def test_the_grids_and_presets():
    r = yardstick_response()
    assert r.shared_percents == r.migrated_percents == list(range(0, 101, 5))
    assert all(v == 0 for row in r.one_socket_percent for v in row)
    assert [p.label for p in r.presets] == [
        "Independent VMs", "Mixed", "Shared buffer pool",
    ]
    assert all(p.shared_percent in r.shared_percents for p in r.presets)
    assert all("stimate" in p.summary for p in r.presets)


def test_the_copy_is_leveled_and_states_the_limits():
    texts = {}
    for level in (1, 3, 5):
        r = leveled(yardstick_response(), level)
        texts[level] = (r.pinning, r.note, *(p.summary for p in r.presets))
        assert "cache" in r.note.lower()
    assert all(a != b != c for a, b, c in zip(texts[1], texts[3], texts[5]))
    assert all(len(a) > len(c) for a, c in zip(texts[1], texts[5]))


def test_the_route():
    client = TestClient(app)
    body = client.get("/api/yardstick").json()
    assert body["twoSocketPercent"][0][14] == 35.0
    assert body["twoSocketPercent"][4][14] == 41.0
    assert_deterministic(lambda: yardstick_response().model_dump())
