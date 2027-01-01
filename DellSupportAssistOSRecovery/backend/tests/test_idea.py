"""SupportAssist OS Recovery's one idea: a helper on the drive dies with the drive, so another has to come from outside."""

from app.engine import ACT_PHASE, WHAT_IF, _FAULTS, outcome, simulate
from app.facts import EMPTY_DRIVE, OTHER, PCS, REPAIRABLE, ROOM_TOO, WINDOWS_ONLY


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_the_whole_hundred():
    assert [_rows(label) for label in _act()] == [[55, 0, 45], [65, 15, 20], [65, 27, 8], [55, 0, 45], [45, 47, 8]]
    assert PCS == 100 and all(sum(f[1][:2]) + sum(f[1][3:]) == PCS for f in _FAULTS)


def test_without_a_network_no_pc_gets_more_than_its_own_drive_can_give():
    assert _rows("The same hundred without internet") == _rows("The helper from the room next door")
    for c in WHAT_IF.cells:
        faults, net, _ = map(int, c.key.split("-"))
        if net:
            assert c.ledger.rows[0].value + c.ledger.rows[1].value == _FAULTS[faults][1][0]


def test_a_reset_pc_never_counts_as_one_with_its_files():
    for lost in range(WINDOWS_ONLY + REPAIRABLE + 1):
        with_files, without, dead = outcome(WINDOWS_ONLY, ROOM_TOO, REPAIRABLE, EMPTY_DRIVE, OTHER, fetch=True, keys_lost=lost)
        assert with_files == WINDOWS_ONLY + REPAIRABLE - lost
        assert without == ROOM_TOO - REPAIRABLE + EMPTY_DRIVE + lost and dead == OTHER


def test_no_download_mends_dead_hardware():
    assert min(c.ledger.rows[2].value for c in WHAT_IF.cells) == OTHER


def test_the_helper_comes_from_dell_only_when_the_room_is_no_use_and_the_line_works():
    for s in _act().values():
        reads = {k.region_id: k.text for k in s.looks}
        from_dell = any(n.source == "dell" for n in s.lines)
        assert from_dell == (reads["room"] != "ready" and reads["network"] == "connected")
