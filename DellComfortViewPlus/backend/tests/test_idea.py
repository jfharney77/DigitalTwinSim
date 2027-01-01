"""ComfortView Plus's one idea: the blue is moved and not turned down, and the certificate measures a share."""

import app.anatomy
import app.catalog
import app.tour
import app.usecases
from app.engine import ACT_PHASE, HILLS, IN_BAND, PANELS, PART, ROWS, category, parts, ratio_of, simulate
from app.facts import BEST, DIMMED, PLUS, YELLOW_LEAVES
from app.leveling import registry


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_a_hundred_parts_are_the_total_on_every_step():
    assert all(s.ledger.total == 100 for s in _act())
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[50, 50, 0], [25, 25, 50], [35, 65, 0], [20, 80, 0], [17.5, 32.5, 50]]


def test_brightness_never_changes_the_ratio():
    for ratio in PANELS.values():
        for left in (1.0, 0.8, 0.5, 0.2):
            assert ratio_of(*parts(ratio, left)[:2]) == ratio


def test_a_better_category_never_has_more_in_the_band_at_the_same_brightness():
    inside = [parts(r)[0] for r in sorted(PANELS.values())]
    assert inside == sorted(inside) and [category(r) for r in (20, 35, 50)] == [1, 2, 3]


def test_the_yellow_setting_never_leaves_the_page_white():
    for s in _act():
        read = {k.region_id: k.text for k in s.looks}
        assert (read["yellow"] == "on") == (read["page"] == "yellowish")


def test_the_dimmed_panel_beats_the_best_one_in_amount():
    assert parts(PLUS, DIMMED)[0] < parts(BEST)[0]


def test_every_drawn_hill_holds_the_parts_of_the_ledger():
    for (panel, yellow, dim), shape in HILLS.items():
        left = (YELLOW_LEAVES if yellow else 1) * (DIMMED if dim else 1)
        inside, beside, _ = parts(PANELS[panel], left)
        assert sum(shape[i] for i in IN_BAND) * PART == inside and (sum(shape) - sum(shape[i] for i in IN_BAND)) * PART == beside
        assert max(shape) <= ROWS and len(shape) == 20


def test_no_statement_about_health_slips_in():
    said = " ".join(t for v in registry().values() for t in v.values()).lower()
    for word in ("eye strain", "sleep", "damage", "protect", "harm", "retina", "fatigue"):
        assert word not in said, word
