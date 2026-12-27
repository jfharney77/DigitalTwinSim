"""The closet: closed form against simulation, and DCI-102's table."""

from __future__ import annotations

import pytest

import app.room
from app.room import ROOM, TICK_S, crossing_s, gradient_over_c, simulated_crossing_s, temp_at
from app.rules import class_ceiling_c
from twinkit.testing import assert_engine_is_pure


def test_the_room_module_is_pure():
    assert_engine_is_pure(app.room)


def test_the_constants_are_dci_102s():
    assert ROOM.c_j_per_k == 247_300
    assert ROOM.tau_s / 3600 == pytest.approx(4.58, abs=0.01)
    assert ROOM.settles_c == pytest.approx(57.3, abs=0.05)
    assert ROOM.initial_gradient_c_per_h == pytest.approx(7.3, abs=0.05)


def test_the_gradient_stays_inside_the_manual_s_limits():
    """Table 4: 20 °C in an hour and 5 °C in 15 minutes."""
    assert gradient_over_c(3600) < 20 and gradient_over_c(900) < 5


@pytest.mark.parametrize("limit", [27.8, 32.6, 35.0, 36.2, 40.0, 45.0, 50.0])
def test_the_simulated_crossing_is_within_one_tick_of_the_closed_form(limit):
    exact = crossing_s(limit)
    sim = simulated_crossing_s(limit)
    assert abs(sim - exact) <= TICK_S
    assert temp_at(exact) == pytest.approx(limit)


def test_a_ceiling_above_where_the_closet_settles_is_never_crossed():
    assert crossing_s(60.0) is None and simulated_crossing_s(60.0) is None


@pytest.mark.parametrize("alt, slopes, hours", [
    (0, "manual", (1.8, 3.0, 4.6)),
    (1609, "guide", (1.4, 2.0, 2.8)),      # DCI-102's six rows (guide slopes)
    (1609, "manual", (1.4, 2.4, 3.8)),     # the same closet under the manual's slopes
])
def test_dci_102s_table(alt, slopes, hours):
    got = tuple(round(crossing_s(class_ceiling_c(k, alt, slopes)) / 3600, 1) for k in ("A2", "A3", "A4"))
    assert got == hours
