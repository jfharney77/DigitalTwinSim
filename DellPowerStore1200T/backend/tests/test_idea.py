"""The 1200T's one idea: which side gives way is settled beforehand, and that has a hole."""

from itertools import permutations

from app.engine import ACT_PHASE, machines, round_trip_ms, simulate, who_goes_on
from app.facts import KM_BETWEEN, MACHINES, MAX_ROUND_TRIP_MS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_100_machines():
    assert all(s.ledger.total == MACHINES == 100 for s in _act().values())


def test_the_days_read_as_the_rule_says():
    assert [_rows(label) for label in _act()] == [[50, 50, 0], [50, 0, 50], [100, 0, 0], [0, 0, 100], [0, 100, 0], [50, 50, 0]]


def test_the_two_sides_never_both_write_once_they_have_parted():
    for n in range(1, 5):
        for events in permutations(("line", "a", "b", "witness"), n):
            for preferred in "ab":
                for witness in ("none", "third", "a", "b"):
                    writing = who_goes_on(events, preferred, witness)
                    assert len(writing) <= 1 or set(events) == {"witness"}
                    assert not writing & set(events), "a lost array takes writes"


def test_when_the_preferred_side_is_lost_only_a_witness_in_touch_helps():
    assert who_goes_on(["a"], "a", "none") == set()
    assert who_goes_on(["a"], "a", "third") == {"b"}
    assert who_goes_on(["witness", "a"], "a", "third") == who_goes_on(["a"], "a", "a") == who_goes_on(["a"], "a", "none")


def test_the_witness_is_not_asked_after_the_line_has_broken():
    assert who_goes_on(["line"], "a", "third") == {"a"}
    assert who_goes_on(["line", "a"], "a", "third") == set()


def test_on_the_worst_day_a_copy_is_whole_and_nothing_runs():
    s = _act()["The preferred building burns"]
    halves = [c.tone for c in next(k for k in s.looks if k.region_id == "volume").cells for _ in range(c.count)]
    assert halves == ["warn", "second"] and machines(set(), {"b"}, True) == (0, 0, 100)


def test_the_distance_fits_dells_limit_and_800_km_does_not():
    assert round_trip_ms(KM_BETWEEN) == 0.5 <= MAX_ROUND_TRIP_MS < round_trip_ms(800) == 8
