"""PowerPath's one idea: a path that fails one time in a hundred is better not used."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, WHAT_IF, is_benched, loads, met, screens_held_up, simulate
from app.facts import LIMIT, PATHS, REQUESTS, WORN_CABLE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _cable(label, n):
    return next(k for k in _act()[label].looks if k.region_id == f"cable-{n}")


def test_every_step_accounts_for_36000_requests():
    assert all(s.ledger.total == REQUESTS == 36_000 for s in _act().values())


def test_so_does_every_answer_under_the_map():
    assert all(c.ledger.total == REQUESTS for c in WHAT_IF.cells)


def test_the_five_steps_read_as_the_arithmetic_says():
    assert [_rows(label) for label in _act()] == [[36_000, 0, 0], [27_000, 8_910, 90], [36_000, 0, 0], [24_000, 11_996, 4], [27_000, 8_910, 90]]


def test_a_path_is_benched_exactly_when_it_is_under_the_limit():
    for per_failure in (2, 100, 999, 1000, 1001, 3000):
        assert is_benched(per_failure, LIMIT) is (per_failure < LIMIT)
    assert not is_benched(None, LIMIT) and not is_benched(2, 0)


def test_a_benched_path_carries_nothing_and_is_still_drawn_as_connected():
    s = _act()["PowerPath benches the path"]
    assert _cable(s.label, 3).text == "0"
    own = [n for n in s.lines if "cable-3" in (n.source, n.target)]
    assert len(own) == 2 and not any(n.moving for n in own)


def test_the_first_and_third_step_differ_only_in_what_each_path_carries():
    assert _rows("Four clean paths") == _rows("PowerPath benches the path")
    assert (_cable("Four clean paths", 1).text, _cable("PowerPath benches the path", 1).text) == ("9,000", "12,000")


def test_no_split_of_the_load_beats_leaving_the_bad_path_out():
    faults = [WORN_CABLE, *[None] * (PATHS - 1)]
    assert met(faults, [True, False, False, False])[2] == 0 < met(faults, [False] * 4)[2]
    assert sum(loads(faults, [True, False, False, False])) == REQUESTS


def test_about_22_screens_in_100_wait():
    assert screens_held_up(90) == 22 and screens_held_up(0) == 0


def test_every_path_has_a_cable_and_a_port_of_its_own():
    ids = {r.id for r in ANATOMY.regions}
    assert {f"{part}-{n}" for part in ("count", "cable", "port") for n in range(1, PATHS + 1)} <= ids
