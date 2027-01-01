"""Unisphere for PowerMax's one idea: a rank is kept by making somebody else wait."""

from app.engine import ACT_PHASE, CROWDED, PAYDAY, WHAT_IF, answer_ms, serve, simulate
from app.facts import AIM_MS, ARRAY_KIOPS, LONGEST_PAUSE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_array_does_400_on_every_step_with_or_without_ranks():
    assert all(s.ledger.total == ARRAY_KIOPS == 400 for s in _act().values())
    assert sum(serve(*CROWDED, False)) == sum(serve(*CROWDED, True)) == 400


def test_the_figures_of_the_story():
    assert [_rows(k) for k in _act()] == [[120, 80, 60, 140], [90, 60, 250, 0], [120, 80, 200, 0], [240, 80, 80, 0], [20, 10, 60, 310]]


def test_a_higher_rank_never_gives_way_while_a_lower_one_still_can():
    for d in range(20, 401, 20):
        for s in range(20, 201, 20):
            for b in range(20, 601, 20):
                got = serve(d, s, b, True)
                if got[0] < d:
                    assert got[1] <= s / LONGEST_PAUSE + 1 and got[2] <= b / LONGEST_PAUSE + 1
                if got[1] < s:
                    assert got[2] <= b / LONGEST_PAUSE + 1


def test_without_ranks_everybody_gives_up_the_same_share():
    got = serve(*CROWDED, False)
    assert all(abs(g / a - 400 / sum(CROWDED)) < 0.005 for g, a in zip(got, CROWDED))


def test_bronze_waits_at_least_its_floor_and_at_most_five_times_that():
    assert answer_ms("Bronze", 60, 60) == AIM_MS["Bronze"] == 7.2
    assert answer_ms("Bronze", CROWDED[2], 200) == 12 and answer_ms("Bronze", PAYDAY[2], 80) == 30
    assert abs(LONGEST_PAUSE * AIM_MS["Bronze"] - 36) < 1e-9
    for b in (60, 140, 200, 333, 500):
        assert answer_ms("Bronze", b, serve(360, 80, b, True)[2]) <= 36.5


def test_ranks_run_out_of_people_to_hold_back():
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert "too small" in said["5-3-1"] and "too small" not in said["3-3-1"]
