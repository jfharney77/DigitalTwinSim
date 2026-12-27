"""The twin's mount records name the two monitors the twin models (DCI-405)."""

from app.anatomy import ANATOMY
from app.mount import MOUNTS, PROFILE_IDS
from app.profiles import FACTS, PROFILES
from twinkit.mount import fits_vesa, in_range, problems


def test_one_record_for_each_profile_the_twin_serves():
    assert set(MOUNTS) == set(PROFILE_IDS) == set(PROFILES) == {"aw2725q", "aw2725d"}
    for pid, record in MOUNTS.items():
        assert record.model == PROFILES[pid].model
        assert problems(record) == []
        assert record.read_on.isoformat() == "2026-12-18"
        assert record.source_url == PROFILES[pid].url
        assert record.vesa_mm == ((100, 100),) and record.diagonal_in == 26.7


def test_the_weights_are_the_ones_the_profiles_hold():
    q, d = MOUNTS["aw2725q"], MOUNTS["aw2725d"]
    assert MOUNTS["aw2725q"].model in ANATOMY.name
    assert (q.panel_kg, q.with_stand_kg) == (4.30, 6.79) == FACTS["q_weight"].value
    assert (d.panel_kg, d.with_stand_kg) == (3.92, 6.35) == FACTS["d_weight"].value


def test_both_sit_inside_a_2_2_to_10_kg_arm_with_a_100_mm_plate():
    for record in MOUNTS.values():
        assert fits_vesa(record, (100, 100)) is True
        assert in_range(record, 2.2, 10.0)
