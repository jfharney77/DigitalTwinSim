"""DCI-107: the PowerEdge XR7620's restriction tables, on the shared matrix
type, and the platform they rate.

The worked table below is DCI-107's, row for row, with the table numbers of
the Installation and Service Manual the cells were read from (the spec quoted
the technical guide's, which could not be fetched). The manual's page was
opened in a browser on 2026-12-29, so merged cells are read as drawn.
"""

from __future__ import annotations

import pytest

import app.lesson as lesson
import app.xr7620_rules as rules
from app.anatomy import ANATOMY, XR7620_ANATOMY, anatomy_for
from app.constants import CONSTANTS, value as C
from app.engine import effective_psu_w, simulate
from app.lesson import annotate
from app.main import _run
from app.models import PLATFORM_TDP_TIERS, Environment, Scenario, ServerConfig, SimEvent
from app.presets import (
    CELL_SITE,
    CONFIG_PRESETS,
    GUIDED_SCENARIOS,
    RAN,
    VIDEO,
    XR7620_L40S,
    XR7620_NO_GPU,
    XR7620_VIDEO,
)
from app.validation import validate
from app.xr7620_rules import FRONT, FRONT_FULL, REAR, REAR_FULL, ceiling_c, describe, matrix_for, parts_of
from twinkit.testing import (
    TraceProfile,
    assert_derate,
    assert_engine_is_pure,
    assert_matrix_sourced,
    assert_presets_judged,
    assert_trace_invariants,
)

BASE = ServerConfig(
    platform="xr7620", cpu_tdp_w=125, drives=4, accels_single_wide=0,
    psu_count=2, psu_capacity_w=1400, redundancy="1+0",
    storage_media="e3s", optics="qsfp85",
)


def build(**update) -> ServerConfig:
    return BASE.model_copy(update=update)


#: DCI-107's worked rule table: build, binding part, table, the ceiling at or
#: below 900 m, and at 1,500 m.
WORKED = [
    ("e3s-no-gpu", build(), "e3s", "Table 3", 45, 40.2),
    ("micron-sfp", build(storage_media="micron-7400-480", optics="sfp"),
     "", "Environmental specifications", 55, 47.5),
    ("qsfp70", build(storage_media="micron-7400-480", optics="qsfp70"),
     "qsfp70", "Table 3", 50, 42.5),
    ("a100", build(accels_double_wide=2, gpu_model="a100"), "a100", "Table 6", 45, 40.2),
    ("l40s", build(accels_double_wide=2, gpu_model="l40s"), "l40s", "Table 6", 40, 36.6),
    ("l4-beside-full-length", build(accels_double_wide=2, gpu_model="a30", accels_single_wide=2),
     "a2-l4-beside-full-length", "Table 6", 35, 33.0),
]


@pytest.mark.parametrize("cfg, part, table, sea_c, at_1500_c",
                         [row[1:] for row in WORKED], ids=[row[0] for row in WORKED])
def test_ceiling_c_returns_the_six_rows_of_the_worked_table(cfg, part, table, sea_c, at_1500_c):
    sea = ceiling_c(cfg)
    assert (sea.limit_c, sea.part, sea.table) == (sea_c, part, table)
    assert ceiling_c(cfg, 900).limit_c == sea_c, "no derate at 900 m"
    high = ceiling_c(cfg, 1500)
    assert (round(high.limit_c, 1), high.part, high.table) == (at_1500_c, part, table)


def test_the_l4_row_carries_its_processor_condition():
    assert ceiling_c(WORKED[5][1]).note == "CPU ≤ 185 W"


def test_the_two_modules_are_pure():
    assert_engine_is_pure(rules)
    assert_engine_is_pure(lesson)


def test_every_cell_names_its_table_and_every_class_its_slope():
    cases = [
        ("A2", 1500, 33.0), ("A3", 1500, 36.6), ("A4", 1500, 40.2),
        ("Edge1", 1500, 42.5), ("Edge2", 1500, 47.5),
        ("A2", 900, 35.0), ("Edge2", 3048, 28.15),
    ]
    for matrix in (FRONT, FRONT_FULL, REAR, REAR_FULL):
        assert_matrix_sourced(matrix)
        assert "Installation and Service Manual" in matrix.source
        assert "in a browser" in matrix.source
        ids = {c.id for c in matrix.classes}
        assert_derate(matrix, [c for c in cases if c[0] in ids])
    assert [c.id for c in REAR.classes] == ["A2", "A3", "A4"], "rear: up to 45 °C only"
    assert [(c.id, c.max_c, c.derate_m_per_c) for c in FRONT.classes] == [
        ("A2", 35, 300), ("A3", 40, 175), ("A4", 45, 125), ("Edge1", 50, 80), ("Edge2", 55, 80),
    ]


def test_every_xr7620_preset_gets_an_answer():
    presets = {p.id: parts_of(p.config) for p in CONFIG_PRESETS if p.config.platform == "xr7620"}
    assert set(presets) == {"xr7620-video", "xr7620-l40s", "xr7620-no-gpu"}
    for p in CONFIG_PRESETS:
        if p.config.platform == "xr7620":
            assert_presets_judged(matrix_for(p.config), {p.id: presets[p.id]})
    got = {pid: (ceiling_c(p.config).limit_c, ceiling_c(p.config).part)
           for p in CONFIG_PRESETS if p.config.platform == "xr7620" for pid in [p.id]}
    assert got == {
        "xr7620-video": (45, "a30"), "xr7620-l40s": (40, "l40s"), "xr7620-no-gpu": (45, "e3s"),
    }


def test_the_binding_part_moves_from_card_to_drive_to_optic_to_processor():
    assert ceiling_c(build(storage_media="u2-nvme")).part == "u2-nvme"
    assert ceiling_c(build(storage_media="u2-nvme")).limit_c == 40
    assert ceiling_c(build(storage_media="micron-7400-960", optics="qsfp85")).limit_c == 50
    hot = ceiling_c(build(cpu_tdp_w=195, storage_media="micron-7400-480", optics="sfp"))
    assert (hot.limit_c, hot.part, hot.table) == (45, "cpu-195", "Table 1")
    hottest = ceiling_c(build(cpu_tdp_w=225, storage_media="micron-7400-480", optics="sfp"))
    assert (hottest.limit_c, hottest.part, hottest.table) == (35, "cpu-225", "Table 1")
    assert ceiling_c(build(cpu_tdp_w=165, storage_media="micron-7400-480", optics="sfp")).limit_c == 55


def test_the_manual_settles_table_48_against_table_49():
    """DCI-107's open question: the guide's Table 48 as transcribed held A4
    to processors of at most 120 W and A3 to under 185 W. The manual's
    Table 1 runs the 125 W and 165 W parts through Edge2, which the twin
    follows; a 185 W-class limit survives only on the small cards' rows."""
    for watts in (125, 165):
        free = ceiling_c(build(cpu_tdp_w=watts, storage_media="micron-7400-480", optics="sfp"))
        assert (free.limit_c, free.class_id) == (55, "Edge2")


def test_with_full_length_cards_the_processor_rows_tighten():
    l40s = dict(accels_double_wide=2, gpu_model="l40s")
    assert ceiling_c(build(cpu_tdp_w=165, **l40s)).limit_c == 40
    warm = ceiling_c(build(cpu_tdp_w=195, **l40s))
    assert (warm.limit_c, warm.part, warm.table) == (35, "cpu-195", "Table 4")
    refused = ceiling_c(build(cpu_tdp_w=225, **l40s))
    assert (refused.limit_c, refused.part, refused.table) == (None, "cpu-225", "Table 4")
    # No Edge class with a full-length card, whatever else is fitted.
    edge = ceiling_c(build(accels_double_wide=2, gpu_model="a30",
                           storage_media="micron-7400-480", optics="sfp"))
    assert (edge.limit_c, edge.part, edge.class_id) == (45, "a30", "A4")


def test_the_rear_side_without_full_length_cards_is_read():
    rear = ceiling_c(build(access="rear"))
    assert (rear.limit_c, rear.class_id) == (45, "A4")
    assert ceiling_c(build(access="rear", storage_media="u2-nvme")).limit_c == 35
    assert ceiling_c(build(access="rear", accels_single_wide=2)).limit_c == 35
    assert ceiling_c(build(access="rear", cpu_tdp_w=195)).limit_c == 35
    seventy = ceiling_c(build(access="rear", optics="qsfp70"))
    assert (seventy.limit_c, seventy.part, seventy.table) == (None, "qsfp70", "Table 9")


#: Table 6 (front) and Table 12 (rear) as drawn on Dell's page: the highest
#: inlet each full-length card is supported to, °C.
CARD_CEILINGS = {
    "a100": (45, 40), "a30": (45, 40), "a800": (45, 40), "intel-300": (45, 40),
    "l40s": (40, 40),
}


@pytest.mark.parametrize("card, front_c, rear_c", [(k, *v) for k, v in CARD_CEILINGS.items()])
def test_every_full_length_cards_cell_front_and_rear(card, front_c, rear_c):
    assert set(CARD_CEILINGS) == set(rules.GPU_WATTS)
    cool = dict(accels_double_wide=2, gpu_model=card)
    front = ceiling_c(build(**cool))
    assert (front.limit_c, front.part, front.table) == (front_c, card, "Table 6")
    rear = ceiling_c(build(access="rear", **cool))
    assert (rear.limit_c, rear.part, rear.table) == (rear_c, card, "Table 12")


def test_the_rear_side_with_full_length_cards_is_read():
    """Tables 10 and 12."""
    cards = dict(access="rear", accels_double_wide=2, gpu_model="a30")
    assert ceiling_c(build(cpu_tdp_w=165, **cards)).limit_c == 40
    warm = ceiling_c(build(cpu_tdp_w=195, **cards))
    assert (warm.limit_c, warm.part, warm.table) == (35, "cpu-195", "Table 10")
    hot = ceiling_c(build(cpu_tdp_w=225, **cards))
    assert (hot.limit_c, hot.verdict, hot.table) == (None, "not-supported", "Table 10")
    small = ceiling_c(build(accels_single_wide=1, **cards))
    assert (small.limit_c, small.part, small.table) == (
        None, "a2-l4-beside-full-length", "Table 12")
    for media in ("u2-nvme", "micron-7400-960", "micron-7400-480"):
        cold = ceiling_c(build(storage_media=media, **cards))
        assert (cold.limit_c, cold.part, cold.table) == (35, media, "Table 12"), media
    assert ceiling_c(build(optics="qsfp70", **cards)).verdict == "not-supported"
    # 1 °C per 175 m above 900 m: Table 12's 40 °C falls in A3.
    assert round(ceiling_c(build(**cards), 1500).limit_c, 1) == 36.6


#: Tables 1, 4, 7 and 10 as drawn: the highest class each processor row is
#: supported at, by chassis side and full-length card. None = refused.
CPU_ROWS = {
    ("front", 0): {125: 55, 165: 55, 195: 45, 225: 35},
    ("front", 1): {125: 45, 165: 45, 195: 35, 225: None},
    ("rear", 0): {125: 45, 165: 45, 195: 35, 225: 35},
    ("rear", 1): {125: 45, 165: 45, 195: 35, 225: None},
}


def test_the_processor_rows_match_the_four_tables_cell_by_cell():
    for (side, cards), rows in CPU_ROWS.items():
        matrix = rules.MATRICES[(side, bool(cards))]
        for watts, top in rows.items():
            cells = matrix.parts[f"cpu-{watts}"]
            ok = [c for c in matrix.classes
                  if c.id in cells and cells[c.id].verdict == "std"]
            assert (max(c.max_c for c in ok) if ok else None) == top, (side, cards, watts)


def test_what_the_tables_do_not_list_gets_no_ceiling():
    spinning = ceiling_c(build(drive_type="hdd"))
    assert (spinning.limit_c, spinning.part, spinning.verdict) == (None, "hdd", "not-listed")
    assert "not listed" in describe(build(drive_type="hdd"))


def test_describe_names_the_part_the_table_and_the_assumption():
    text = describe(XR7620_L40S, 1500)
    assert "36.6 °C" in text and "NVIDIA L40S" in text and "Table 6" in text
    assert "1 °C per 175 m" in text and "assumption" in text
    plain = describe(build(storage_media="micron-7400-480", optics="sfp"), 1500)
    assert "47.5 °C" in plain and "Edge2 class itself" in plain and "assumption" not in plain


# --- validation ------------------------------------------------------------------


def rule(cfg: ServerConfig, rule_id: str, **env):
    found = [v for v in validate(Scenario(config=cfg, environment=Environment(**env)))
             if v.rule_id == rule_id]
    return found[0] if found else None


def test_a_third_double_width_card_is_rejected():
    assert rule(build(accels_double_wide=2, gpu_model="a30"), "xr7620-cards").level == "ok"
    third = rule(build(accels_double_wide=3, gpu_model="a30"), "xr7620-cards")
    assert third.level == "error" and "2 at most" in third.message
    with pytest.raises(ValueError):
        build_five = ServerConfig(platform="xr7620", accels_double_wide=5)
        del build_five


def test_an_l40s_with_processors_over_the_table_4_rows_is_held_or_rejected():
    ok = build(accels_double_wide=2, gpu_model="l40s", cpu_tdp_w=165)
    assert rule(ok, "xr7620-ceiling").level == "ok"
    held = rule(build(accels_double_wide=2, gpu_model="l40s", cpu_tdp_w=195), "xr7620-ceiling", inlet_c=40)
    assert held.level == "warning" and "35.0 °C" in held.message and "195 W processors" in held.message
    bad = rule(build(accels_double_wide=2, gpu_model="l40s", cpu_tdp_w=225), "xr7620-ceiling")
    assert bad.level == "error" and "Table 4" in bad.source


def test_the_small_cards_processor_conditions_are_enforced():
    beside = dict(accels_double_wide=2, gpu_model="a30", accels_single_wide=1)
    assert rule(build(cpu_tdp_w=165, **beside), "xr7620-card-cpu") is None
    bad = rule(build(cpu_tdp_w=195, **beside), "xr7620-card-cpu")
    assert bad.level == "error" and "185 W" in bad.message and "Table 6" in bad.source
    assert rule(build(access="rear", accels_single_wide=1, cpu_tdp_w=195), "xr7620-card-cpu") is None
    rear = rule(build(access="rear", accels_single_wide=1, cpu_tdp_w=225), "xr7620-card-cpu")
    assert rear.level == "error" and "205 W" in rear.message and "Table 9" in rear.source
    assert rule(build(cpu_tdp_w=225), "xr7620-card-cpu") is None, "no small card, no rule"


def test_no_listed_card_exceeds_the_cable():
    assert max(rules.GPU_WATTS.values()) == rules.GPU_CABLE_MAX_W == 350
    for key, watts in rules.GPU_WATTS.items():
        assert C("gpu_w_" + key.replace("-", "_")) == watts
        source = CONSTANTS["gpu_w_" + key.replace("-", "_")].source
        assert "read 2026-12-10" in source or "opened 2026-12-10" in source


def test_the_ceiling_rule_follows_the_inlet_and_the_altitude():
    assert rule(XR7620_VIDEO, "xr7620-ceiling", inlet_c=45).level == "ok"
    over = rule(XR7620_VIDEO, "xr7620-ceiling", inlet_c=46)
    assert over.level == "warning" and "1.0 °C over" in over.message
    high = rule(XR7620_VIDEO, "xr7620-ceiling", inlet_c=45, altitude_m=1500)
    assert high.level == "warning" and "40.2 °C" in high.message
    rear = build(access="rear", accels_double_wide=2)
    assert rule(rear, "xr7620-ceiling", inlet_c=40).level == "ok"
    assert rule(rear, "xr7620-ceiling", inlet_c=41).level == "warning"
    refused = rear.model_copy(update={"accels_single_wide": 1})
    assert rule(refused, "xr7620-ceiling").level == "error"
    for v in validate(Scenario(config=XR7620_VIDEO)):
        assert v.source.strip(), v.rule_id
    assert rule(XR7620_VIDEO, "altitude", altitude_m=1500) is None, "the class slopes replace it"


def test_processor_tiers_and_supplies_are_the_xr7620s():
    assert PLATFORM_TDP_TIERS["xr7620"] == list(rules.CPU_TIERS_W)
    assert rule(build(cpu_tdp_w=205), "cpu-tier").level == "error"
    assert rule(build(psu_capacity_w=800), "xr7620-psu").level == "error"
    assert "1050 W" in rule(build(psu_capacity_w=1400), "xr7620-psu").message
    assert effective_psu_w(build(psu_capacity_w=1400)) == 1050
    assert effective_psu_w(build(psu_capacity_w=1100)) == 1050
    assert effective_psu_w(CELL_SITE) == CELL_SITE.psu_capacity_w


def test_the_other_platforms_are_untouched():
    scenario = Scenario(config=CELL_SITE, workload=RAN)
    ids = {v.rule_id for v in validate(scenario)}
    assert not any(i.startswith("xr7620") for i in ids)
    trace, log, summary = simulate(scenario)
    assert annotate(scenario, log, summary) == (log, summary)
    assert summary.ceiling_c is None and summary.ceiling_part == ""
    assert all(s.gpu_power_w == 0 and not s.gpu_throttling for s in trace)
    ignored = rule(CELL_SITE.model_copy(update={"accels_double_wide": 2}), "double-wide")
    assert ignored.level == "warning"
    with_cards = simulate(Scenario(config=CELL_SITE.model_copy(update={"accels_double_wide": 2}), workload=RAN))
    assert [s.dc_power_w for s in with_cards[0]] == [s.dc_power_w for s in trace]


# --- the engine on the new platform ------------------------------------------------


XR_PROFILE = TraceProfile(
    no_phases="per-tick physics trace: one state per timestep, no narrative phases",
    anatomy=XR7620_ANATOMY,
    painted=("region_temps",),
    clock="t",
)


@pytest.mark.parametrize("cfg", [XR7620_VIDEO, XR7620_L40S, XR7620_NO_GPU], ids=["video", "l40s", "no-gpu"])
def test_the_xr7620_trace_paints_its_own_map_and_balances(cfg):
    trace, _, _ = simulate(Scenario(config=cfg, workload=VIDEO, duration_s=300))
    assert_trace_invariants(trace, XR_PROFILE)
    for s in trace:
        parts = (s.cpu_power_w + s.accel_power_w + s.gpu_power_w + s.dimm_power_w
                 + s.drive_power_w + s.io_power_w + s.platform_power_w + s.fan_power_w)
        assert abs(parts - s.dc_power_w) <= 0.5, s.t
        assert s.alive_fans == 6


def test_the_cards_are_a_third_heat_source_behind_the_processors():
    with_cards, _, _ = simulate(Scenario(config=XR7620_VIDEO, workload=VIDEO, duration_s=600))
    without, _, _ = simulate(Scenario(config=XR7620_NO_GPU, workload=VIDEO, duration_s=600))
    last, bare = with_cards[-1], without[-1]
    assert last.gpu_power_w == pytest.approx(2 * 165, abs=0.1), "two A30s at full load"
    assert bare.gpu_power_w == 0
    assert last.dc_power_w > bare.dc_power_w + 300
    # The card inhales air the processors have heated: it runs hotter than
    # the same card would on inlet air alone.
    alone = last.inlet_effective_c + 165 * C("gpu_r_th")
    assert last.gpu_temp_c > alone
    assert last.region_temps["gpu-1"] == last.region_temps["gpu-2"] == round(last.gpu_temp_c, 1)
    assert last.region_temps["cpu1"] == last.region_temps["cpu2"]
    assert bare.region_temps["gpu-1"] < last.region_temps["gpu-1"]


def test_two_sockets_draw_twice_one():
    one = simulate(Scenario(config=XR7620_NO_GPU, workload=VIDEO, duration_s=120))[0][-1]
    idle, tdp = C("cpu_idle_fraction") * 165, 165
    per_socket = idle + (tdp - idle) * 0.5 ** C("cpu_util_exponent")
    assert one.cpu_power_w == pytest.approx(2 * per_socket, abs=0.1)


def test_the_maps_are_two_and_the_xr7620s_is_well_formed():
    assert anatomy_for("xr7620") is XR7620_ANATOMY
    assert anatomy_for("xr8000") is anatomy_for("xr4000") is anatomy_for("") is ANATOMY
    m = XR7620_ANATOMY
    assert (m.width, m.height) == (ANATOMY.width, ANATOMY.height), "no layout shift between platforms"
    ids = [r.id for r in m.regions]
    assert len(ids) == len(set(ids))
    assert {"gpu-1", "gpu-2", "cpu1", "cpu2"} <= set(ids)
    assert len([r for r in m.regions if r.kind == "cooling"]) == C("xr7620_fan_count") == 6
    for i, a in enumerate(m.regions):
        assert 0 <= a.x and a.x + a.w <= m.width and 0 <= a.y and a.y + a.h <= m.height, a.id
        assert a.description.strip(), a.id
        for b in m.regions[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x
                    or a.y + a.h <= b.y or b.y + b.h <= a.y), f"{a.id} overlaps {b.id}"
    by_id = {r.id: r for r in m.regions}
    assert by_id["cpu1"].x + by_id["cpu1"].w <= by_id["gpu-1"].x, "cards sit behind the processors"
    # N+1 fans rests on a review that was read, not on Dell's refused guide (IMP-1291).
    assert any("StorageReview" in src["label"] for src in m.sources)


# --- the lesson -----------------------------------------------------------------------


def test_the_guided_scenarios_log_names_the_binding_part_at_each_step():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "who-sets-the-ceiling")
    response = _run(g.scenario)
    lines = [e for e in response.log if "Dell's tables put this build's ceiling" in e.message]
    steps = [(0, 35), (120, 40), (240, 45), (360, 50), (480, 55)]
    assert [e.t for e in lines] == [t for t, _ in steps]
    for entry, (_, inlet) in zip(lines, steps):
        assert "45.0 °C" in entry.message and "NVIDIA A30 (full-length GPU)" in entry.message
        assert "Table 6" in entry.message
        assert "Installation and Service Manual" in entry.message
        assert "could also be read" not in entry.message, "the drawn page settles the cell"
        assert f"The inlet is {inlet} °C" in entry.message
        assert entry.severity == ("warning" if inlet > 45 else "info")
    assert "5.0 °C over it" in lines[3].message and "10.0 °C over it" in lines[4].message
    assert [e.t for e in response.log] == sorted(e.t for e in response.log)
    s = response.summary
    assert (s.ceiling_c, s.ceiling_part, s.ceiling_table) == (45.0, "NVIDIA A30 (full-length GPU)", "Table 6")


def test_the_margin_dell_kept_is_the_models_air_against_nvidias_rating():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "who-sets-the-ceiling")
    response = _run(g.scenario)
    margins = [e for e in response.log if e.message.startswith("Margin at the ceiling")]
    assert len(margins) == 1, "one line, at the highest step inside the ceiling"
    line = margins[0]
    assert 240 <= line.t < 360, "read at the end of the 45 °C step"
    state = next(s for s in response.trace if s.t == line.t)
    air = lesson.card_air_c(state, 2)
    # The engine's own air behind the processors: the card's temperature
    # less its rise; it must sit above the inlet (the processors heated it).
    assert air > 45
    assert f"settles at {air:.1f} °C" in line.message
    assert f"{55 - air:+.1f} °C" in line.message and "PB-10418-001_v03" in line.message
    # A card with no datasheet read gets no margin line.
    l40s = g.scenario.model_copy(update={"config": XR7620_L40S})
    assert not [e for e in _run(l40s).log if e.message.startswith("Margin")]


def test_the_margin_reads_the_air_the_engine_computes():
    """With no card fitted the engine reports the air behind the processors
    as ``gpu_temp_c`` directly; one watt-free card check pins the helper."""
    trace, _, _ = simulate(Scenario(config=XR7620_VIDEO, workload=VIDEO, duration_s=400))
    last = trace[-1]
    rise = (last.gpu_power_w / 2) * C("gpu_r_th")
    assert lesson.card_air_c(last, 2) == pytest.approx(last.gpu_temp_c - rise)


def test_the_log_follows_the_build_and_the_altitude():
    def first_line(cfg, altitude_m):
        scenario = Scenario(config=cfg, workload=VIDEO, duration_s=30,
                            environment=Environment(inlet_c=35, altitude_m=altitude_m))
        return _run(scenario)
    assert "NVIDIA L40S" in first_line(XR7620_L40S, 0).log[0].message
    assert "E3.S drives" in first_line(XR7620_NO_GPU, 0).log[0].message
    high = first_line(XR7620_L40S, 1500)
    assert high.summary.ceiling_c == 36.6 and "36.6 °C" in high.log[0].message
    assert first_line(XR7620_VIDEO, 1500).summary.ceiling_c == 40.2
    assert first_line(XR7620_NO_GPU, 1500).summary.ceiling_c == 40.2


def test_an_inlet_event_after_the_run_ends_adds_no_line():
    scenario = Scenario(config=XR7620_VIDEO, duration_s=60,
                        events=[SimEvent(at_s=30, action="set-inlet", value=50),
                                SimEvent(at_s=600, action="set-inlet", value=55)])
    log = _run(scenario).log
    lines = [e for e in log if e.message.startswith("Dell's tables")]
    assert [e.t for e in lines] == [0, 30]
    assert not [e for e in log if e.message.startswith("Margin")], "no step settles"
