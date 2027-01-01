"""SmartFabric Services' one idea: nearly everything by itself, and the last bit not at all."""

from app.engine import ACT_PHASE, settings, simulate
from app.facts import ODD, SELF_PERCENT, SETTINGS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _typed_today(label):
    return _act()[label].readouts[0].value


def test_every_step_accounts_for_500_settings():
    assert all(s.ledger.total == SETTINGS == 500 for s in _act().values())
    for odd in range(0, 600, 7):
        for own in (False, True):
            parts = settings("fabric", odd, own)
            assert sum(parts) == SETTINGS and min(parts) >= 0


def test_the_counts_of_the_act():
    assert _rows("Set up by hand") == [0, 500, 0]
    assert _rows("The same rack sets itself up") == [495, 5, 0]
    assert _rows("A server is replaced, and nobody types") == [495, 5, 0]
    assert _rows("An old device wants something else") == [490, 5, 5]
    assert _rows("Back to ordinary mode") == [0, 500, 0]
    assert _rows("A small switch of its own") == [490, 10, 0]


def test_the_switches_make_99_of_100():
    assert settings("fabric")[0] == SETTINGS * SELF_PERCENT / 100


def test_replacing_a_server_needs_no_typing():
    assert _typed_today("A server is replaced, and nobody types") == "0"
    assert _rows("A server is replaced, and nobody types") == _rows("The same rack sets itself up")
    assert "person" not in {n.source for n in _act()["A server is replaced, and nobody types"].lines}


def test_an_unforeseen_setting_cannot_be_made_while_the_mode_is_on():
    assert settings("fabric", ODD)[2] == ODD and settings("ordinary", ODD)[2] == settings("fabric", ODD, True)[2] == 0


def test_after_the_lever_nothing_the_switches_made_is_left():
    assert _rows("Back to ordinary mode")[0] == 0 and _typed_today("Back to ordinary mode") == "500"


def test_a_small_switch_costs_five_and_the_lever_five_hundred():
    assert _typed_today("A small switch of its own") == str(ODD)
