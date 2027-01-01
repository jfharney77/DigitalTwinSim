"""Wyse Management Suite's one idea: the nearest layer has the last word, however old it is."""

from itertools import combinations

from app.engine import ACT_PHASE, count, decide, fleet, simulate
from app.facts import CALL_CENTRE, DEVICES, LAYERS, MANAGERS, RECEPTIONS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _read(step, region):
    return next(k.text for k in step.looks if k.region_id == region)


def test_a_thousand_devices_on_every_step():
    assert all(s.ledger.total == DEVICES == 1000 for s in _act().values())
    assert [_rows(k) for k in _act()] == [[1000, 0, 0], [700, 300, 0], [696, 300, 4], [696, 300, 4], [689, 297, 14]]


def test_the_lowest_layer_that_speaks_decides():
    for n in range(1, len(LAYERS) + 1):
        for speak in combinations(LAYERS, n):
            assert decide(dict.fromkeys(speak)) == max(speak, key=LAYERS.index)


def test_a_new_rule_at_the_top_never_changes_a_device_with_a_nearer_voice():
    before, after = _act()["Four screens that must never lock"], _act()["The company changes its rule"]
    assert _read(before, "office") == "10 min" and _read(after, "office") == "5 min"
    for sample in ("call-centre", "reception"):
        assert _read(before, sample) == _read(after, sample)


def test_taking_an_exception_away_lets_the_layer_above_speak_again():
    voices = {"company": 5, "device-exception": None}
    assert decide(voices) == "device-exception"
    del voices["device-exception"]
    assert voices[decide(voices)] == 5


def test_every_device_has_one_layer_that_decided():
    for group in (0, 100, 300, 600):
        for receptions in (0, 4, 50, 200):
            for managers in (0, 10, 100):
                by = count(group, receptions, managers)
                assert sum(by.values()) == DEVICES == len(fleet(group, receptions, managers))
                assert by["device-exception"] == receptions and by["user-exception"] == managers
    assert count(CALL_CENTRE, RECEPTIONS, MANAGERS)["device-group"] == 297
