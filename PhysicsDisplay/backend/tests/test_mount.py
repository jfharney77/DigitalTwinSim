"""Every model preset has the mount record of the monitor it is named after (DCI-405)."""

from app.mount import MOUNTS, PROFILE_IDS
from app.presets import MODEL_PRESETS
from twinkit.mount import problems


def test_a_record_for_every_preset_and_no_other():
    assert set(PROFILE_IDS) == set(MOUNTS) == {p.id for p in MODEL_PRESETS}


def test_each_record_is_the_monitor_the_preset_names():
    for preset in MODEL_PRESETS:
        record = MOUNTS[preset.id]
        assert f"{record.model}-class" in preset.blurb, preset.id
        assert problems(record) == []


def test_the_page_that_states_no_stand_weight_or_pattern_carries_none():
    up = MOUNTS["miniled-32"]
    assert up.panel_kg == 11.29 and up.with_stand_kg is None and up.vesa_mm is None
