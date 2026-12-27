"""Geometry/data invariants for the G-SYNC signal-chain map."""

from typing import get_args

from app.anatomy import ANATOMY, DISPLAY_SIDE, SIGNAL_ORDER, SOURCE_SIDE
from app.engine import CHAIN, TRIGGER
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size_and_described():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert r.description.strip() and r.label.strip(), r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            apart = (a.x + a.w <= b.x or b.x + b.w <= a.x
                     or a.y + a.h <= b.y or b.y + b.h <= a.y)
            assert apart, (a.id, b.id)


def test_every_kind_is_drawn_exactly_once():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind


def test_every_region_is_on_one_side_or_is_the_cable():
    assert set(SOURCE_SIDE) | set(DISPLAY_SIDE) | {"cable"} == set(BY_ID)
    assert not set(SOURCE_SIDE) & set(DISPLAY_SIDE)


def test_the_cable_is_the_boundary_between_computer_and_monitor():
    cable = BY_ID["cable"]
    for rid in SOURCE_SIDE:
        r = BY_ID[rid]
        assert r.x + r.w <= cable.x, rid
    for rid in DISPLAY_SIDE:
        assert BY_ID[rid].x >= cable.x + cable.w, rid


def test_the_one_thing_that_starts_a_scan_is_on_the_gpus_side():
    """The twin's idea in space: the display waits for the GPU, so the only
    region of kind ``timing`` sits left of the cable and nothing on the
    monitor's side is one."""
    (trigger,) = _of("timing")
    assert trigger.id == TRIGGER == "output"
    assert trigger.id in SOURCE_SIDE
    assert trigger.x + trigger.w <= BY_ID["cable"].x
    for rid in DISPLAY_SIDE:
        assert BY_ID[rid].kind != "timing", rid
    # ... and it is the last thing on the computer's side before the cable.
    assert trigger.x + trigger.w == max(
        BY_ID[rid].x + BY_ID[rid].w for rid in SOURCE_SIDE)


def test_the_signal_path_reads_left_to_right():
    assert SIGNAL_ORDER == CHAIN
    centres = [BY_ID[rid].x + BY_ID[rid].w / 2 for rid in SIGNAL_ORDER]
    assert centres == sorted(centres) and len(set(centres)) == len(centres)
    # Neighbours on the path never overlap horizontally.
    for a, b in zip(SIGNAL_ORDER, SIGNAL_ORDER[1:]):
        assert BY_ID[a].x + BY_ID[a].w <= BY_ID[b].x, (a, b)
    # The cable sits level with the row it joins.
    cable, out, scaler = BY_ID["cable"], BY_ID["output"], BY_ID["scaler"]
    for r in (out, scaler):
        assert r.y <= cable.y and cable.y + cable.h <= r.y + r.h


def test_the_panel_is_the_largest_region():
    panel = BY_ID["panel"]
    for r in ANATOMY.regions:
        if r.id != "panel":
            assert panel.w * panel.h > r.w * r.h, r.id


def test_the_backlight_lies_under_the_panel_at_the_same_width():
    panel, bl = BY_ID["panel"], BY_ID["backlight"]
    assert (bl.x, bl.w) == (panel.x, panel.w)
    assert bl.y >= panel.y + panel.h


def test_the_2013_module_is_history_drawn_above_the_scaler_that_replaced_it():
    module, scaler = BY_ID["module-2013"], BY_ID["scaler"]
    assert module.kind == "history"
    assert (module.x, module.w) == (scaler.x, scaler.w)
    assert module.y + module.h <= scaler.y
    assert "module-2013" not in SIGNAL_ORDER      # no frame passes through it


def test_the_driver_settings_sit_above_what_they_govern():
    policy = BY_ID["policy"]
    for rid in ("framebuffer", "output"):
        r = BY_ID[rid]
        assert policy.y + policy.h <= r.y
        assert policy.x <= r.x and r.x + r.w <= policy.x + policy.w


def test_sources_and_stats_are_present_and_honest():
    assert len(ANATOMY.sources) >= 5
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    values = " ".join(s.value for s in ANATOMY.stats)
    assert "illustrative" in values.lower()
    assert "NVIDIA's claim" in values
    assert ANATOMY.photo is None and all(r.photo is None for r in ANATOMY.regions)
