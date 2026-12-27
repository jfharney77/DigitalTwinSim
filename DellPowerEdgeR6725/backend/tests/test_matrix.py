"""Dell's thermal tables, as transcribed in app/matrix.py.

These tests pin the transcription, cell by cell, to what the manual prints
(Installation and Service Manual, Rev. A06, Tables 37 to 44), and hold the
two kinds of table to each other where they can be compared. They are
deliberately written out by hand and do not import the row constants: a typo
in matrix.py should fail here, not be copied here.
"""

from __future__ import annotations

import collections

import pytest

import app.matrix as matrix
from app.engine import build_order
from app.matrix import (
    AIR,
    AIR_RESTRICTED,
    ASHRAE_BY_ID,
    ASHRAE_IDS,
    CHASSIS,
    CHASSIS_BY_ID,
    CHASSIS_IDS,
    CPU_BY_MODEL,
    CPUS,
    DLC_REQUIRED,
    MATRIX,
    NOT_LISTED,
    NOT_SUPPORTED,
    STORE_HEATSINK_LINE_SOURCE,
    STORE_HEATSINK_LINE_WATTS,
    air_table_reading,
    all_verdicts,
    cell,
    verdict,
)
from twinkit.testing import assert_engine_is_pure

#: Table 37 as printed, by column, in the manual's left-to-right order:
#: 8x2.5 (C02-02/03), 8x2.5 (C02-04/05), 8xE3.S, no backplane, 16xE3.S,
#: 4x3.5, 10x2.5, 20xE3.S. S/V/P = Standard / HPR Silver / HPR Platinum fan,
#: * = the 30 C mark, D = Require DLC.
PRINTED = {
    "9015":  "S  S  S  S  S  V  S  V",
    "9115":  "S  S  S  S  S  V  S  V",
    "9335":  "S  S  S  S  S  V  S  P",
    "9255":  "S  S  S  S  S  V  S  P",
    "9135":  "S  S  S  S  S  V  S  P",
    "9355":  "V  V  V  V  V  V* V  P*",
    "9175F": "P  V* P  V  P  D  V  P",
    "9275F": "P  V* P  V  P  D  V  P",
    "9375F": "P  V* P  V  P  D  V* P*",
    "9475F": "P  V* P  V  P  D  V* P*",
    "9555":  "P  V* P  V  P  D  V* P*",
    "9575F": "P  V* P  V  P  D  V* P*",
    "9655":  "P  V* P  V  P  D  V* P*",
    "9745":  "P  V* P  V  P  D  V* P*",
    "9825":  "P  V* P  V  P  D  V* P*",
    "9845":  "P  V* P  V  P  D  V* P*",
    "9965":  "P* D  P* P* P* D  D  D",
    "9755":  "P* D  P* P* P* D  D  D",
}
PRINTED_TDP = {
    "9015": 125, "9115": 125, "9335": 210, "9255": 200, "9135": 200, "9355": 280,
    "9175F": 320, "9275F": 320, "9375F": 320, "9475F": 400, "9555": 360,
    "9575F": 400, "9655": 400, "9745": 400, "9825": 390, "9845": 390,
    "9965": 500, "9755": 500,
}
COLUMNS = ["8x25-a", "8x25-b", "8xe3s", "no-bp", "16xe3s", "4x35", "10x25", "20xe3s"]


def test_the_module_is_pure():
    assert_engine_is_pure(matrix)


def test_the_columns_are_the_manuals_eight_in_order():
    assert list(CHASSIS_IDS) == COLUMNS
    assert len({c.label for c in CHASSIS}) == 8


def test_every_cell_is_the_printed_cell():
    assert set(MATRIX) == set(PRINTED)
    for model, row in PRINTED.items():
        assert list(MATRIX[model]) == row.split(), model
        for column, want in zip(COLUMNS, row.split()):
            assert cell(model, column) == want, (model, column)


def test_the_store_and_the_matrix_agree_on_every_wattage():
    """The store's watts and Table 37's TDP column are the same number for
    every processor that appears in both."""
    for model, tdp in PRINTED_TDP.items():
        assert CPU_BY_MODEL[model].tdp_watts == tdp, model


def test_twenty_processors_on_the_store_and_two_have_no_matrix_row():
    assert len(CPUS) == 20
    unlisted = sorted(c.model for c in CPUS if c.model not in MATRIX)
    assert unlisted == ["9455", "9535"]
    for model in unlisted:
        assert CPU_BY_MODEL[model].group == ""
        for v in all_verdicts(model):
            assert v.kind == NOT_LISTED and v.fan == "" and v.max_inlet_c is None
    assert min(c.tdp_watts for c in CPUS) == 125 and max(c.tdp_watts for c in CPUS) == 500


def test_the_240_watt_line_is_quoted_from_the_store():
    assert STORE_HEATSINK_LINE_WATTS == 240
    assert STORE_HEATSINK_LINE_SOURCE == "https://www.dell.com/en-uk/shop/ipovw/poweredge-r6725"


# --- A2: the matrix read directly -------------------------------------------


def test_a2_verdicts_are_the_matrix_cells():
    """dlc-required iff the cell is "Require DLC"; restricted iff it carries
    the 30 C mark; otherwise air at the class's 35 C. For every processor in
    every chassis."""
    fan = {"S": "STD", "V": "HPR Silver", "P": "HPR Platinum"}
    for model, row in PRINTED.items():
        for column, code in zip(COLUMNS, row.split()):
            v = verdict(model, column, "A2")
            if code == "D":
                assert (v.kind, v.fan, v.max_inlet_c) == (DLC_REQUIRED, "", None), (model, column)
            elif code.endswith("*"):
                assert (v.kind, v.fan, v.max_inlet_c) == (AIR_RESTRICTED, fan[code[0]], 30), (model, column)
            else:
                assert (v.kind, v.fan, v.max_inlet_c) == (AIR, fan[code[0]], 35), (model, column)
            assert v.dlc_required == (code == "D")


def test_the_spec_s_two_named_cases():
    """DCI-042's acceptance: the 9015 ends on air at A2; the 9965 ends with
    whatever the matrix says. In the default chassis that is Require DLC, and
    it is not the answer in every chassis."""
    for column in COLUMNS:
        assert verdict("9015", column, "A2").kind == AIR
    assert verdict("9965", "10x25", "A2").kind == DLC_REQUIRED
    on_air = [c for c in COLUMNS if verdict("9965", c, "A2").kind == AIR_RESTRICTED]
    assert on_air == ["8x25-a", "8xe3s", "no-bp", "16xe3s"]
    assert [verdict("9965", c, "A2").fan for c in on_air] == ["HPR Platinum"] * 4


def test_the_ladder_in_the_default_chassis():
    """The story the twin tells in the 10 x 2.5-inch chassis: the fan type
    climbs, then the inlet limit falls, then air is refused."""
    got = {m: (verdict(m, "10x25", "A2").kind, verdict(m, "10x25", "A2").fan, verdict(m, "10x25", "A2").max_inlet_c)
           for m in PRINTED}
    assert got["9015"] == got["9135"] == got["9335"] == (AIR, "STD", 35)
    assert got["9355"] == got["9175F"] == got["9275F"] == (AIR, "HPR Silver", 35)
    assert got["9375F"] == got["9575F"] == got["9845"] == (AIR_RESTRICTED, "HPR Silver", 30)
    assert got["9755"] == got["9965"] == (DLC_REQUIRED, "", None)


def test_group_g_agrees_with_the_air_tables_on_every_chassis():
    """Table 37 prints nine cells for group G's eight columns. The reading in
    matrix.py (drop the first) is held here to Tables 38 to 44: a 500 W part
    reads Require DLC exactly where the chassis's A2 air column says a CPU
    over 400 W is not supported, and carries the 30 C mark everywhere else."""
    for box in CHASSIS:
        for model in ("9755", "9965"):
            code = cell(model, box.id)
            if box.a2_unsupported_above is not None:
                assert box.a2_unsupported_above == 400 and code == "D", (model, box.id)
            else:
                assert box.a2_max30_above == 400 and code == "P*", (model, box.id)


def test_known_disagreements_between_dells_two_tables():
    """Where Table 37's 30 C mark and the air tables' "Maximum 30 C for CPU >
    N W" line give different answers for a processor that is on air in both.
    The twin follows Table 37; this list is the record, and it is exact: a
    transcription change that adds or removes a disagreement fails here."""
    differ = []
    for model in PRINTED:
        tdp = CPU_BY_MODEL[model].tdp_watts
        for box in CHASSIS:
            code = cell(model, box.id)
            if code == "D":
                # Table 37 is stricter than "Maximum 30 C" where the air table
                # still supports the wattage.
                if box.a2_unsupported_above is None or tdp <= box.a2_unsupported_above:
                    differ.append((model, box.id, "matrix requires DLC, air table allows air"))
                continue
            marked, table_says = code.endswith("*"), tdp > box.a2_max30_above
            if marked != table_says:
                differ.append((model, box.id, "matrix 30 C" if marked else "air table 30 C"))
    by_kind = collections.Counter((box, why) for _, box, why in differ)
    assert by_kind == {
        ("4x35", "matrix requires DLC, air table allows air"): 10,   # all of group E
        ("4x35", "matrix 30 C"): 1,                                  # 9355, 280 W
        ("20xe3s", "matrix 30 C"): 1,                                # 9355, 280 W
        ("10x25", "air table 30 C"): 2,                              # 9175F, 9275F, 320 W
        ("20xe3s", "air table 30 C"): 2,                             # 9175F, 9275F, 320 W
    }
    pinned = {(model, box) for model, box, _ in differ}
    assert len(pinned) == 16

    # DCI/TI-102: the served field is exactly this list, at A2 and only at A2.
    served = set()
    for part in CPUS:
        order = build_order(part.model, "10x25", "A2")
        for alt in order.alternatives:
            if alt.conflict is None:
                assert "conflict" not in alt.model_dump(by_alias=True)
                continue
            assert alt.ashrae == "A2", (part.model, alt.chassis_id)
            served.add((part.model, alt.chassis_id))
    assert served == pinned

    for part in CPUS:
        for box in CHASSIS:
            for ashrae in ASHRAE_IDS:
                order = build_order(part.model, box.id, ashrae)
                c = order.conflict
                if (part.model, box.id) not in pinned or ashrae != "A2":
                    assert c is None and verdict(part.model, box.id, ashrae).conflict is None
                    assert "conflict" not in order.model_dump(by_alias=True)
                    continue
                assert (c.matrix_table, c.air_table) == ("Table 37", box.air_table)
                assert "Table 37" in c.note and box.air_table in c.note
                assert (c.matrix_kind, c.matrix_max_inlet_c) == (order.verdict.kind, order.verdict.max_inlet_c)
                assert (c.matrix_kind, c.matrix_max_inlet_c) != (c.air_kind, c.air_max_inlet_c)


def test_the_second_reading_of_one_order_is_the_printed_one():
    """9555 in 4 x 3.5-inch: Table 37 reads Require DLC, Table 39 allows air
    with the room at most 30 C. The verdict stays Table 37's."""
    order = build_order("9555", "4x35", "A2")
    assert order.dlc_required and order.verdict.kind == DLC_REQUIRED
    assert order.conflict.note == (
        "Dell's Table 37 says: Require DLC. Dell's Table 39 says: air, room at most 30 °C. "
        "The twin follows Table 37. Ask Dell before ordering."
    )
    assert air_table_reading("9555", "4x35") == ("Table 39", AIR_RESTRICTED, 30)
    assert air_table_reading("9755", "4x35") == ("Table 39", NOT_SUPPORTED, None)
    assert air_table_reading("9015", "4x35") == ("Table 39", AIR, 35)


# --- A3 and A4: the air tables ------------------------------------------------


def test_the_class_ranges_are_the_manuals():
    assert [(a.id, a.min_c, a.max_c) for a in ASHRAE_BY_ID.values()] == [
        ("A2", 10, 35), ("A3", 5, 40), ("A4", 5, 45),
    ]
    assert (matrix.DERATE_ABOVE_M, matrix.DERATE_M_PER_C) == (900, 300)


def test_the_air_table_limits_are_the_printed_ones():
    a3 = {c.id: c.a3_limit for c in CHASSIS}
    a4 = {c.id: c.a4_limit for c in CHASSIS}
    assert a3 == {"8x25-a": 240, "8x25-b": 240, "8xe3s": 240, "no-bp": 240,
                  "16xe3s": 240, "4x35": 195, "10x25": 195, "20xe3s": 240}
    assert a4 == {"8x25-a": 195, "8x25-b": 195, "8xe3s": None, "no-bp": 195,
                  "16xe3s": None, "4x35": None, "10x25": None, "20xe3s": None}


@pytest.mark.parametrize("ashrae", ["A3", "A4"])
def test_hot_class_verdicts_are_the_wattage_limit(ashrae):
    for part in CPUS:
        if part.model not in MATRIX:
            continue
        for box in CHASSIS:
            limit = box.a3_limit if ashrae == "A3" else box.a4_limit
            v = verdict(part.model, box.id, ashrae)
            if limit is None or part.tdp_watts > limit:
                assert v.kind == NOT_SUPPORTED and v.refused, (part.model, box.id)
                assert v.fan == "" and v.max_inlet_c is None
            else:
                assert v.kind == AIR and v.max_inlet_c == ASHRAE_BY_ID[ashrae].max_c
                assert v.fan in ("HPR Silver", "HPR Platinum"), "the hot classes need the HPR Silver fan at least"
            assert not v.dlc_required, "the air tables never answer with liquid"


def test_the_stores_240_watt_line_is_the_a3_limit_in_most_chassis():
    """A coincidence worth stating, not a derivation: the number on the
    store's heat sink is the A3 processor limit in six of eight columns."""
    assert sum(1 for c in CHASSIS if c.a3_limit == STORE_HEATSINK_LINE_WATTS) == 6


def test_a4_leaves_only_the_125_watt_parts_and_three_columns():
    ok = sorted({(v.cpu, v.chassis) for p in CPUS for v in all_verdicts(p.model)
                 if v.ashrae == "A4" and not v.refused})
    assert {m for m, _ in ok} == {"9015", "9115"}
    assert {c for _, c in ok} == {"8x25-a", "8x25-b", "no-bp"}


def test_hot_class_conditions_are_listed_and_a4_adds_to_a3():
    assert matrix.conditions("A2") == ()
    a3, a4 = matrix.conditions("A3"), matrix.conditions("A4")
    assert any("64 GB" in c for c in a3) and any("GPU" in c for c in a3)
    assert any("BOSS" in c for c in a4) and not any("BOSS" in c for c in a3)


def test_unknown_ids_raise():
    for args in [("9999", "10x25", "A2"), ("9755", "12x25", "A2"), ("9755", "10x25", "A1")]:
        with pytest.raises(KeyError):
            verdict(*args)


def test_the_census_of_all_480_cells():
    kinds = collections.Counter(
        verdict(p.model, c, a).kind for p in CPUS for c in CHASSIS_IDS for a in ASHRAE_IDS
    )
    assert sum(kinds.values()) == 20 * 8 * 3
    assert kinds[NOT_LISTED] == 2 * 8 * 3
    assert kinds[DLC_REQUIRED] == 10 + 2 * 4, "group E in 4 x 3.5-inch, group G in four columns"
    assert all(CHASSIS_BY_ID[c] for c in CHASSIS_IDS)


# --- the shared matrix type (DCI-110) -------------------------------------------


def _verdict_before_the_shared_type(cpu: str, chassis: str, ashrae: str):
    """verdict() as it was written before DCI-110 moved the tables onto
    twinkit.restrictions, kept here word for word as the reference."""
    part, box, klass = CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis], ASHRAE_BY_ID[ashrae]
    fans = {"S": "STD", "V": "HPR Silver", "P": "HPR Platinum"}
    code = cell(cpu, chassis)
    if not code:
        return (cpu, chassis, ashrae, NOT_LISTED, "", None, "")
    if klass.id == "A2":
        if code == "D":
            return (cpu, chassis, ashrae, DLC_REQUIRED, "", None, code)
        if code.endswith("*"):
            return (cpu, chassis, ashrae, AIR_RESTRICTED, fans[code[0]], 30, code)
        return (cpu, chassis, ashrae, AIR, fans[code[0]], klass.max_c, code)
    limit = box.a3_limit if klass.id == "A3" else box.a4_limit
    if limit is None or part.tdp_watts > limit or code == "D":
        return (cpu, chassis, ashrae, NOT_SUPPORTED, "", None, code)
    return (cpu, chassis, ashrae, AIR, matrix.stricter_fan(fans[code[0]], "HPR Silver"), klass.max_c, code)


def test_every_one_of_the_480_verdicts_is_what_it_was_before_the_shared_type():
    checked = 0
    for part in CPUS:
        for column in CHASSIS_IDS:
            for ashrae in ASHRAE_IDS:
                got = verdict(part.model, column, ashrae)
                assert tuple(got) == _verdict_before_the_shared_type(part.model, column, ashrae)
                assert got.max_inlet_c is None or type(got.max_inlet_c) is int
                checked += 1
    assert checked == 480


def test_the_shared_matrix_names_a_table_on_every_cell():
    from twinkit.testing import assert_matrix_sourced

    shared = matrix.RESTRICTIONS
    assert_matrix_sourced(shared)
    assert shared.source.startswith("Dell PowerEdge R6725 Installation and Service Manual, Rev. A06")
    assert len(shared.parts) == 18 * 8 + 8, "18 processors in 8 chassis, and 8 air tables"
    tables = {c.table for row in shared.parts.values() for c in row.values()}
    assert tables == {"Table 37"} | {f"Table {n}" for n in range(38, 45)}
    assert {c.table for c in shared.ceilings.values()} == {"Table 37"}
    starred = sum(1 for row in PRINTED.values() for code in row.split() if code.endswith("*"))
    assert len(shared.ceilings) == starred


def test_each_chassis_names_its_air_table():
    assert {c.id: c.air_table for c in CHASSIS} == {
        "no-bp": "Table 38", "4x35": "Table 39", "8x25-a": "Table 40", "8x25-b": "Table 40",
        "8xe3s": "Table 41", "10x25": "Table 42", "16xe3s": "Table 43", "20xe3s": "Table 44",
    }


def test_the_altitude_slope_is_300_m_for_each_class_as_tables_27_to_29_print():
    """Re-read for DCI-110 on 2026-12-09 from page 39 of the Rev. A06 mirror
    PDF: Tables 27, 28 and 29 each print "Maximum temperature is reduced by
    1°C/300 m (1.8°F/984 ft) above 900 m (2953 ft)"."""
    from twinkit.testing import assert_derate

    assert [(c.id, c.derate_above_m, c.derate_m_per_c, c.table) for c in matrix.RESTRICTIONS.classes] == [
        ("A2", 900, 300, "Table 27"), ("A3", 900, 300, "Table 28"), ("A4", 900, 300, "Table 29"),
    ]
    assert_derate(matrix.RESTRICTIONS, [
        ("A2", 900, 35.0), ("A2", 1500, 33.0), ("A3", 1500, 38.0), ("A4", 1500, 43.0),
        ("A2", 3000, 28.0),
    ])


def test_the_30_degree_mark_never_meets_a_hot_class():
    """A part ceiling applies at every class in the shared type. No marked
    cell is supported at A3 or A4, so the mark and the hot classes' own
    maximum never have to be reconciled."""
    for part_id in matrix.RESTRICTIONS.ceilings:
        cpu, chassis = part_id.split("@")
        assert verdict(cpu, chassis, "A3").refused and verdict(cpu, chassis, "A4").refused


def test_every_preset_order_gets_an_answer_from_the_shared_matrix():
    from twinkit.testing import assert_presets_judged

    listed = {f"{c.model}@{box}": [f"{c.model}@{box}", f"air@{box}"]
              for c in CPUS if c.model in MATRIX for box in CHASSIS_IDS}
    unlisted = {f"{m}@{box}": [f"{m}@{box}", f"air@{box}"] for m in ("9455", "9535") for box in CHASSIS_IDS}
    assert_presets_judged(
        matrix.RESTRICTIONS, {**listed, **unlisted},
        allow={name: "on Dell's UK store, no row in Table 37 (VERIFICATION.md, item 4)" for name in unlisted},
    )
