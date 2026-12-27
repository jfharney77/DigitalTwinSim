"""Flow paths on the pipeline map (future_enhancements/11 and 52).

The moving markers follow data. Each path's rate is a field the trace
already carries, and the paths keep clear of every region label.
"""

from app.anatomy import ANATOMY
from app.engine import simulate
from app.models import PipelineAnatomy, PixelState
from app.scenarios import simulate_input_starved
from twinkit.flow import flow_path_problems

BY_ID = {r.id: r for r in ANATOMY.regions}
# Half the marker's drawn width (FlowLayer strokes markers 1.1 units wide).
MARKER_RADIUS = 0.55
# The tallest label the map prints is 1.5 units; half of it either side of
# the block's centre line, with room for descenders.
LABEL_HALF_HEIGHT = 1.0


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    trace = simulate()
    assert ANATOMY.flow_paths, "this twin draws flow paths"
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    wire = trace[0].model_dump(by_alias=True)
    for path in ANATOMY.flow_paths:
        assert path.rate_field in PixelState.model_fields, path.id
        assert path.rate_key in wire, path.id
        assert wire[path.rate_key] == getattr(trace[0], path.rate_field), path.id
        # The shared browser check needs a step with nothing flowing.
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        for x, y in path.points:
            assert 0 <= x <= ANATOMY.width and 0 <= y <= ANATOMY.height, path.id


def test_the_failure_trace_feeds_the_same_paths():
    trace = simulate_input_starved()
    assert [p for p in flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) if "never above zero" not in p] == []
    for path in ANATOMY.flow_paths:
        assert any(getattr(s, path.rate_field) > 0 for s in trace), path.id


def test_each_network_is_off_before_its_step_and_flows_after():
    trace = simulate()
    by_phase = {s.phase: s for s in trace}
    rates = {p.id: p.rate_field for p in ANATOMY.flow_paths}
    assert getattr(by_phase["render"], rates["upscaled-pixels"]) == 0
    assert getattr(by_phase["upscale"], rates["upscaled-pixels"]) > 0
    assert getattr(by_phase["upscale"], rates["generated-frames"]) == 0
    assert getattr(by_phase["generate"], rates["generated-frames"]) > 0


def test_paths_start_at_their_model_and_end_at_the_panel():
    starts = {"upscaled-pixels": "sr-model", "generated-frames": "fg-model"}
    panel = BY_ID["panel"]
    for path in ANATOMY.flow_paths:
        model = BY_ID[starts[path.id]]
        x0, y0 = path.points[0]
        assert x0 == model.x + model.w and model.y <= y0 <= model.y + model.h, path.id
        x1, y1 = path.points[-1]
        assert x1 == panel.x and panel.y <= y1 <= panel.y + panel.h, path.id
        # Left to right, in straight horizontal or vertical runs.
        for a, b in zip(path.points, path.points[1:]):
            assert a[0] == b[0] or a[1] == b[1], path.id
            assert b[0] >= a[0], path.id


def test_no_flow_path_runs_over_a_label():
    """A label sits on its block's centre line. Wherever a path is inside a
    block (or on its edge), the marker's whole width stays off that band."""
    for path in ANATOMY.flow_paths:
        for a, b in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                x_lo, x_hi = max(min(a[0], b[0]), r.x), min(max(a[0], b[0]), r.x + r.w)
                y_lo, y_hi = max(min(a[1], b[1]), r.y), min(max(a[1], b[1]), r.y + r.h)
                if x_lo >= x_hi and y_lo >= y_hi:
                    continue  # touches at most a corner or an edge point
                if x_lo > x_hi or y_lo > y_hi:
                    continue  # misses the block
                mid = r.y + r.h / 2
                clear = (
                    y_lo - MARKER_RADIUS >= mid + LABEL_HALF_HEIGHT
                    or y_hi + MARKER_RADIUS <= mid - LABEL_HALF_HEIGHT
                )
                assert clear, f"{path.id} crosses the label of {r.id}"


def test_the_anatomy_is_otherwise_unchanged_and_the_field_is_optional():
    assert PipelineAnatomy.model_fields["flow_paths"].is_required() is False
    bare = ANATOMY.model_copy(update={"flow_paths": []})
    assert bare.model_dump(exclude={"flow_paths"}) == ANATOMY.model_dump(exclude={"flow_paths"})
    without = PipelineAnatomy(**ANATOMY.model_dump(exclude={"flow_paths"}))
    assert without.flow_paths == []
    assert without.regions == ANATOMY.regions and without.wires == ANATOMY.wires
