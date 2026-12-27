"""Geometry/data invariants for the DLSS pipeline map. The drawing carries the
twin's argument, so the argument is pinned here."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import OUTPUT_HEIGHT_PX, OUTPUT_WIDTH_PX
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
LEDGER_KINDS = {"rendered", "upscaled", "generated"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _area(regions) -> float:
    return sum(r.w * r.h for r in regions)


def _neighbours(rid: str) -> set[str]:
    out = set()
    for w in ANATOMY.wires:
        if w.a == rid:
            out.add(w.b)
        if w.b == rid:
            out.add(w.a)
    return out


def _reachable_downstream(start: str) -> set[str]:
    """Everything a wire path leads to, following wires a -> b."""
    seen, todo = set(), [start]
    while todo:
        here = todo.pop()
        for w in ANATOMY.wires:
            if w.a == here and w.b not in seen:
                seen.add(w.b)
                todo.append(w.b)
    return seen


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
        assert r.description.strip(), r.id


def test_every_kind_is_exercised():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_wires_join_real_regions():
    for w in ANATOMY.wires:
        assert w.a in BY_ID and w.b in BY_ID, (w.a, w.b)
        assert w.a != w.b


def test_photos_are_credited_when_present():
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip(), r.id
    assert ANATOMY.photo is None


# --- the one idea, drawn to scale -------------------------------------------


def test_the_rendered_quarter_is_one_sixteenth_of_the_strip():
    """The hero counter as geometry: areas are in the ledger's 1 : 3 : 12."""
    rendered, upscaled, generated = _of("rendered"), _of("upscaled"), _of("generated")
    assert (len(rendered), len(upscaled), len(generated)) == (1, 3, 3)
    r, u, g = _area(rendered), _area(upscaled), _area(generated)
    assert u == 3 * r
    assert g == 12 * r
    assert r * 16 == r + u + g


def test_every_frame_is_drawn_in_the_panels_proportion():
    """3840 : 2160 exactly, by cross-multiplication, for the generated frames,
    the rendered frame as a whole and each of its quarters."""
    for r in _of("generated") + _of("rendered") + _of("upscaled"):
        assert r.w * OUTPUT_HEIGHT_PX == r.h * OUTPUT_WIDTH_PX, r.id


def test_the_rendered_frame_is_four_equal_quarters_tiling_one_frame():
    quarters = _of("rendered") + _of("upscaled")
    frame = _of("generated")[0]
    assert {(q.w, q.h) for q in quarters} == {(frame.w / 2, frame.h / 2)}
    x0 = min(q.x for q in quarters)
    y0 = min(q.y for q in quarters)
    assert {(q.x - x0, q.y - y0) for q in quarters} == {
        (0, 0), (frame.w / 2, 0), (0, frame.h / 2), (frame.w / 2, frame.h / 2),
    }
    assert _area(quarters) == frame.w * frame.h


def test_the_strip_is_one_row_with_the_rendered_frame_first():
    generated = sorted(_of("generated"), key=lambda r: r.x)
    quarters = _of("rendered") + _of("upscaled")
    assert len({g.y for g in generated}) == 1
    assert len({(g.w, g.h) for g in generated}) == 1
    assert min(q.y for q in quarters) == generated[0].y
    first_frame_right = max(q.x + q.w for q in quarters)
    assert first_frame_right < generated[0].x
    for a, b in zip(generated, generated[1:]):
        assert a.x + a.w < b.x
    assert [g.id for g in generated] == ["frame-gen-1", "frame-gen-2", "frame-gen-3"]


def test_generated_frames_are_the_largest_thing_drawn():
    by_kind = {k: _area(_of(k)) for k in EXPECTED_KINDS}
    assert max(by_kind, key=by_kind.get) == "generated"


# --- the cost, drawn: input reaches the rendered frame only -----------------


def test_the_one_input_sample_sits_under_the_rendered_frame_and_no_other():
    samples = _of("sample")
    assert len(samples) == 1
    sample = samples[0]
    quarters = _of("rendered") + _of("upscaled")
    x0 = min(q.x for q in quarters)
    x1 = max(q.x + q.w for q in quarters)
    assert (sample.x, sample.x + sample.w) == (x0, x1)
    assert sample.y >= max(q.y + q.h for q in quarters)
    for g in _of("generated"):
        assert sample.x + sample.w <= g.x or g.x + g.w <= sample.x, g.id


def test_the_slot_band_spans_all_four_frames_exactly():
    band = _of("slots")[0]
    strip = _of("rendered") + _of("upscaled") + _of("generated")
    assert band.x == min(r.x for r in strip)
    assert band.x + band.w == max(r.x + r.w for r in strip)
    assert band.y >= max(r.y + r.h for r in strip)


def test_input_is_wired_to_the_game_and_to_nothing_else():
    assert _neighbours("input") == {"game"}
    assert _neighbours("game") == {"input", "renderer"}


def test_no_wire_carries_input_to_the_frame_generation_model():
    """A generated frame cannot hold an input sample: the model's inputs are
    finished frames and the renderer's buffers, never the game or the input."""
    into_fg = {w.a for w in ANATOMY.wires if w.b == "fg-model"}
    assert into_fg == {"sr-model", "buf-depth", "buf-motion", "tensor-cores"}
    assert not into_fg & {"game", "input", "renderer"}
    assert {w.path for w in ANATOMY.wires if "input" in (w.a, w.b)} == {"input"}
    assert [w for w in ANATOMY.wires if w.path == "input"] == [
        w for w in ANATOMY.wires if {w.a, w.b} == {"input", "game"}
    ]


def test_every_frame_reaches_the_panel_through_flip_metering():
    assert {w.a for w in ANATOMY.wires if w.b == "panel"} == {"flip-meter"}
    assert "panel" in _reachable_downstream("fg-model")
    assert "panel" in _reachable_downstream("input")


# --- the pipeline reads left to right ---------------------------------------


def test_the_pipeline_reads_left_to_right():
    def cx(rid: str) -> float:
        return BY_ID[rid].x + BY_ID[rid].w / 2

    order = ["game", "renderer", "buf-color", "sr-model", "flip-meter", "panel"]
    xs = [cx(r) for r in order]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)
    for w in ANATOMY.wires:
        if w.path != "compute":
            assert BY_ID[w.a].x <= BY_ID[w.b].x, (w.a, w.b)


def test_the_pipeline_sits_above_the_ledger():
    top = [r for r in ANATOMY.regions if r.zone != "ledger"]
    ledger = [r for r in ANATOMY.regions if r.zone == "ledger"]
    assert {r.kind for r in ledger} == LEDGER_KINDS | {"slots", "sample"}
    assert max(r.y + r.h for r in top) < min(r.y for r in ledger)


def test_the_two_models_are_drawn_the_same_size_over_the_tensor_cores():
    models = _of("model")
    assert len(models) == 2
    assert len({(m.w, m.h) for m in models}) == 1
    cores = _of("compute")[0]
    for m in models:
        assert cores.x <= m.x and m.x + m.w <= cores.x + cores.w
        assert cores.y >= m.y + m.h


def test_there_are_three_buffers_and_one_of_everything_else_in_the_pipeline():
    assert {r.id for r in _of("buffer")} == {"buf-color", "buf-depth", "buf-motion"}
    for kind in ("engine", "input", "render", "history", "pacing", "compute",
                 "memory", "display", "slots", "sample", "rendered"):
        assert len(_of(kind)) == 1, kind


def test_sources_and_stats_are_present_and_claims_are_labelled():
    assert len(ANATOMY.sources) >= 5
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()
    labels = " ".join(st.label for st in ANATOMY.stats)
    assert "NVIDIA" in labels and "Illustrative" in " ".join(st.value for st in ANATOMY.stats)
    # The November 2026 verification pass read every listed source; two only
    # as Internet Archive copies, and their labels say so.
    unopened = [s for s in ANATOMY.sources if "not opened" in s.label or "could not be opened" in s.label]
    assert unopened == []
    archived = [s for s in ANATOMY.sources if "Internet Archive" in s.label]
    assert {s.url.split("/")[2] for s in archived} == {"www.techpowerup.com", "hothardware.com"}
    guides = [s for s in ANATOMY.sources if "github.com/NVIDIA/DLSS" in s.url]
    assert len(guides) == 3
