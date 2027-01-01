"""The SR1.2's one idea: light both ways through each fibre makes six links where one filled the bundle."""

from app.engine import ACT_PHASE, SR4, SR12, WHAT_IF, fits, glass, reaches, simulate
from app.facts import FIBRES, PRICE_USD


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_there_are_twelve_fibres_on_every_step():
    assert all(s.ledger.total == FIBRES == 12 for s in _act().values())


def test_the_story_in_numbers():
    assert [_rows(k) for k in _act()] == [[8, 4, 0], [8, 4, 0], [2, 0, 10], [12, 0, 0], [10, 2, 0]]


def test_a_link_takes_two_fibres_or_the_whole_bundle():
    for n in range(1, 7):
        assert glass(SR12, n) == (2 * n, 0, FIBRES - 2 * n)
    assert sum(glass(SR4, 1)[:2]) == FIBRES
    assert (fits(SR4), fits(SR12)) == (1, 6)


def test_two_different_kinds_hold_their_fibres_and_carry_nothing():
    assert glass(SR12, 6, broken=1) == (10, 2, 0)
    s = _act()["The wrong spare"]
    text = {k.region_id: k.text for k in s.looks}
    assert text["port-a6"] == "BiDi" and text["port-b6"] == "SR1.2" and text["links"].startswith("5 links")


def test_no_link_is_longer_than_the_sheet_allows():
    assert reaches(SR12, "OM5", 150) and not reaches(SR12, "OM5", 151)
    assert not reaches(SR4, "OM5", 130) and not reaches(SR4, "OM3", 90) and reaches(SR4, "OM4", 90)
    for c in WHAT_IF.cells:
        if "plan a link" in c.headline:
            assert c.ledger.rows[2].value == FIBRES


def test_what_the_prices_come_to():
    assert 2 * PRICE_USD[SR12] == 3564 and 2 * PRICE_USD[SR4] == 3000
    assert 40 * 2 * (PRICE_USD[SR12] - PRICE_USD[SR4]) == 22_560 and 8 * PRICE_USD[SR12] == 14_256


def test_the_rows_of_the_drawing_are_the_fibres_of_the_ledger():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "fibres").cells
        by = {t: sum(c.count for c in cells if c.tone == t) for t in ("on", "second", "warn", "off")}
        assert [(by["on"] + by["second"]) / 2, by["warn"] / 2, by["off"] / 2] == [r.value for r in s.ledger.rows]
