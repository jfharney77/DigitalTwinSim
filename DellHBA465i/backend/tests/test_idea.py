"""The HBA465i's one idea: it does nothing, and what lies above it decides whether that is right."""

from app.engine import ACT_PHASE, TOTAL_TB, book_of, disks_seen, simulate
from app.facts import DISK_TB, DISKS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_servers_64_tb_are_the_total_on_every_step():
    assert all(s.ledger.total == TOTAL_TB == 64 for s in _act().values())
    assert all(sum(book_of(c, a, n)) == TOTAL_TB and min(book_of(c, a, n)) >= 0 for c in ("raid", "hba") for a in ("nothing", "software") for n in range(DISKS + 1))


def test_the_three_pictures():
    assert _rows("A controller that takes care") == [56, 0, 4, 4]
    assert _rows("A counter without a clerk") == [0, 64, 0, 0]
    assert _rows("The same disk dies") == [0, 60, 0, 4]
    assert _rows("The same nothing, and now it is right") == [32, 0, 28, 4]


def test_the_card_reads_the_same_whatever_lies_above_it():
    said = {s.label: next(k.text for k in s.looks if k.region_id.startswith("card-")) for s in _act().values()}
    assert said["The same disk dies"] == said["The same nothing, and now it is right"] == "does nothing"


def test_behind_the_hba_the_server_sees_the_disks_that_are_there():
    assert all(disks_seen("hba", n) == DISKS - n for n in range(4)) and all(disks_seen("raid", n) == 1 for n in range(4))


def test_without_software_every_dead_disk_costs_its_own_files_and_no_more():
    assert all(book_of("hba", "nothing", n)[2:] == (0, n * DISK_TB) for n in range(DISKS + 1))
    assert [book_of("raid", "nothing", n)[1] for n in range(4)] == [0, 0, 56, 0] and book_of("raid", "nothing", 3)[3] == TOTAL_TB


def test_a_new_card_changes_nothing_and_raid_below_the_software_costs_room():
    after, before = _rows("The card itself dies"), _rows("The same nothing, and now it is right")
    assert after == [32, 0, 32, 0] and after[0] == before[0]
    assert all(book_of("hba", "software", n)[0] - book_of("raid", "software", n)[0] == 4 for n in range(4))
