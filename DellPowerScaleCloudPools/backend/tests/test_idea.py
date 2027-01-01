"""CloudPools' one idea: the content moves, or is lost, and the folder never shows it."""

from app.engine import ACT_PHASE, WHAT_IF, may_archive, names, simulate, where
from app.facts import FILM_GB, FILMS, IDLE_DAYS, OLD_FILMS, PIECES_PER_FILM, SLIPS_MB, TOTAL_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_folder_shows_ten_thousand_names_whatever_happens():
    assert all({r.label: r.value for r in s.readouts}["names in the folder"] == "10,000" for s in _act().values())
    assert all(names(sent, back) == FILMS for sent in range(0, FILMS + 1, 500) for back in range(0, FILMS + 1, 500))
    assert all("10,000 names" in c.headline for c in WHAT_IF.cells)


def test_the_content_adds_up_to_100_tb_everywhere():
    for sent in range(0, FILMS + 1, 500):
        for back in range(0, FILMS + 1, 500):
            for open_ in (True, False):
                assert sum(where(sent, back, open_)) == TOTAL_TB == 100


def test_the_story_in_terabytes():
    assert [list(map(int, (r.value for r in s.ledger.rows))) for s in _act().values()] == [
        [100, 0, 0], [20, 80, 0], [20, 80, 0], [30, 70, 0], [30, 0, 70], [30, 0, 70]]


def test_reading_a_film_moves_nothing_and_only_a_recall_does():
    assert _rows("Somebody watches an old film") == _rows("Four fifths leave, and the folder stays the same")
    assert _rows("A thousand films come home for good") != _rows("Somebody watches an old film")


def test_small_files_and_young_files_never_leave():
    assert not may_archive(31.9, 10 * IDLE_DAYS) and not may_archive(FILM_GB * 1_000_000, IDLE_DAYS - 1)
    assert may_archive(32, IDLE_DAYS)


def test_slips_and_pieces():
    assert PIECES_PER_FILM == 5000 and SLIPS_MB == 64 and OLD_FILMS == 8000


def test_the_loss_doesn_t_show_on_the_shelf_or_in_the_folder():
    before, after = _act()["A thousand films come home for good"], _act()["A contract is ended that nobody claimed"]
    for rid in ("folder", "cluster"):
        assert [k for k in before.looks if k.region_id == rid] == [k for k in after.looks if k.region_id == rid]
