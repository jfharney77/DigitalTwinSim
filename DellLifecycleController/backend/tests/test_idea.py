"""The Lifecycle Controller's one idea: the new part gets the old one's settings, and its old firmware too."""

from app.engine import ACT_PHASE, ALL, WHAT_IF, replace, simulate
from app.facts import CARD_NEWER, CARD_NOTED, CARD_OLDER, RAID_BY_HAND


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _firmware(label):
    return next(r.value for r in _act()[label].readouts if r.label == "firmware on the network card")


def test_forty_settings_on_every_step():
    assert all(s.ledger.total == ALL == 40 for s in _act().values())


def test_the_specs_numbers():
    assert _rows("Everything as it was set") == [40, 0, 0]
    assert _rows("The network card dies, a new one goes in") == [16, 24, 0]
    assert _rows("One restart, and the new card is the old one") == [40, 0, 0]
    assert _rows("The RAID controller is replaced") == [36, 0, 4]
    assert _rows("A person does the last four") == [40, 0, 0]


def test_the_newer_firmware_is_lost_at_the_restart():
    assert _firmware("The network card dies, a new one goes in") == str(CARD_NEWER)
    assert _firmware("One restart, and the new card is the old one") == str(CARD_NOTED)
    assert replace(CARD_NOTED, CARD_NEWER) == (CARD_NOTED, True)


def test_only_upwards_never_goes_down():
    for arrives in (CARD_OLDER, CARD_NOTED, CARD_NEWER):
        runs, _ = replace(CARD_NOTED, arrives, "up")
        assert runs >= arrives and runs >= CARD_NOTED


def test_matching_settings_with_the_firmware_option_off_leaves_factory_values():
    assert replace(CARD_NOTED, CARD_NEWER, "off", "matching") == (CARD_NEWER, False)
    assert replace(CARD_NOTED, CARD_NOTED, "off", "matching") == (CARD_NOTED, True)


def test_without_stock_taking_nothing_happens_by_itself():
    for firmware in ("off", "up", "match"):
        for settings in ("off", "matching", "always"):
            assert replace(CARD_NOTED, CARD_NEWER, firmware, settings, stock=False) == (CARD_NEWER, False)


def test_the_four_things_about_the_disks_are_never_done_by_the_machine():
    raid = [c for c in WHAT_IF.cells if c.key.endswith("-2")]
    assert len(raid) == 9 and all(c.ledger.rows[2].value == RAID_BY_HAND == 4 for c in raid)


def test_one_pair_of_options_keeps_the_new_version_and_the_settings():
    best = [c.key for c in WHAT_IF.cells if c.key.endswith("-0") and "keeps the 3.4" in c.headline and "gets its 24" in c.headline]
    assert best == ["0-2-0", "1-2-0"]
