"""The Dell Pro 14's one idea: a worn port costs a module and not a board, and the work stays."""

from app.engine import ACT_PHASE, JOBS, WHAT_IF, job, simulate, undone
from app.facts import ALL_SCREWS, SCREWS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(state, region):
    return next(k for k in state.looks if k.region_id == region)


def test_the_screws_add_to_34_on_every_step():
    assert ALL_SCREWS == sum(SCREWS.values()) == 34
    assert all(s.ledger.total == 34 for s in _act().values())
    assert [s.ledger.rows[0].value for s in _act().values()] == [0, 14, 26, 31, 34, 30]


def test_the_short_cut_leaves_exactly_the_heat_sinks_screws():
    assert _rows("A shorter way, and what it still costs") == [30, 4]
    assert undone(job("usb-module")) - undone(job("usb-module", sink_stays=True)) == SCREWS["heat-sink"] == 4


def test_the_board_is_never_thrown_away_and_the_module_is():
    said = [_look(s, "bin").text for s in _act().values()]
    assert said == ["nothing"] * 4 + ["one module"] * 2
    assert not any("board" in t for t in said)


def test_the_module_comes_after_the_board_and_everything_else():
    order = list(JOBS["usb-module"])
    assert order[-2:] == ["system-board", "usb-module"] and set(order) == set(SCREWS)


def test_solder_differs_by_three_screws_and_by_what_is_replaced():
    assert undone(job("usb-module")) - undone(job("usb-module", soldered=True)) == SCREWS["usb-module"] == 3
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert "31 screws are undone and the whole system board" in said["0-1-0"]
    assert "34 screws are undone and the USB-C module" in said["0-0-0"]


def test_the_ports_are_the_deepest_repair():
    assert all(undone(job(p)) < undone(job("usb-module", sink_stays=True)) for p in JOBS if p != "usb-module")
