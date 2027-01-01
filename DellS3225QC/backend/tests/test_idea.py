"""The S3225QC's one idea: the sound is aimed at one head and goes where it goes."""

from app.engine import ACT_PHASE, COLS, ROWS, WHAT_IF, air, ears, separation, simulate, squares
from app.facts import AIMED_DB, BEST_TO_CM, FADES_TO_CM, PLAIN_DB, SAFE_OFF_CM


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _says(label, region):
    return next(k.text for k in _act()[label].looks if k.region_id == region)


def test_two_ears_share_one_sound():
    assert all(s.ledger.total == 100 for s in _act().values())
    assert all(sum(ears(db / 10)) == 100 for db in range(0, 300))


def test_the_spot_is_lost_with_the_sensor_covered_and_comes_back():
    plain = _rows("Spatial Audio is off")
    assert _rows("Lean over with a hand on the sensor") == plain == [58, 42]
    assert _rows("The hand is gone, and the spot comes to you") == _rows("Switched on, and you sit still") == [91, 9]


def test_covered_the_place_decides_and_uncovered_only_the_distance():
    said = {c.key: [r.value for r in c.ledger.rows] for c in WHAT_IF.cells}
    offs, distances = len(WHAT_IF.knobs[0].options), len(WHAT_IF.knobs[1].options)
    for d in range(distances):
        assert len({tuple(said[f"{o}-{d}-1"]) for o in range(offs)}) == 1
    assert len({tuple(said[f"{o}-1-0"]) for o in range(offs)}) > 2


def test_the_effect_holds_to_1_20_and_is_gone_at_1_50():
    assert separation(True, 0, BEST_TO_CM) == AIMED_DB == separation(True, SAFE_OFF_CM, 100)
    assert PLAIN_DB < separation(True, 0, 140) < AIMED_DB
    assert separation(True, 0, FADES_TO_CM) == separation(True, 0, 300) == PLAIN_DB


def test_the_friend_hears_a_plain_monitor_while_you_do_not():
    last = "A friend pulls up a chair"
    assert _rows(last) == _rows("Spatial Audio is off")
    assert (_says(last, "your-left"), _says(last, "friend-left")) == ("91%", "58%")


def test_there_is_never_more_than_one_spot_on_the_map():
    for s in _act().values():
        field = next(k for k in s.looks if k.region_id == "air")
        aimed = sum(c.count for c in field.cells if c.tone in ("on", "good", "warn"))
        assert aimed in (0, 4) and sum(c.count for c in field.cells) == COLS * ROWS


def test_a_head_is_drawn_where_it_sits():
    # 1 m from the screen is the line between the third and fourth row of 10 cm, and 20 cm is two squares.
    assert squares(0, 100) == [2 * COLS + 9, 2 * COLS + 10, 3 * COLS + 9, 3 * COLS + 10]
    assert squares(-20, 100) == [i - 2 for i in squares(0, 100)]
    assert sum(n for t, n in air((0, 100), [((-20, 100), "second")]) if t == "on") == 4
