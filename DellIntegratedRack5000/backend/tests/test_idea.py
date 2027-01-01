"""The IR5000's one idea: the usual width costs height, and takes everything else you own."""

from app.anatomy import ANATOMY, MM
from app.engine import ACT_PHASE, cards, fill, simulate
from app.facts import AIR_MM, AIR_UNITS, UNITS, WATER_MM, WATER_UNITS, WIDE_MM, WIDE_UNITS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_48_units():
    assert all(s.ledger.total == UNITS == 48 for s in _act().values())
    for kind in (WATER_UNITS, AIR_UNITS):
        for n in range(15):
            for rest in range(50):
                fit, ai, other, empty = fill(kind, n, rest)
                assert ai + other + empty == UNITS and min(fit, other, empty) >= 0 and ai == fit * kind


def test_the_counts_of_the_act():
    assert _rows("Nine graphics servers go in") == [36, 0, 12]
    assert _rows("Switches and the cooling unit follow") == [36, 9, 3]
    assert _rows("AI and everyday machines in one rack") == [16, 30, 2]
    assert _rows("The newer cards come in tall boxes") == [40, 6, 2]
    assert _rows("Years later the rack stays") == [0, 46, 2]


def test_cards_follow_from_the_servers():
    assert cards(9) == 72 and cards(fill(WATER_UNITS, 12, 0)[0]) == 96
    for s in _act().values():
        units = AIR_UNITS if "tall boxes" in s.label else WATER_UNITS
        assert s.readouts[0].value == str(s.ledger.rows[0].value // units * 8).removesuffix(".0")


def test_other_machines_always_fit_while_units_are_free():
    for n in range(13):
        free = UNITS - fill(WATER_UNITS, n, 0)[1]
        assert fill(WATER_UNITS, n, free)[2:] == (free, 0)


def test_the_same_32_cards_cost_40_units_16_or_12():
    assert (4 * AIR_UNITS, 4 * WATER_UNITS, 4 * WIDE_UNITS) == (40, 16, 12)
    assert round(1 - WIDE_MM / WATER_MM, 2) == 0.19


def test_the_flat_server_never_enters_this_rack():
    for s in simulate():
        assert not any(n.source == "flat-server" and n.target == "rack" for n in s.lines)


def test_the_three_servers_are_drawn_to_one_scale():
    by = {r.id: r.h for r in ANATOMY.regions}
    for rid, mm in (("water-server", WATER_MM), ("air-server", AIR_MM), ("flat-server", WIDE_MM)):
        assert abs(by[rid] - mm / MM) < 0.01
