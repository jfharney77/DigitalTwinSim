"""How much context fits beside the resident weights (DCI-164). Pure.

The trace says the 3 GB left on the card is headroom for the KV cache (the
model's record of the conversation so far) without saying how much
conversation that is. These are closed forms over the model's shape:
``kv_bytes`` (one key and one value vector per layer and KV head for every
token), ``max_context`` (the longest context a byte budget holds) and
``decode_rate`` (decode bound by bytes read per token). Nothing here changes
the trace: ``main.py`` serves the result from ``GET /api/context``.

What is whose. The shape is from the Hugging Face Transformers Llama 4
configuration, whose defaults it says are similar to Llama-4-Scout-17B-16E:
48 layers, 8 KV heads, head dimension 128, chunks of 8,192 tokens, and every
fourth layer without rotary embedding. In that code the other 36 layers use
chunked attention and every fourth layer attends to the whole context. Whether
the AI 100 keeps the smaller cache is a separate question: in Qualcomm's public
efficient-transformers export code, read on 12 December 2026, every layer of
the static KV cache is allocated at the same context length, and a comment
there lists per-layer shapes as still to do. So the full-cache row is the
default here and the chunked row is what a per-layer allocation would give.
The 61 GB of weights, the 22 tokens/s, the 0.5 GB runtime reserve, the layer
split across the two NPUs and the decode model are this twin's estimates.
"""

from __future__ import annotations

from .engine import MODEL_GB, simulate
from .leveling import L
from .models import (
    ContextBank,
    ContextCase,
    ContextMode,
    ContextResponse,
    SourceLink,
)

LAYERS = 48
GLOBAL_LAYERS = 12
KV_HEADS = 8
HEAD_DIM = 128
CHUNK = 8192
GLOBAL_EVERY = 4  # layers 3, 7, ... 47 attend to the whole context

CARD_GB = 64
BANK_GB = 32
GB = 1_000_000_000
HEADROOM_BYTES = (CARD_GB - MODEL_GB) * GB
RESERVE_BYTES = GB // 2  # activations and runtime; an estimate

#: Active weight bytes read per decoded token: 17B active parameters at
#: 61/109 bytes each.
ACTIVE_BYTES = 9.51e9
BASE_TPS = float(next(s.tokens_per_second for s in simulate() if s.phase == "decode"))

CONTEXT_LENGTHS = [
    2048, 4096, 8192, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 131072,
]
DEFAULT_TOKENS = 2048  # the trace names no prompt length; illustrative
CACHE_MODES = ["full", "chunked"]
KV_BITS = [16, 8]
NPU1_LAYERS = [24, 25]  # layers placed on NPU 1: an even split, and one over
DEFAULT_CACHE_MODE = "full"
DEFAULT_KV_BITS = 16
DEFAULT_NPU1_LAYERS = 24


def kv_bytes(
    tokens: int,
    bytes_per_elem: int = 2,
    global_layers: int = GLOBAL_LAYERS,
    layers: int = LAYERS,
    kv_heads: int = KV_HEADS,
    head_dim: int = HEAD_DIM,
    chunk: int = CHUNK,
) -> int:
    """KV cache bytes for ``tokens`` of context. Global layers grow with every
    token; the others stop growing at one chunk."""
    per_layer_token = 2 * kv_heads * head_dim * bytes_per_elem
    return per_layer_token * (
        global_layers * tokens + (layers - global_layers) * min(tokens, chunk)
    )


def max_context(budget_bytes: float, **kw) -> int:
    """Most tokens whose KV cache is no larger than ``budget_bytes``."""
    if budget_bytes < kv_bytes(1, **kw):
        return 0
    low, high = 1, 2
    while kv_bytes(high, **kw) <= budget_bytes:
        low, high = high, high * 2
        if high > 1 << 40:
            raise ValueError("this cache never outgrows the budget")
    while high - low > 1:
        mid = (low + high) // 2
        if kv_bytes(mid, **kw) <= budget_bytes:
            low = mid
        else:
            high = mid
    return low


def decode_rate(
    tokens: int,
    base_tps: float = BASE_TPS,
    active_bytes: float = ACTIVE_BYTES,
    **kw,
) -> float:
    """Tokens a second when decode is bound by bytes read per token: the
    active weights plus the KV cache. A first-order estimate."""
    return base_tps * active_bytes / (active_bytes + kv_bytes(tokens, **kw))


def _shape(mode: str, layers: int, global_layers: int) -> dict:
    """The keyword arguments for one bank (or the whole card) in one mode."""
    return dict(layers=layers, global_layers=layers if mode == "full" else global_layers)


def bank_layers(npu1_layers: int) -> list[tuple[str, int, int]]:
    """(region id, layers, global layers) for each NPU when the first
    ``npu1_layers`` layers go to NPU 1."""
    is_global = [(i + 1) % GLOBAL_EVERY == 0 for i in range(LAYERS)]
    return [
        ("npu-1", npu1_layers, sum(is_global[:npu1_layers])),
        ("npu-2", LAYERS - npu1_layers, sum(is_global[npu1_layers:])),
    ]


def bank_max_context(
    mode: str, bits: int, npu1_layers: int, reserve_bytes: int = 0
) -> tuple[int, str]:
    """The longest context both banks hold, and the bank that fills first."""
    limits = []
    for region, layers, global_layers in bank_layers(npu1_layers):
        budget = (BANK_GB - MODEL_GB * layers / LAYERS) * GB - reserve_bytes / 2
        limits.append((
            max_context(budget, bytes_per_elem=bits // 8, **_shape(mode, layers, global_layers)),
            region,
        ))
    return min(limits)


REFUSAL = L(
    novice=(
        "This much conversation would not fit beside the weights, the model's "
        "learned numbers. The software would have to throw some of it away or "
        "refuse the request."
    ),
    standard="Would not fit beside the weights; the runtime would have to evict or refuse.",
    expert="Does not fit beside the weights: evict or refuse.",
)

PAST_RESERVE = L(
    novice=(
        "This fits only if the software running the model needs none of the "
        "spare memory for itself. With half a gigabyte kept back for it, it "
        "would not fit."
    ),
    standard="Fits only without the 0.5 GB kept back for activations and runtime.",
    expert="Fits only with zero runtime reserve.",
)


def _case(tokens: int, mode: str, bits: int, npu1: int) -> ContextCase:
    banks = []
    for region, layers, global_layers in bank_layers(npu1):
        weights = MODEL_GB * layers / LAYERS
        kv = kv_bytes(tokens, bytes_per_elem=bits // 8, **_shape(mode, layers, global_layers)) / GB
        banks.append(ContextBank(
            region_id=region,
            layers=layers,
            global_layers=global_layers,
            weights_gb=round(weights, 2),
            kv_gb=round(kv, 2),
            headroom_gb=round(BANK_GB - weights - kv, 2),
            fits=kv * GB <= (BANK_GB - weights) * GB,
        ))
    whole = dict(bytes_per_elem=bits // 8, **_shape(mode, LAYERS, GLOBAL_LAYERS))
    kv = kv_bytes(tokens, **whole)
    fits = all(b.fits for b in banks)
    reserved_max, _ = bank_max_context(mode, bits, npu1, RESERVE_BYTES)
    return ContextCase(
        context_tokens=tokens,
        cache_mode=mode,
        kv_bits=bits,
        npu1_layers=npu1,
        kv_gb=round(kv / GB, 2),
        headroom_left_gb=round((HEADROOM_BYTES - kv) / GB, 2),
        fits=fits,
        tokens_per_second=round(decode_rate(tokens, **whole), 1) if fits else None,
        banks=banks,
        message=REFUSAL if not fits else (PAST_RESERVE if tokens > reserved_max else ""),
    )


def _mode_note(mode: str, most: int, reserved: int) -> str:
    kept = f"{reserved:,}" if reserved else "none"
    how = (
        "every layer keeps its full cache" if mode == "full"
        else "36 of the 48 layers stop growing at 8,192 tokens"
    )
    return L(
        novice=(
            f"In tokens (the small pieces of words a model reads and writes), "
            f"the spare memory holds about {most:,} of conversation when {how}. "
            f"If half a gigabyte is kept back for the software, it holds {kept}."
        ),
        standard=(
            f"In tokens: the headroom holds about {most:,} of context when "
            f"{how}, or {kept} with 0.5 GB kept back for activations and "
            f"runtime."
        ),
        expert=f"Headroom: {most:,} tokens ({kept} with 0.5 GB reserved); {mode} cache.",
    )


def _mode(mode: str, bits: int, npu1: int) -> ContextMode:
    most, first = bank_max_context(mode, bits, npu1)
    reserved, _ = bank_max_context(mode, bits, npu1, RESERVE_BYTES)
    return ContextMode(
        cache_mode=mode,
        kv_bits=bits,
        npu1_layers=npu1,
        max_tokens=most,
        max_tokens_with_reserve=reserved,
        first_bank_to_fill=None if npu1 * 2 == LAYERS else first,
        note=_mode_note(mode, most, reserved),
    )


HF_CONFIG_URL = "https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/llama4/configuration_llama4.py"  # noqa: E501
QEFF_EXPORT_URL = "https://raw.githubusercontent.com/quic/efficient-transformers/main/QEfficient/transformers/models/modeling_auto.py"  # noqa: E501
QEFF_LLAMA4_URL = "https://raw.githubusercontent.com/quic/efficient-transformers/main/QEfficient/transformers/models/llama4/modeling_llama4.py"  # noqa: E501

SOURCES = [
    SourceLink(
        label="Hugging Face Transformers: Llama 4 text configuration (layer shape and pattern)",
        url=HF_CONFIG_URL,
    ),
    SourceLink(
        label="Qualcomm efficient-transformers: export code (one KV cache shape for every layer)",
        url=QEFF_EXPORT_URL,
    ),
    SourceLink(
        label="Qualcomm efficient-transformers: Llama 4 modeling (chunked positions)",
        url=QEFF_LLAMA4_URL,
    ),
]

CONTEXT_RESPONSE = ContextResponse(
    title="Context that fits beside the weights",
    intro=L(
        novice=(
            "The model takes 61 of the card's 64 gigabytes. What is left has to "
            "hold its notes on your conversation, called the KV cache, which "
            "grow with every word. Choose how long the conversation is and see "
            "whether it fits and how fast the answer then comes out."
        ),
        standard=(
            "61 GB of the card's 64 GB is weights. The rest holds the KV cache, "
            "which grows with the context. Pick a context length to see whether "
            "it fits and what decode slows to."
        ),
        expert="3 GB for KV. Context length against capacity and decode rate.",
    ),
    notes=L(
        novice=(
            "These are estimates from the model's published shape, not "
            "measurements of this card. The card's public software sets aside "
            "the same space for every layer of the model, so the full-cache "
            "choice is the one to trust. The two processors on the card each "
            "have their own 32 gigabytes, and the fuller one decides what fits."
        ),
        standard=(
            "Estimates from the model's shape, not measurements. Qualcomm's "
            "public export code, as read, allocates the same cache length for "
            "every layer, so the full cache is the default; the chunked choice "
            "is what a per-layer allocation would give. Decode counts bytes "
            "read and ignores attention arithmetic. The layer split across the "
            "two NPUs is assumed."
        ),
        expert=(
            "Estimates. Public export allocates one ctx_len for all layers, so "
            "full is the default. Bytes-bound decode; assumed layer split."
        ),
    ),
    context_lengths=CONTEXT_LENGTHS,
    default_tokens=DEFAULT_TOKENS,
    default_cache_mode=DEFAULT_CACHE_MODE,
    default_kv_bits=DEFAULT_KV_BITS,
    default_npu1_layers=DEFAULT_NPU1_LAYERS,
    npu1_layer_choices=NPU1_LAYERS,
    headroom_gb=CARD_GB - MODEL_GB,
    reserve_gb=RESERVE_BYTES / GB,
    modes=[_mode(m, b, n) for m in CACHE_MODES for b in KV_BITS for n in NPU1_LAYERS],
    cases=[
        _case(t, m, b, n)
        for t in CONTEXT_LENGTHS
        for m in CACHE_MODES
        for b in KV_BITS
        for n in NPU1_LAYERS
    ],
    sources=SOURCES,
)
