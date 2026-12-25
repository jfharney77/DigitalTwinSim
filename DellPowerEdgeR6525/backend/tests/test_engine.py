"""The shared power-on, then this machine's act (twinkit/poweredge_checks.py)."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, simulate
from app.machine import C
from twinkit.poweredge import POWERON_PHASES
from twinkit.poweredge_checks import assert_ledgers_close, assert_poweron_then_act
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants


def test_trace_invariants():
    assert_trace_invariants(simulate(), TraceProfile(phases=[*POWERON_PHASES, ACT_PHASE], anatomy=ANATOMY))
    assert_deterministic(simulate)


def test_the_power_on_is_followed_by_the_act():
    assert_poweron_then_act(simulate(), C, ACT_PHASE)


def test_every_ledger_adds_up():
    assert_ledgers_close(simulate())


def test_the_modules_that_make_claims_are_pure():
    import app.anatomy, app.catalog, app.engine, app.machine, app.usecases, app.viz

    for module in (app.anatomy, app.catalog, app.engine, app.machine, app.usecases, app.viz):
        assert_engine_is_pure(module)


def test_every_step_reads_differently_at_levels_one_and_five():
    from app.leveling import leveled_all

    novice, expert = leveled_all(simulate(), 1), leveled_all(simulate(), 5)
    assert all(a.description != b.description for a, b in zip(novice, expert))
