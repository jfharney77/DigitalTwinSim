"""Split by tensor or by layer (DCI-145): pure arithmetic on the engine's
own constants.

The trace splits the model **by layer**: one unit reads its half of the
weights, the activations cross the cable, the other unit reads its half,
and the result comes back. The units take turns, so one stream gets no
speed from the second box. The alternative this module adds is the
**tensor split**: every layer is cut in half across the two units, both
read their half at once, and every layer ends with two all-reduces across
the cable. That halves the memory time and multiplies the crossings by the
layer count, so whether it wins depends on what one crossing costs.

Three answers, each pinned by ``tests/test_split.py``:

- one stream, layer split: about 13.5 tokens/s (the trace's figure);
- one stream, tensor split: 25.8 tokens/s at 10 µs a crossing, 7.6 at
  500 µs, with the break-even near 199 µs;
- two streams through the layer split: about 26.9 tokens/s in aggregate,
  each stream still at 13.5, because while one unit serves stream A the
  other serves stream B.

What is an estimate, and said so in the copy: ``LAYERS`` (94, the layer
count of one public 235-billion-parameter mixture-of-experts, Qwen3-235B-A22B,
standing in for the twin's illustrative model) and ``TP_CROSSING_S``
(10 µs, an RDMA-class guess; the sweep runs 5 to 500 µs). No Dell or NVIDIA
source gives a tensor-split rate for this pair. The model is the
no-overlap bound: real tensor-parallel runtimes overlap communication with
compute, which moves the break-even up. Per-unit reads are taken as the
trace's even 6 + 6 GB; mixture-of-experts routing makes them uneven.

A tensor-split crossing moves its activations at the community-measured
14 GB/s per port, not the 25 GB/s wire rate the layer split's crossing
uses; at 16 kB the difference is half a microsecond.
"""

from __future__ import annotations

from .engine import (
    ACHIEVED_FRACTION,
    ACTIVATION_KB,
    BIG_READ_GB,
    CROSSING_OVERHEAD_S,
    CROSSINGS_PER_TOKEN,
    MEMORY_BW_GBPS,
    PORT_MEASURED_GBYTES_PER_S,
    seconds_per_token,
)
from .leveling import L
from .models import SplitChoiceResponse, SplitRow, SplitSweepPoint

# Estimate: transformer layers in the split model. 94 is the published layer
# count of Qwen3-235B-A22B, one 235-billion-parameter mixture-of-experts of
# the twin's size; the twin's model is illustrative, so this is a stand-in.
LAYERS = 94
# Estimate: software plus wire latency of one tensor-split crossing, seconds.
# RDMA-class; nothing measured on this pair.
TP_CROSSING_S = 10e-6
# Tensor-split all-reduces per layer (after attention, after the MLP).
ALLREDUCES_PER_LAYER = 2
# The sweep the chart draws, microseconds per crossing.
SWEEP_US = [5, 10, 20, 50, 100, 150, 200, 250, 300, 400, 500]


def _achieved_bw() -> float:
    return MEMORY_BW_GBPS * ACHIEVED_FRACTION


def _xfer_s(xfer_kb: float = ACTIVATION_KB) -> float:
    return xfer_kb * 1e3 / (PORT_MEASURED_GBYTES_PER_S * 1e9)


def layer_seconds_per_token(read_gb_per_unit: list[float] = BIG_READ_GB) -> float:
    """One token through the layer split: the trace's own arithmetic."""
    return seconds_per_token(read_gb_per_unit, CROSSINGS_PER_TOKEN)


def tensor_crossings_per_token(layers: int = LAYERS) -> int:
    return ALLREDUCES_PER_LAYER * layers


def tensor_seconds_per_token(
    read_gb_per_unit: list[float] = BIG_READ_GB,
    layers: int = LAYERS,
    crossing_s: float = TP_CROSSING_S,
    xfer_kb: float = ACTIVATION_KB,
) -> float:
    """One token through the tensor split, no overlap: both units read their
    half at once (the slower one sets the pace), then every layer pays two
    crossings of latency plus 16 kB over the measured port rate."""
    memory = max(read_gb_per_unit) / _achieved_bw()
    return memory + tensor_crossings_per_token(layers) * (crossing_s + _xfer_s(xfer_kb))


def break_even_crossing_s(
    read_gb_per_unit: list[float] = BIG_READ_GB,
    layers: int = LAYERS,
    xfer_kb: float = ACTIVATION_KB,
) -> float:
    """The per-crossing latency at which the tensor split is exactly as fast
    as the layer split for one stream. Below it the tensor split wins."""
    saved = layer_seconds_per_token(read_gb_per_unit) - max(read_gb_per_unit) / _achieved_bw()
    return saved / tensor_crossings_per_token(layers) - _xfer_s(xfer_kb)


def layer_split_throughput(
    streams: int, read_gb_per_unit: list[float] = BIG_READ_GB
) -> tuple[float, float]:
    """(per-stream tokens/s, aggregate tokens/s) for ``streams`` independent
    streams pipelined through the layer split. A stage is one unit's read
    plus one crossing; a round is the longer of every stream taking a stage
    on the busiest unit and one token's full trip. Each stream reads its own
    experts (the mixture-of-experts worst case), so nothing is shared."""
    if streams < 1:
        raise ValueError("streams must be at least 1")
    full = layer_seconds_per_token(read_gb_per_unit)
    crossings = full - sum(read_gb_per_unit) / _achieved_bw()
    stage = max(read_gb_per_unit) / _achieved_bw() + crossings / len(read_gb_per_unit)
    round_s = max(streams * stage, full)
    return 1 / round_s, streams / round_s


def _tps(seconds: float) -> float:
    return round(1 / seconds, 1)


LAYER_TPS = _tps(layer_seconds_per_token())
TENSOR_TPS_FAST = _tps(tensor_seconds_per_token(crossing_s=TP_CROSSING_S))
TENSOR_TPS_SLOW = _tps(tensor_seconds_per_token(crossing_s=CROSSING_OVERHEAD_S))
BREAK_EVEN_US = round(break_even_crossing_s() * 1e6, 1)
TWO_STREAM_PER, TWO_STREAM_AGG = (round(v, 1) for v in layer_split_throughput(2))


def _row(
    id: str,
    label: str,
    split_mode: str,
    streams: int,
    crossing_s: float,
    seconds: float,
    per_stream: float,
    aggregate: float,
    crossings: int,
    memory_s: float,
) -> SplitRow:
    return SplitRow(
        id=id,
        label=label,
        split_mode=split_mode,
        streams=streams,
        crossing_us=round(crossing_s * 1e6, 1),
        crossings_per_token=crossings,
        memory_ms=round(memory_s * 1e3, 2),
        crossing_ms=round((seconds - memory_s) * 1e3, 2),
        ms_per_token=round(seconds * 1e3, 2),
        tokens_per_second=round(per_stream, 1),
        aggregate_tokens_per_second=round(aggregate, 1),
    )


def split_choice() -> SplitChoiceResponse:
    """The ``split-choice`` comparison as plain data."""
    bw = _achieved_bw()
    layer_s = layer_seconds_per_token()
    layer_mem = sum(BIG_READ_GB) / bw
    tensor_mem = max(BIG_READ_GB) / bw
    tp_fast = tensor_seconds_per_token(crossing_s=TP_CROSSING_S)
    tp_slow = tensor_seconds_per_token(crossing_s=CROSSING_OVERHEAD_S)
    per2, agg2 = layer_split_throughput(2)
    n_tp = tensor_crossings_per_token()
    rows = [
        _row("layer-one", "Layer split, one stream (the trace)", "layer", 1,
             CROSSING_OVERHEAD_S, layer_s, 1 / layer_s, 1 / layer_s,
             CROSSINGS_PER_TOKEN, layer_mem),
        _row("tensor-slow", "Tensor split, 500 µs a crossing", "tensor", 1,
             CROSSING_OVERHEAD_S, tp_slow, 1 / tp_slow, 1 / tp_slow, n_tp, tensor_mem),
        _row("tensor-fast", "Tensor split, 10 µs a crossing (estimate)", "tensor", 1,
             TP_CROSSING_S, tp_fast, 1 / tp_fast, 1 / tp_fast, n_tp, tensor_mem),
        _row("layer-two", "Layer split, two streams", "layer", 2,
             CROSSING_OVERHEAD_S, 1 / per2, per2, agg2, CROSSINGS_PER_TOKEN, layer_mem),
    ]
    sweep = [
        SplitSweepPoint(
            crossing_us=us,
            tensor_tokens_per_second=round(1 / tensor_seconds_per_token(crossing_s=us * 1e-6), 1),
        )
        for us in SWEEP_US
    ]
    return SplitChoiceResponse(
        id="split-choice",
        title="Split by tensor or by layer",
        layers=LAYERS,
        layers_is_estimate=True,
        tensor_crossing_us=round(TP_CROSSING_S * 1e6, 1),
        break_even_us=BREAK_EVEN_US,
        layer_tokens_per_second=LAYER_TPS,
        rows=rows,
        sweep=sweep,
        summary=L(
            novice=(
                "The pair can share a model two ways. In the way the trace "
                "uses, the first box does the first half of the model and "
                "then the second box does the rest, so only one box works "
                "at a time: about 13.5 tokens (pieces of words) a second. In "
                "the other way, every layer of the model is cut in half and "
                "both boxes work at once, which halves the reading but "
                "makes the boxes talk across the cable 188 times for every "
                "token instead of twice. If each of those talks takes about "
                "200 millionths of a second or more, the boxes spend more "
                "time talking than they saved. With a very fast cable "
                "connection (10 millionths a talk, our guess) one user gets "
                "about 25.8 tokens a second. With several users, the first "
                "way does just as well: while one box works on one user's "
                "token, the other works on another's, so two users get "
                "about 26.9 tokens a second between them. The 94 layers and "
                "the 10-millionths figure are estimates; neither Dell nor "
                "NVIDIA publishes a rate for splitting by tensor on this "
                "pair."
            ),
            standard=(
                "Two ways to split a model the pair cannot hold in one box. "
                "By layer (what the trace does): each token reads 6 GB in "
                "one unit, crosses, reads 6 GB in the other and comes back, "
                "about 74 ms and 13.5 tokens/s, the figure the community "
                "measurement the README cites anchors. By tensor: both "
                "units read their half of every layer at once (about "
                "36.6 ms), but every layer ends with two all-reduces across "
                "the cable, 188 crossings a token for 94 layers. The answer "
                "turns on the cost of one crossing, not on bandwidth: below "
                "about 199 µs the tensor split wins for one stream (25.8 "
                "tokens/s at 10 µs), above it the layer split does (7.6 at "
                "the trace's 500 µs). Two streams through the layer split "
                "keep both units busy and reach about 26.9 tokens/s in "
                "aggregate with two loose crossings a token. One user and a "
                "low-latency transport: split by tensor. Several users or "
                "an ordinary TCP path: split by layer and run two streams. "
                "Estimates: the 94 layers (one public 235-billion-parameter "
                "mixture-of-experts' count) and the 10 µs crossing; no Dell "
                "or NVIDIA source gives a tensor-split rate for this pair. "
                "This is the no-overlap bound, with even 6 + 6 GB reads."
            ),
            expert=(
                "Layer split 13.5 tok/s (2 crossings, sequential reads). "
                "Tensor split, no overlap: 36.6 ms read + 188 × (t + 1.1 µs); "
                "25.8 tok/s at 10 µs, 7.6 at 500 µs, break-even ≈ 199 µs. "
                "Layer split × 2 streams: 26.9 tok/s aggregate. LAYERS = 94 "
                "and 10 µs are estimates; no vendor tensor-split figure."
            ),
        ),
    )
