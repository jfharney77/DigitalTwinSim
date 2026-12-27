"""The multiplier ladder (TI-002): input rate, frames shown and added wait for
every frame-generation setting on one scene."""

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    LADDER_SCENES,
    MULTIPLIERS,
    PANEL_HZ,
    SCENE_RENDER_US_1080P,
    SMALL_GAIN_FRAMES,
    ladder_table,
    max_rendered_fps,
    multiplier_ladder,
    simulate,
    small_gains,
)
from app.main import app

client = TestClient(app)


def test_the_ladder_covers_every_scene_and_multiplier():
    assert set(LADDER_SCENES) == set(SCENE_RENDER_US_1080P)
    for scene in LADDER_SCENES:
        assert [r.multiplier for r in multiplier_ladder(scene)] == list(MULTIPLIERS)


@pytest.mark.parametrize("scene", LADDER_SCENES)
def test_no_row_renders_past_the_panel_or_the_card(scene):
    for r in multiplier_ladder(scene):
        fits = max_rendered_fps(scene, "performance", r.multiplier, True, r.multiplier > 1)
        assert r.rendered_fps * r.multiplier <= PANEL_HZ
        assert r.rendered_fps <= fits
        assert r.rendered_fps == min(fits, PANEL_HZ // r.multiplier)
        assert r.card_fps == fits
        assert r.panel_limited == (fits > PANEL_HZ // r.multiplier)
        assert r.frames_shown == r.rendered_fps * r.multiplier


def test_the_standard_scene_table():
    rows = multiplier_ladder("standard")
    assert [r.rendered_fps for r in rows] == [73, 65, 62, 59, 48, 40]
    assert [r.frames_shown for r in rows] == [73, 130, 186, 236, 240, 240]
    assert [r.added_wait_ms for r in rows] == [0, 7.692, 10.753, 12.712, 16.667, 20.833]
    assert [r.cost_estimated for r in rows] == [False, False, True, False, True, True]


def test_the_4x_row_is_the_traces_generate_step():
    row = multiplier_ladder("standard")[3]
    step = next(s for s in simulate() if s.phase == "generate")
    assert (row.rendered_fps, row.frames_shown, row.added_wait_ms) == (
        step.rendered_frames,
        step.frames_out,
        step.hold_back_ms,
    )
    assert (row.rendered_fps, row.frames_shown, row.added_wait_ms) == (59, 236, 12.712)


@pytest.mark.parametrize("scene", LADDER_SCENES)
def test_input_rate_never_rises_with_the_multiplier(scene):
    reads = [r.rendered_fps for r in multiplier_ladder(scene)]
    assert reads == sorted(reads, reverse=True)


def test_5x_and_6x_add_almost_no_frames_and_lose_input_reads():
    rows = multiplier_ladder("standard")
    assert small_gains(rows) == [5, 6]
    four, five, six = rows[3], rows[4], rows[5]
    assert (five.frames_shown - four.frames_shown, four.rendered_fps - five.rendered_fps) == (4, 11)
    assert (six.frames_shown - four.frames_shown, four.rendered_fps - six.rendered_fps) == (4, 19)
    assert all(r.frames_added < SMALL_GAIN_FRAMES for r in (five, six))
    # The heavier scenes never fill the panel early enough for that.
    for scene in LADDER_SCENES:
        if scene != "standard":
            assert small_gains(multiplier_ladder(scene)) == []


def test_the_notes_quote_the_rows():
    notes = {s.scene: s.note for s in ladder_table().scenes}
    assert "5X shows 4 more frames a second than 4X and reads input 11 fewer times" in notes["standard"]
    assert "6X shows 4 more frames a second than 4X and reads input 19 fewer times" in notes["standard"]
    assert "every step up the ladder shows more frames" in notes["heaviest"]


def test_native_fps_identifies_each_scene():
    """The UI finds a step's scene by its native frame rate."""
    fps = [s.native_fps for s in ladder_table().scenes]
    assert len(set(fps)) == len(fps)
    standard = next(s for s in ladder_table().scenes if s.scene == "standard")
    assert simulate()[0].cf_native_fps == standard.native_fps


def test_the_trace_response_carries_the_ladder_at_every_level():
    seen = set()
    for level in (1, 3, 5):
        body = client.get(f"/api/pixels?level={level}").json()
        table = body["multipliers"]
        assert [s["scene"] for s in table["scenes"]] == list(LADDER_SCENES)
        assert table["scenes"][0]["rows"][3]["renderedFps"] == 59
        seen.add((table["pointer"], table["basis"], table["scenes"][0]["note"]))
    assert len(seen) == 3


def test_the_what_if_that_changes_the_render_model_has_no_ladder():
    assert client.get("/api/pixels?scenario=fixed-share").json()["multipliers"] is None
    assert client.get("/api/pixels?scenario=input-starved").json()["multipliers"]
