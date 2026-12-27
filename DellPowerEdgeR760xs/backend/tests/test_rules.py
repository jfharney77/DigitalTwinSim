"""Dell's Table 3 as data, every number sourced, and the footnote rules."""

from __future__ import annotations

import pytest

from app import rules
from app.rules import (
    A2_GPU,
    ALL_ROWS,
    BOSS,
    CONFIGS,
    NUMBER_SOURCES,
    RESTRICTIONS,
    Build,
    check,
    exclusions_of,
    fan_cap_pct,
    fans,
    heat_sink,
)
from twinkit.testing import assert_matrix_sourced


def test_every_row_and_config_carries_a_source():
    for row in ALL_ROWS:
        assert row.source.startswith("ISM thermal restriction matrix"), row.id
        assert len(row.cells) == len(CONFIGS), row.id
    for cfg in CONFIGS:
        assert cfg.source, cfg.id


def test_every_named_number_has_a_source():
    for name, source in NUMBER_SOURCES.items():
        assert hasattr(rules, name), name
        assert source.strip(), name
    # Every module-level integer constant is in the sourced list.
    ints = [n for n, v in vars(rules).items() if n.isupper() and isinstance(v, int) and not isinstance(v, bool)]
    assert set(ints) <= set(NUMBER_SOURCES), sorted(set(ints) - set(NUMBER_SOURCES))


def test_the_matrix_is_sourced():
    assert_matrix_sourced(RESTRICTIONS)


def test_cells_are_the_documented_temperatures():
    for row in ALL_ROWS:
        for c in row.cells:
            assert c is None or c in (30, 35, 40, 45), row.id


def test_a2_not_supported_in_both_12x35_columns_only():
    cols = [c.id for c, v in zip(CONFIGS, A2_GPU.cells) if v is None]
    assert cols == ["12x35", "12x35r"]


def test_boss_is_35_everywhere():
    assert set(BOSS.cells) == {35}


def test_every_none_cell_refuses_in_the_matrix():
    for row in ALL_ROWS:
        for cfg, v in zip(CONFIGS, row.cells):
            if v is None:
                pid = f"{row.id}@{cfg.id}"
                assert all(cell.verdict == "not-supported" for cell in RESTRICTIONS.parts[pid].values())


def test_fan_cap_is_90_in_every_35_inch_column():
    for cfg in CONFIGS:
        assert fan_cap_pct(cfg.id) == (90 if "x35" in cfg.id else 100), cfg.id
    assert sum(1 for c in CONFIGS if fan_cap_pct(c.id) == 90) == 3


def test_heat_sink_rule():
    assert heat_sink("4514Y", "nobp") == "standard"
    assert heat_sink("5512U", "nobp") == "hpr"
    assert heat_sink("4514Y", "12x35") == "hpr"


def test_fan_zone_1_holds_hpr_gold_only_with_boss_gpu_or_rear():
    assert fans("nobp", False, 0) == ("blank", "std")
    assert fans("nobp", True, 0)[0] == "hpr-gold"
    assert fans("8x35", False, 1) == ("hpr-gold", "hpr-silver")
    assert fans("12x35r", False, 0) == ("hpr-gold", "hpr-silver")


def test_extended_ambient_exclusions():
    assert exclusions_of(Build()) == []
    assert exclusions_of(Build(cpu="6548Y+", config="12x35r", boss=True, gpus=1, psus=1)) == [
        "ext:12x35", "ext:rear", "ext:boss", "ext:cpu-over-185", "ext:pcie-over-25", "ext:one-psu"]
    assert exclusions_of(Build(cpu="5512U")) == []   # 185 W is not above 185 W


@pytest.mark.parametrize("bad", [{"cpu": "8592+"}, {"dimm": "128-5200"}, {"config": "24x35"}, {"gpus": 3}, {"psus": 0}])
def test_unknown_ids_are_refused(bad):
    with pytest.raises(KeyError):
        check(Build(**bad))
