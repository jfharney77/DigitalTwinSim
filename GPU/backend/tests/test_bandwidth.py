"""Bandwidth / roofline model tests (spec_04 §5)."""

from __future__ import annotations

import pytest

from app.engine import analyze, simulate
from app.models import Workload
from app.profiles import GENERIC_128


def wl(n: int, tile: int = 0, dtype: str = "fp32") -> Workload:
    return Workload(N=n, tile_size=tile, dtype=dtype)  # type: ignore[arg-type]


def test_determinism():
    assert analyze(GENERIC_128, wl(4, 2)) == analyze(GENERIC_128, wl(4, 2))


def test_intensity_is_macs_per_byte():
    s = analyze(GENERIC_128, wl(4, 4, "fp32"))
    assert s.arithmetic_intensity == pytest.approx(64 / s.bytes_moved)


def test_smaller_tiles_lower_intensity_toward_memory_bound():
    # Less reuse -> more bytes moved -> lower intensity.
    big = analyze(GENERIC_128, wl(8, 8))
    small = analyze(GENERIC_128, wl(8, 2))
    assert small.arithmetic_intensity < big.arithmetic_intensity
    assert small.bytes_moved > big.bytes_moved


def test_lower_precision_raises_intensity_toward_compute_bound():
    fp32 = analyze(GENERIC_128, wl(4, 2, "fp32"))
    fp16 = analyze(GENERIC_128, wl(4, 2, "fp16"))
    int8 = analyze(GENERIC_128, wl(4, 2, "int8"))
    assert fp16.arithmetic_intensity > fp32.arithmetic_intensity
    assert int8.arithmetic_intensity > fp16.arithmetic_intensity


def test_regime_flips_with_dtype():
    # Same workload; fp32 is memory-bound, int8 tips to compute-bound.
    assert analyze(GENERIC_128, wl(4, 2, "fp32")).regime == "memory"
    assert analyze(GENERIC_128, wl(4, 2, "int8")).regime == "compute"


def test_regime_consistent_with_cycle_totals():
    for w in (wl(4, 2, "fp32"), wl(8, 4, "fp16"), wl(6, 2, "int8")):
        s = analyze(GENERIC_128, w)
        if s.regime == "memory":
            assert s.load_cycles_total > s.compute_cycles_total
        else:
            assert s.load_cycles_total <= s.compute_cycles_total


def test_load_states_are_stalled_and_costly():
    trace = simulate(GENERIC_128, wl(4, 4, "fp32"))
    loads = [s for s in trace if s.phase == "load"]
    assert loads and all(s.stalled for s in loads)
    assert all(s.cycle_cost >= 1 for s in loads)
    # A big fp32 whole-matrix load costs more than one cycle.
    assert max(s.cycle_cost for s in loads) > 1
    # Non-load states are never stalled.
    assert all(not s.stalled for s in trace if s.phase != "load")


# --- DCI-016: the roofline chart's tile-size sweep ---------------------------

import math  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app.engine import effective_macs_per_cycle, roofline_points  # noqa: E402
from app.models import DTYPE_BITS  # noqa: E402
from app.profiles import PROFILES  # noqa: E402


def _roof(profile, workload, intensity: float) -> float:
    """P(I) = min(compute roof, memory roof), rebuilt from the profile."""
    return min(
        effective_macs_per_cycle(profile, workload),
        profile.bandwidth.bytes_per_cycle * intensity,
    )


def test_roofline_has_one_point_per_offered_tile_size():
    for n in (2, 4, 7, 16):
        pts = roofline_points(GENERIC_128, wl(n, 2))
        assert [p.tile_size for p in pts] == list(range(1, n + 1))


def test_roofline_point_at_the_selected_tile_is_analyze():
    for n in (4, 6, 9):
        for t in range(1, n + 1):
            w = wl(n, t)
            point = roofline_points(GENERIC_128, w)[t - 1]
            assert point.arithmetic_intensity == analyze(GENERIC_128, w).arithmetic_intensity
    # T = 0 is the whole matrix, which is the last point.
    w = wl(8, 0)
    assert (
        roofline_points(GENERIC_128, w)[-1].arithmetic_intensity
        == analyze(GENERIC_128, w).arithmetic_intensity
    )


def test_roofline_points_do_not_depend_on_the_selected_tile():
    """The hollow dots stay put while the slider moves the filled one."""
    assert roofline_points(GENERIC_128, wl(8, 1)) == roofline_points(GENERIC_128, wl(8, 8))


def test_roofline_intensity_never_rises_as_the_tile_shrinks():
    """Exact for every byte-aligned dtype: bytes = 2 N^2 b ceil(N/T)."""
    for profile in PROFILES.values():
        for dtype, bits in DTYPE_BITS.items():
            if bits % 8:
                continue
            for n in (2, 3, 5, 8, 13):
                xs = [
                    p.arithmetic_intensity
                    for p in roofline_points(profile, wl(n, 0, dtype))
                ]
                assert xs == sorted(xs), (profile.name, dtype, n)


def test_fp4_rounding_can_wobble_the_order_but_not_the_ends():
    """fp4 is half a byte and each load rounds up to whole bytes (spec_23), so
    a tile size with more odd-celled edge loads can cost a few more bytes than
    its smaller neighbour. The wobble is the engine's rounding, drawn as is:
    T=1 is still the least intense point and T=N the most."""
    for n in (2, 3, 5, 8, 13):
        xs = [p.arithmetic_intensity for p in roofline_points(GENERIC_128, wl(n, 0, "fp4"))]
        assert xs[0] == min(xs) and xs[-1] == max(xs)
    xs = [p.arithmetic_intensity for p in roofline_points(GENERIC_128, wl(13, 0, "fp4"))]
    assert xs != sorted(xs)  # the known case; if this ever sorts, tidy the README note


def test_roofline_matches_the_closed_form_for_a_square_byte_aligned_matmul():
    """Hand calculation: bytes = 2 N^2 b ceil(N/T), so I = N / (2 b ceil(N/T))."""
    n, b = 8, 4
    for p in roofline_points(GENERIC_128, wl(n, 0, "fp32")):
        assert p.arithmetic_intensity == pytest.approx(
            n / (2 * b * math.ceil(n / p.tile_size))
        )
    # N=8, fp32, Generic-128 (4 MACs and 8 bytes per cycle, ridge 0.5):
    pts = {p.tile_size: p for p in roofline_points(GENERIC_128, wl(8))}
    assert pts[1].arithmetic_intensity == pytest.approx(0.125)
    assert pts[1].attainable_macs_per_cycle == pytest.approx(1.0)
    assert pts[4].arithmetic_intensity == pytest.approx(0.5)  # on the ridge
    assert pts[4].attainable_macs_per_cycle == pytest.approx(4.0)
    assert pts[8].arithmetic_intensity == pytest.approx(1.0)
    assert pts[8].attainable_macs_per_cycle == pytest.approx(4.0)  # flat roof


def test_every_roofline_point_lies_on_the_roof_and_never_above_it():
    for profile in PROFILES.values():
        for execution in ("cuda", "tensor"):
            w = Workload(N=8, dtype="fp16", execution=execution)  # type: ignore[arg-type]
            ridge = analyze(profile, w).ridge_point
            compute_roof = effective_macs_per_cycle(profile, w)
            for p in roofline_points(profile, w):
                assert p.attainable_macs_per_cycle == _roof(profile, w, p.arithmetic_intensity)
                assert p.attainable_macs_per_cycle <= compute_roof
                on_slope = p.attainable_macs_per_cycle < compute_roof
                # Sloped part if and only if the point is memory-bound.
                assert on_slope == (p.arithmetic_intensity < ridge)


def test_tensor_mode_raises_the_roof_and_leaves_every_intensity_alone():
    profile = PROFILES["H100-SXM"]
    scalar = Workload(N=8, dtype="fp16")  # type: ignore[arg-type]
    tensor = Workload(N=8, dtype="fp16", execution="tensor")  # type: ignore[arg-type]
    mult = profile.tensor.multipliers["fp16"]
    a, b = roofline_points(profile, scalar), roofline_points(profile, tensor)
    assert [p.arithmetic_intensity for p in a] == [p.arithmetic_intensity for p in b]
    assert analyze(profile, tensor).ridge_point == mult * analyze(profile, scalar).ridge_point
    assert all(y.attainable_macs_per_cycle >= x.attainable_macs_per_cycle for x, y in zip(a, b))
    assert max(p.attainable_macs_per_cycle for p in b) <= mult * profile.bandwidth.macs_per_cycle


def _simulate(workload: dict) -> dict:
    from app.main import app

    profile = GENERIC_128.model_dump(by_alias=True, mode="json")
    res = TestClient(app).post(
        "/api/simulate", json={"profile": profile, "workload": workload}
    )
    assert res.status_code == 200, res.text
    return res.json()


def test_the_sweep_is_off_the_wire_unless_asked_for():
    body = _simulate({"N": 4, "tileSize": 2})
    assert "tilePoints" not in body["summary"]
    assert "tilePoints" not in analyze(GENERIC_128, wl(4, 2)).model_dump(by_alias=True)
    asked = _simulate({"N": 4, "tileSize": 2, "roofline": True})
    without = {k: v for k, v in asked["summary"].items() if k != "tilePoints"}
    assert without == body["summary"]
    assert asked["trace"] == body["trace"]


def test_the_api_sweep_agrees_with_the_summary_it_rides_on():
    for kind, extra in (
        ("matmul", {}),
        ("mlp_step", {}),
        ("llm_decode", {"prefill": True}),
    ):
        for t in (1, 2, 4):
            body = _simulate({"kind": kind, "N": 4, "tileSize": t, "roofline": True, **extra})
            pts = body["summary"]["tilePoints"]
            assert [p["tileSize"] for p in pts] == [1, 2, 3, 4]
            assert set(pts[0]) == {"tileSize", "arithmeticIntensity", "attainableMacsPerCycle"}
            assert pts[t - 1]["arithmeticIntensity"] == body["summary"]["arithmeticIntensity"]


def test_llm_decode_gets_no_sweep_because_tile_size_does_not_move_its_dot():
    a = _simulate({"kind": "llm_decode", "N": 4, "tileSize": 1, "roofline": True})
    b = _simulate({"kind": "llm_decode", "N": 4, "tileSize": 4, "roofline": True})
    assert "tilePoints" not in a["summary"]
    assert a["summary"]["arithmeticIntensity"] == b["summary"]["arithmeticIntensity"]
