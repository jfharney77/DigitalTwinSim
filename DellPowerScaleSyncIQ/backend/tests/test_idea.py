"""SyncIQ's one idea: it makes the far folder equal, and copies a deletion made by mistake as well."""

from app.engine import ACT_PHASE, COPY, EQUAL, places, simulate, wait_for_run
from app.facts import CHECK_S, FILES, FILES_PER_SQUARE, SLIP_FILES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_files_are_counted_on_every_step():
    assert all(s.ledger.total == FILES == 10_000 for s in _act().values())


def test_the_story_in_numbers():
    assert [_rows(k) for k in _act()] == [[0, 10_000, 0], [10_000, 0, 0], [9_600, 400, 0], [9_600, 0, 400], [0, 9_600, 400], [9_600, 400, 0]]


def test_equal_means_gone_at_the_next_run_and_not_before():
    for every in (CHECK_S / 60, 15, 60, 240, 1440):
        wait = wait_for_run(every)
        assert 0 < wait <= every
        assert places(wait - 0.001, every, EQUAL)[2] == 0 and places(wait, every, EQUAL)[2] == SLIP_FILES


def test_the_slip_at_ten_past_nine_leaves_fifty_minutes():
    assert wait_for_run(60) == 50


def test_a_copy_rule_and_kept_snapshots_never_lose_the_files():
    for after in (0, 10, 100, 10_000):
        assert places(after, 60, COPY)[2] == 0 and places(after, 60, EQUAL, pictures=True)[2] == 0


def test_only_the_rule_writes_to_the_far_copy_until_the_disaster():
    for label, s in _act().items():
        who = next(k.text for k in s.looks if k.region_id == "who-writes")
        assert who == ("everybody" if label == "The first building loses its power" else "only the rule")


def test_the_squares_show_what_the_ledger_says():
    s = _act()["The next run makes both sides equal"]
    for folder in ("home", "far"):
        cells = next(k for k in s.looks if k.region_id == folder).cells
        assert sum(c.count for c in cells) * FILES_PER_SQUARE == FILES
        assert sum(c.count for c in cells if c.tone == "off") * FILES_PER_SQUARE == s.ledger.rows[2].value


def test_a_square_has_the_colour_of_where_its_file_is():
    for label, s in _act().items():
        cells = {k.region_id: k.cells for k in s.looks if k.region_id in ("home", "far")}
        count = {t: [sum(c.count for c in cells[f] if c.tone == t) * FILES_PER_SQUARE for f in ("home", "far")] for t in ("on", "second")}
        both, one, _ = _rows(label)
        assert count["on"] == [both, both], label
        # In the last step the 400 are in the older snapshots, which have no squares.
        assert sum(count["second"]) == (0 if label.endswith("snapshots kept") else one), label
