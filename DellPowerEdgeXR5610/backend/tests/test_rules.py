"""The XR5610's two matrices and the four pinned builds (DCI-152)."""

from __future__ import annotations

import itertools

import app.rules
from app.rules import (
    BUILDS,
    CPUS,
    FRONT,
    MATRICES,
    PARTS,
    REAR,
    ceiling,
    orientation_cost,
    part_ceiling,
    site_ceiling,
)
from twinkit.testing import assert_derate, assert_engine_is_pure, assert_matrix_sourced, assert_presets_judged


def test_both_matrices_are_sourced_on_every_cell():
    assert_matrix_sourced(FRONT)
    assert_matrix_sourced(REAR)
    for m in (FRONT, REAR):
        for row in m.parts.values():
            for cell in row.values():
                assert "ISM Table" in cell.table


def test_every_build_is_judged_in_both_chassis():
    presets = {b.id: b.parts for b in BUILDS.values()}
    assert_presets_judged(FRONT, presets)
    assert_presets_judged(REAR, presets)


def test_the_altitude_arithmetic():
    cases = [("A2", 1800, 32.0), ("A3", 1775, 35.0), ("A4", 1525, 40.0), ("Edge1", 1700, 40.0), ("Edge2", 1700, 45.0)]
    assert_derate(FRONT, cases)
    assert_derate(REAR, cases)


def test_telco_build_is_held_to_45_by_its_sas_ssds_in_both_chassis():
    b = BUILDS["telco"].parts
    for ch in ("front", "rear"):
        got = ceiling(b, ch)
        assert got.limit_c == 45.0 and got.binding_parts == ("sas-25",), ch
    assert orientation_cost(b) == 0


def test_inference_build_costs_10_degrees_and_the_gpu_binds_in_both():
    b = BUILDS["inference"].parts
    f, r = ceiling(b, "front"), ceiling(b, "rear")
    assert (f.limit_c, r.limit_c) == (50.0, 40.0)
    assert f.binding_parts == r.binding_parts == ("nvidia-l4",)
    assert orientation_cost(b) == 10.0


def test_sas_drives_move_the_front_binding_part_and_halve_the_cost():
    b = BUILDS["inference-sas"].parts
    assert ceiling(b, "front").binding_parts == ("sas-25",)
    assert ceiling(b, "rear").binding_parts == ("nvidia-l4",)
    assert orientation_cost(b) == 5.0


def test_nvme_build_is_35_either_way_and_orientation_costs_nothing():
    b = BUILDS["nvme"].parts
    for ch in ("front", "rear"):
        got = ceiling(b, ch)
        assert got.limit_c == 35.0 and got.binding_parts == ("nvme-25",)
    assert orientation_cost(b) == 0


def test_inference_front_at_1700_m_equals_rear_at_sea_level():
    b = BUILDS["inference"].parts
    assert site_ceiling(b, "front", 1700) == 40.0 == site_ceiling(b, "rear", 0)
    assert site_ceiling(b, "front", 900) == 50.0


def test_gpus_are_50_front_40_rear_and_never_55():
    for gpu in ("nvidia-a2", "nvidia-l4"):
        assert part_ceiling(gpu, "front") == 50.0 and part_ceiling(gpu, "rear") == 40.0


def test_the_matrix_rows_the_spec_named():
    assert part_ceiling("rdimm-128", "front") == part_ceiling("rdimm-96", "rear") == 35.0
    assert part_ceiling("rdimm-64", "rear") == 55.0
    assert part_ceiling("psu-single", "front") == 50.0 and part_ceiling("psu-pair", "front") == 55.0
    assert part_ceiling("optics-70", "rear") == 35.0 and part_ceiling("optics-85", "rear") == 45.0
    assert part_ceiling("ocp", "rear") == 35.0 and part_ceiling("ocp", "front") is None
    assert part_ceiling("boss-n1", "rear") == 35.0 and part_ceiling("boss-n1", "front") is None
    assert part_ceiling("4514Y", "rear") == 50.0 and part_ceiling("4514Y", "front") == 55.0
    assert REAR.parts["4514Y"]["Edge1"].verdict == "heatsink:HPR"
    assert FRONT.parts["6433N"]["Edge1"].verdict == "heatsink:HPR"
    assert set(FRONT.parts) >= set(CPUS) and set(REAR.parts) >= set(CPUS)


def test_a_part_with_no_row_refuses_the_build_in_that_chassis():
    got = ceiling(("6421N", "ocp"), "front")
    assert got.limit_c is None and got.refused_by == ("ocp",)


def test_adding_a_part_never_raises_the_ceiling():
    """Property: over every pair of listed parts, in both chassis."""
    ids = sorted(PARTS)
    for ch, m in MATRICES.items():
        listed = [p for p in ids if p in m.parts]
        for a, b in itertools.combinations(listed, 2):
            alone = ceiling((a,), ch).limit_c
            both = ceiling((a, b), ch).limit_c
            if alone is None:
                assert both is None
            elif both is not None:
                assert both <= alone + 1e-9, (ch, a, b)


def test_rules_module_is_pure():
    assert_engine_is_pure(app.rules)
