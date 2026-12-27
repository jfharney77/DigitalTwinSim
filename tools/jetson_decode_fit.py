#!/usr/bin/env python3
"""Second implementation of the Jetson decode-time model (DCI-343).

``NvidiaJetsonOrinNanoSuper/backend/app/decode.py`` models the time to write
one token of Llama 3.2 3B as

    t = bytes / bandwidth(memory clock)  +  g / GPU clock  +  h / CPU clock

and fits ``g`` and ``h`` to NVIDIA's two published rates. This file does the
same arithmetic a second way and imports nothing from the twin: every clock,
rate and model dimension is typed here again from the source it came from,
and the fit is a search (coordinate descent with a ternary line search over
``g >= 0, h >= 0``), where the backend solves the two-by-two system and
clamps. ``backend/tests/test_decode.py`` compares the two.

Run it to print the tables in ``NvidiaJetsonOrinNanoSuper/spec_decode.md``:

    python3 tools/jetson_decode_fit.py
"""

from __future__ import annotations

from functools import lru_cache
from math import log

# NVIDIA Jetson Linux Developer Guide r36.4.3, Orin Nano 8GB:
# (memory clock, GPU clock, CPU clock) caps in MHz.
ROWS = {
    "original-15w": (2133.0, 624.75, 1510.4),
    "super-15w": (2133.0, 612.0, 1497.6),
    "super-25w": (3199.0, 918.0, 1344.0),
    "super-maxn": (3199.0, 1020.0, 1728.0),
}

# NVIDIA's JetPack 6.2 post, Table 4, Llama 3.2 3B on the Orin Nano 8GB,
# tokens per second, "INT4 quantization using MLC API".
PUBLISHED = {"original-15w": 27.7, "super-maxn": 43.1}

# The same table's gain column for every model on this module.
TABLE_4_GAINS = {
    "Llama 3.1 8B": (14.00, 19.10),
    "Llama 3.2 3B": (27.70, 43.10),
    "Qwen 2.5 7B": (14.20, 21.80),
    "Gemma 2 2B": (21.5, 35.0),
    "Gemma 2 9B": (7.20, 9.20),
    "Phi-3.5 3.8B": (24.70, 38.10),
    "SmolLM2 1.7B": (41.00, 64.50),
}

# Bytes of weights. 1.807 GB is the sum of the 58 params_shard files of
# mlc-ai/Llama-3.2-3B-Instruct-q4f16_1-MLC (1,807,423,488 bytes, Hugging
# Face file listing read 2026-12-19). 1.6 GB is the round figure the twin
# and the catalog item used.
WEIGHT_FILE_BYTES = 1_807_423_488
WEIGHT_FILE_GB = WEIGHT_FILE_BYTES / 1e9
SPEC_WEIGHT_GB = 1.6

# Llama 3.2 3B's shape (config.json of a public mirror, read 2026-12-19;
# Meta's own repository needs a sign-in).
LAYERS, KV_HEADS, HEAD_DIM = 28, 8, 128
CACHE_BYTES_PER_VALUE = 2  # 16-bit cache: the "f16" of q4f16
KV_BYTES_PER_CONTEXT_TOKEN = 2 * LAYERS * KV_HEADS * HEAD_DIM * CACHE_BYTES_PER_VALUE

# Illustrative module watts of the twin's two generation steps.
WATTS = {"super-15w": 14.5, "super-25w": 24.0}

RESIDUAL_LIMIT = 0.01
BUS_BYTES = 16  # 128-bit LPDDR5, two transfers per clock


def bandwidth(memory_mhz: float) -> float:
    """GB per second at a memory clock: 68.3 at 2,133 MHz, 102.4 at 3,199."""
    return memory_mhz * 2 * BUS_BYTES / 1000.0


def token_seconds(row: str, gb: float, g: float, h: float, overlapped: bool = False) -> float:
    m, fg, fc = ROWS[row]
    memory, gpu, cpu = gb / bandwidth(m), g / fg, h / fc
    return (max(memory, gpu) if overlapped else memory + gpu) + cpu


def _sse(gb: float, g: float, h: float) -> float:
    return sum(
        (token_seconds(row, gb, g, h) * rate - 1.0) ** 2 for row, rate in PUBLISHED.items()
    )


def _line_min(f, lo: float, hi: float) -> float:
    for _ in range(90):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if f(a) < f(b):
            hi = b
        else:
            lo = a
    return (lo + hi) / 2


@lru_cache(maxsize=None)
def fit(gb: float) -> tuple[float, float]:
    """Least squares on the relative error of the token time at the two
    published points, with ``g`` and ``h`` held at or above zero."""
    g, h = 5.0, 0.5
    for _ in range(5000):
        before = (g, h)
        g = _line_min(lambda x: _sse(gb, x, h), 0.0, 60.0)
        h = _line_min(lambda x: _sse(gb, g, x), 0.0, 60.0)
        if abs(g - before[0]) + abs(h - before[1]) < 1e-9:
            break
    return g, h


def residuals(gb: float, g: float, h: float) -> dict[str, float]:
    return {
        row: 1.0 / token_seconds(row, gb, g, h) / rate - 1.0
        for row, rate in PUBLISHED.items()
    }


def rates(gb: float, g: float, h: float, extra_gb: float = 0.0) -> dict[str, float]:
    return {row: 1.0 / token_seconds(row, gb + extra_gb, g, h) for row in ROWS}


def exact_fit_gb() -> float:
    """The bytes per token at which both points are met exactly with no
    processor term. For each trial figure, ``g`` is set so the MAXN SUPER
    point is met, and the bisection is on the sign of what is then left
    over at the original row."""
    m0, f0, _ = ROWS["original-15w"]
    m1, f1, _ = ROWS["super-maxn"]

    def left_over(gb: float) -> float:
        g = (1.0 / PUBLISHED["super-maxn"] - gb / bandwidth(m1)) * f1
        return gb / bandwidth(m0) + g / f0 - 1.0 / PUBLISHED["original-15w"]

    lo, hi = 0.5, 3.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if left_over(lo) * left_over(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def envelope(step_gb: float = 0.02) -> dict:
    """Every bytes-per-token figure from the exact fit upward whose fit
    holds both published rates within the limit."""
    start = exact_fit_gb()
    kept = []
    gb = start
    while True:
        g, h = fit(gb)
        if max(abs(r) for r in residuals(gb, g, h).values()) >= RESIDUAL_LIMIT:
            break
        kept.append((gb, g, h, rates(gb, g, h)))
        gb += step_gb
    out = {"low_gb": kept[0][0], "high_gb": kept[-1][0]}
    for row in ROWS:
        values = [k[3][row] for k in kept]
        out[row] = (min(values), max(values))
    return out


def shapley(before: str, after: str, gb: float, g: float) -> tuple[float, float]:
    """Two-factor Shapley split of ln(gain) between the memory clock and
    the GPU clock, with no processor term."""
    mb, gb_, _ = ROWS[before]
    ma, ga, _ = ROWS[after]

    def t(m: float, f: float) -> float:
        return gb / bandwidth(m) + g / f

    total = log(t(mb, gb_) / t(ma, ga))
    memory = 0.5 * (log(t(mb, gb_) / t(ma, gb_)) + log(t(mb, ga) / t(ma, ga)))
    return memory / total, 1.0 - memory / total


def overlapped_fit() -> tuple[float, float]:
    """The variant where memory and GPU time overlap: t = max(memory, gpu).
    The only assignment consistent with both points is GPU-bound at the
    original row and memory-bound at MAXN SUPER."""
    m0, f0, _ = ROWS["original-15w"]
    m1, f1, _ = ROWS["super-maxn"]
    g = f0 / PUBLISHED["original-15w"]
    gb = bandwidth(m1) / PUBLISHED["super-maxn"]
    assert gb / bandwidth(m0) <= g / f0 and g / f1 <= gb / bandwidth(m1)
    return gb, g


def context_table(gb: float, g: float, h: float, lengths=(0, 1024, 4096, 8192)) -> list[dict]:
    return [
        {"context": n, "gb": gb + n * KV_BYTES_PER_CONTEXT_TOKEN / 1e9,
         **rates(gb, g, h, n * KV_BYTES_PER_CONTEXT_TOKEN / 1e9)}
        for n in lengths
    ]


def main() -> None:
    print(f"KV bytes per context token: {KV_BYTES_PER_CONTEXT_TOKEN:,}")
    print(f"exact-fit bytes per token (h = 0): {exact_fit_gb():.4f} GB")
    print("\nbytes GB |   g    |   h   | orig15 | 15 W  | 25 W  | MAXN  | residuals % | 25/15")
    for gb in (1.3, exact_fit_gb(), SPEC_WEIGHT_GB, WEIGHT_FILE_GB, 2.0):
        g, h = fit(gb)
        r = rates(gb, g, h)
        res = residuals(gb, g, h)
        print(
            f"  {gb:.3f}  | {g:6.3f} | {h:5.3f} | {r['original-15w']:.2f}  | {r['super-15w']:.2f} |"
            f" {r['super-25w']:.2f} | {r['super-maxn']:.2f} |"
            f" {res['original-15w'] * 100:+.2f} {res['super-maxn'] * 100:+.2f} |"
            f" {r['super-25w'] / r['super-15w']:.4f}"
        )
    env = envelope()
    print(f"\nenvelope: {env['low_gb']:.3f} to {env['high_gb']:.3f} GB")
    for row in ROWS:
        print(f"  {row}: {env[row][0]:.2f} to {env[row][1]:.2f} tokens/s")
    for label, gb in (("file size", WEIGHT_FILE_GB), ("1.6 GB", SPEC_WEIGHT_GB)):
        g, h = fit(gb)
        r = rates(gb, g, h)
        m, f = shapley("super-15w", "super-25w", gb, g)
        m2, f2 = shapley("original-15w", "super-maxn", gb, g)
        j15, j25 = WATTS["super-15w"] / r["super-15w"], WATTS["super-25w"] / r["super-25w"]
        print(f"\n{label}: g {g:.3f} s.MHz, h {h:.3f}")
        print(f"  15 W to 25 W: memory {m:.1%}, GPU {f:.1%}; original to MAXN: memory {m2:.1%}")
        print(f"  joules per token: {j15:.4f} at 15 W, {j25:.4f} at 25 W ({j25 / j15 - 1:+.1%})")
        for line in context_table(gb, g, h):
            print(
                f"  context {line['context']:5d}: {line['gb']:.3f} GB  "
                f"{line['super-15w']:.1f}  {line['super-25w']:.1f}  {line['super-maxn']:.1f}"
            )
    gb, g = overlapped_fit()
    ro = {row: 1.0 / token_seconds(row, gb, g, 0.0, overlapped=True) for row in ROWS}
    print(f"\noverlapped variant: {gb:.3f} GB, g {g:.3f}: 15 W {ro['super-15w']:.2f}, "
          f"25 W {ro['super-25w']:.2f}, ratio {ro['super-25w'] / ro['super-15w']:.4f}")
    lo = ROWS["super-maxn"][0] / ROWS["original-15w"][0]
    hi = ROWS["super-maxn"][1] / ROWS["original-15w"][1]
    print(f"\nTable 4 gains against the model's range {lo:.3f} to {hi:.3f} (h = 0):")
    for name, (a, b) in TABLE_4_GAINS.items():
        gain = b / a
        print(f"  {name}: {gain:.2f} {'inside' if lo - 0.005 <= gain <= hi + 0.005 else 'outside'}")


if __name__ == "__main__":
    main()
