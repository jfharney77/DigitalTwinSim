"""The contract's one idea: its four hours begin when the fault has been found."""

from app.engine import ACT_PHASE, WHAT_IF, clock, finding, night, simulate
from app.facts import EARLY_VAN_MIN, FOUR_HOURS_MIN, LIMIT_KM, NIGHT_MIN
from app.usecases import USE_CASES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _cells(label, region):
    k = next(k for k in _act()[label].looks if k.region_id == region)
    return [c.tone for c in k.cells for _ in range(c.count)]


def test_the_night_has_720_minutes_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[210, 300, 210], [60, 300, 360], [30, 300, 390], [60, 660, 0], [60, 540, 120]]
    assert all(s.ledger.total == NIGHT_MIN for s in _act().values())


def test_the_four_hours_never_run_while_the_fault_is_unknown():
    for label in ("Four hours that begin at half past one", "The server rings by itself", "The person is there and the part isn't"):
        for hour, contract in zip(_cells(label, "night-strip"), _cells(label, "contract-strip")):
            assert not (hour == "on" and contract == "second")


def test_only_sending_in_parallel_starts_before_the_end_of_the_call():
    assert finding(0, 60) == 60 and finding(0, 60, parallel=True) == EARLY_VAN_MIN
    assert finding(60, 150) == 210 and clock(210) == "01:30"


def test_a_shorter_call_never_changes_the_vans_way():
    assert all(night(finding(0, call))[1] == night(0)[1] for call in (0, 30, 60, 150, 240))
    assert night(60)[1] == FOUR_HOURS_MIN + 60


def test_the_server_that_reports_itself_saves_two_and_a_half_hours():
    a, b = _act()["Four hours that begin at half past one"].ledger.rows, _act()["The server rings by itself"].ledger.rows
    assert b[2].value - a[2].value == 150


def test_no_build_beyond_the_limit_gets_four_hours():
    factory = next(u for u in USE_CASES if u.id == "factory")
    assert "200 km" in factory.title and 200 > LIMIT_KM
    assert {i.option_id for u in USE_CASES for i in u.config if "far" in {j.option_id for j in u.config}}.isdisjoint({"four-hour", "plus"})


def test_a_quick_start_beats_the_dearest_contract_with_a_slow_one():
    by_key = {c.key: c.ledger.rows[2].value for c in WHAT_IF.cells}
    assert by_key["0-1-1"] > by_key["2-2-2"]
