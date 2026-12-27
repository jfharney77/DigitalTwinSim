"""Dell's rules for the R760xd2, one test per rule, each quoting where it
was read (the ISM pages named in app/rules.py, read 2026-12-10)."""

from __future__ import annotations

import itertools

import pytest

from app.engine import judge
from app.rules import (
    CONFIG_IDS,
    RESTRICTIONS,
    TDPS,
    Build,
    class_for_room,
    parts_of,
)
from twinkit.restrictions import build_ceiling
from twinkit.testing import assert_derate, assert_matrix_sourced, assert_presets_judged


def _refused(**kw) -> bool:
    return judge(Build(**kw)).refused


def test_the_matrix_is_sourced_on_every_cell():
    assert_matrix_sourced(RESTRICTIONS)


def test_altitude_slopes_are_each_classes_own():
    """Environmental specifications, Tables 1 to 3: 1 °C per 300, 175 and 125 m above 900 m."""
    assert_derate(RESTRICTIONS, [("A2", 1800, 32.0), ("A3", 1775, 35.0), ("A4", 1525, 40.0)])


def test_every_build_the_twin_offers_gets_an_answer():
    presets = {}
    for tdp, cfg, rear, gpu in itertools.product(TDPS, CONFIG_IDS, (True, False), ("none", "a2")):
        presets[f"{tdp}/{cfg}/{rear}/{gpu}"] = parts_of(Build(tdp=tdp, config=cfg, rear=rear, gpu=gpu))
    assert_presets_judged(RESTRICTIONS, presets)


def test_rooms_map_to_the_lowest_class_that_reaches_them():
    assert [class_for_room(t) for t in (25, 30, 35, 40, 45)] == ["A2", "A2", "A2", "A3", "A4"]


@pytest.mark.parametrize("cfg", CONFIG_IDS)
@pytest.mark.parametrize("tdp", TDPS)
def test_table_3_every_cell_at_35_c(tdp, cfg):
    """Table 3: 125 W and 150 W at 35 °C everywhere; 165 W and 185 W NA in
    configuration 1 ("Maximum CPU TDP supported is 185 W in configuration 2
    and configuration 3")."""
    want_refused = tdp >= 165 and cfg.startswith("cfg1")
    assert _refused(tdp=tdp, config=cfg, room_c=35) is want_refused


def test_a4_bars_185_w():
    """Thermal air restrictions, A4: "CPU TDP equal or greater than 185 W are not supported"."""
    assert _refused(tdp=185, config="cfg2", rear=False, room_c=45)
    assert not _refused(tdp=165, config="cfg2", rear=False, room_c=45)
    assert not _refused(tdp=185, config="cfg2", rear=False, room_c=40)


@pytest.mark.parametrize("room", [40, 45])
def test_rear_module_is_not_supported_at_a3_or_a4(room):
    """"Rear storage module is not supported." (fresh air, A3, A4)"""
    assert _refused(tdp=125, config="cfg2", rear=True, room_c=room)
    assert not _refused(tdp=125, config="cfg2", rear=False, room_c=room)


def test_gpu_only_in_configuration_3_at_30_c():
    """Table 4: GPUs only in configuration 3; low-profile A2 up to 30 °C (86 °F)."""
    for cfg in CONFIG_IDS:
        assert _refused(tdp=125, config=cfg, gpu="a2", room_c=30) is (cfg != "cfg3")
    assert _refused(tdp=125, config="cfg3", gpu="a2", room_c=35)
    assert _refused(tdp=125, config="cfg3", rear=False, gpu="a2", room_c=40)
    s = judge(Build(tdp=125, config="cfg3", gpu="a2", room_c=30))
    assert (s.ceiling_c, s.ceiling_part) == (30, "NVIDIA A2 GPU")


def test_96_gb_dimms_need_30_c_everywhere():
    """Matrix notes: "96 GB memory ... require a 30°C ambient limit" in all configurations."""
    for cfg in CONFIG_IDS:
        assert not _refused(tdp=125, config=cfg, dimm_gb=96, room_c=30)
        assert _refused(tdp=125, config=cfg, dimm_gb=96, room_c=35)


def test_boss_rules():
    """Notes: the 960 GB BOSS in configurations 2 and 3 needs 30 °C. Air
    restrictions: "BOSS-N1 (M.2) module is not supported" at fresh air, A3, A4."""
    assert _refused(tdp=125, config="cfg2", boss="960", room_c=35)
    assert not _refused(tdp=125, config="cfg1-4x35", boss="960", room_c=35)
    assert not _refused(tdp=125, config="cfg2", boss="480", room_c=35)
    assert _refused(tdp=125, config="cfg2", rear=False, boss="480", room_c=40)


def test_two_psus_in_redundant_mode_above_a2():
    """"Two PSUs are required in redundant mode." (fresh air, A3, A4)"""
    assert not _refused(tdp=125, config="cfg2", psus=1, room_c=35)
    assert _refused(tdp=125, config="cfg2", rear=False, psus=1, room_c=40)


def test_a_refusal_names_its_rule():
    s = judge(Build(tdp=185, config="cfg2", room_c=45))
    assert s.refused and "185 W" in s.reason and "not supported" in s.reason
    assert any(line.refused and line.table for line in s.lines)


def test_the_ceiling_of_a_bare_build_is_a4():
    c = build_ceiling(RESTRICTIONS, parts_of(Build(tdp=125, config="cfg2", rear=False)))
    assert (c.class_id, c.sea_level_c) == ("A4", 45.0)
