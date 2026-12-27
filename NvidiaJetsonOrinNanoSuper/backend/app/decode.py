"""Where a token's time goes: a decode-time model beside the trace's line
(DCI-343). Pure, like the engine: no FastAPI, no IO, no clock, no randomness.

The trace's 25 W rate (39.2 tokens/s) is a straight line on the GPU clock
between NVIDIA's two published figures. This module is a second reading. It
does not replace the line and no trace number comes from it.

The model. Writing one token reads the weights once and does a fixed amount
of work on the GPU and on the processor:

    t = bytes / bandwidth(memory clock)  +  g / GPU clock  +  h / CPU clock

``bytes`` is the weights' size times ``bytes_scale`` (1 for every byte read
once at peak bandwidth), plus the attention cache for the context so far.
``g`` and ``h`` are not known, so they are fitted to NVIDIA's two rates for
Llama 3.2 3B on this module: 27.7 tokens/s on the original configuration and
43.1 in Super Mode, taken here as the original 15 W row and MAXN SUPER.

Two points cannot pin three unknowns. The fit is therefore run for every
bytes-per-token figure from the exact fit upward, and what is reported is
what holds across the fits that keep both published points within 1%.
``tools/jetson_decode_fit.py`` does the same arithmetic a second way and
``tests/test_decode.py`` compares the two; ``spec_decode.md`` has the
derivation.

Sourced: the clock caps (NVIDIA's mode table), the two rates and that they
were measured "with INT4 quantization using MLC API" (NVIDIA's JetPack 6.2
post), the size of MLC's 4-bit weight files for this model (Hugging Face
file listing) and the model's shape (its config.json, read from a public
mirror). Estimates: everything fitted or derived here, the module watts the
energy figures use, and that NVIDIA's benchmark used those weight files.
"""

from __future__ import annotations

from math import log

from .engine import (
    MODE,
    RATE_ORIGINAL_TOK_S,
    RATE_SUPER_TOK_S,
    SMALL_WEIGHTS_GB,
    memory_bandwidth_gb_s,
    simulate,
    token_rate,
)
from .leveling import L
from .models import (
    ContextRow,
    DecodeConstant,
    DecodeFitRow,
    DecodeModel,
    DecodeReport,
    GainSplit,
    PowerMode,
    RateBreakdown,
    SourceLink,
)

# ---- Sourced inputs -------------------------------------------------------

#: The 58 params_shard files of mlc-ai/Llama-3.2-3B-Instruct-q4f16_1-MLC,
#: summed from Hugging Face's file listing: 1,807,423,488 bytes.
WEIGHT_FILE_BYTES = 1_807_423_488
WEIGHT_FILE_GB = WEIGHT_FILE_BYTES / 1e9

#: The round figure the twin's memory note and the catalog item used.
SPEC_WEIGHT_GB = SMALL_WEIGHTS_GB

#: Llama 3.2 3B's shape, from its config.json.
LAYERS = 28
KV_HEADS = 8
HEAD_DIM = 128
#: Bytes per cached value: the 16-bit activations of MLC's q4f16 format.
CACHE_BYTES_PER_VALUE = 2
#: Keys and values, every layer, every key-value head: 114,688 bytes of
#: cache read per token already in the context.
KV_BYTES_PER_CTX_TOKEN = 2 * LAYERS * KV_HEADS * HEAD_DIM * CACHE_BYTES_PER_VALUE

#: NVIDIA's two rates, each with the row this twin reads it as. A third
#: published point can be appended; the fit takes any number.
POINTS: tuple[tuple[str, float], ...] = (
    ("original-15w", RATE_ORIGINAL_TOK_S),
    ("super-maxn", RATE_SUPER_TOK_S),
)

#: A fit is admitted when it holds every published point within this.
RESIDUAL_LIMIT = 0.01

#: The envelope's step in bytes per token, in GB.
ENVELOPE_STEP_GB = 0.001

#: The rows the report lists, and the context lengths of its table.
REPORT_ROWS = ("super-15w", "super-25w", "super-maxn")
CONTEXT_LENGTHS = (0, 1024, 4096, 8192)

MODEL_CONFIG_URL = "https://huggingface.co/unsloth/Llama-3.2-3B-Instruct/resolve/main/config.json"
WEIGHT_FILES_URL = "https://huggingface.co/mlc-ai/Llama-3.2-3B-Instruct-q4f16_1-MLC/tree/main"
RATES_URL = "https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules"

SOURCES = [
    SourceLink(
        label=(
            "NVIDIA Technical Blog: JetPack 6.2 Super Mode (Table 4: Llama "
            "3.2 3B at 27.7 and 43.1 tokens/s, INT4 with the MLC API)"
        ),
        url=RATES_URL,
    ),
    SourceLink(
        label=(
            "Hugging Face, mlc-ai: Llama 3.2 3B Instruct in MLC's 4-bit "
            "format (58 weight files, 1.81 GB)"
        ),
        url=WEIGHT_FILES_URL,
    ),
    SourceLink(
        label=(
            "Hugging Face, a public mirror of Meta's Llama 3.2 3B Instruct: "
            "config.json (28 layers, 8 key-value heads of 128)"
        ),
        url=MODEL_CONFIG_URL,
    ),
]


# ---- The model ------------------------------------------------------------


def kv_gb(context: int) -> float:
    """GB of attention cache read per token with ``context`` tokens held."""
    return context * KV_BYTES_PER_CTX_TOKEN / 1e9


def terms(mode: PowerMode, bytes_gb: float, g: float, h: float) -> tuple[float, float, float]:
    """Seconds of memory, GPU and processor time for one token."""
    return (
        bytes_gb / memory_bandwidth_gb_s(mode),
        g / mode.gpu_max_mhz,
        h / mode.cpu_max_mhz,
    )


def token_seconds(mode: PowerMode, bytes_gb: float, g: float, h: float,
                  overlapped: bool = False) -> float:
    """One token's time. ``overlapped`` is the variant where the GPU works
    while the weights stream, so the longer of the two is paid, not both."""
    memory, gpu, cpu = terms(mode, bytes_gb, g, h)
    return (max(memory, gpu) if overlapped else memory + gpu) + cpu


def fit_gh(bytes_gb: float, points=POINTS) -> tuple[float, float]:
    """Least squares in ``(g, h)`` on the relative error of the token time
    at each published point, with both held at or above zero.

    The normal equations are two by two. If their solution has a negative
    part, that part is set to zero and the other is solved alone, which is
    the whole of non-negative least squares in two unknowns."""
    rows = []
    for mode_id, rate in points:
        mode = MODE[mode_id]
        t = 1.0 / rate
        left = (t - bytes_gb / memory_bandwidth_gb_s(mode)) / t
        rows.append((1.0 / mode.gpu_max_mhz / t, 1.0 / mode.cpu_max_mhz / t, left))
    aa = sum(a * a for a, _, _ in rows)
    bb = sum(b * b for _, b, _ in rows)
    ab = sum(a * b for a, b, _ in rows)
    ay = sum(a * y for a, _, y in rows)
    by = sum(b * y for _, b, y in rows)

    def sse(g: float, h: float) -> float:
        return sum((a * g + b * h - y) ** 2 for a, b, y in rows)

    candidates = [(max(0.0, ay / aa), 0.0), (0.0, max(0.0, by / bb)), (0.0, 0.0)]
    det = aa * bb - ab * ab
    if abs(det) > 1e-18:
        g = (ay * bb - by * ab) / det
        h = (by * aa - ay * ab) / det
        if g >= 0 and h >= 0:
            candidates.insert(0, (g, h))
    return min(candidates, key=lambda c: sse(*c))


def residuals(bytes_gb: float, g: float, h: float, points=POINTS) -> list[float]:
    """Model rate over published rate, less one, at each point."""
    return [
        1.0 / token_seconds(MODE[mode_id], bytes_gb, g, h) / rate - 1.0
        for mode_id, rate in points
    ]


def admitted(bytes_gb: float, points=POINTS) -> bool:
    g, h = fit_gh(bytes_gb, points)
    return max(abs(r) for r in residuals(bytes_gb, g, h, points)) < RESIDUAL_LIMIT


def exact_fit_gb(points=POINTS) -> float:
    """The bytes per token at which the unconstrained solution's processor
    term is exactly zero. That solution is linear in the bytes figure, so
    two evaluations give the crossing."""
    (id0, r0), (id1, r1) = points[0], points[-1]
    m0, m1 = MODE[id0], MODE[id1]

    def free_h(bytes_gb: float) -> float:
        y0 = 1.0 / r0 - bytes_gb / memory_bandwidth_gb_s(m0)
        y1 = 1.0 / r1 - bytes_gb / memory_bandwidth_gb_s(m1)
        det = 1.0 / (m0.gpu_max_mhz * m1.cpu_max_mhz) - 1.0 / (m1.gpu_max_mhz * m0.cpu_max_mhz)
        return (y1 / m0.gpu_max_mhz - y0 / m1.gpu_max_mhz) / det

    a, b = free_h(1.0), free_h(2.0)
    return 1.0 + a / (a - b)


def envelope(points=POINTS) -> list[float]:
    """Every bytes-per-token figure, from the exact fit upward in steps,
    whose fit holds the published points within the limit."""
    start = exact_fit_gb(points)
    kept = []
    n = 0
    while admitted(start + n * ENVELOPE_STEP_GB, points):
        kept.append(start + n * ENVELOPE_STEP_GB)
        n += 1
    return kept


def model_rate(mode: PowerMode, bytes_gb: float = WEIGHT_FILE_GB, context: int = 0,
               points=POINTS) -> float:
    """Tokens per second by the central fit: the weight files read once
    per token at peak bandwidth."""
    g, h = fit_gh(bytes_gb, points)
    return 1.0 / token_seconds(mode, bytes_gb + kv_gb(context), g, h)


def shapley_split(before: PowerMode, after: PowerMode, bytes_gb: float, g: float) -> GainSplit:
    """Split ln(gain) between the memory-clock change and the GPU-clock
    change, averaged over the two orders in which they could be made. The
    processor term is left out; the fit puts it at zero."""

    def t(memory_from: PowerMode, gpu_from: PowerMode) -> float:
        return bytes_gb / memory_bandwidth_gb_s(memory_from) + g / gpu_from.gpu_max_mhz

    total = log(t(before, before) / t(after, after))
    memory = 0.5 * (
        log(t(before, before) / t(after, before)) + log(t(before, after) / t(after, after))
    )
    return GainSplit(
        before_id=before.id, after_id=after.id,
        gain=round(t(before, before) / t(after, after), 4),
        memory_share=round(memory / total, 4),
        gpu_share=round(1.0 - memory / total, 4),
    )


def overlapped_fit(points=POINTS) -> tuple[float, float]:
    """The overlapped variant's bytes and ``g``. With t = max(memory, GPU)
    the only assignment both points allow is GPU-bound at the first and
    memory-bound at the last; the other three contradict themselves."""
    (id0, r0), (id1, r1) = points[0], points[-1]
    m0, m1 = MODE[id0], MODE[id1]
    g = m0.gpu_max_mhz / r0
    bytes_gb = memory_bandwidth_gb_s(m1) / r1
    if bytes_gb / memory_bandwidth_gb_s(m0) > g / m0.gpu_max_mhz:
        raise ValueError("the first point is not GPU-bound")
    if g / m1.gpu_max_mhz > bytes_gb / memory_bandwidth_gb_s(m1):
        raise ValueError("the last point is not memory-bound")
    return bytes_gb, g


# ---- Prose ----------------------------------------------------------------

TITLE = L(
    novice="Where the time for one word-piece goes",
    plain="Where one token's time goes",
    standard="Where a token's time goes: memory and GPU clock",
    technical="Decode time per token: bytes over bandwidth plus work over clock",
    expert="Decode time: EMC term and GPC term",
)

CAPTION = L(
    novice=(
        "The model writes its answer one small piece of a word at a time, "
        "and each piece is called a token. To write one token the kit has "
        "to read through all of the model's numbers in memory, and then do "
        "some sums on the graphics processor. Each bar is the time one "
        "token takes, in thousandths of a second. The blue part is time "
        "spent reading memory and the grey part is time spent on the "
        "graphics processor. In the 15-watt mode a token takes about 36 "
        "thousandths of a second, so the kit writes about 28 tokens a "
        "second. The 25-watt mode lets the memory be read half as fast "
        "again, and lets the graphics processor run half as fast again. "
        "Both parts of the bar shrink by the same amount, so the whole "
        "bar does too, and the kit writes about 41 or 42 tokens a second, "
        "one and a half times as many. The session above says about 39. "
        "That number comes from a simpler guess that looks only at the "
        "graphics processor's speed. Neither number was measured. NVIDIA "
        "has published no speed for the 25-watt mode, and this bar is our "
        "estimate, worked out from the two speeds NVIDIA did publish."
    ),
    plain=(
        "Each bar is the time to write one token in a power mode, split "
        "into time reading the weights from memory and time working on "
        "the graphics processor. At 15 W a token takes about 36 ms, 26.5 "
        "of it memory, which is 27.8 tokens per second. The 25 W mode "
        "raises the memory clock and the graphics clock by the same half, "
        "so both parts shrink together and the token takes 24 ms: 41.6 "
        "tokens per second, 1.50 times the 15 W rate. The session's own "
        "figure, 39.2, is a straight line on the graphics clock alone and "
        "gives 1.42 times. Both are estimates. NVIDIA publishes no 25 W "
        "rate for this model. The processor's clock goes down at 25 W, "
        "and the fit finds it costs almost nothing."
    ),
    standard=(
        "A second reading of the 25 W rate, beside the trace's line. One "
        "token reads the weights once and does a fixed amount of GPU "
        "work, so its time is bytes over memory bandwidth plus work over "
        "GPU clock. The bytes are the 1.81 GB of MLC's 4-bit weight files "
        "for Llama 3.2 3B; the GPU work is fitted to NVIDIA's two "
        "published rates, 27.7 and 43.1 tokens/s, which the fit holds "
        "within 0.8%. In the 15 W row a token takes 36.0 ms, 26.5 of "
        "memory and 9.6 of GPU: 27.8 tokens/s. The 25 W row raises the "
        "memory clock from 2,133 to 3,199 MHz and the GPU clock from 612 "
        "to 918 MHz, both by 1.50, so both terms shrink by the same "
        "factor whatever the split between them: 24.0 ms, 41.6 tokens/s, "
        "1.50 times the 15 W rate. Across every fit that holds both "
        "published rates within 1% the 25 W figure runs from 41.2 to "
        "41.8. The trace's 39.2 follows the GPU clock alone and reads "
        "1.42 times. The CPU cap falls at 25 W, from 1,497.6 to "
        "1,344 MHz, and the fit puts the CPU's share at zero; allowing "
        "fewer bytes gives it at most a quarter of a millisecond. About "
        "73% of the gain is the memory clock and 27% the GPU clock. On "
        "the trace's illustrative watts a token costs about 10% more "
        "energy at 25 W by this model, against 17% by the line. All of "
        "this is an estimate pinned by two points: NVIDIA publishes no "
        "25 W figure, and if memory and GPU time overlap instead of "
        "adding, the same two points give 40.7."
    ),
    technical=(
        "t = E / BW(EMC) + g / f_GPU + h / f_CPU, with E = 1.807 GB (MLC "
        "q4f16_1 shards) and (g, h) by non-negative least squares on "
        "NVIDIA's 27.7 (original 15 W) and 43.1 (MAXN SUPER): g = 5.84 "
        "s·MHz, h = 0, residuals +0.75% and -0.78%. 15 W: 26.48 + 9.55 = "
        "36.03 ms, 27.8 tok/s. 25 W: 17.66 + 6.36 = 24.02 ms, 41.6 tok/s. "
        "EMC x1.4998 and GPU x1.5000, so the ratio is 1.50 for any split; "
        "the trace's GPU-clock line gives 39.2 (1.415). Admitted fits "
        "(both residuals under 1%): E from 1.371 to 1.933 GB, 25 W from "
        "41.2 to 41.8. Shapley shares of ln(gain), 15 W to 25 W: memory "
        "0.73, GPU 0.27. Energy per token at 25 W over 15 W: +10.4% "
        "(line: +17.0%) on illustrative watts. Overlapped variant, t = "
        "max(memory, GPU): E = 2.375 GB, 40.7 tok/s, ratio 1.500. "
        "Estimates; no 25 W measurement exists for this model."
    ),
    expert=(
        "t = E/BW + g/f_GPU; E 1.807 GB, g 5.84 s·MHz, h 0. 15 W 36.0 ms "
        "(27.8), 25 W 24.0 ms (41.6; admitted fits 41.2 to 41.8), ratio "
        "1.50 against the line's 1.415. Memory 73%, GPU 27%. +10.4% J/tok. "
        "Overlapped: 40.7. Unmeasured."
    ),
)

TENSION = L(
    novice=(
        "One thing does not add up, and we would rather say so. For the "
        "two speeds NVIDIA published to fit this picture exactly, the kit "
        "would have to read about 1.37 gigabytes for each token. The "
        "model's files are 1.81 gigabytes. Either the kit reads less than "
        "the whole model for each token, or NVIDIA's two speeds were not "
        "measured in quite the same way. We cannot tell which. NVIDIA's "
        "article names the software it used and how the model was "
        "squeezed, and does not say how long the question or the answer "
        "was."
    ),
    plain=(
        "NVIDIA's two rates fit exactly only if about 1.37 GB is read "
        "per token at the memory's top speed. The model's 4-bit weight "
        "files are 1.81 GB. Either fewer bytes are read per token than "
        "the files hold, or the two rates were measured under different "
        "conditions, and the twin cannot tell which. NVIDIA's post gives "
        "the quantization and the runtime, not the prompt or the output "
        "length."
    ),
    standard=(
        "The two published rates imply about 1.37 GB read per token at "
        "peak bandwidth, and MLC's 4-bit weight files for this model are "
        "1.81 GB. The twin cannot tell whether that is fewer bytes read "
        "per token or a difference in how the two figures were measured. "
        "NVIDIA's post says the rates were measured with INT4 "
        "quantization using the MLC API and that throttling influences "
        "them; it does not give the prompt, the output length, or the "
        "power mode of the original-configuration figure, which this "
        "twin reads as the original 15 W row. Of the seven models in the "
        "same table, five gain between 1.53 and 1.63 times, inside the "
        "1.50 to 1.63 this model allows, and the two largest (Llama 3.1 "
        "8B at 1.37 and Gemma 2 9B at 1.28) gain less than it can "
        "explain."
    ),
    technical=(
        "Exact fit with h = 0 needs E = 1.371 GB, 76% of the 1.807 GB of "
        "q4f16_1 shards: fewer bytes per token, or two figures measured "
        "differently; not identifiable from two points. NVIDIA states "
        "INT4, MLC API and that throttling affects the figures; no "
        "prompt, output length or original power mode. Table 4 gains on "
        "this module: five of seven within the model's 1.50 to 1.63; "
        "Llama 3.1 8B (1.37) and Gemma 2 9B (1.28) below it."
    ),
    expert=(
        "Exact fit: E = 1.371 GB against 1.807 GB of shards. Fewer bytes "
        "or mismatched measurements; unidentifiable. Table 4: 5 of 7 "
        "gains in [1.50, 1.63]; the 8B and 9B fall below."
    ),
)


# ---- The report -----------------------------------------------------------


def _generation_watts() -> dict[str, float]:
    """Module watts of the trace's two generation steps, by row."""
    by_phase = {s.phase: s for s in simulate()}
    return {
        "super-15w": by_phase["low"].module_watts,
        "super-25w": by_phase["high"].module_watts,
    }


def _fit_row(label: str, bytes_gb: float) -> DecodeFitRow:
    g, h = fit_gh(bytes_gb)
    res = residuals(bytes_gb, g, h)
    low = 1.0 / token_seconds(MODE["super-15w"], bytes_gb, g, h)
    high = 1.0 / token_seconds(MODE["super-25w"], bytes_gb, g, h)
    return DecodeFitRow(
        label=label, bytes_gb=round(bytes_gb, 3),
        g_s_mhz=round(g, 3), h_s_mhz=round(h, 3),
        residual_original=round(res[0], 4), residual_maxn=round(res[-1], 4),
        rate_15w=round(low, 2), rate_25w=round(high, 2),
        ratio=round(high / low, 4),
        admitted=max(abs(r) for r in res) < RESIDUAL_LIMIT,
    )


def decode_report() -> DecodeReport:
    g, h = fit_gh(WEIGHT_FILE_GB)
    kept = envelope()
    fits = [fit_gh(b) for b in kept]
    watts = _generation_watts()
    measured = {"super-maxn": RATE_SUPER_TOK_S}

    rows = []
    for mode_id in REPORT_ROWS:
        mode = MODE[mode_id]
        memory, gpu, cpu = terms(mode, WEIGHT_FILE_GB, g, h)
        total = memory + gpu + cpu
        spread = [1.0 / token_seconds(mode, b, *gh) for b, gh in zip(kept, fits)]
        rows.append(RateBreakdown(
            mode_id=mode_id, name=mode.name,
            memory_max_mhz=mode.memory_max_mhz, gpu_max_mhz=mode.gpu_max_mhz,
            cpu_max_mhz=mode.cpu_max_mhz,
            bandwidth_gb_s=round(memory_bandwidth_gb_s(mode), 1),
            memory_ms=round(memory * 1000, 2), gpu_ms=round(gpu * 1000, 2),
            cpu_ms=round(cpu * 1000, 2), total_ms=round(total * 1000, 2),
            rate=round(1.0 / total, 1),
            rate_low=round(min(spread), 1), rate_high=round(max(spread), 1),
            measured_tok_s=measured.get(mode_id),
            gpu_line_tok_s=token_rate(mode),
            module_watts=watts.get(mode_id),
            joules_per_token=(
                round(watts[mode_id] * total, 3) if mode_id in watts else None
            ),
        ))

    low, high = MODE["super-15w"], MODE["super-25w"]
    t_low = token_seconds(low, WEIGHT_FILE_GB, g, h)
    t_high = token_seconds(high, WEIGHT_FILE_GB, g, h)
    over_bytes, over_g = overlapped_fit()
    over_low = token_seconds(low, over_bytes, over_g, 0.0, overlapped=True)
    over_high = token_seconds(high, over_bytes, over_g, 0.0, overlapped=True)
    exact = exact_fit_gb()

    return DecodeReport(
        title=TITLE,
        caption=CAPTION,
        tension=TENSION,
        model=DecodeModel(
            weight_gb=DecodeConstant(
                value=round(WEIGHT_FILE_GB, 6), unit="GB", estimated=False,
                source=(
                    "Sum of the 58 weight files of MLC's 4-bit Llama 3.2 3B "
                    "(Hugging Face listing). That NVIDIA's benchmark used "
                    "these files is this twin's assumption."
                ),
            ),
            bytes_scale=DecodeConstant(
                value=1.0, unit="", estimated=True,
                source=(
                    "Every weight byte read once per token at peak "
                    "bandwidth. The fits admitted run from "
                    f"{kept[0] / WEIGHT_FILE_GB:.2f} to {kept[-1] / WEIGHT_FILE_GB:.2f}."
                ),
            ),
            g_s_mhz=DecodeConstant(
                value=round(g, 5), unit="s·MHz", estimated=True,
                source="Fitted to NVIDIA's two rates by least squares.",
            ),
            h_s_mhz=DecodeConstant(
                value=round(h, 5), unit="s·MHz", estimated=True,
                source="Fitted; held at or above zero, and the fit leaves it at zero.",
            ),
            kv_bytes_per_ctx_token=DecodeConstant(
                value=float(KV_BYTES_PER_CTX_TOKEN), unit="B", estimated=True,
                source=(
                    "2 x 28 layers x 8 key-value heads x 128 x 2 bytes, from "
                    "the model's config.json; the 16-bit cache is assumed."
                ),
            ),
        ),
        rows=rows,
        splits=[
            shapley_split(low, high, WEIGHT_FILE_GB, g),
            shapley_split(MODE["original-15w"], MODE["super-maxn"], WEIGHT_FILE_GB, g),
        ],
        contexts=[
            ContextRow(
                context=n, bytes_gb=round(WEIGHT_FILE_GB + kv_gb(n), 3),
                rates={
                    mode_id: round(
                        1.0 / token_seconds(MODE[mode_id], WEIGHT_FILE_GB + kv_gb(n), g, h), 1
                    )
                    for mode_id in REPORT_ROWS
                },
            )
            for n in CONTEXT_LENGTHS
        ],
        fits=[
            _fit_row("fewer bytes, with a processor term", 1.3),
            _fit_row("both published rates met exactly", exact),
            _fit_row("1.6 GB, the round figure", SPEC_WEIGHT_GB),
            _fit_row("MLC's weight files, the fit drawn", WEIGHT_FILE_GB),
            _fit_row("2.0 GB, the trace's memory ledger", 2.0),
        ],
        exact_fit_gb=round(exact, 3),
        envelope_low_gb=round(kept[0], 3),
        envelope_high_gb=round(kept[-1], 3),
        residual_limit=RESIDUAL_LIMIT,
        ratio_model=round(t_low / t_high, 3),
        ratio_line=round(token_rate(high) / token_rate(low), 3),
        energy_premium_model=round(
            watts["super-25w"] * t_high / (watts["super-15w"] * t_low) - 1.0, 3
        ),
        energy_premium_line=round(
            (watts["super-25w"] / token_rate(high))
            / (watts["super-15w"] / token_rate(low)) - 1.0, 3
        ),
        overlapped_bytes_gb=round(over_bytes, 3),
        overlapped_rate_25w=round(1.0 / over_high, 1),
        overlapped_ratio=round(over_low / over_high, 3),
        sources=SOURCES,
    )
