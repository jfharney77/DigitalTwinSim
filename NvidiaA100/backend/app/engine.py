"""Pure engine for the NVIDIA A100: one FP32 matmul, run two ways.

The arithmetic is exact. Every input is an integer multiple of 2^-20 below
1/2 in size, so it is exactly an FP32 number; a product of two inputs is an
integer multiple of 2^-40, and so is every partial sum. Python integers hold
those exactly, and rounding to p significant bits (round to nearest, ties to
even) is integer arithmetic on them. Nothing here uses a float to compute.

* **The FP32 path** (the CUDA cores): one fused multiply-add per product,
  acc = round24(acc + a*b), in the order k runs.
* **The TF32 path** (the Tensor Cores): each input rounded to 11 significant
  bits first, a' = round11(a); the product a'b' has at most 22 significant
  bits, so it is exact in FP32, which the engine checks for every product;
  then acc = round24(acc + a'b').

The exact answer is the integer sum. The error is normwise, max |C - exact|
over max |exact|, over a 4 x 4 block of outputs. How a real Tensor Core
groups its additions inside one MMA step is not published and not modelled:
the twin adds in order with one FP32 rounding per product on both paths, so
the difference between the paths is the input rounding alone.

Time is peak arithmetic only: 2 n^3 operations at 19.5 or 156 TFLOPS. No
memory, launch or clock effects; PyTorch measured "~7x", not 8.

No FastAPI, no IO, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

from .leveling import L
from .models import Bits, MatmulRequest, MatmulResult, MatmulState
from .product import (
    BITS_DROPPED,
    FP32_SIGNIFICAND,
    FP32_TFLOPS,
    PYTORCH_MATMUL_OFF_FROM,
    PYTORCH_MEASURED_SPEEDUP,
    PYTORCH_TF32_ON_FROM,
    PYTORCH_TF32_ON_UNTIL,
    TF32_SIGNIFICAND,
    TF32_TFLOPS,
)

SCALE_BITS = 20          # inputs are integers times 2^-20
OUT = 4                  # a 4 x 4 block of outputs, computed exactly
KS = (64, 256, 1024, 4096)
NS = (1024, 2048, 4096, 8192, 16384)
SIGNS = ("mixed", "positive")


def round_sig(n: int, p: int) -> int:
    """n rounded to p significant bits, to nearest, ties to even."""
    if n == 0:
        return 0
    sign = -1 if n < 0 else 1
    a = -n if n < 0 else n
    extra = a.bit_length() - p
    if extra <= 0:
        return n
    q, r = divmod(a, 1 << extra)
    half = 1 << (extra - 1)
    if r > half or (r == half and q & 1):
        q += 1
    return sign * (q << extra)


def significant_bits(n: int) -> int:
    """Bits from the leading 1 to the last 1."""
    a = -n if n < 0 else n
    if a == 0:
        return 0
    return a.bit_length() - ((a & -a).bit_length() - 1)


def _entry(i: int, j: int, salt: int, signs: str) -> int:
    """A deterministic input in (-2^19, 2^19) x 2^-20, or (0, 2^20) x 2^-20 halved."""
    h = (i * 2654435761 + j * 40503 + salt * 97 + 12345) % (1 << 20)
    h = (h * 2246822519 + 3266489917) % (1 << 20)
    if signs == "positive":
        return (h >> 1) | 1
    return (h - (1 << 19)) or 1


def matrices(k: int, signs: str) -> tuple[list[list[int]], list[list[int]]]:
    """A is 4 x k and B is k x 4, as integers times 2^-20."""
    a = [[_entry(i, t, 1, signs) for t in range(k)] for i in range(OUT)]
    b = [[_entry(t, j, 2, signs) for j in range(OUT)] for t in range(k)]
    return a, b


def _bits(v: int) -> Bits:
    """One input as FP32 holds it (exactly) and as TF32 rounds it."""
    a = -v if v < 0 else v
    lead = a.bit_length()
    fp32 = bin(a)[2:].ljust(FP32_SIGNIFICAND, "0")
    r = round_sig(v, TF32_SIGNIFICAND)
    ra = -r if r < 0 else r
    shift = ra.bit_length() - lead          # 1 when rounding carried into a new bit
    tf = bin(ra)[2:].ljust(FP32_SIGNIFICAND, "0")[:TF32_SIGNIFICAND]
    return Bits(
        value=v / (1 << SCALE_BITS),
        fp32=f"1.{fp32[1:]}", tf32=f"1.{tf[1:]}",
        dropped=fp32[TF32_SIGNIFICAND:],
        exponent=lead - 1 - SCALE_BITS + shift,
        changed_by=abs(r - v) / a,
    )


def check(req: MatmulRequest) -> MatmulRequest:
    if req.k not in KS:
        raise KeyError(f"k {req.k}")
    if req.signs not in SIGNS:
        raise KeyError(f"signs {req.signs}")
    if req.n not in NS:
        raise KeyError(f"n {req.n}")
    return req


def ms_at(n: int, tflops: float) -> float:
    return 2 * n**3 / (tflops * 1e12) * 1e3


def run(req: MatmulRequest) -> MatmulResult:
    req = check(req)
    a, b = matrices(req.k, req.signs)
    ra = [[round_sig(v, TF32_SIGNIFICAND) for v in row] for row in a]
    rb = [[round_sig(v, TF32_SIGNIFICAND) for v in row] for row in b]
    worst_change = max(abs(r - v) / abs(v) for m, rm in ((a, ra), (b, rb))
                       for row, rrow in zip(m, rm) for v, r in zip(row, rrow))
    exact_max = err32 = err_tf = 0
    checked = 0
    exact_products = True
    for i in range(OUT):
        for j in range(OUT):
            exact = acc32 = acc_tf = 0
            for t in range(req.k):
                p = a[i][t] * b[t][j]
                exact += p
                acc32 = round_sig(acc32 + p, FP32_SIGNIFICAND)
                q = ra[i][t] * rb[t][j]
                if significant_bits(q) > FP32_SIGNIFICAND:
                    exact_products = False
                checked += 1
                acc_tf = round_sig(acc_tf + q, FP32_SIGNIFICAND)
            exact_max = max(exact_max, abs(exact))
            err32 = max(err32, abs(acc32 - exact))
            err_tf = max(err_tf, abs(acc_tf - exact))
    e32, etf = err32 / exact_max, err_tf / exact_max
    t32, ttf = ms_at(req.n, FP32_TFLOPS), ms_at(req.n, TF32_TFLOPS)
    return MatmulResult(
        request=req, outputs=OUT * OUT, products_checked=checked, products_exact=exact_products,
        fp32_error=e32, tf32_error=etf, error_ratio=etf / e32 if e32 else 0.0,
        input_change_max=worst_change, fp32_ms=round(t32, 3), tf32_ms=round(ttf, 3),
        speedup=round(t32 / ttf, 3), example=_bits(a[0][0]),
    )


# --- The story -------------------------------------------------------------------

STORY = MatmulRequest()
STEPS = [
    ("fp32-code", "fp32", 0),
    ("cuda-cores", "fp32", 1),
    ("round-inputs", "tf32", 2),
    ("exact-products", "tf32", 3),
    ("fp32-sums", "tf32", 4),
    ("eight-times", "tf32", 5),
    ("who-decides", "tf32", 6),
]
REGIONS = {
    "fp32-code": ["pcie", "hbm-left", "hbm-right"],
    "cuda-cores": ["cuda-cores", "l2"],
    "round-inputs": ["tensor-cores"],
    "exact-products": ["tensor-cores"],
    "fp32-sums": ["tensor-cores", "l2"],
    "eight-times": ["tensor-cores", "cuda-cores"],
    "who-decides": ["pcie"],
}


def sci(x: float) -> str:
    """A ratio as '3.1 x 10^-7'."""
    if x == 0:
        return "0"
    exp = 0
    m = x
    while m < 1:
        m *= 10
        exp -= 1
    while m >= 10:
        m /= 10
        exp += 1
    return f"{m:.1f} x 10^{exp}"


def _text(phase: str, r: MatmulResult) -> tuple[str, str]:
    n, k = r.request.n, r.request.k
    ex = r.example
    if phase == "fp32-code":
        return (
            f"A program asks for one FP32 matmul: {n:,} x {n:,}",
            L(
                novice=(
                    f"A program multiplies two big tables of numbers, {n:,} rows by {n:,} "
                    f"columns, and stores every number in FP32, the ordinary 32-bit format "
                    f"that keeps about 7 decimal digits. It says nothing about how the A100 "
                    f"should do the work."
                ),
                standard=(
                    f"An FP32 GEMM, {n:,} x {n:,} x {n:,}: {2 * n**3 / 1e12:.2f} trillion "
                    f"operations. The data are FP32 in HBM; the code names no Tensor Core and "
                    f"no format other than FP32."
                ),
                expert=f"FP32 SGEMM {n}^3: {2 * n**3 / 1e12:.2f} TFLOP; data FP32.",
            ),
        )
    if phase == "cuda-cores":
        return (
            f"On the FP32 cores: {FP32_TFLOPS:g} TFLOPS, all {FP32_SIGNIFICAND} bits kept, "
            f"{r.fp32_ms:,.1f} ms",
            L(
                novice=(
                    f"Run the plain way, the A100's 6,912 ordinary FP32 cores do it: at their "
                    f"top speed of {FP32_TFLOPS:g} trillion operations a second it takes "
                    f"{r.fp32_ms:,.1f} ms. Every number keeps all 24 of its binary digits. The "
                    f"twin also does a small piece of the same work exactly, summing {k:,} "
                    f"products per answer, and the FP32 answer is off by about "
                    f"{sci(r.fp32_error)} of its size."
                ),
                standard=(
                    f"On the CUDA cores (108 SMs x 64) at the {FP32_TFLOPS:g} TFLOPS peak: "
                    f"{r.fp32_ms:,.1f} ms. One FP32 rounding per fused multiply-add. On the "
                    f"twin's exact 4 x 4 block with k = {k:,}, the normwise error is "
                    f"{sci(r.fp32_error)}."
                ),
                expert=f"CUDA cores, {FP32_TFLOPS:g} TF: {r.fp32_ms:.1f} ms; err {sci(r.fp32_error)} (k={k}).",
            ),
        )
    if phase == "round-inputs":
        return (
            f"TF32: every input rounded from {FP32_SIGNIFICAND} to {TF32_SIGNIFICAND} significant bits",
            L(
                novice=(
                    f"Now the same work on the Tensor Cores in TF32. TF32 keeps FP32's range "
                    f"but only 11 of its 24 binary digits, so every input is rounded first. "
                    f"The first input, {ex.value:.7f}, is {ex.fp32} times 2 to the "
                    f"{ex.exponent} in FP32; TF32 keeps {ex.tf32} and drops the last "
                    f"{BITS_DROPPED} digits, {ex.dropped}. No input moves by more than "
                    f"{r.input_change_max * 100:.3f}%."
                ),
                standard=(
                    f"TF32 is 1 sign, 8 exponent and 10 mantissa bits: FP32's range, FP16's "
                    f"precision. Each input is rounded to 11 significant bits, dropping "
                    f"{BITS_DROPPED}: {ex.fp32} becomes {ex.tf32} (x 2^{ex.exponent}). The largest "
                    f"relative change to any input is {sci(r.input_change_max)}, within "
                    f"2^-11."
                ),
                expert=f"round11: {ex.fp32} -> {ex.tf32}; max input change {sci(r.input_change_max)}.",
            ),
        )
    if phase == "exact-products":
        return (
            f"Each TF32 product fits in FP32 exactly: {r.products_checked:,} checked",
            L(
                novice=(
                    f"Multiplying two 11-digit binary numbers gives at most 22 digits, and FP32 "
                    f"holds 24, so no product loses anything. The twin checked all "
                    f"{r.products_checked:,} of its products: every one is exact. What TF32 "
                    f"loses, it loses when the inputs are rounded."
                ),
                standard=(
                    f"An 11-bit by 11-bit significand product has at most 22 significant bits, "
                    f"under FP32's 24, so a TF32 product is exact in FP32. All "
                    f"{r.products_checked:,} products in the twin's block are. The precision is "
                    f"lost at the input rounding, not at the multiply."
                ),
                expert=f"11 x 11 <= 22 < 24 bits: {r.products_checked} products exact.",
            ),
        )
    if phase == "fp32-sums":
        return (
            "The products are added in FP32, and FP32 comes out",
            L(
                novice=(
                    "The products are added up in full FP32, and the answer is handed back as "
                    "an ordinary FP32 number. The program cannot see from the result's type "
                    "that anything else happened."
                ),
                standard=(
                    "Accumulation is FP32 and the output is standard IEEE FP32 (\"before "
                    "producing a standard IEEE FP32 output\"). The result has FP32's type and "
                    "range; only its inputs were rounded."
                ),
                expert="FP32 accumulate, IEEE FP32 out.",
            ),
        )
    if phase == "eight-times":
        return (
            f"{BITS_DROPPED} bits for eight times: {TF32_TFLOPS:g} against {FP32_TFLOPS:g} TFLOPS, "
            f"error x {r.error_ratio:,.0f}",
            L(
                novice=(
                    f"The trade: the Tensor Cores' TF32 top speed is {TF32_TFLOPS:g} trillion "
                    f"operations a second, eight times the FP32 cores' {FP32_TFLOPS:g}, so the "
                    f"big multiply could take {r.tf32_ms:,.1f} ms instead of {r.fp32_ms:,.1f}. "
                    f"The price is {BITS_DROPPED} binary digits of every input: on the twin's "
                    f"exact check the answer's error grows from {sci(r.fp32_error)} to "
                    f"{sci(r.tf32_error)}, about {r.error_ratio:,.0f} times larger. "
                    f"PyTorch's own test on an A100 measured about {PYTORCH_MEASURED_SPEEDUP} "
                    f"times the speed and an error about 100 times larger."
                ),
                standard=(
                    f"Peak {TF32_TFLOPS:g} against {FP32_TFLOPS:g} TFLOPS: {r.tf32_ms:,.1f} ms "
                    f"against {r.fp32_ms:,.1f} ms at peak. For it, {BITS_DROPPED} of 24 input "
                    f"bits: the twin's normwise error goes from {sci(r.fp32_error)} to "
                    f"{sci(r.tf32_error)}, x {r.error_ratio:,.0f}. PyTorch measured \"~7x\" "
                    f"and an error \"approximately 2 orders of magnitude larger\" on a 10240 "
                    f"x 10240 matmul."
                ),
                expert=(
                    f"{TF32_TFLOPS:g}/{FP32_TFLOPS:g} = 8x peak; err {sci(r.fp32_error)} -> "
                    f"{sci(r.tf32_error)} (x{r.error_ratio:,.0f}). PyTorch: ~7x, ~100x err."
                ),
            ),
        )
    return (
        f"Who decides: the library default (PyTorch matmuls: off since {PYTORCH_MATMUL_OFF_FROM})",
        L(
            novice=(
                f"The program never chose. NVIDIA built TF32 to be used with no change to "
                f"anyone's code, and the math libraries decide by default. PyTorch used TF32 "
                f"for matrix multiplies from version {PYTORCH_TF32_ON_FROM} to "
                f"{PYTORCH_TF32_ON_UNTIL}, then switched it off for them in "
                f"{PYTORCH_MATMUL_OFF_FROM}; for convolutions it is still on. The same FP32 "
                f"code gets a different answer, and a different speed, depending on a setting "
                f"it never mentions."
            ),
            standard=(
                f"NVIDIA: \"By default, TF32 Tensor Cores are used, with no adjustment to user "
                f"scripts.\" PyTorch's matmul flag defaulted to True from {PYTORCH_TF32_ON_FROM} "
                f"to {PYTORCH_TF32_ON_UNTIL} and to False from {PYTORCH_MATMUL_OFF_FROM}; its "
                f"cuDNN flag still defaults to True. The setting, not the code, picks the path."
            ),
            expert=(
                f"Default-on per NVIDIA; PyTorch matmul allow_tf32 True {PYTORCH_TF32_ON_FROM}-"
                f"{PYTORCH_TF32_ON_UNTIL}, False >= {PYTORCH_MATMUL_OFF_FROM}; cuDNN True."
            ),
        ),
    )


def simulate() -> list[MatmulState]:
    """The story trace: one matmul, followed from the FP32 cores to TF32 and its default."""
    r = run(STORY)
    out: list[MatmulState] = []
    for phase, path, t in STEPS:
        label, text = _text(phase, r)
        tf32 = path == "tf32"
        out.append(MatmulState(
            step=len(out), phase=phase, label=label, description=text,
            active_regions=REGIONS[phase], path=path, result=r,
            significand_bits=float(TF32_SIGNIFICAND if tf32 else FP32_SIGNIFICAND),
            peak_tflops=TF32_TFLOPS if tf32 else FP32_TFLOPS,
            error_ppm=round((r.tf32_error if tf32 else r.fp32_error) * 1e6, 4),
            elapsed_seconds=t, cycle_cost=2 if phase == "eight-times" else 1,
        ))
    return out


__all__ = ["KS", "NS", "OUT", "SIGNS", "STORY", "check", "matrices", "ms_at", "round_sig", "run", "sci",
           "significant_bits", "simulate"]
