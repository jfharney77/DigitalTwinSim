"""Dell's thermal tables for the R860, transcribed (``app/restrictions.py``)."""

from __future__ import annotations

from app.build import BUILDS, LAYOUT
from app.engine import processor_rows
from app.restrictions import (
    BY_ID, LAYOUTS, PROCESSORS, RESTRICTIONS, inlet, inlet_note, part, parts_for,
)
from twinkit.testing import assert_derate, assert_matrix_sourced, assert_presets_judged

CPU_OF = {"light": "6418H", "full": "8490H"}


def test_every_cell_names_its_table():
    assert_matrix_sourced(RESTRICTIONS)
    assert len([c for c in RESTRICTIONS.ceilings if not c.startswith("330W+")]) == 10 * 9


def test_the_altitude_slopes_are_the_three_in_the_guide():
    """1 °C per 300, 175 and 125 m above 900 m (Tables 34 to 36)."""
    assert_derate(RESTRICTIONS, [("A2", 900, 35), ("A2", 1800, 32), ("A3", 1600, 36), ("A4", 1900, 37)])


def test_both_builds_are_judged():
    assert_presets_judged(RESTRICTIONS, {b: parts_for(CPU_OF[b], LAYOUT) for b in BUILDS})
    assert inlet("6418H", LAYOUT).limit_c == 35
    assert inlet("8490H", LAYOUT).limit_c == 30


def test_table_3_supports_the_two_processors_the_builds_use():
    assert len(PROCESSORS) == len(BY_ID) == 10
    assert (BY_ID["8490H"].tdp_w, BY_ID["8490H"].cores) == (350, 60)
    assert (BY_ID["6418H"].tdp_w, BY_ID["6418H"].cores) == (185, 24)
    assert (min(p.tdp_w for p in PROCESSORS), max(p.tdp_w for p in PROCESSORS)) == (165, 350)


def test_where_dells_tables_disagree_the_lower_figure_is_used_and_both_are_shown():
    printed = {l: t for (l, _), t in zip(LAYOUTS, BY_ID["8490H"].ambient_c)}
    differ = [l for l in printed if inlet("8490H", l).limit_c != printed[l]]
    assert differ == ["16n", "16s", "8s"]
    for layout in differ:
        assert printed[layout] == 35 and inlet("8490H", layout).limit_c == 30
        note = inlet_note("8490H", layout)
        assert "35 °C" in note and "30 °C" in note and "takes the lower" in note
    # E3.S is in neither rule's heading, so Table 44 stands alone.
    assert inlet("8490H", "8e").limit_c == 35
    assert "agrees" in inlet_note("8490H", "24n")


def test_the_smallest_processor_runs_warmest_and_only_behind_sas_drives():
    warm = [l for l, _ in LAYOUTS if inlet("6416H", l).limit_c == 45]
    assert warm == ["24s", "16s", "8s"]
    assert part("6416H", "24n") in RESTRICTIONS.ceilings


def test_the_served_rows_carry_the_limit():
    rows = {r.id: r for r in processor_rows()}
    for r in rows.values():
        assert r.inlet_limit_c == (30 if r.tdp_watts >= 330 else 35)
        assert "Technical Guide" in r.inlet_note
