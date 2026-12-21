"""DCI-388: accumulator precision and summation order.

The model and its derivations are in GPU/spec_34_accumulator_numerics.md. The
figures are pinned here and checked against tools/accumulator_tables.py, which
shares no code with the app: exact rationals there, floats here; its own
loops there, the engine's trace here.
"""

from __future__ import annotations

import importlib.util
import math
import random
import struct
from fractions import Fraction
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import numerics as nm
from app.engine import effective_tile_size, resolve_dims, simulate
from app.main import app
from app.matrices import make_operands
from app.models import Workload
from app.profiles import PROFILES
from twinkit.testing import assert_engine_is_pure

GENERIC = PROFILES["Generic-128"]
H100 = PROFILES["H100-SXM"]
client = TestClient(app)


def _load_tool():
    path = Path(__file__).resolve().parents[3] / "tools" / "accumulator_tables.py"
    spec = importlib.util.spec_from_file_location("accumulator_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load_tool()


def run(profile=GENERIC, acc="bf16", chunk_sum=False, **wl):
    wl.setdefault("dtype", "bf16")
    workload = Workload(**wl)
    m, k, n = resolve_dims(workload)
    t = effective_tile_size(max(m, k, n), workload.tile_size)
    trace = simulate(profile, workload)
    a, b = make_operands(workload.n, workload.seed, m=workload.m, k=workload.k_dim)
    return trace, nm.replay(trace, a, b, t, workload.dtype, acc, chunk_sum)


# --- rounding ------------------------------------------------------------------

def _c_round(x: float, code: str) -> float:
    try:
        return struct.unpack(code, struct.pack(code, x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)


def _samples(count: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        kind = rng.random()
        if kind < 0.5:  # anywhere a 32-bit pattern can point
            bits = rng.getrandbits(32)
            v = struct.unpack("<f", struct.pack("<I", bits))[0]
            if v != v or v in (math.inf, -math.inf):
                v = 1.0
            v *= 1.0 + rng.random() * 2.0 ** -20  # off the fp32 grid
        elif kind < 0.8:  # across fp16's range, subnormals and overflow included
            v = math.ldexp(rng.random() + 0.5, rng.randint(-30, 18)) * rng.choice((-1, 1))
        else:  # exact ties of the 16-bit grids
            p = rng.choice((8, 11))
            e = rng.randint(-10, 12)
            v = math.ldexp(2 * rng.getrandbits(p - 1) + 2 ** p + 1, e - p) * rng.choice((-1, 1))
        out.append(v)
    return out


def test_round_to_agrees_with_the_c_library_on_100_000_values():
    """Identity 6. The spec asked for NumPy's float16; the venv has no NumPy,
    and struct's 'e' and 'f' are the same IEEE conversions done by C."""
    for x in _samples(100_000, 388):
        assert nm.round_to(x, "fp16") == _c_round(x, "<e"), x
        assert nm.round_to(x, "fp32") == _c_round(x, "<f"), x


def test_round_to_agrees_with_exact_rationals_in_all_three_formats():
    for x in _samples(4_000, 389):
        for fmt in ("fp32", "fp16", "bf16"):
            try:
                want = float(tool.rnd(Fraction(x), fmt))
            except tool.Overflow:
                want = math.copysign(math.inf, x)
            assert nm.round_to(x, fmt) == want, (x, fmt)


def test_bf16_is_fp32_with_the_low_sixteen_bits_rounded_away():
    """The spec's own description of bf16, on values fp32 holds exactly."""
    rng = random.Random(7)
    for _ in range(20_000):
        bits = rng.getrandbits(31) % 0x7F000000
        x = struct.unpack("<f", struct.pack("<I", bits))[0]
        low, high = bits & 0xFFFF, bits >> 16
        if low > 0x8000 or (low == 0x8000 and high & 1):
            high += 1
        want = struct.unpack("<f", struct.pack("<I", high << 16))[0]
        assert nm.round_to(x, "bf16") == want


def test_a_sum_is_rounded_once_not_twice():
    """1 + (2^-8 + 2^-30) in bf16 lies just above the halfway point between
    1 and 1 + 2^-7. Rounded once it goes up. Added in fp32 and then cut to
    bf16 it lands on the tie and goes to the even neighbour, down: the model
    here is the first, and the spec file says so."""
    x = 2.0 ** -8 + 2.0 ** -30
    assert nm.add(1.0, x, "bf16") == 1.0 + 2.0 ** -7
    assert nm.round_to(nm.round_to(1.0 + x, "fp32"), "bf16") == 1.0
    assert float(tool.rnd(Fraction(1) + Fraction(x), "bf16")) == 1.0 + 2.0 ** -7


def test_add_is_right_even_when_the_double_sum_itself_rounds():
    """1 + (2^-11 + 2^-60): the double sum is exactly the fp16 tie, and only
    the part the double lost says which way to go."""
    for tiny, want in ((2.0 ** -60, 1.0 + 2.0 ** -10), (-(2.0 ** -60), 1.0)):
        x = 2.0 ** -11 + tiny
        assert 1.0 + x == 1.0 + 2.0 ** -11  # the double sum lost the tiny part
        assert nm.add(1.0, x, "fp16") == want
        assert float(tool.rnd(Fraction(1) + Fraction(x), "fp16")) == want
    rng = random.Random(11)
    for _ in range(3_000):
        s = nm.round_to(math.ldexp(rng.random() + 0.5, rng.randint(-4, 12)), "fp32")
        x = nm.round_to(math.ldexp(rng.random() - 0.5, rng.randint(-60, 12)), "fp32")
        for fmt in ("fp32", "fp16", "bf16"):
            assert nm.add(s, x, fmt) == float(tool.rnd(Fraction(s) + Fraction(x), fmt))


def test_format_constants():
    assert nm.unit_roundoff("fp32") == 2.0 ** -24
    assert nm.unit_roundoff("fp16") == 2.0 ** -11
    assert nm.unit_roundoff("bf16") == 2.0 ** -8
    assert nm.largest_finite("fp16") == 65504.0
    assert nm.largest_finite("fp32") == struct.unpack("<f", struct.pack("<I", 0x7F7FFFFF))[0]
    assert nm.round_to(65520.0, "fp16") == math.inf  # the first value that overflows
    assert nm.round_to(65519.9, "fp16") == 65504.0
    for fmt, top in (("fp16", 2048), ("bf16", 256), ("fp32", 16_777_216)):
        assert nm.integers_exact_to(fmt) == top
        assert nm.round_to(float(top), fmt) == top
        assert nm.round_to(float(top + 1), fmt) != top + 1
        assert all(nm.round_to(float(v), fmt) == v for v in range(top - 64, top + 1))
    assert tool.FORMATS == nm.FORMATS


# --- the twin's own operands ---------------------------------------------------

# N, accumulator -> wrong cells, cells, stalled additions, worst cell
TWIN = {
    (8, "fp16"): (0, 64, 0, None),
    (8, "bf16"): (0, 64, 0, None),
    (16, "fp16"): (0, 256, 0, None),
    (16, "bf16"): (210, 256, 17, (2, 5, 500, 496)),
    (32, "fp16"): (0, 1024, 0, None),
    (32, "bf16"): (919, 1024, 429, (8, 4, 695, 704)),
    (64, "fp16"): (0, 4096, 0, None),
    (64, "bf16"): (4047, 4096, 9652, (1, 2, 1791, 1840)),
}


@pytest.mark.parametrize("n,acc", sorted(TWIN))
def test_the_twin_operand_table(n, acc):
    """Identity 4: the catalog spec's four rows reproduce exactly."""
    wrong, cells, stalled, worst = TWIN[(n, acc)]
    _trace, r = run(n=n, acc=acc)
    assert (r["wrong_cells_final"], n * n, r["stalled_adds_total"]) == (wrong, cells, stalled)
    assert r["terms_are_integers"] and r["products_rounded"] == 0
    if worst is None:
        assert r["worst_cell"] is None and r["c_rounded"] == r["c_exact"]
    else:
        i, j, exact, rounded = worst
        assert r["worst_cell"] == (i, j)
        assert (r["c_exact"][i][j], r["c_rounded"][i][j]) == (exact, rounded)
        assert r["worst_rel_err"] == abs(rounded - exact) / exact


def test_worst_errors_as_the_page_quotes_them():
    quoted = {16: 0.80, 32: 1.29, 64: 2.74}
    for n, pct in quoted.items():
        assert round(100 * run(n=n)[1]["worst_rel_err"], 2) == pct


@pytest.mark.parametrize("n", [8, 16, 32])
@pytest.mark.parametrize("acc", ["fp16", "bf16"])
def test_the_replay_matches_the_independent_tool_cell_for_cell(n, acc):
    _trace, r = run(n=n, acc=acc)
    t = tool.matmul(n, acc)
    assert r["c_rounded"] == t["rounded"]
    assert (r["wrong_cells_final"], r["stalled_adds_total"]) == (t["wrong"], t["stalledAdds"])
    assert r["worst_rel_err"] == t["worstRelErr"]


def test_the_largest_case_matches_the_tool_too():
    _trace, r = run(n=64, acc="bf16")
    t = tool.matmul(64, "bf16")
    assert r["c_rounded"] == t["rounded"] and r["wrong_cells_final"] == t["wrong"] == 4047


def test_fp32_accumulator_is_exact_on_the_twin_operands():
    """Identity 2."""
    for n in (2, 3, 7, 16, 33, 64):
        for dtype in ("fp32", "fp16", "bf16"):
            _trace, r = run(n=n, acc="fp32", dtype=dtype)
            assert r["c_rounded"] == r["c_exact"] and r["wrong_cells_final"] == 0
            assert r["max_rel_err"][-1] == 0.0


def test_why_fp16_is_exact_here_and_where_bf16_first_fails():
    """Every partial sum is an integer. fp16 holds every integer to 2,048 and
    the largest cell at N = 64 is 1,866; bf16 holds them to 256."""
    largest = {n: max(max(row) for row in run(n=n, acc="fp32")[1]["c_exact"])
               for n in (8, 16, 32, 64)}
    assert largest == {8: 254, 16: 503, 32: 970, 64: 1866}
    assert {str(n): v for n, v in largest.items()} == {
        k: float(v) for k, v in ((str(n), tool.largest_cell(n)) for n in largest)}
    assert largest[64] < nm.integers_exact_to("fp16")
    assert largest[8] < nm.integers_exact_to("bf16") < largest[16]
    first = next(n for n in range(2, 65) if run(n=n)[1]["wrong_cells_final"])
    assert first == 10 == tool.first_wrong_n("bf16")["n"]
    assert run(n=10)[1]["wrong_cells_final"] == 21
    assert run(n=9)[1]["wrong_cells_final"] == 0


# --- order: what the schedule can and cannot change ----------------------------

SCHEDULES = [
    dict(),
    dict(tile_size=4),
    dict(tile_size=8),
    dict(tile_size=16),
    dict(tile_size=5),  # ragged
    dict(tile_size=8, double_buffer=True),
    dict(tile_size=4, tile_order="col"),
    dict(tile_size=4, tile_order="grouped", group_rows=3),
    dict(tile_size=4, l2_blocks=8),
    dict(tile_size=8, smem_layout="transposed"),
]


@pytest.mark.parametrize("acc", ["fp16", "bf16", "fp32"])
def test_no_schedule_changes_the_running_sum(acc):
    """Identity 3, and more than the spec asked: tile size, double buffering,
    tile order, the L2 and the shared-memory layout all leave C's bits alone,
    because each cell keeps one accumulator and its ranks arrive in order."""
    digests = {run(n=32, acc=acc, **s)[1]["digest"] for s in SCHEDULES}
    assert len(digests) == 1
    rect = {run(n=12, m=20, k_dim=48, acc=acc, **s)[1]["digest"] for s in SCHEDULES[:6]}
    assert len(rect) == 1


def test_host_operands_and_the_tensor_path_do_not_change_it_either():
    base = run(H100, n=32, tile_size=8)[1]["digest"]
    assert run(H100, n=32, tile_size=8, operands="host")[1]["digest"] == base
    for tile in (0, 4, 8, 16):
        for db in (False, True):
            got = run(H100, n=32, tile_size=tile, double_buffer=db, execution="tensor")[1]
            assert got["digest"] == base
            assert got["max_step_ranks"] == (16 if tile in (0, 16) else tile)
    assert base == run(n=32)[1]["digest"]  # nor does the die


def test_both_engine_paths_feed_each_cell_its_ranks_in_order():
    """The argument's premise, read off the traces: within a tile the compute
    states' k rises by exactly the ranks each takes, from 0 to K."""
    for profile, wl in ((GENERIC, dict(n=20, tile_size=8)),
                        (GENERIC, dict(n=20, tile_size=8, double_buffer=True)),
                        (H100, dict(n=40, tile_size=0, execution="tensor", dtype="fp16")),
                        (H100, dict(n=40, tile_size=8, execution="tensor", dtype="fp16",
                                    double_buffer=True))):
        trace = simulate(profile, Workload(**wl))
        depth: dict[tuple[int, int], int] = {}
        for s in trace:
            if s.phase == "compute":
                key = (s.tile_row, s.tile_col)
                assert s.k - (s.ranks_per_step or 1) == depth.get(key, 0)
                depth[key] = s.k
        assert set(depth.values()) == {wl["n"]}


def test_the_replay_refuses_a_trace_that_is_not_in_order():
    workload = Workload(n=8, tile_size=4, dtype="bf16")
    trace = simulate(GENERIC, workload)
    a, b = make_operands(8)
    first = [i for i, s in enumerate(trace) if s.phase == "compute"][:8]
    swapped = list(trace)
    swapped[first[0]], swapped[first[5]] = swapped[first[5]], swapped[first[0]]
    with pytest.raises(ValueError, match="not an in-order sum"):
        nm.replay(swapped, a, b, 4, "bf16", "bf16")
    with pytest.raises(ValueError, match="stopped at rank"):
        nm.replay(trace[:12], a, b, 4, "bf16", "bf16")


# tile -> (wrong cells, worst error) for bf16 at N = 64 on the tensor path
CHUNKED_64 = {0: (3823, 0.583), 32: (3823, 0.583), 16: (3823, 0.583),
              8: (3984, 0.697), 4: (3830, 1.273)}


@pytest.mark.parametrize("tile", sorted(CHUNKED_64))
def test_summing_each_steps_ranks_first_changes_the_answer(tile):
    wrong, pct = CHUNKED_64[tile]
    _trace, off = run(H100, n=64, tile_size=tile, execution="tensor")
    _trace, on = run(H100, n=64, tile_size=tile, execution="tensor", chunk_sum=True)
    assert (off["wrong_cells_final"], round(100 * off["worst_rel_err"], 3)) == (4047, 2.736)
    assert (on["wrong_cells_final"], round(100 * on["worst_rel_err"], 3)) == (wrong, pct)
    assert on["worst_rel_err"] < off["worst_rel_err"]
    t = tool.matmul(64, "bf16", tile=tile, chunk=16, chunk_sum=True)
    assert on["c_rounded"] == t["rounded"]


def test_with_the_switch_on_a_small_tile_does_change_the_answer():
    """A step never crosses a k-tile, so a tile under 16 ranks shortens the
    chunk. The switch is what makes the tile size matter, not the tiling."""
    d = {tile: run(H100, n=64, tile_size=tile, execution="tensor", chunk_sum=True)[1]["digest"]
         for tile in (0, 32, 16, 8, 4)}
    assert d[0] == d[32] == d[16]
    assert len({d[16], d[8], d[4]}) == 3


def test_the_switch_does_nothing_on_the_scalar_path():
    for tile in (0, 4):
        assert (run(n=32, tile_size=tile, chunk_sum=True)[1]["digest"]
                == run(n=32, tile_size=tile)[1]["digest"])


def test_chunk_table_matches_the_tool_at_smaller_sizes():
    for n in (16, 32):
        for tile in (0, 8, 4):
            _trace, on = run(H100, n=n, tile_size=tile, execution="tensor", chunk_sum=True)
            t = tool.matmul(n, "bf16", tile=tile, chunk=16, chunk_sum=True)
            assert on["c_rounded"] == t["rounded"], (n, tile)
            assert on["stalled_adds_total"] == t["stalledAdds"]


# --- per-state read-outs -------------------------------------------------------

@pytest.mark.parametrize("wl", [
    dict(n=16, tile_size=4), dict(n=16, tile_size=8, double_buffer=True),
    dict(n=10, m=6, k_dim=24, tile_size=4, tile_order="col"),
])
def test_per_state_lists_agree_with_a_recount(wl):
    trace, r = run(**wl)
    assert len(r["max_rel_err"]) == len(r["wrong_cells"]) == len(r["stalled_adds"]) == len(trace)
    assert sum(r["stalled_adds"]) == r["stalled_adds_total"]
    assert r["wrong_cells"][-1] == r["wrong_cells_final"]
    assert r["max_rel_err"][-1] == r["worst_rel_err"]
    ends = r["chunk_ends"]
    assert ends == sorted(set(ends)) and ends[-1] == len(make_operands(
        wl["n"], m=wl.get("m", 0), k=wl.get("k_dim", 0))[1])
    m_dim, n = len(r["c_exact"]), len(r["c_exact"][0])
    a, b = r["inputs"]
    # recount every state from the partials alone
    workload = Workload(dtype="bf16", **wl)
    t = effective_tile_size(max(resolve_dims(workload)), workload.tile_size)
    depth = [[0] * n for _ in range(m_dim)]
    for idx, s in enumerate(trace):
        if s.phase == "compute":
            for i in range(s.tile_row * t, min(s.tile_row * t + t, m_dim)):
                for j in range(s.tile_col * t, min(s.tile_col * t + t, n)):
                    depth[i][j] = s.k
        wrong, worst = 0, 0.0
        for i in range(m_dim):
            for j in range(n):
                d = depth[i][j]
                if not d:
                    continue
                got = r["partials"][i][j][ends.index(d)]
                exact = sum(a[i][kk] * b[kk][j] for kk in range(d))
                wrong += got != exact
                worst = max(worst, abs(got - exact) / exact)
        assert wrong == r["wrong_cells"][idx], idx
        assert worst == pytest.approx(r["max_rel_err"][idx], abs=1e-15), idx
    for i in range(m_dim):
        for j in range(n):
            assert r["partials"][i][j][-1] == r["c_rounded"][i][j]


def test_the_replay_leaves_the_trace_alone():
    workload = Workload(n=8, tile_size=4, dtype="bf16")
    trace = simulate(GENERIC, workload)
    before = [s.model_dump() for s in trace]
    a, b = make_operands(8)
    nm.replay(trace, a, b, 4, "bf16", "bf16", True)
    assert [s.model_dump() for s in trace] == before
    assert trace == simulate(GENERIC, workload)


# --- bounds --------------------------------------------------------------------

def test_bounds_against_the_tool_and_the_first_order_forms():
    assert nm.bound_rows() == tool.bound_table()
    rows = {r["k"]: r for r in nm.bound_rows()}
    u = 2.0 ** -11
    # The catalog spec tabled (K - 1) u. Two corrections: gamma, not its
    # first-order term, is the bound; and a 16-bit accumulator rounds the
    # first addition too (an fp32 product is not one of its values), so K.
    assert rows[64]["fp16Running"] == pytest.approx(64 * u / (1 - 64 * u))
    assert rows[64]["fp16Running"] == pytest.approx(3.23e-2, rel=5e-3)  # spec: 3.1e-2
    assert rows[256]["fp16Running"] == pytest.approx(0.1429, rel=1e-3)  # spec: 0.125
    assert rows[1024]["fp16Running"] == pytest.approx(1.0)  # spec: 0.50
    assert rows[4096]["fp16Running"] is None  # n u >= 1: vacuous, as the spec says
    assert rows[4096]["fp16BlockedSqrt"] == pytest.approx(6.50e-2, rel=2e-3)  # spec: 6.3e-2
    assert rows[64]["fp32Running"] == pytest.approx(3.76e-6, rel=2e-3)  # spec: 3.8e-6
    assert rows[4096]["fp32Running"] == pytest.approx(2.44e-4, rel=2e-3)
    assert rows[64]["bf16Running"] == pytest.approx(1 / 3)
    assert rows[256]["bf16Running"] is None


def test_the_first_addition_rounds_in_a_narrow_accumulator():
    """Why K and not K - 1: one fp32 term into an empty fp16 accumulator is
    already off by nearly u, where a K - 1 bound would allow nothing."""
    x = 1.0 + 2.0 ** -11 - 2.0 ** -20  # an fp32 value just under an fp16 tie
    assert nm.round_to(x, "fp32") == x
    got = nm.sum_running([x], "fp16")[0]
    rel = abs(got - x) / x
    assert 0 < rel <= nm.bound_running(1, "fp16") == pytest.approx(2.0 ** -11, rel=1e-3)
    assert nm.gamma(0, "fp16") == 0.0 < rel
    assert nm.bound_running(1, "fp32") == 0.0 and nm.sum_running([x], "fp32")[0] == x


def test_every_twin_run_is_inside_its_bound():
    for n in (16, 32, 64):
        _t, r = run(n=n)
        assert r["worst_rel_err"] <= nm.bound_running(n, "bf16")
        _t, c = run(H100, n=n, execution="tensor", chunk_sum=True)
        assert 0 < c["worst_rel_err"] <= nm.bound_blocked(n, "bf16", 16, "fp32")


def test_bounds_hold_on_adversarial_and_random_sums():
    rng = random.Random(5)
    for _ in range(300):
        k = rng.choice((16, 64, 256))
        xs = [nm.round_to(rng.random() * rng.choice((1, 1, -1)), "fp16") for _ in range(k)]
        exact = sum(Fraction(x) for x in xs)
        mag = sum(abs(Fraction(x)) for x in xs)
        for acc in ("fp16", "fp32"):
            got = nm.sum_running(xs, acc)[0]
            assert abs(Fraction(got) - exact) / mag <= nm.bound_running(k, acc)
        root = math.isqrt(k)
        got = nm.sum_blocked(xs, "fp16", root, "fp16")
        assert abs(Fraction(got) - exact) / mag <= nm.bound_blocked(k, "fp16", root, "fp16")
        got = nm.sum_blocked(xs, "fp16", 16, "fp32")
        assert abs(Fraction(got) - exact) / mag <= nm.bound_blocked(k, "fp16", 16, "fp32")


# --- the seeded study ----------------------------------------------------------

def test_the_two_generators_make_the_same_stream():
    gen = tool.SplitMix(12345)
    state = 12345
    for _ in range(1000):
        state, u = nm._splitmix(state)
        assert Fraction(u) == gen.u()
    assert 0.0 <= u < 1.0


@pytest.mark.parametrize("centred", [False, True])
def test_study_matches_the_tool_bit_for_bit(centred):
    ks = (16, 64, 256)
    assert nm.study(centred, ks, 3) == tool.study(centred, ks, 3)
    assert nm.study(centred, (4096,), 1) == tool.study(centred, (4096,), 1)


# K -> the served means (12 trials, seed 388). The full table was compared
# with the tool's on 2026-12-18 (python3 tools/accumulator_tables.py, about
# two and a half minutes); the test above repeats it at a size that is quick.
POSITIVE = {
    1024: dict(fp16Running=6.54e-3, bf16Running=0.2152, fp16Blocked16=7.11e-4,
               fp16BlockedSqrt=4.79e-4, fp16Chunk16Fp32=9.49e-4, fp16Split16=1.85e-4),
    4096: dict(fp16Running=7.03e-2, bf16Running=0.7503, fp16Blocked16=2.23e-3,
               fp16BlockedSqrt=7.54e-4, fp16Chunk16Fp32=2.10e-3, fp16Split16=6.78e-4),
}


@pytest.fixture(scope="module")
def served_study():
    r = client.get("/api/numerics/study")
    assert r.status_code == 200
    return r.json()


def test_the_served_study_table(served_study):
    rows = {r["k"]: r for r in served_study["positive"]}
    assert sorted(rows) == [16, 64, 256, 1024, 4096]
    for k, want in POSITIVE.items():
        for name, value in want.items():
            assert rows[k][name] == pytest.approx(value, rel=6e-3), (k, name)
    # Identity 5: blocking beats the running sum, and both sit under their
    # bounds where the bound says anything.
    b = {r["k"]: r for r in served_study["bounds"]}
    r = rows[1024]
    assert r["fp16BlockedSqrt"] < r["fp16Running"] < b[1024]["fp16Running"]
    assert r["fp16BlockedSqrt"] < b[1024]["fp16BlockedSqrt"]
    assert r["fp16Chunk16Fp32"] < b[1024]["fp16Chunk16Fp32"]
    assert rows[4096]["fp16Running"] / rows[4096]["fp16BlockedSqrt"] > 90
    # the running fp16 sum degrades with K; fp32 does not notice
    runs = [rows[k]["fp16Running"] for k in sorted(rows)]
    assert runs == sorted(runs)
    assert all(rows[k]["fp32Running"] < 1e-6 for k in rows)


def test_zero_mean_data_does_not_stagnate(served_study):
    centred = {r["k"]: r for r in served_study["centred"]}
    positive = {r["k"]: r for r in served_study["positive"]}
    assert centred[4096]["fp16Running"] == pytest.approx(2.11e-4, rel=6e-3)
    assert centred[4096]["bf16Running"] == pytest.approx(1.26e-3, rel=6e-3)
    assert centred[4096]["fp16BlockedSqrt"] == pytest.approx(3.58e-5, rel=6e-3)
    assert positive[4096]["fp16Running"] > 300 * centred[4096]["fp16Running"]
    assert positive[4096]["bf16Running"] > 500 * centred[4096]["bf16Running"]


# --- stagnation ----------------------------------------------------------------

def test_stagnation_closed_form_against_quadrature():
    ours, theirs = nm.stagnation_rows(), tool.stagnation_table()
    assert [(r["acc"], r["from"]) for r in ours] == [(r["acc"], r["from"]) for r in theirs]
    for a, b in zip(ours, theirs):
        assert a["lost"] == pytest.approx(b["lost"], abs=2e-6)
        assert a["mean"] == pytest.approx(b["mean"], abs=2e-6)


def test_the_worked_stagnation_case():
    half = nm.increment(0.5)  # an fp16 sum in [512, 1024), a bf16 sum in [64, 128)
    assert half["lost"] == pytest.approx(0.25 + 0.25 * math.log(4))
    assert round(half["lost"], 3) == 0.597
    assert round(half["mean"], 3) == 0.219
    assert round(half["shortfall"], 3) == 0.125
    one = nm.increment(1.0)
    assert round(one["lost"], 3) == 0.847 and round(one["mean"], 3) == 0.153
    assert round(one["shortfall"], 3) == 0.386
    assert nm.increment(2.0)["mean"] == 0.0  # every term below 1 vanishes
    rows = {(r["acc"], r["from"]): r for r in nm.stagnation_rows()}
    assert rows[("fp16", 512.0)]["spacing"] == 0.5 == rows[("bf16", 64.0)]["spacing"]
    assert rows[("fp16", 2048.0)]["mean"] == 0.0 == rows[("bf16", 256.0)]["mean"]


def test_the_drift_model_lands_where_the_study_does(served_study):
    d = {(r["acc"], r["k"]): r for r in served_study["drift"]}
    assert d[("fp16", 4096)]["modelEnd"] == pytest.approx(949.74, abs=0.01)
    assert d[("bf16", 4096)]["modelEnd"] == pytest.approx(256.09, abs=0.01)
    assert d[("bf16", 1024)]["modelEnd"] == pytest.approx(200.09, abs=0.01)
    for row in d.values():
        model_low = 1 - row["modelEnd"] / row["exactMean"]
        assert model_low == pytest.approx(row["measuredLow"], abs=0.004)
    assert nm.drift(4096, "fp16") == pytest.approx(tool.drift(4096, "fp16"), abs=1e-3)


def test_where_a_term_stops_counting():
    assert nm.stall_from("fp16", 0.25) == 1024.0 == float(tool.stall_value("fp16", Fraction(1, 4)))
    assert nm.stall_from("bf16", 0.25) == 128.0
    assert nm.stall_from("bf16", 1.0) == 512.0 == float(tool.stall_value("bf16", Fraction(1)))
    assert nm.stall_from("fp16", 1.0) == 4096.0
    for fmt, term in (("bf16", 1.0), ("fp16", 0.25), ("bf16", 25.0), ("fp32", 3.0)):
        s = nm.stall_from(fmt, term)
        assert nm.add(s, term, fmt) == s and nm.add(2 * s - nm.spacing(s, fmt), term, fmt) < 2 * s
        below = s / 2
        assert any(nm.add(v, term, fmt) != v
                   for v in (below, below + nm.spacing(below, fmt)))


def test_split_k_on_the_twin_operands():
    _t, r = run(n=64)
    a, b = r["inputs"]
    got = {w: nm.split_k_cells(a, b, "bf16", w) for w in (2, 4, 16)}
    assert (got[2]["wrong_cells"], got[4]["wrong_cells"], got[16]["wrong_cells"]) == (4040, 3676, 0)
    assert round(100 * got[4]["max_rel_err"], 3) == 0.447
    # sixteen workers of four ranks each stay under 256, and fp32 adds them exactly
    for w, want in ((2, 832), (4, 0)):
        _t, r32 = run(n=32)
        assert nm.split_k_cells(*r32["inputs"], "bf16", w)["wrong_cells"] == want
        assert tool.split_cells(32, "bf16", w)["wrong"] == want
    assert nm.split_bounds(10, 4) == [(0, 2), (2, 5), (5, 7), (7, 10)]


# --- the routes ----------------------------------------------------------------

def _body(profile, workload, **numerics):
    return {"profile": profile.model_dump(mode="json", by_alias=True),
            "workload": workload, "numerics": numerics}


def test_route_serves_the_replay_aligned_with_simulate():
    wl = {"N": 16, "dtype": "bf16", "tileSize": 4}
    r = client.post("/api/numerics", json=_body(GENERIC, wl, accDtype="bf16", splitK=4))
    assert r.status_code == 200
    d = r.json()
    sim = client.post("/api/simulate", json={"profile": _body(GENERIC, wl)["profile"],
                                             "workload": wl}).json()
    assert d["states"] == len(sim["trace"]) == len(d["wrongCells"])
    assert (d["wrongCellsFinal"], d["cells"], d["stalledAddsTotal"]) == (210, 256, 17)
    assert d["worstCell"] == {"i": 2, "j": 5, "exact": 500.0, "rounded": 496.0, "relErr": 0.008}
    assert d["order"] == "running" and d["maxStepRanks"] == 1
    assert d["bound"]["value"] == pytest.approx(16 / 256 / (1 - 16 / 256))
    assert d["bound"]["additions"] == 16
    assert d["worstRelErr"] <= d["bound"]["value"]
    assert d["termsAreIntegers"] and d["integersExactTo"] == 256 and d["largestExact"] == 503.0
    assert d["stall"][0] == {"term": 1.0, "what": "smallest", "fromValue": 512.0}
    assert d["split"]["workers"] == 4
    assert d["cExact"] == [[float(sum(x * y for x, y in zip(row, col)))
                            for col in zip(*sim["b"])] for row in sim["a"]]


def test_route_defaults_are_the_exact_answer():
    d = client.post("/api/numerics", json=_body(GENERIC, {"N": 32})).json()
    assert d["accDtype"] == "fp32" and d["chunkSum"] is False and d["split"] is None
    assert d["cRounded"] == d["cExact"] and d["wrongCellsFinal"] == 0


def test_route_tensor_path_reports_the_order_it_really_used():
    wl = {"N": 64, "dtype": "bf16", "execution": "tensor", "tileSize": 8}
    d = client.post("/api/numerics", json=_body(H100, wl, accDtype="bf16", chunkSum=True)).json()
    assert d["order"] == "chunked" and d["maxStepRanks"] == 8
    assert d["chunkEnds"] == list(range(8, 65, 8)) and d["bound"]["additions"] == 8
    assert (d["wrongCellsFinal"], round(100 * d["worstRelErr"], 3)) == (3984, 0.697)
    assert d["worstRelErr"] <= d["bound"]["value"]
    scalar = client.post("/api/numerics", json=_body(
        GENERIC, {"N": 16, "dtype": "bf16"}, accDtype="bf16", chunkSum=True)).json()
    assert scalar["order"] == "running"  # one rank a step: nothing to sum first


@pytest.mark.parametrize("workload,numerics", [
    ({"N": 8, "kind": "mlp_step"}, {}),
    ({"N": 8, "gpus": 2}, {}),
    ({"N": 8, "dtype": "int8"}, {}),
    ({"N": 8, "dtype": "fp8"}, {}),
    ({"N": 8}, {"splitK": 9}),
    ({"N": 8}, {"accDtype": "fp8"}),
    ({"N": 8, "dtype": "bf16", "execution": "tensor"}, {}),  # Generic has no tensor path
])
def test_route_refusals(workload, numerics):
    profile = H100 if workload.get("gpus") == 2 else GENERIC
    assert client.post("/api/numerics", json=_body(profile, workload, **numerics)).status_code == 422


def test_simulate_does_not_know_the_replay_exists():
    """Identity 1, beside the golden store: no numerics key reaches a
    simulate answer, and the workload model gained no field."""
    body = {"profile": _body(GENERIC, {})["profile"], "workload": {"N": 4, "tileSize": 2}}
    d = client.post("/api/simulate", json=body).json()
    text = str(d).lower()
    assert "numerics" not in text and "accdtype" not in text and "chunksum" not in text
    assert not {"numerics", "acc_dtype", "chunk_sum", "split_k"} & set(Workload.model_fields)


def test_module_is_pure():
    assert_engine_is_pure(nm, also_ban=("numpy", "pydantic"))


def test_the_frontend_fixture_is_what_the_replay_says_now():
    """frontend/tests/fixtures/numerics.json is written by
    scripts/dump_numerics_fixture.py; a change to the replay fails here until
    it is refreshed and `npm test` is run again in GPU/frontend."""
    path = Path(__file__).resolve().parent.parent / "scripts" / "dump_numerics_fixture.py"
    spec = importlib.util.spec_from_file_location("dump_numerics_fixture", path)
    dump = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dump)
    assert dump.FIXTURE.read_text() == dump.render(), (
        "stale fixture: cd GPU/backend && .venv/bin/python scripts/dump_numerics_fixture.py"
    )
