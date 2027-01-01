"""Data Destruction's one idea: the report proves what was destroyed, and only the company's own list shows what wasn't."""

from app.engine import ACT_PHASE, WHAT_IF, dells_count, fate, open_lines, simulate
from app.facts import DRIVES, NO_NUMBER, NOT_BROUGHT


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return tuple(int(r.value) for r in _act()[label].ledger.rows)


def _text(label, region):
    return next(k.text for k in _act()[label].looks if k.region_id == region)


def test_the_400_comes_from_the_companys_list_on_every_step():
    assert all(s.ledger.total == DRIVES == 400 for s in _act().values())


def test_the_story_in_numbers():
    assert [_rows(k) for k in _act()] == [(0, 0, 400), (197, 3, 200), (390, 7, 3), (390, 7, 3), (392, 7, 1)]


def test_dells_figure_is_what_went_through_the_shredder():
    for label in _act():
        pieces = dells_count(_rows(label))
        assert _text(label, "dell-list") == (f"{pieces} pieces" if pieces else "empty")


def test_nothing_changes_between_the_last_day_and_the_comparison_but_what_is_known():
    a, b = _act()["The table is empty"], _act()["The two lists side by side"]
    assert _rows("The table is empty") == _rows("The two lists side by side")
    assert a.readouts[0] == b.readouts[0] and a.readouts[1].value == "none" and b.readouts[1].value == "3"


def test_ten_lines_stay_open_and_three_of_them_are_missing():
    parts = fate(DRIVES - NOT_BROUGHT, NO_NUMBER)
    assert open_lines(parts) == 10 and DRIVES - dells_count(parts) == 3


def test_without_a_list_the_company_only_ever_reads_dells_figure():
    own = WHAT_IF.knobs[0].options.index("No")
    for c in WHAT_IF.cells:
        if c.key.startswith(f"{own}-"):
            pieces = int(c.ledger.rows[0].value + c.ledger.rows[1].value)
            assert c.headline.startswith(f"Dell's paper says {pieces} pieces, all destroyed.") and c.tone != "good"
