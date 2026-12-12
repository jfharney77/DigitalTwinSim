"""Dell's rows as data: sourced, transcribed faithfully, and read by a pure
``verdict``."""

from __future__ import annotations

import pytest

import app.rules
from app.rules import (
    CPUS,
    DEFAULT_BUILD,
    RISER_CONFIGS,
    ROOM_MATRIX,
    RULES,
    blocked,
    configs_selectable,
    gpu_max,
    processors_allowed,
    verdict,
)
from twinkit.testing import assert_engine_is_pure, assert_matrix_sourced

TWO = DEFAULT_BUILD._replace(sockets=2, riser=2, chassis="24x25", psus=2, dimm_gb=32)


def test_the_rules_module_is_pure():
    assert_engine_is_pure(app.rules)


def test_every_cell_and_class_names_its_source():
    assert_matrix_sourced(ROOM_MATRIX)


def test_every_rule_quotes_a_dell_page():
    for r in RULES.values():
        assert r.quote and r.source and ("dell.com" in r.url or "delltechnologies.com" in r.url), r.id
    assert [r.id for r in RULES.values() if not r.verified] == ["gpu-12x35"]


def test_every_finding_cites_a_known_rule():
    for b in (DEFAULT_BUILD, TWO, TWO._replace(ashrae="A4", gpu="a2", gpu_count=2, rear=True, psus=1)):
        assert {f.rule for f in verdict(b)} <= set(RULES)


def test_the_processor_list_is_the_product_page():
    assert len(CPUS) == 18 and CPUS[0].model == "9124"
    assert processors_allowed("A3") == processors_allowed("A4") == ["9124", "9224"]
    assert len(processors_allowed("A2")) == 18


def test_table_2_has_sixteen_rows_and_one_for_one_processor():
    assert [r.number for r in RISER_CONFIGS] == list(range(16))
    assert configs_selectable(1) == [9] and len(configs_selectable(2)) == 15
    nine = RISER_CONFIGS[9]
    assert (nine.x8_cpu1, nine.x16_cpu1, nine.x8_cpu2, nine.x16_cpu2) == (2, 1, 0, 0)
    assert [r.number for r in RISER_CONFIGS if r.rear_storage] == [6, 7, 10, 11]


def test_a_two_processor_config_is_blocked_on_one_processor():
    assert blocked(DEFAULT_BUILD._replace(riser=2))
    assert not blocked(TWO)


@pytest.mark.parametrize("change, rule", [
    ({"cpu": "9654"}, "hot-cpu"), ({"dimm_gb": 64}, "hot-dimm"), ({"psus": 1}, "hot-psu"),
    ({"gpu": "a2", "gpu_count": 2}, "hot-gpu"), ({"rear": True, "riser": 7}, "hot-rear"),
])
@pytest.mark.parametrize("room", ["A3", "A4"])
def test_each_warm_room_line_blocks_alone(change, rule, room):
    warm = TWO._replace(ashrae=room)
    assert not blocked(warm)
    b = warm._replace(**change)
    assert rule in {f.rule for f in verdict(b) if f.verdict == "blocks"}
    assert rule not in {f.rule for f in verdict(b._replace(ashrae="A2")) if f.verdict == "blocks"}


def test_gpu_maximums_are_the_config_tables():
    assert gpu_max(TWO._replace(riser=4), "dw") == 2
    assert gpu_max(TWO._replace(riser=5), "dw") == 1
    assert gpu_max(TWO._replace(riser=2), "a2") == 6
    assert gpu_max(TWO._replace(riser=4, chassis="12x35"), "dw") == 0
    assert gpu_max(DEFAULT_BUILD, "a2") == 0  # 12 x 3.5-inch (guide, as quoted)
    assert gpu_max(DEFAULT_BUILD._replace(chassis="24x25"), "a2") == 2  # Table 14


def test_the_classes_carry_the_manuals_slopes():
    assert [(c.id, c.max_c, c.derate_m_per_c) for c in ROOM_MATRIX.classes] == [
        ("A2", 35, 300), ("A3", 40, 175), ("A4", 45, 125)]
