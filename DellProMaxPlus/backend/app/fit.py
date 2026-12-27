"""Does the model fit: size per weight against the card's 64 GB (TI-015). Pure.

Dell's ceiling for the card is about 120 billion parameters. The twin takes
61 GB for a 109-billion-parameter model, which is 4.48 bits a weight, and at
that rate 120 billion does not fit. ``weights_gb`` and ``max_params`` are the
closed forms; ``FIT_RESPONSE`` is the table ``GET /api/fit`` serves. Nothing
here changes the trace.

What is whose. 120 billion is Dell's figure (its blog; its product brief, as
recorded in this repo, attaches MXINT4 to it). The OCP Microscaling paper
(arXiv 2310.10537) gives its four concrete formats one 8-bit scale per block
of 32 values; MXINT4 is not one of the four, and no published Qualcomm layout
for it was found (searched 12 December 2026). So 4.5 bits a weight is this
twin's assumption, chosen to agree with its 61 GB: four element bits, a
quarter bit for the shared scale if MXINT4 is laid out like the others, and a
quarter bit for tables and tensors kept at higher precision.
"""

from __future__ import annotations

from .context import CARD_GB, GB, RESERVE_BYTES, kv_bytes
from .leveling import L
from .models import FitResponse, FitRow, SourceLink

BITS_USED = 4.5  # assumption; see the module docstring
RESERVE_GB = RESERVE_BYTES / GB
CACHE_TOKENS = 8192
#: Scout's cache at one chunk of context, the same full or chunked.
CACHE_GB = kv_bytes(CACHE_TOKENS) / GB
DEMONSTRATED = 109e9
DELL_CEILING = 120e9


def weights_gb(params: float, bits: float) -> float:
    """Gigabytes of weights for ``params`` parameters at ``bits`` each."""
    return params * bits / 8 / GB


def max_params(
    bits: float,
    reserve_gb: float = RESERVE_GB,
    cache_gb: float = CACHE_GB,
    card_gb: float = CARD_GB,
) -> float:
    """Most parameters that leave room for the runtime and the cache."""
    return (card_gb - reserve_gb - cache_gb) * GB * 8 / bits


def _row(bits: float, label: str) -> FitRow:
    small = weights_gb(DEMONSTRATED, bits)
    big = weights_gb(DELL_CEILING, bits)
    return FitRow(
        bits=bits,
        label=label,
        gb_109=round(small, 2),
        fits_109=small <= CARD_GB,
        gb_120=round(big, 2),
        fits_120=big <= CARD_GB,
        largest_billion=round(max_params(bits) / 1e9, 1),
        used=bits == BITS_USED,
    )


ROWS = [
    _row(4.0, L(
        novice="Four bits for each weight and nothing else",
        standard="4-bit values alone",
        expert="INT4 elements only",
    )),
    _row(4.25, L(
        novice="Four bits, plus a shared scale for every 32 weights",
        standard="4-bit values with one 8-bit scale per 32",
        expert="INT4 + E8M0 per 32",
    )),
    _row(BITS_USED, L(
        novice="The figure this twin uses, to match its 61 GB",
        standard="This twin's assumption, matching its 61 GB",
        expert="Twin's assumption (61 GB)",
    )),
    _row(6.25, L(
        novice="MXFP6, a gentler six-bit rounding with its shared scale",
        standard="MXFP6 with one 8-bit scale per 32",
        expert="MXFP6 (6 + 8/32)",
    )),
    _row(16.0, L(
        novice="FP16, not squeezed at all",
        standard="FP16, uncompressed",
        expert="FP16",
    )),
]

SOURCES = [
    SourceLink(
        label="Dell: Reimagining AI, discrete NPU power with Dell Pro Max (up to about 120 billion parameters)",  # noqa: E501
        url="https://www.dell.com/en-us/blog/reimagining-ai-discrete-npu-power-with-dell-pro-max/",
    ),
    SourceLink(
        label="Microscaling Data Formats for Deep Learning (arXiv 2310.10537): block of 32, 8-bit scale",  # noqa: E501
        url="https://arxiv.org/abs/2310.10537",
    ),
    SourceLink(
        label="Qualcomm: Cloud AI 100 and Microscaling formats (MXFP6 weight compression)",
        url="https://www.qualcomm.com/developer/blog/2024/01/qualcomm-cloud-ai-100-accelerates-large-language-model-inference-2x-using-microscaling-mx",  # noqa: E501
    ),
]

FIT_RESPONSE = FitResponse(
    title="Does the model fit?",
    intro=L(
        novice=(
            "A model is a long list of numbers called weights. How much memory "
            "it needs is the number of weights times the bits used for each. "
            "The card has 64 GB, and some of that has to stay free for the "
            "software and for the notes on your conversation."
        ),
        standard=(
            "Size is parameters times bits per weight. The card holds 64 GB, "
            "less 0.5 GB for the runtime and the KV cache for the "
            "conversation."
        ),
        expert="Parameters x bits/weight against 64 GB, less reserve and KV cache.",
    ),
    verdict=L(
        novice=(
            "Dell says the card runs models of up to about 120 billion "
            "weights. That is Dell's figure. At the 4.5 bits a weight this "
            "twin assumes, such a model needs 67.5 GB, which is more than the "
            "card has. Even at 4.25 bits it needs 63.75 GB and leaves less "
            "than the half a gigabyte the software is allowed here."
        ),
        standard=(
            "Dell's figure is up to about 120 billion parameters. This twin's "
            "estimate of size per weight does not reproduce it: at 4.5 bits, "
            "120B takes 67.5 GB. At 4.25 bits it takes 63.75 GB, leaving 0.25 "
            "GB, less than the 0.5 GB runtime reserve and with no room for a "
            "conversation."
        ),
        expert=(
            "Dell: ~120B. Here: 67.5 GB at 4.5 bits (does not fit); 63.75 GB "
            "at 4.25 bits, under the 0.5 GB reserve, zero context."
        ),
    ),
    notes=L(
        novice=(
            "No single figure is exact. Real model files mix several formats "
            "and carry extra tables, so read the rows as a range. Qualcomm and "
            "Dell have not published how many bits MXINT4, the four-bit format "
            "Dell names, takes for each weight. The last column assumes a "
            "larger model keeps the same size of conversation notes as the 109 "
            "billion one."
        ),
        standard=(
            "No single bits figure is exact: real containers mix precisions "
            "and add tables, so read the rows as a range. No published layout "
            "for MXINT4 was found, so 4.5 is an assumption. The largest-model "
            "column keeps room for the runtime and an 8,192-token cache of the "
            "109B model's shape."
        ),
        expert=(
            "A range, not a file size. MXINT4 layout unpublished; 4.5 assumed. "
            "Cache uses Scout's shape."
        ),
    ),
    card_gb=CARD_GB,
    reserve_gb=RESERVE_GB,
    cache_tokens=CACHE_TOKENS,
    cache_gb=round(CACHE_GB, 2),
    bits_used=BITS_USED,
    rows=ROWS,
    sources=SOURCES,
)
