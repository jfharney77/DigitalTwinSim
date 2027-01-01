"""SafeData with Absolute's one idea: the program grows back, if the part in the firmware was ever woken."""

from app.engine import ACT_PHASE, NEW, WHAT_IF, count, fate, first_start, simulate, start, wipe
from app.facts import LAPTOPS, ONLINE, STOLEN


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_laptops_add_to_100_on_every_step():
    assert all(sum(r) == LAPTOPS == 100 for r in _rows().values())


def test_the_counts_of_each_step():
    rows = _rows()
    assert rows["Handed out, and heard from once"] == [100, 0, 0]
    assert rows["Five are stolen and wiped"] == [95, 5, 0]
    assert rows["It grows back"] == rows["Started once before the shelf"] == [99, 1, 0]
    assert rows["Stolen while still in the box"] == [95, 0, 5]


def test_no_laptop_comes_back_that_was_never_woken():
    for online in (False, True):
        assert fate(start(wipe(NEW), online)) == "lost"
    assert all(count(n, n, woken=False) == (100 - n, 0, n) for n in range(0, 101, 10))


def test_wiping_the_disk_changes_nothing_in_the_firmware():
    used = first_start(NEW)
    assert wipe(used).woken and not wipe(used).program and not wipe(NEW).woken


def test_a_laptop_that_never_goes_online_stays_silent():
    assert fate(start(wipe(first_start(NEW)), online=False)) == "silent"
    assert count(STOLEN, 0, woken=True) == (95, 5, 0) and count(STOLEN, ONLINE, woken=True) == (99, 1, 0)


def test_the_entry_says_enabled_while_the_part_sleeps():
    looks = {k.region_id: k.text for k in next(s for s in simulate() if s.label == "Stolen while still in the box").looks}
    assert looks["bios-setting"] == "enabled" and looks["seed"] == "asleep"


def test_the_panel_never_loses_a_woken_laptop():
    for c in WHAT_IF.cells:
        lost = c.ledger.rows[2].value
        assert (lost > 0) == c.key.startswith("1-")
