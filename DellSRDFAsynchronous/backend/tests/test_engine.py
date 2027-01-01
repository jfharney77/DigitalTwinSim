"""Setup, then the act, with one ledger that closes on every step of it."""

import app.anatomy
import app.catalog
import app.engine
import app.facts
import app.usecases
from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, COLOURS, WHAT_IF, simulate
from twinkit.oneidea import SETUP
from twinkit.oneidea_checks import assert_colours, assert_trace, assert_what_if
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants


def test_trace_invariants():
    assert_trace_invariants(simulate(), TraceProfile(phases=[SETUP, ACT_PHASE], anatomy=ANATOMY))
    assert_deterministic(simulate)


def test_the_act_keeps_one_ledger_and_every_reading_fits_its_block():
    # MOVING_TOTAL is an engine's written reason for a ledger whose total does move.
    assert_trace(simulate(), ANATOMY, ACT_PHASE, moving_total=getattr(app.engine, "MOVING_TOTAL", ""))


def test_the_ledger_and_the_map_use_one_set_of_colours():
    assert_colours(COLOURS, simulate(), WHAT_IF)


def test_every_what_if_is_answered():
    assert_what_if(WHAT_IF)


def test_the_story_and_the_what_if_agree():
    # The what-if splits the story's "not safe" row in two and stops at the fire, so the two are compared by hand.
    story = {r.label: r.value for r in next(s for s in simulate() if s.label == "The far building opens").ledger.rows}
    answer = {r.label: r.value for r in next(c for c in WHAT_IF.cells if c.key == "0-0-0").ledger.rows}
    assert story["Safe at the far site"] == answer["Safe at the far site"] == 3000
    assert story["Made, and not safe there"] == answer["Arrived in part, and thrown away"] + answer["Never arrived"] == 2000


def test_the_modules_that_make_claims_are_pure():
    for module in (app.anatomy, app.catalog, app.engine, app.facts, app.usecases):
        assert_engine_is_pure(module)
