"""The DA326's one idea: the hub takes its share of the charger before the laptop is asked."""

from app.engine import ACT_PHASE, DELL_FIGURES, SOCKETS, WHAT_IF, known, offered, simulate, split
from app.facts import FULL_SPEED, KEEPS, MOST_ON


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_rows_add_to_the_charger_on_the_desk():
    assert [s.ledger.total for s in _act().values()] == [65, 130, 100, 65, 65]
    assert all(sum(split(c, hub)) == c for c in range(0, 131) for hub in (True, False))


def test_dells_two_figures_come_out_of_the_rule():
    assert offered(130) == 100 == MOST_ON and offered(100) == 85
    assert _rows("A 100 watt charger through the hub") == [85, KEEPS, 0]
    assert _rows("A big charger through the hub") == [100, 15, 15]


def test_the_offer_never_passes_100_watts():
    assert max(offered(c) for c in range(0, 300)) == MOST_ON


def test_the_small_charger_is_enough_alone_and_short_through_the_hub():
    assert offered(65, False) >= FULL_SPEED > offered(65) == 50


def test_unplugging_everything_else_does_not_change_the_offer():
    busy, bare = _act()["The small charger through the hub"], _act()["Unplug everything else"]
    assert [r.value for r in busy.ledger.rows] == [r.value for r in bare.ledger.rows]
    used = lambda s: [k.region_id for k in s.looks if k.region_id in SOCKETS and k.text != "empty"]
    assert len(used(busy)) == 4 and used(bare) == [] == used(_act()["A 100 watt charger through the hub"])


def test_every_figure_that_is_not_dells_says_so():
    for s in _act().values():
        through = any(k.region_id == "controller" and k.tone != "off" for k in s.looks)
        assert (known(int(s.ledger.total), through) in {r.value for r in s.readouts})
    for c in WHAT_IF.cells:
        i, path, _ = (int(n) for n in c.key.split("-"))
        watts = int(WHAT_IF.knobs[0].options[i].split(" ")[0])
        assert ("inferred" in c.headline) == (path == 0 and watts not in DELL_FIGURES)
