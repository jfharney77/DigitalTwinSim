"""File size against throughput (DCI-269): when the metadata server comes back.

The trace reads large files, so one question per file costs nothing worth
drawing. A dataset of small files asks the question so often that the metadata
service sets the pace. With M files opened a second (summed over however many
metadata servers there are), files of s bytes and data servers that sum to D:

    throughput = min(D, M * s)        crossover size s* = D / M

D is the engine's own read rate, not a second constant. M is an input: no Dell
figure for it was looked up for this model, so the default is illustrative.
Pure: no I/O, no clock, and the data-path trace does not import it.
"""

from __future__ import annotations

import math

from .engine import simulate
from .models import (
    SmallFileCrossover,
    SmallFileEpoch,
    SmallFilePoint,
    SmallFileRow,
    SmallFilesResponse,
)

# The trace's peak read rate (Dell's claim of about 6 TB/s a rack), in bytes.
DATA_BYTES_PER_S = max(s.throughput_gbps for s in simulate()) * 1e9 / 8

# Illustrative: 1.5 million metadata operations a second at three a file
# (open, layout, close).
DEFAULT_META_FILES_PER_S = 500_000
META_MIN, META_MAX = 50_000, 5_000_000
CROSSOVER_RATES = (100_000, 500_000, 2_000_000)

SAMPLE_BYTES = 110_000
SHARD_BYTES = 256_000_000
SAMPLES = 1_000_000_000

FILE_SIZES = (
    ("110 KB", "a typical training image", SAMPLE_BYTES),
    ("1 MB", "", 1_000_000),
    ("12 MB", "", 12_000_000),
    ("256 MB", "a packed shard", SHARD_BYTES),
    ("4 GB", "a checkpoint shard", 4_000_000_000),
)

# The drawn line runs from 10 KB to 10 GB, eight points a decade.
CURVE_BYTES = tuple(10 ** (4 + i / 8) for i in range(49))


def throughput(
    file_bytes: float,
    meta_files_per_s: float,
    data_bytes_per_s: float = DATA_BYTES_PER_S,
) -> float:
    """Bytes a second: the lesser of the data servers and the opens."""
    return min(data_bytes_per_s, meta_files_per_s * file_bytes)


def crossover_bytes(
    meta_files_per_s: float, data_bytes_per_s: float = DATA_BYTES_PER_S
) -> float:
    """The smallest file that lets the data servers run flat out."""
    return data_bytes_per_s / meta_files_per_s


def epoch(
    samples: int,
    sample_bytes: int,
    shard_bytes: int | None = None,
    meta_files_per_s: float = DEFAULT_META_FILES_PER_S,
    data_bytes_per_s: float = DATA_BYTES_PER_S,
) -> SmallFileEpoch:
    """One pass over the dataset, one sample a file or packed into shards.

    Opens and reads overlap, so the pass takes the longer of the two."""
    total = samples * sample_bytes
    files = samples if shard_bytes is None else math.ceil(total / shard_bytes)
    open_s = files / meta_files_per_s
    read_s = total / data_bytes_per_s
    return SmallFileEpoch(
        files=files,
        total_bytes=total,
        open_seconds=open_s,
        read_seconds=read_s,
        epoch_seconds=max(open_s, read_s),
        bound="metadata" if open_s > read_s else "data",
    )


def small_files(
    meta_files_per_s: int = DEFAULT_META_FILES_PER_S,
) -> SmallFilesResponse:
    m = meta_files_per_s
    return SmallFilesResponse(
        meta_files_per_s=m,
        default_meta_files_per_s=DEFAULT_META_FILES_PER_S,
        data_bytes_per_s=DATA_BYTES_PER_S,
        crossover_bytes=crossover_bytes(m),
        crossovers=[
            SmallFileCrossover(meta_files_per_s=r, crossover_bytes=crossover_bytes(r))
            for r in CROSSOVER_RATES
        ],
        rows=[
            SmallFileRow(
                label=label,
                note=note,
                file_bytes=size,
                throughput_bytes_per_s=throughput(size, m),
                share=throughput(size, m) / DATA_BYTES_PER_S,
                bound="metadata" if m * size < DATA_BYTES_PER_S else "data",
            )
            for label, note, size in FILE_SIZES
        ],
        curve=[
            SmallFilePoint(file_bytes=b, throughput_bytes_per_s=throughput(b, m))
            for b in CURVE_BYTES
        ],
        loose=epoch(SAMPLES, SAMPLE_BYTES, None, m),
        packed=epoch(SAMPLES, SAMPLE_BYTES, SHARD_BYTES, m),
    )
