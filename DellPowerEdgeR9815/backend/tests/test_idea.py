"""The R9815's one idea: big memory or fast memory, and the work decides which is quicker."""

import pytest

from app.engine import ACT_PHASE, capacity_tb, crossover_tb, pass_seconds, peak_gbps, simulate
from app.facts import BIG_GB, BIG_MTS, DATA_TB, DRIVES_GBPS, FAST_GB, FAST_MTS, OFTEN_TB
from app.usecases import USE_CASES

BIG = capacity_tb(BIG_GB), peak_gbps(BIG_MTS)
FAST = capacity_tb(FAST_GB), peak_gbps(FAST_MTS)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_memory_and_drives_hold_the_whole_job_on_every_step():
    assert all(s.ledger.total == DATA_TB == 3 for s in _act().values())


def test_capacity_and_speed_are_dells_figures():
    assert BIG == (4, 1024) and FAST == (2, 1638.4)
    assert FAST[1] / BIG[1] == pytest.approx(1.6)


def test_the_seconds_shown_are_size_over_speed():
    want = {"Sixteen big modules": (3, BIG), "Sixteen fast modules, same job": (3, FAST), "Another job, on the fast ones": (OFTEN_TB, FAST),
            "That job on the big ones": (OFTEN_TB, BIG)}
    shown = {k: _act()[k].readouts[0].value for k in want}
    assert shown == {k: f"{pass_seconds(w, *m):.1f} s" for k, (w, m) in want.items()}
    assert list(shown.values()) == ["2.9 s", "11.2 s", "0.9 s", "1.5 s"]


def test_the_two_kinds_swap_places_just_above_two_terabytes():
    turn = crossover_tb()
    assert 2 < turn < 2.1
    assert pass_seconds(turn, *FAST) == pytest.approx(pass_seconds(turn, *BIG))
    assert pass_seconds(turn - 0.01, *FAST) < pass_seconds(turn - 0.01, *BIG)
    assert pass_seconds(turn + 0.01, *FAST) > pass_seconds(turn + 0.01, *BIG)


def test_no_step_and_no_build_has_both_kinds():
    for s in _act().values():
        tones = {c.tone for k in s.looks if k.region_id.startswith("slots") for c in k.cells}
        assert len(tones) == 1
    for u in USE_CASES:
        assert len([i for i in u.config if i.category_id == "module-kind"]) == 1


def test_the_builds_quote_the_engine():
    out = {u.id: dict((o.label, o.value) for o in u.outcomes) for u in USE_CASES}
    assert out["weather"] == {"One pass, fast modules": f"{pass_seconds(1, *FAST):.2f} s", "One pass, big modules": f"{pass_seconds(1, *BIG):.2f} s"}
    assert out["database"]["One pass, fast modules"] == f"{pass_seconds(3, *FAST):.1f} s"
    assert round(FAST[1] / DRIVES_GBPS) == 16
