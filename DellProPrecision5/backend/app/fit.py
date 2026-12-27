"""Pure arithmetic: where a set of model weights runs, and its ceiling (TI-020).

Capacity decides whether a model fits. The memory bus decides how fast it can
be read. A module upgrade changes the first and not the second: LPCAMM2 is
one 128-bit module at 8533 MT/s whether it holds 16 GB or 64.

A model whose weights are all read once for each token cannot produce more
tokens per second than bandwidth divided by weight size. That is a **ceiling**,
the standard upper bound for one request at a time, and not a benchmark: real
rates are lower and depend on the software. A mixture-of-experts model reads
only part of its weights per token, so the rule does not apply to it.

Sourced: 8533 MT/s and one dual-channel module (Dell, PW516261); 128 bits
(iFixit, LPCAMM2). Estimates: what the operating system keeps and the SSD read
rate. Assumed: the soldered peer has the same 128-bit width, and the model
size is its weights alone, with no room counted for working data.

No FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import MEMORY_SPEED_MTPS, MODULE_SIZES_GB
from .engine import SOLDERED_PEER_MTPS, WORKING_SET_GB
from .leveling import L
from .models import FitCell, FitResponse, FitRow, FitVerdict

BUS_WIDTH_BITS = 128      # one LPCAMM2 module
OS_RESERVED_GB = 4        # estimate: what the OS and background keep
SSD_READ_GBPS = 5.0       # estimate: sustained read of the one M.2 drive
MODEL_SIZES_GB = (4, 8, 20, 40, 60)   # plain sizes, not named models
CARD_SIZES_GB = (0, 6, 8)             # integrated only, or the card's GDDR7
DEFAULT_CARD_GB = 6                   # the smallest card (RTX PRO 500)


def peak_gbps(mtps: int, width_bits: int) -> float:
    """Peak transfer rate: transfers a second times bytes per transfer."""
    return mtps * width_bits / 8 / 1000


def token_ceiling(model_gb: float, gbps: float) -> float:
    """Tokens per second if every weight is read once per token."""
    return gbps / model_gb


def paged_token_ceiling(
    model_gb: float, resident_gb: float, gbps: float, ssd_gbps: float = SSD_READ_GBPS
) -> float:
    """The estimate when weights do not all fit: each token waits for the
    resident part from memory and then the rest from the SSD (a harmonic
    combination of the two rates)."""
    resident = min(model_gb, resident_gb)
    return 1 / (resident / gbps + (model_gb - resident) / ssd_gbps)


def room_gb(memory_gb: int) -> int:
    """System memory left for weights."""
    return max(0, memory_gb - OS_RESERVED_GB)


def verdict(model_gb: float, memory_gb: int, gpu_gb: int) -> FitVerdict:
    """``gpu``: the weights fit in the card's memory. ``system``: they fit in
    system memory only. ``pages``: they fit in neither."""
    if model_gb <= gpu_gb:
        return "gpu"
    if model_gb <= room_gb(memory_gb):
        return "system"
    return "pages"


def cell(model_gb: float, memory_gb: int, gpu_gb: int = DEFAULT_CARD_GB) -> FitCell:
    where = verdict(model_gb, memory_gb, gpu_gb)
    gbps = peak_gbps(MEMORY_SPEED_MTPS, BUS_WIDTH_BITS)
    if where == "gpu":
        # The card reads its own GDDR7. This module's figure does not apply,
        # and the card's rate is not computed here.
        ceiling = None
    elif where == "system":
        ceiling = round(token_ceiling(model_gb, gbps), 2)
    else:
        ceiling = round(paged_token_ceiling(model_gb, room_gb(memory_gb), gbps), 2)
    return FitCell(
        memory_gb=memory_gb,
        where=where,
        tokens_per_second=ceiling,
        estimate=where == "pages",
    )


PEAK = peak_gbps(MEMORY_SPEED_MTPS, BUS_WIDTH_BITS)
PEER_PEAK = peak_gbps(SOLDERED_PEER_MTPS, BUS_WIDTH_BITS)
PEER_GAIN_PERCENT = (PEER_PEAK / PEAK - 1) * 100
_C40 = token_ceiling(WORKING_SET_GB, PEAK)
_C8 = token_ceiling(8, PEAK)

TITLE = L(
    standard="Capacity buys fit, not speed",
    novice="A bigger module holds more, but is not quicker",
    expert="Fit vs. bandwidth",
)

INTRO = L(
    novice=(
        "Suppose you run an AI model on this laptop. The model is one very "
        "large file of numbers, and to produce each word-sized piece of its "
        "answer (a token) the computer reads all of them once. A bigger "
        "memory card decides whether the file fits. How fast the numbers can "
        "be read is a different thing, and it is the same for the 16, 32 and "
        f"64 GB cards: at most {PEAK:.1f} gigabytes a second. So a 40 GB "
        f"model that now fits can still produce no more than {_C40:.1f} "
        f"tokens a second, while an 8 GB model could reach {_C8:.0f}. These "
        "are upper limits worked out by division, not measurements."
    ),
    standard=(
        "The new module is bigger and no faster: one 128-bit LPCAMM2 module "
        f"at {MEMORY_SPEED_MTPS} MT/s peaks at {PEAK:.1f} GB/s at every "
        "capacity. A model whose weights are all read for each token cannot "
        "exceed that rate divided by the size of the weights, so a 40 GB "
        f"model has a ceiling of {_C40:.1f} tokens/s and an 8 GB model "
        f"{_C8:.0f}. The upgrade moves the 40 GB model from paging to loading "
        "and running at its ceiling. This is arithmetic, not a benchmark."
    ),
    expert=(
        f"1x128-bit LPDDR5X-{MEMORY_SPEED_MTPS}: {PEAK:.1f} GB/s at 16/32/64 "
        "GB. Decode ceiling (batch 1, dense weights) = BW / weights: "
        f"{_C40:.1f} tok/s at 40 GB, {_C8:.0f} at 8 GB. Capacity moves fit only."
    ),
)

NOTE = L(
    novice=(
        "Read every number as an upper limit: real programs are slower. The "
        "figures marked as estimates are for a model too big for the memory, "
        "where part of it has to be read from the storage drive each time; "
        f"they assume the drive reads {SSD_READ_GBPS:.0f} GB a second. The "
        f"table also assumes the operating system keeps {OS_RESERVED_GB} GB, "
        "and counts only the model file itself. A small model that fits on "
        "the graphics chip's own 6 GB of memory is read from there instead, "
        "at a speed this table does not work out. Soldered memory at "
        f"{SOLDERED_PEER_MTPS} MT/s would reach {PEER_PEAK:.1f} GB a second, "
        f"{PEER_GAIN_PERCENT:.1f} percent more."
    ),
    standard=(
        "Every figure is a ceiling; real rates are lower and depend on the "
        f"software. Estimates: the operating system keeps {OS_RESERVED_GB} GB, "
        f"and a paged model reads the rest from the SSD at {SSD_READ_GBPS:.0f} "
        "GB/s on every token. Only the weights are counted, not working data. "
        "A model that fits the 6 GB card is read from the card's GDDR7, whose "
        "bandwidth is separate and not computed here; an 8 GB card would also "
        "hold the 8 GB model, with nothing to spare, and integrated graphics "
        "leaves every model in system memory. A mixture-of-experts model "
        "reads only part of its weights per token, so this rule does not "
        f"apply to it. Soldered LPDDR5X-{SOLDERED_PEER_MTPS} at the same "
        f"width (assumed) gives {PEER_PEAK:.1f} GB/s, {PEER_GAIN_PERCENT:.1f} "
        "percent more."
    ),
    expert=(
        f"Upper bounds. Est.: OS {OS_RESERVED_GB} GB, SSD "
        f"{SSD_READ_GBPS:.0f} GB/s, harmonic split when paged; weights only; "
        "not MoE. GDDR7 bandwidth not computed. Soldered "
        f"{SOLDERED_PEER_MTPS} at 128-bit (assumed): {PEER_PEAK:.1f} GB/s, "
        f"+{PEER_GAIN_PERCENT:.1f}%."
    ),
)


def fit_table(
    memory_gb: int | None = None,
    model_gb: float | None = None,
    gpu_gb: int = DEFAULT_CARD_GB,
) -> FitResponse:
    """The table, or the part of it one memory size and one model size pick."""
    memories = MODULE_SIZES_GB if memory_gb is None else (memory_gb,)
    models = MODEL_SIZES_GB if model_gb is None else (model_gb,)
    return FitResponse(
        title=TITLE,
        intro=INTRO,
        note=NOTE,
        memory_speed_mtps=MEMORY_SPEED_MTPS,
        bus_width_bits=BUS_WIDTH_BITS,
        peak_gbps=round(PEAK, 1),
        soldered_peer_gbps=round(PEER_PEAK, 1),
        os_reserved_gb=OS_RESERVED_GB,
        ssd_read_gbps=SSD_READ_GBPS,
        gpu_gb=gpu_gb,
        rows=[
            FitRow(
                model_gb=size,
                same_size_as_working_set=size == WORKING_SET_GB,
                cells=[cell(size, m, gpu_gb) for m in memories],
            )
            for size in models
        ],
    )
