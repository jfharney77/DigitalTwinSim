"""The Ready Node's one idea: a second box stores again what the first one already knows."""

from app.engine import ACT_PHASE, book, one_that_grows, ready_nodes, simulate
from app.facts import DATA_DRIVES, DATA_DRIVE_TB, DD6410_TB, HELD_TB, NEW_TB, NODE_TB, PARITY_TB, RAW_TB, UNEXPLAINED_TB


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return tuple(r.value for r in s.ledger.rows)


def test_the_six_steps_read_as_the_spec_has_them():
    assert [_rows(s) for s in _act()] == [(200, 0, 20), (200, 0, 20), (200, 0, 240), (250, 40, 150), (250, 10, 180), (250, 0, 6)]


def test_every_box_adds_up_to_its_own_size():
    for new in range(0, 200, 10):
        for shared in range(0, 40, 5):
            assert all(sum(s) == NODE_TB and min(s) >= 0 for s in ready_nodes(new, shared))
    assert sum(one_that_grows(NEW_TB)[0]) == DD6410_TB


def test_one_box_never_holds_anything_twice():
    for new in range(NODE_TB - HELD_TB + 1):
        stores = ready_nodes(new, 80)
        assert len(stores) == 1 and stores[0][1] == 0
    assert len(ready_nodes(NODE_TB - HELD_TB + 1, 80)) == 2


def test_sorting_the_jobs_creates_no_new_blocks():
    careless, tidy = (_rows(s) for s in _act()[3:5])
    assert careless[0] == tidy[0] == HELD_TB + NEW_TB
    assert careless[1] - tidy[1] == tidy[2] - careless[2] == 30


def test_the_squares_drawn_are_the_terabytes_counted():
    for s in _act():
        stores = [k for k in s.looks if k.cells and (k.region_id.startswith("store") or k.region_id == "grower")]
        drawn = tuple(2 * sum(c.count for k in stores for c in k.cells if c.tone == tone) for tone in ("on", "warn", "off"))
        assert drawn == _rows(s), s.label


def test_the_drives_explain_all_but_25_76_tb():
    assert RAW_TB == DATA_DRIVES * DATA_DRIVE_TB and round(RAW_TB, 2) == 307.2
    assert round(PARITY_TB, 2) == 61.44 and round(UNEXPLAINED_TB, 2) == 25.76
    assert abs(PARITY_TB + NODE_TB + UNEXPLAINED_TB - RAW_TB) < 1e-9


def test_the_book_is_the_sum_of_the_boxes():
    assert book(ready_nodes(50, 40)).total == 2 * NODE_TB
