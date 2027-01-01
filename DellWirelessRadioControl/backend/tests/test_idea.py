"""Wireless Radio Control's one idea: a cable turns the radio off, wherever the cable leads."""

import pytest

from app.engine import ACT_PHASE, day, simulate
from app.facts import DAY, DEAD, DESK


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _look(label, block):
    return next(k for k in _act()[label].looks if k.region_id == block)


def test_every_minute_is_counted_once():
    assert all(s.ledger.total == DAY == 480 for s in _act().values())
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[0, 120, 360, 0], [360, 120, 0, 0], [180, 120, 180, 0], [360, 120, 0, 0], [300, 120, 0, 60]]


@pytest.mark.parametrize("desk", [240, 300, 360, 420, 480])
@pytest.mark.parametrize("dead", [0, 30, 60, 120])
def test_the_rule_never_leaves_two_networks_and_without_it_there_is_always_one(desk, dead):
    assert day("on", desk, dead)[2] == 0
    assert day("off", desk, dead)[3] == 0
    assert all(sum(day(r, desk, dead)) == DAY and min(day(r, desk, dead)) >= 0 for r in ("off", "on", "missed"))


def test_pulling_the_cable_always_brings_back_the_radio():
    assert all(day(r, DESK)[1] == DAY - DESK for r in ("off", "on", "missed"))


def test_the_strip_shows_the_same_minutes_as_the_ledger():
    tone = {"Cable only": "on", "Wi-Fi only": "second", "In both networks": "warn", "In no network": "off"}
    for s in _act().values():
        strip = _look(s.label, "day").cells
        for row in s.ledger.rows:
            assert sum(c.count for c in strip if c.tone == tone[row.label]) * 10 == row.value, (s.label, row.label)


def test_a_dead_cable_costs_the_network_only_with_the_rule_on():
    assert day("on", DESK, DEAD)[3] == DEAD == 60
    assert day("off", DESK, DEAD)[3] == day("missed", DESK, DEAD)[3] == 0


def test_the_radio_is_never_on_while_the_rule_is_obeyed():
    for s in _act().values():
        rule, radio = (_look(s.label, b) for b in ("rule", "radio"))
        assert (rule.tone == "good") == (radio.text == "off")
