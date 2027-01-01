"""Replace Member's one idea: a copy made while the disk still runs leaves no hour without protection."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, course, hours, simulate
from app.facts import COPY_HOURS, DISK_TB, LIVES_HOURS, WINDOW_HOURS

ALL = [(card, lives, spare) for card in ("waits", "copies", "back") for lives in (*range(1, 48), None) for spare in (True, False)]


def _act():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_is_the_one_told():
    assert list(_act().values()) == [[36, 0, 12], [12, 0, 36], [43, 5, 0], [33, 3, 12], [38, 10, 0]]
    assert [course(*c)[1] for c in (("waits", 10, True), ("waits", 10, False), ("copies", 10, True), ("copies", 3, True), ("back", 10, True))] == [12, 12, 4, 14.4, 8]


def test_every_course_fills_the_two_days():
    assert all(sum(hours(course(*c)[0])) == WINDOW_HOURS for c in ALL)


def test_a_disk_that_outlives_the_copy_costs_no_hour_of_protection():
    for lives in (*range(1, 48), None):
        bare = hours(course("copies", lives, True)[0])[2]
        assert (bare == 0) == (lives is None or lives >= COPY_HOURS)


def test_without_a_spare_a_copy_never_begins():
    assert all(hours(course(card, lives, False)[0])[1] == 0 for card, lives, _ in ALL)


def test_the_old_disk_is_retired_only_when_the_spare_has_everything():
    for s in simulate():
        reads = {k.region_id: k for k in s.looks}
        if reads["disk-4"].text == "retired":
            assert [(c.tone, c.count) for c in reads["spare"].cells] == [("on", 10)]


def test_a_copy_reads_one_disk():
    assert course("copies", LIVES_HOURS, True)[1] == DISK_TB
    assert next(r for r in ANATOMY.regions if r.id == "hours").grid == [WINDOW_HOURS, 1]
