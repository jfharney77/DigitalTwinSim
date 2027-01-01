"""InsightIQ's one idea: the height of a peak survives the press, and its length doesn't."""

from itertools import product

from app.engine import ACT_PHASE, WHAT_IF, busy_range, press, readings, seconds, simulate
from app.facts import BUSY_ABOVE, ENTRY_S, PEAK, READING_S, READINGS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_the_600_seconds():
    assert [_rows(label) for label in _act()] == [[90, 510, 0], [30, 330, 240], [0, 210, 390], [90, 510, 0], [0, 0, 600]]
    assert READINGS * READING_S == ENTRY_S == 600


def test_the_highest_reading_survives_the_press_unchanged():
    for n, peak in product((1, 3, 10, 18), (15.0, 42.0, 100.0)):
        low, high, mean = press(readings(n, peak))
        assert high == peak and low < mean < high
    assert round(press(readings())[2], 1) == 6.7 and press(readings())[1] == PEAK


def test_the_truth_always_lies_in_the_range():
    for n, peak in product(range(1, READINGS), (15.0, 42.0, 100.0)):
        for left in ("all", "three", "mean", "nothing"):
            fewest, most = busy_range(readings(n, peak), left)
            assert 0 <= fewest <= n <= most <= READINGS


def test_the_edges_of_the_range_can_really_happen():
    # One reading at 42 and nine busy ones, both with the mean and the extremes of the story.
    total = sum(readings())
    one = [42.0, 0.5] + [(total - 42.5) / 18] * 18
    nine = [42.0, 0.5] + [10.1] * 8 + [(total - 42.5 - 80.8) / 10] * 10
    for made, busy in ((one, 1), (nine, 9)):
        assert len(made) == READINGS and abs(sum(made) - total) < 1e-9 and max(made) == 42.0 and min(made) >= 0.5
        assert sum(v > BUSY_ABOVE for v in made) == busy
    assert busy_range(readings(), "three") == (1, 9)


def test_each_loss_makes_the_unknown_larger_or_leaves_it():
    for n, peak in product(range(1, READINGS), (15.0, 42.0, 100.0)):
        unknown = [seconds(readings(n, peak), left)[2] for left in ("all", "three", "mean", "nothing")]
        assert unknown == sorted(unknown)


def test_after_the_press_the_fine_readings_never_come_back():
    for label in list(_act())[1:]:
        assert next(k for k in _act()[label].looks if k.region_id == "fine").text == "thrown away"


def test_a_single_bad_reading_is_the_case_the_three_figures_settle():
    cells = {c.key: c.ledger.rows[2].value for c in WHAT_IF.cells}
    assert cells["0-1-1"] == 0 and cells["1-1-1"] == 240 and cells["1-2-1"] > cells["1-1-1"] > cells["1-0-1"]
