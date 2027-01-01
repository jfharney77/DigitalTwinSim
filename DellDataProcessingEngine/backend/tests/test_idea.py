"""The engine's one idea: a shared job lasts as long as its largest piece, until that piece is cut."""

import re

from app.engine import ACT_PHASE, SQUARES, WHAT_IF, lasts, progress, simulate, too_big
from app.facts import BIG, ORDINARY, PORTION_MB, PORTIONS, THRESHOLD_MB, WORKERS


def test_done_in_hand_and_waiting_add_to_299_at_every_second():
    rows = [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]
    assert rows == [[0, 20, 279], [200, 1, 98], [250, 1, 48], [299, 0, 0], [200, 20, 79], [299, 0, 0]]
    for cut in (False, True):
        for t in range(0, 120):
            parts = progress(t, cut)
            assert sum(parts) == PORTIONS == 299 and min(parts) >= 0
    assert progress(9, False) == (180, 20, 99)


def test_no_number_of_workers_gets_below_the_big_piece():
    assert lasts(WORKERS, BIG, False) == 109 and lasts(40, BIG, False) == 104
    assert all(lasts(n, BIG, False) >= BIG for n in range(1, 1000))
    assert lasts(WORKERS, BIG, True) == 15 and lasts(40, BIG, True) == 8


def test_a_piece_is_cut_only_when_it_passes_both_limits():
    # 4 portions are exactly 256 MB, 5 are exactly 5 times the middle size: neither is over both.
    assert [n for n in range(1, 12) if too_big(n)] == [6, 7, 8, 9, 10, 11]
    assert 5 * PORTION_MB > THRESHOLD_MB and not too_big(5)


def test_worked_and_waited_are_workers_times_duration():
    assert WORKERS * 109 - PORTIONS == 1881 and round(100 * 1881 / 2180) == 86
    for c in WHAT_IF.cells:
        w, b, _ = map(int, c.key.split("-"))
        workers, portions = (5, 10, 20, 40, 100)[w], ORDINARY + (1, 5, 10, 25, 100)[b]
        paid, waited = (int(n.replace(",", "")) for n in re.search(r"Of ([\d,]+) worker-seconds ([\d,]+) are", c.headline).groups())
        assert c.ledger.total == portions == paid - waited and paid % workers == 0


def test_the_readers_job_is_finished_when_its_duration_is_over():
    for workers in (5, 10, 20, 40, 100):
        for big in (1, 5, 10, 25, 100):
            for cut in (False, True):
                end = lasts(workers, big, cut)
                assert progress(end, cut, workers, big) == (ORDINARY + big, 0, 0) != progress(end - 1, cut, workers, big)


def test_the_picture_of_the_workers_is_the_schedule():
    end = next(s for s in simulate() if s.label == "The job is finished")
    cells = {}
    for run in next(k for k in end.looks if k.region_id == "workers").cells:
        cells[run.tone] = cells.get(run.tone, 0) + run.count
    assert cells == {"on": WORKERS, "warn": (WORKERS - 1) * (SQUARES - 1), "second": SQUARES - 1}
    assert ORDINARY + 1 == 200
