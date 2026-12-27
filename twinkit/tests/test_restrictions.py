"""``twinkit.restrictions``: the shared thermal-restriction matrix.

The first half is a toy matrix that exercises each rule by itself. The second
is a toy PowerEdge XR7620 matrix with cells from the technical guide's Tables
51 and 54 as DCI-107's spec transcribes them, which must reproduce that
spec's six-row worked table. ``PhysicsXR`` carries the full transcription; the
copy here is the type's acceptance test and must not import a component.
"""

from __future__ import annotations

import pytest

import twinkit.restrictions as restrictions
from twinkit.restrictions import (
    AIR_RESTRICTED,
    LIQUID,
    NOT_LISTED,
    NOT_SUPPORTED,
    STD,
    Cell,
    EnvClass,
    Matrix,
    build_ceiling,
    build_verdict,
    cell_max_c,
    class_max_c,
    is_verdict,
    slope_class,
    strictness,
)
from twinkit.testing import (
    assert_derate,
    assert_engine_is_pure,
    assert_matrix_sourced,
    assert_presets_judged,
)

A2 = EnvClass("A2", 10, 35, 900, 300, "Table 1")
A3 = EnvClass("A3", 5, 40, 900, 175, "Table 2")
A4 = EnvClass("A4", 5, 45, 900, 125, "Table 2")

TOY = Matrix(
    product="Toy server",
    source="Toy manual, Rev. A00",
    classes=(A2, A3, A4),
    parts={
        "cpu-small": {c: Cell(STD, "", "Table 3") for c in ("A2", "A3", "A4")},
        "cpu-mid": {
            "A2": Cell("fan:STD", "", "Table 3"),
            "A3": Cell("fan:HPR", "", "Table 3"),
            "A4": Cell(NOT_SUPPORTED, "CPU > 120 W", "Table 3"),
        },
        "cpu-big": {
            "A2": Cell(LIQUID, "Require DLC", "Table 3"),
            "A3": Cell(NOT_SUPPORTED, "", "Table 3"),
            "A4": Cell(NOT_SUPPORTED, "", "Table 3"),
        },
        "dimm": {"A2": Cell(STD, "", "Table 5")},          # no A3 or A4 cell
        "backplane": {
            "A2": Cell("fan:HPR", "", "Table 6"),
            "A3": Cell("fan:STD", "", "Table 6"),
            "A4": Cell("heatsink:tall", "", "Table 6"),
        },
        "marked": {"A2": Cell("max:30", "the ** mark", "Table 3")},
    },
    ceilings={
        "card": Cell("max:35", "", "Table 4"),
        "drive": Cell("max:40", "", "Table 4"),
    },
    fan_tiers=("STD", "HPR"),
)


def test_the_module_is_pure():
    assert_engine_is_pure(restrictions)


def test_the_toy_matrix_passes_the_shared_helpers():
    assert_matrix_sourced(TOY)
    assert_presets_judged(TOY, {"small": ["cpu-small"], "card": ["cpu-small", "card"]})
    assert_derate(TOY, [("A2", 1500, 33.0), ("A3", 1500, 36.6), ("A4", 1500, 40.2)])


# --- verdict strings -----------------------------------------------------------


@pytest.mark.parametrize("text", [
    "std", "fan:HPR Silver", "heatsink:tall", "air-restricted", "liquid",
    "max:45", "max:36.5", "not-supported", "not-listed",
])
def test_the_eight_verdict_forms_are_verdicts(text):
    assert is_verdict(text)


@pytest.mark.parametrize("text", ["", "fan:", "heatsink:", "max:", "max:hot", "ok", "STD"])
def test_anything_else_is_not(text):
    assert not is_verdict(text)


def test_cell_max_c_reads_only_max_cells():
    assert cell_max_c("max:45") == 45.0
    assert cell_max_c("std") is None and cell_max_c("max:hot") is None


def test_strictness_orders_the_verdicts():
    order = [STD, "fan:STD", "fan:HPR", "heatsink:tall", AIR_RESTRICTED, LIQUID,
             NOT_LISTED, NOT_SUPPORTED]
    keys = [strictness(v, TOY.fan_tiers) for v in order]
    assert keys == sorted(keys) and len(set(keys)) == len(keys)
    assert strictness("max:30")[0] == strictness(AIR_RESTRICTED)[0]
    assert strictness("fan:unknown", TOY.fan_tiers) < strictness("fan:STD", TOY.fan_tiers)


# --- altitude --------------------------------------------------------------------


def test_no_derate_at_or_below_the_derate_altitude():
    for cls in TOY.classes:
        assert class_max_c(cls) == cls.max_c
        assert class_max_c(cls, 900) == cls.max_c
        assert class_max_c(cls, 899) == cls.max_c


def test_each_class_derates_with_its_own_slope():
    assert class_max_c(A2, 1500) == pytest.approx(35 - 600 / 300)
    assert class_max_c(A3, 1500) == pytest.approx(40 - 600 / 175)
    assert class_max_c(A4, 1500) == pytest.approx(45 - 600 / 125)
    assert len({round(c.max_c - class_max_c(c, 1500), 3) for c in TOY.classes}) == 3


def test_a_part_ceiling_takes_the_slope_of_the_class_it_falls_in():
    assert [slope_class(TOY, t).id for t in (30, 35, 36, 40, 45, 50)] == [
        "A2", "A2", "A3", "A3", "A4", "A4",
    ]


# --- build_verdict ---------------------------------------------------------------


def test_the_strictest_cell_wins_and_names_its_part_and_table():
    v = build_verdict(TOY, ["cpu-small", "cpu-mid"], "A3")
    assert (v.verdict, v.part, v.table) == ("fan:HPR", "cpu-mid", "Table 3")
    assert v.limit_c == 40 and v.limit_part == "" and v.limit_table == "Table 2"
    assert not v.refused and not v.assumed


def test_the_stronger_fan_wins_whichever_part_asks_for_it():
    assert build_verdict(TOY, ["cpu-mid", "backplane"], "A2").part == "backplane"
    assert build_verdict(TOY, ["cpu-mid", "backplane"], "A3").part == "cpu-mid"
    assert build_verdict(TOY, ["backplane", "cpu-mid"], "A3").verdict == "fan:HPR"


def test_a_tie_goes_to_the_earlier_part():
    assert build_verdict(TOY, ["cpu-small", "dimm"], "A2").part == "cpu-small"
    assert build_verdict(TOY, ["dimm", "cpu-small"], "A2").part == "dimm"


def test_not_listed_propagates():
    for parts in (["cpu-small", "no-such-part"], ["cpu-mid", "dimm"], ["cpu-small", "backplane", "dimm"]):
        v = build_verdict(TOY, parts, "A3")
        assert v.verdict == NOT_LISTED and v.refused and v.limit_c is None, parts
    assert build_verdict(TOY, ["cpu-small", "no-such-part"], "A3").part == "no-such-part"
    assert build_verdict(TOY, ["cpu-mid", "dimm"], "A3").part == "dimm"


def test_a_refused_part_refuses_the_build_even_beside_an_unlisted_one():
    v = build_verdict(TOY, ["dimm", "cpu-big"], "A3")
    assert (v.verdict, v.part) == (NOT_SUPPORTED, "cpu-big")


def test_liquid_is_an_answer_not_a_refusal():
    v = build_verdict(TOY, ["cpu-small", "cpu-big"], "A2")
    assert v.verdict == LIQUID and not v.refused and v.limit_c == 35


def test_a_part_ceiling_lowers_the_limit_without_changing_the_verdict():
    v = build_verdict(TOY, ["cpu-small", "drive"], "A4")
    assert v.verdict == STD and v.part == "cpu-small"
    assert (v.limit_c, v.limit_part, v.limit_table, v.assumed) == (40, "drive", "Table 4", True)


def test_a_max_cell_under_a_class_is_a_limit_at_that_class():
    v = build_verdict(TOY, ["marked"], "A2")
    assert (v.verdict, v.limit_c, v.limit_part) == ("max:30", 30, "marked")
    assert build_verdict(TOY, ["marked"], "A2", 1500).limit_c == pytest.approx(28.0)


def test_an_empty_build_is_the_class_itself():
    v = build_verdict(TOY, [], "A3", 1500)
    assert (v.verdict, v.part, v.table) == (STD, "", "Table 2")
    assert v.limit_c == pytest.approx(40 - 600 / 175)


def test_an_undeclared_class_raises():
    with pytest.raises(KeyError):
        build_verdict(TOY, ["cpu-small"], "Edge2")


# --- build_ceiling ---------------------------------------------------------------


def test_the_ceiling_is_the_highest_class_every_part_supports():
    c = build_ceiling(TOY, ["cpu-small"])
    assert (c.limit_c, c.class_id, c.part, c.table, c.assumed) == (45, "A4", "", "Table 2", False)
    c = build_ceiling(TOY, ["cpu-small", "cpu-mid"])
    assert (c.limit_c, c.class_id, c.part, c.note) == (40, "A3", "cpu-mid", "CPU > 120 W")
    assert c.verdict == "max:40" and c.table == "Table 3"


def test_a_lower_part_ceiling_binds_and_says_which_slope_it_took():
    c = build_ceiling(TOY, ["cpu-small", "drive", "card"], 1500)
    assert (c.part, c.sea_level_c, c.slope_class_id, c.derate_m_per_c) == ("card", 35, "A2", 300)
    assert c.limit_c == pytest.approx(33.0) and c.assumed and c.verdict == "max:35"


def test_the_class_wins_a_tie_and_then_the_earlier_part():
    assert build_ceiling(TOY, ["cpu-mid", "drive"]).part == "cpu-mid"   # class A3 = 40 = drive
    two = TOY._replace(ceilings={**TOY.ceilings, "drive-2": Cell("max:40", "", "Table 7")})
    assert build_ceiling(two, ["cpu-small", "drive-2", "drive"]).part == "drive-2"
    assert build_ceiling(two, ["cpu-small", "drive", "drive-2"]).part == "drive"


def test_the_binding_part_can_change_with_altitude():
    """Slopes differ by class, so a 44 °C part (in A4, 125 m per °C)
    undercuts a 40 °C part (in A3, 175 m per °C) high enough up. The crossing
    is at 900 + 4 / (1/125 - 1/175) = 2,650 m."""
    m = TOY._replace(ceilings={"hot": Cell("max:44", "", "Table 4"), "cool": Cell("max:40", "", "Table 4")})
    assert build_ceiling(m, ["cpu-small", "hot", "cool"], 2600).part == "cool"
    assert build_ceiling(m, ["cpu-small", "hot", "cool"], 2700).part == "hot"


def test_a_build_no_class_supports_has_no_ceiling():
    retired = {c: Cell(NOT_SUPPORTED, "withdrawn", "Table 3") for c in ("A2", "A3", "A4")}
    m = TOY._replace(parts={**TOY.parts, "retired": retired})
    c = build_ceiling(m, ["cpu-small", "retired"], 1500)
    assert (c.limit_c, c.sea_level_c, c.verdict, c.part, c.table) == (None, None, NOT_SUPPORTED, "retired", "Table 3")
    assert c.refused and c.class_id == "" and not c.assumed
    c = build_ceiling(TOY, ["no-such-part"])
    assert (c.limit_c, c.verdict, c.part, c.class_id) == (None, NOT_LISTED, "no-such-part", "")
    assert c.refused and c.derate_m_per_c == 0


def test_liquid_at_the_lowest_class_only_is_a_ceiling_at_that_class():
    c = build_ceiling(TOY, ["cpu-big"])
    assert (c.limit_c, c.class_id, c.part) == (35, "A2", "cpu-big")


# --- the acceptance test: a toy XR7620 ---------------------------------------------

GUIDE = "PowerEdge XR7620 Technical Guide, Rev. A03, December 2024 (as transcribed in DCI-107)"
ENV = "Environmental specifications"
XR7620 = Matrix(
    product="PowerEdge XR7620 (toy, front-accessed)",
    source=GUIDE,
    classes=(
        EnvClass("A2", 10, 35, 900, 300, ENV),
        EnvClass("A3", 5, 40, 900, 175, ENV),
        EnvClass("A4", 5, 45, 900, 125, ENV),
        EnvClass("Edge1", -5, 50, 900, 80, ENV),
        EnvClass("Edge2", -5, 55, 900, 80, ENV),
    ),
    parts={
        # Table 49 as the spec reads it: the 125 W Silver 4509Y on the standard
        # heat sink through Edge2.
        "cpu-4509y": {c: Cell(STD, "", "Table 49") for c in ("A2", "A3", "A4", "Edge1", "Edge2")},
    },
    ceilings={
        "e3s": Cell("max:45", "", "Table 51"),
        "micron-7400-480": Cell("max:55", "", "Table 51"),
        "qsfp70": Cell("max:50", "optics rated 70 °C", "Table 51"),
        "qsfp85": Cell("max:55", "optics rated 85 °C", "Table 51"),
        "sfp": Cell("max:55", "", "Table 51"),
        "a100": Cell("max:45", "", "Table 54"),
        "l40s": Cell("max:40", "", "Table 54"),
        "l4-beside-full-length": Cell("max:35", "CPU ≤ 185 W", "Table 54"),
    },
)

#: DCI-107's worked rule table: build, binding part, table, ceiling at or
#: below 900 m, and at 1,500 m.
WORKED = [
    (["cpu-4509y", "e3s", "qsfp85"], "e3s", "Table 51", 45, 40.2),
    (["cpu-4509y", "micron-7400-480", "sfp"], "", ENV, 55, 47.5),
    (["cpu-4509y", "micron-7400-480", "qsfp70"], "qsfp70", "Table 51", 50, 42.5),
    (["a100", "cpu-4509y", "e3s", "qsfp85"], "a100", "Table 54", 45, 40.2),
    (["l40s", "cpu-4509y", "e3s", "qsfp85"], "l40s", "Table 54", 40, 36.6),
    (["l4-beside-full-length", "cpu-4509y", "e3s", "qsfp85"], "l4-beside-full-length", "Table 54", 35, 33.0),
]


def test_the_toy_xr7620_is_sourced_and_its_five_slopes_are_pinned():
    assert_matrix_sourced(XR7620)
    assert_derate(XR7620, [
        ("A2", 1500, 33.0), ("A3", 1500, 36.6), ("A4", 1500, 40.2),
        ("Edge1", 1500, 42.5), ("Edge2", 1500, 47.5), ("Edge2", 900, 55.0),
    ])
    assert_presets_judged(XR7620, {str(i): row[0] for i, row in enumerate(WORKED)})


@pytest.mark.parametrize("parts, part, table, sea_c, at_1500_c", WORKED, ids=[r[1] or "class" for r in WORKED])
def test_the_toy_xr7620_reproduces_dci_107s_worked_table(parts, part, table, sea_c, at_1500_c):
    sea = build_ceiling(XR7620, parts)
    assert (sea.limit_c, sea.part, sea.table) == (sea_c, part, table)
    high = build_ceiling(XR7620, parts, 1500)
    assert round(high.limit_c, 1) == at_1500_c and high.part == part
    assert high.sea_level_c == sea_c
    assert high.assumed == (part != ""), "a class slope on a part ceiling is the stated assumption"


def test_the_l4_row_carries_its_processor_condition():
    assert build_ceiling(XR7620, WORKED[5][0]).note == "CPU ≤ 185 W"
