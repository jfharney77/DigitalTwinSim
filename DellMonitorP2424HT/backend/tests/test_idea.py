"""The monitor's one idea: the finger has one way out, and it need not end where the picture begins."""

from app.engine import ACT_PHASE, WHAT_IF, felt, simulate
from app.facts import FINGERS, TAPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_five_ways_to_plug_it_in():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[0, 0, 20], [20, 0, 0], [20, 0, 0], [0, 20, 0], [0, 0, 20]]
    assert all(s.ledger.total == TAPS for s in _act().values())


def test_a_tap_is_felt_by_one_computer_at_most():
    for seen in ("pc", "laptop", "tablet"):
        for usb in (None, "pc", "laptop", "tablet"):
            for system in ("windows", "mac", "linux", "android", "ipados"):
                split = felt(seen, usb, system)
                assert sum(split) == TAPS and sorted(split) == [0, 0, TAPS]


def test_changing_the_picture_alone_never_changes_who_feels():
    by_key = {c.key: c for c in WHAT_IF.cells}
    for end in range(len(WHAT_IF.knobs[1].options)):
        assert by_key[f"0-{end}"].ledger == by_key[f"1-{end}"].ledger
    # The computer that feels is the one on the port, whichever one is seen.
    assert felt("pc", "laptop")[1] == felt("laptop", "laptop")[0] == TAPS


def test_hdmi_and_displayport_never_carry_a_tap():
    for s in _act().values():
        assert not [n for n in s.lines if n.source in ("hdmi", "displayport") and n.target != "panel"]
        assert not [n for n in s.lines if n.source == "glass" and n.target != "usb-c"]


def test_every_tap_leaves_by_the_usb_c_port_or_not_at_all():
    for s in _act().values():
        left = [n for n in s.lines if n.source == "glass"]
        assert bool(left) or s.ledger.rows[2].value == TAPS


def test_dells_list_of_systems():
    assert FINGERS == {"windows": 10, "mac": 10, "linux": 3}
