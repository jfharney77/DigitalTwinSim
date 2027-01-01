"""Capacity expansion's one idea: to use one more disk, everything on the others is laid down again."""

from app.engine import ACT_PHASE, FILES_TB, SQUARE, TB_AN_HOUR, can_begin, drawn, finished, hours, simulate, under_way


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_sixteen_terabytes_are_the_total_on_every_step():
    assert all(s.ledger.total == 16 for s in _act())
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[8, 4, 0, 4], [8, 4, 0, 4], [8, 3.33, 0, 4.67], [8, 4, 0, 4], [8, 4, 4, 0]]


def test_no_file_is_ever_missing():
    for tenth in range(11):
        files, protection, free, out = under_way(tenth / 10)
        assert files == FILES_TB and free == 0 and min(protection, out) > 0


def test_the_drawn_stripes_hold_what_the_ledger_says():
    for done, free, parts in ((0, None, under_way(0)), (0.5, None, under_way(0.5)), (1, False, finished(False)), (1, True, finished(True))):
        squares = [t for disk in drawn(done, free) for t in disk]
        assert [round(squares.count(t) * SQUARE, 2) for t in ("on", "second", "good", "off")] == [round(v, 2) for v in parts]


def test_every_row_has_one_square_of_protection():
    for done, free in ((0, None), (0.5, None), (1, True)):
        for row in zip(*drawn(done, free)):
            assert row.count("second") == (0 if set(row) == {"off"} else 1)


def test_the_fast_memory_is_off_for_as_long_as_stripes_are_carried():
    for s in _act():
        read = {k.region_id: k.text for k in s.looks}
        assert ("carried" in read["carrier"]) == (read["fast-memory"] == "off for writing") == (read["repair"] == "has to wait")


def test_it_never_begins_where_it_cannot():
    assert can_begin("RAID 5") and not can_begin("RAID 50") and not can_begin("RAID 60") and not can_begin("RAID 5", arrays_on_the_disks=2)


def test_the_time_is_the_forum_users_pace():
    assert round(TB_AN_HOUR, 3) == 0.1 and hours(FILES_TB) == 80 and hours(28) == 280
