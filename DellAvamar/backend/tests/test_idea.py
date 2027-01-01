"""The one idea: a full copy goes out as a few new pieces and comes back whole."""

from app.engine import ACT_PHASE, WHAT_IF, line_hours, night, restore, server_hours, simulate
from app.facts import SERVER_GB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_the_whole_server():
    assert all(s.ledger.total == SERVER_GB == 1000 for s in _act().values())


def test_the_nights_in_order():
    assert _rows("The first night: most of it travels") == [0, 300, 700]
    assert _rows("The second night: do you know this one?") == [980, 18, 2]
    assert _rows("A film that headquarters already has") == [979, 19, 2]
    assert _rows("The night after: all read, nothing sent") == [0, 1000, 0]


def test_an_unchanged_file_is_never_read_while_the_list_exists():
    assert all(night(changed, 0)[0] == SERVER_GB - changed for changed in range(0, 1001, 50))
    assert night(20, 2, lists=False)[0] == 0


def test_the_hours_on_the_line():
    assert round(line_hours(2) * 60) == 3 and line_hours(700) == 17.5 and line_hours(1000) == 25
    assert round(server_hours(20) * 60) == 42 and server_hours(1000) == 10.5


def test_a_restore_always_moves_the_whole_server():
    assert restore() == (0, 0, SERVER_GB) and _rows("The server burns down, and all of it comes back") == [0, 0, 1000]
    assert all(c.ledger.rows[2].value == SERVER_GB for c in WHAT_IF.cells if c.key.startswith("1-"))


def test_the_squares_add_up_to_the_server():
    for s in _act().values():
        assert sum(c.count for c in next(k for k in s.looks if k.region_id == "server").cells) == 200
