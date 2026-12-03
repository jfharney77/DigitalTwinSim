"""Geometry/data invariants for the NVIDIA Reflex click-to-photon map."""

from typing import get_args

from app.anatomy import ANATOMY, PATH_H, PATH_Y
from app.engine import STAGES, ledger, simulate
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}

# The click's path, in ledger order.
PATH = ["mouse", "input-buffer", "sim", "submit", "driver", "render-queue",
        "gpu", "scanout", "panel"]
OFF_PATH = ["frame-pacer", "latency-markers", "frame-warp"]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.label.strip() and len(r.description) > 80, r.id


def test_every_kind_is_exercised_exactly_once():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds))
    assert set(PATH) | set(OFF_PATH) == set(BY_ID)


def test_photos_are_local_and_credited_and_sources_present():
    assert ANATOMY.photo is None
    # Region photographs come through the image pipeline (images.json,
    # photos.lock.json): local files, always credited.
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id
    assert len(ANATOMY.sources) >= 4
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)


def test_the_click_travels_one_row_left_to_right_in_ledger_order():
    """The path is a single row, and reading it left to right is reading the
    ledger top to bottom."""
    for rid in PATH:
        r = BY_ID[rid]
        assert (r.y, r.h) == (PATH_Y, PATH_H), rid
    for a, b in zip(PATH, PATH[1:]):
        assert BY_ID[a].x + BY_ID[a].w < BY_ID[b].x, (a, b)
    assert len(PATH) == len(STAGES)


def test_the_render_queue_is_the_only_thing_between_the_driver_and_the_gpu():
    driver, queue, gpu = BY_ID["driver"], BY_ID["render-queue"], BY_ID["gpu"]
    lo, hi = driver.x + driver.w, gpu.x
    between = [
        r.id for r in ANATOMY.regions
        if r.x >= lo and r.x + r.w <= hi
    ]
    assert between == ["render-queue"]
    assert lo < queue.x and queue.x + queue.w < hi


def test_the_render_queue_is_the_thinnest_thing_on_the_path():
    queue = BY_ID["render-queue"]
    for rid in PATH:
        if rid != "render-queue":
            assert BY_ID[rid].w > queue.w, rid


def test_the_pacer_is_off_the_path_and_upstream_of_simulation():
    """The wait Reflex imposes comes before the click is sampled: the pacer
    is above the row, over the input buffer, and ends before simulation
    starts."""
    pacer, buf, sim = BY_ID["frame-pacer"], BY_ID["input-buffer"], BY_ID["sim"]
    assert pacer.y + pacer.h <= PATH_Y
    assert pacer.x + pacer.w <= sim.x
    assert pacer.x >= buf.x and pacer.x + pacer.w <= buf.x + buf.w
    assert pacer.x >= BY_ID["mouse"].x + BY_ID["mouse"].w


def test_the_gpu_is_the_widest_stage_because_it_is_the_largest_line():
    gpu = BY_ID["gpu"]
    for rid in PATH:
        if rid != "gpu":
            assert BY_ID[rid].w < gpu.w, rid
    row = ledger("reflex")
    assert row["render"] == max(row[s] for s in STAGES)


def test_the_markers_cover_the_pc_stages_and_stop_at_both_ends():
    """Software in the game sees simulation through GPU render, and neither
    the mouse nor the display."""
    m, sim, gpu = BY_ID["latency-markers"], BY_ID["sim"], BY_ID["gpu"]
    assert m.x == sim.x and m.x + m.w == gpu.x + gpu.w
    assert m.y + m.h <= PATH_Y
    assert BY_ID["mouse"].x + BY_ID["mouse"].w <= m.x
    assert BY_ID["input-buffer"].x + BY_ID["input-buffer"].w <= m.x
    assert m.x + m.w <= BY_ID["scanout"].x


def test_frame_warp_hangs_below_the_gpu_and_before_scanout():
    warp, gpu = BY_ID["frame-warp"], BY_ID["gpu"]
    assert warp.y >= PATH_Y + PATH_H
    assert warp.x >= gpu.x and warp.x + warp.w <= gpu.x + gpu.w
    assert warp.x + warp.w <= BY_ID["scanout"].x


def test_zones_run_peripheral_pc_display():
    assert [r.id for r in ANATOMY.regions if r.zone == "peripheral"] == ["mouse"]
    assert [r.id for r in ANATOMY.regions if r.zone == "display"] == ["panel"]
    pc = [r for r in ANATOMY.regions if r.zone == "pc"]
    assert len(pc) == len(ANATOMY.regions) - 2
    assert min(r.x for r in pc) > BY_ID["mouse"].x + BY_ID["mouse"].w
    assert max(r.x + r.w for r in pc) < BY_ID["panel"].x


def test_every_path_region_but_the_queue_is_lit_somewhere_in_the_trace():
    lit = {rid for s in simulate() for rid in s.active_regions}
    assert set(BY_ID) - lit == {"render-queue"}


def test_stats_label_the_claims_and_the_status():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert "not released" in by_label["Reflex 2 Frame Warp"]
    # The status carries the date NVIDIA's own pages were last read.
    assert "November 27, 2026" in by_label["Reflex 2 Frame Warp"]
    assert any("NVIDIA" in label and "50%" in value for label, value in by_label.items())
    assert by_label["Every stage time in the trace"] == "Illustrative"


def test_the_sdk_documentation_is_cited_and_its_cautions_are_in_the_copy():
    """The verification pass read NVIDIA's SDK documentation; what it says
    about the queue, the sleep and the markers is in the map's copy."""
    urls = [s.url for s in ANATOMY.sources]
    assert any("NVIDIA-RTX/REFLEX" in u for u in urls)
    assert any("NVIDIA-RTX/Streamline" in u and "Reflex" in u for u in urls)
    by_id = {r.id: r for r in ANATOMY.regions}
    # NVIDIA: the queue is emptied, not disabled.
    assert "empties" in by_id["render-queue"].description
    # NVIDIA: marked regions overlap, so their sum is not an accurate total.
    assert "overlap" in by_id["latency-markers"].description
    # NVIDIA: the sleep is called before input is gathered.
    assert "before any mouse or keyboard input" in by_id["frame-pacer"].description
    # NVIDIA counts scanout under display latency although the PC does it.
    assert "display latency" in by_id["scanout"].description
