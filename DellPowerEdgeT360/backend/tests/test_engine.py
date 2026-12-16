"""The T360's claims, asserted over the whole trace and Dell's tables."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CATEGORIES,
    CONTINUOUS_AMPS,
    KV_BELS,
    build_rows,
    card_needs_fan,
    card_verdict,
    power_ratio,
    rooms_ruled_out,
    simulate,
    supply_at_outlet,
    supply_rows,
)
from app.matrix import MATRIX
from twinkit.acoustic_categories import (
    CATEGORY_LIMITS,
    category_for_pair,
    margins,
    upper_limit_category,
)
from twinkit.restrictions import NOT_SUPPORTED, build_verdict
from twinkit.testing import (
    TraceProfile,
    assert_derate,
    assert_deterministic,
    assert_engine_is_pure,
    assert_matrix_sourced,
    assert_trace_invariants,
)

PHASES = ["unbox", "quiet", "volume", "storage", "card", "cap", "supply", "decide"]
ROWS = {r.id: r for r in build_rows()}
SUPPLIES = {r.name: r for r in supply_rows()}


def _phase(phase):
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine
    import app.matrix

    assert_engine_is_pure(app.engine)
    assert_engine_is_pure(app.matrix)


# The six rows of DCI-197's table, and the capped build.
@pytest.mark.parametrize("bid, idle, op, category, ruled", [
    ("quietest", 3.6, 3.8, 1, 0),
    ("entry", 3.6, 3.8, 1, 0),
    ("volume", 3.8, 3.8, 1, 0),
    ("volume-plus", 4.7, 4.8, 1, 0),
    ("max-storage", 3.5, 4.7, 1, 0),
    ("gpu-capped", 5.4, 5.9, 4, 3),
    ("gpu", 5.4, 7.5, 5, 4),
])
def test_the_builds(bid, idle, op, category, ruled):
    row = ROWS[bid]
    assert (row.idle_bels, row.operating_bels) == (idle, op)
    assert (row.category, row.rooms_ruled_out) == (category, ruled)


def test_the_function_reproduces_the_two_categories_dell_states():
    """Table 26: 7.5 bels is Category 5, 5.9 with capping is Category 4."""
    assert category_for_pair(ROWS["gpu"].idle_bels, 7.5) == 5
    assert category_for_pair(ROWS["gpu-capped"].idle_bels, 5.9) == 4


def test_the_categories_are_the_shared_copy():
    assert [(c.category, c.idle_max_bels, c.operating_max_bels) for c in CATEGORIES] == [
        (l.category, l.idle_max_bels, l.operating_max_bels) for l in CATEGORY_LIMITS
    ]


def test_only_the_card_builds_leave_the_office():
    assert {bid for bid, r in ROWS.items() if r.category > 1} == {"gpu", "gpu-capped"}
    assert max(ROWS.values(), key=lambda r: r.operating_bels).id == "gpu"


def test_the_sound_power_ratios():
    assert round(power_ratio(7.5, 4.7)) == 631
    assert round(power_ratio(7.5, 5.9)) == 40


def test_the_card_and_the_build_before_it_differ_in_card_and_drives_only():
    a, b = ROWS["max-storage"], ROWS["gpu"]
    assert (a.processor, a.memory, a.supply) == (b.processor, b.memory, b.supply)
    assert a.drives != b.drives
    assert b.cards == a.cards + ", NVIDIA A2 60 W"


def test_rooms_ruled_out_is_category_minus_one_on_every_step():
    for s in simulate():
        assert s.rooms_ruled_out == rooms_ruled_out(s.acoustic_category)
        assert len(s.ruled_out_rooms) == s.rooms_ruled_out
        if s.operating_bels is None:
            assert s.acoustic_category == 0
        else:
            assert s.acoustic_category == category_for_pair(s.idle_bels, s.operating_bels)
    assert [s.rooms_ruled_out for s in simulate()] == [0, 0, 0, 0, 4, 3, 3, 0]


def test_the_socket_ledger_closes_and_every_figure_names_a_table():
    for s in simulate():
        assert s.supply_max_amps + s.socket_headroom_amps == pytest.approx(CONTINUOUS_AMPS)
        assert s.socket_headroom_amps > 0
        assert s.tables, s.phase
    assert _phase("quiet").supply_max_amps == 6.5
    assert _phase("card").supply_max_amps == 7.1


def test_700_watts_is_refused_at_120_volts_and_runs_at_230():
    ok, why = supply_at_outlet("700 W", 120)
    assert not ok and "no 100-120 V rating" in why
    assert supply_at_outlet("700 W", 230)[0]
    assert not SUPPLIES["700 W"].office_outlet and SUPPLIES["700 W"].low_line_watts is None
    assert SUPPLIES["450 W"].office_outlet and SUPPLIES["600 W"].office_outlet
    step = _phase("supply")
    assert step.refused == why and step.supply.startswith("600 W")


def test_the_card_needs_the_fan_and_shroud():
    assert card_needs_fan() and card_verdict("A2") == "fan:HPR PCI"
    for s in simulate():
        assert s.card_fan_fitted == (s.card_watts > 0)
        assert ("fan-card" in s.active_regions) == (s.card_watts > 0 and s.phase in ("card", "cap"))


@pytest.mark.parametrize("cls", ["A3", "A4"])
def test_the_card_is_refused_under_a3_and_a4(cls):
    assert card_verdict(cls) == NOT_SUPPORTED
    assert build_verdict(MATRIX, ["cpu-95w"], cls).verdict == "heatsink:HPR"


def test_the_matrix_is_sourced_and_derates():
    assert_matrix_sourced(MATRIX)
    assert_derate(MATRIX, [("A2", 1500, 33.0), ("A3", 1600, 36.0), ("A4", 1150, 43.0)])


# --- how close each build sits to a line (TI-118) ----------------------------

def test_the_capped_card_is_a_tenth_over_general_use():
    row = ROWS["gpu-capped"]
    assert row.category == 4
    assert row.operating_margin.over_quieter == 0.1
    assert row.near
    # Mean plus K v stays inside category 4: the adder cannot take it back to 3.
    assert row.upper_category == 4
    assert "assumed" in row.kv_basis
    assert row.margin_note == (
        "0.1 B over category 3's operating line; its upper limit is still category 4"
    )


def test_the_quietest_build_is_clear_of_the_lines():
    row = ROWS["quietest"]
    assert (row.idle_margin.under_ceiling, row.operating_margin.under_ceiling) == (1.1, 1.2)
    assert row.idle_margin.over_quieter is None and row.operating_margin.over_quieter is None
    assert not row.near and row.upper_category == 1


def test_the_builds_whose_upper_limit_crosses_a_line():
    assert ROWS["max-storage"].operating_margin.under_ceiling == 0.3
    assert ROWS["max-storage"].margin_note == "could read as category 2 on a given unit"
    assert ROWS["gpu"].operating_margin.over_quieter == 0.4
    assert ROWS["gpu"].upper_category == 6
    assert ROWS["gpu"].margin_note == "could be louder than category 5 allows on a given unit"
    assert {b for b, r in ROWS.items() if r.upper_category and r.upper_category > r.category} == {
        "max-storage", "gpu",
    }


def test_kv_only_adds_and_is_only_used_where_there_is_one():
    for bid, row in ROWS.items():
        assert row.idle_kv_bels == row.operating_kv_bels
        assert row.operating_kv_bels == (None if bid == "volume-plus" else KV_BELS)
        if row.upper_category is not None:
            assert row.upper_category >= row.category
    assert ROWS["volume-plus"].upper_category is None


def test_margins_at_and_beyond_the_lines():
    assert margins(4.7, 4.8).near and margins(4.7, 4.8).idle.under_ceiling == 0.0
    # Exactly K v over a line is near; a hair more is not.
    assert margins(5.0, 7.5).near
    assert not margins(4.2, 4.5, near_bels=0.4).near
    assert margins(4.3, 4.5, near_bels=0.4).near
    loud = margins(8.0, 8.0)
    assert loud.category == 6 and loud.idle.under_ceiling == -0.5 and loud.idle.over_quieter == 0.5
    assert upper_limit_category(4.7, 5.0, 0.0) == 1 and upper_limit_category(4.7, 5.0, 0.1) == 2
