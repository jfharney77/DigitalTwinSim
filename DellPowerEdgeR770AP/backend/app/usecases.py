"""Three ways an R770AP gets bought, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative scenarios, not Dell customer accounts. Every
bandwidth figure comes from ``memory.py``; the workloads are illustrative.
"""

from __future__ import annotations

from .engine import R770_GBPS_PER_CORE
from .leveling import L
from .memory import (
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    R770_CHANNELS_PER_SOCKET,
    R770_MTS,
    RDIMM_MTS,
    knee_cores,
    peak_gbps,
    per_core,
    sustained_gbps,
)
from .models import Stat, UseCase, UseCaseItem

_PEAK = peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
_R770 = peak_gbps(R770_CHANNELS_PER_SOCKET, R770_MTS)
_PC = per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET)
_KNEE = knee_cores(CHANNELS_PER_SOCKET, RDIMM_MTS)
_SUST = sustained_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)

USE_CASES: list[UseCase] = [
    UseCase(
        id="hpc-stencil",
        title="A stencil code that is memory-bound on every core",
        summary="A weather or fluid code streams grids through memory. A socket runs it 1.5 times faster; a core, not.",
        narrative=[
            L(
                novice=(
                    "A weather model steps a huge grid of numbers forward in "
                    "time, reading each point and its neighbours and doing a "
                    "little arithmetic. It spends most of its time waiting "
                    "for memory. Moving it from an R770 to an R770AP gives "
                    "each processor half again as much memory traffic, so a "
                    "whole processor finishes sooner. If the job was split "
                    "into a fixed number of pieces per core, each piece runs "
                    "at about the same speed as before."
                ),
                standard=(
                    f"A stencil sweep does a few FLOP per grid point per "
                    f"16 to 24 bytes moved, far below the socket's roofline "
                    f"ridge. Per socket the ceiling rises from {_R770} to "
                    f"{_PEAK} GB/s; per core it goes from "
                    f"{R770_GBPS_PER_CORE:.2f} to {_PC:.2f} GB/s. Throughput per "
                    f"node rises; time per rank at a fixed per-core "
                    f"decomposition does not."
                ),
                expert=f"Memory-bound: {_R770} -> {_PEAK} GB/s/socket, {R770_GBPS_PER_CORE:.2f} -> {_PC:.2f} GB/s/core.",
            ),
            L(
                novice=(
                    "So the right way to count the gain is per server, not "
                    "per core. A job that keeps every core busy finishes "
                    "sooner on the AP because there are more cores and more "
                    "paths. A job tied to a fixed number of cores sees "
                    "almost no change."
                ),
                standard=(
                    "Sizing note: compare nodes at equal sockets, not at "
                    "equal cores. Per-core licence or per-rank decompositions "
                    "see the per-core ceiling, which the AP leaves where the "
                    "R770 had it."
                ),
                expert="Compare per socket; per-core-licensed work sees ~1.008x.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="xeon-6-128c", qty=2,
                        rationale="Every core the socket's channels can feed, and more."),
            UseCaseItem(category_id="memory", option_id="rdimm-full", qty=1,
                        rationale="Every channel populated: the stencil needs the bandwidth, not the capacity."),
        ],
        outcomes=[
            Stat(label="Ceiling a socket", value=f"{_PEAK} GB/s (R770: {_R770})"),
            Stat(label="Ceiling a core", value=f"{_PC:.2f} GB/s (R770: {R770_GBPS_PER_CORE:.2f})"),
        ],
    ),
    UseCase(
        id="in-memory-analytics",
        title="In-memory analytics that scans more than it computes",
        summary="Column scans saturate the channels well before the cores run out.",
        narrative=[
            L(
                novice=(
                    "A database keeps its tables in memory and answers "
                    "questions by reading through whole columns. Each core "
                    "can only read so fast on its own, so the first few "
                    "dozen cores speed things up. After that the memory "
                    "paths are full and more cores just wait."
                ),
                standard=(
                    f"Scans are bandwidth-bound. On the twin's estimates a "
                    f"socket's channels saturate at about {_KNEE:g} cores, "
                    f"at a sustained {_SUST} GB/s; a query running on more "
                    f"cores than that gains nothing from them. Capacity is "
                    f"capped at 3 TB, so a larger data set needs another "
                    f"server, not another DIMM per channel."
                ),
                expert=f"Scan-bound; knee ~{_KNEE:g} cores/socket (est.); 3 TB cap.",
            ),
            L(
                novice=(
                    "The AP holds at most 3 TB, less than the ordinary "
                    "R770 with two sticks per path. If the data does not "
                    "fit, this is the wrong server, however fast it reads."
                ),
                standard=(
                    "Check the data set against 3 TB first. The R770 twin's "
                    "32 slots hold more; the AP trades that capacity for "
                    "four more channels a socket."
                ),
                expert="Fit check first: 3 TB cap vs R770's 32 slots.",
            ),
        ],
        config=[
            UseCaseItem(category_id="memory", option_id="rdimm-full", qty=1,
                        rationale="3 TB, the most the server holds."),
            UseCaseItem(category_id="storage", option_id="e3s-32", qty=1,
                        rationale="Fast reload of the in-memory set after a restart."),
        ],
        outcomes=[
            Stat(label="Knee (estimate)", value=f"about {_KNEE:g} cores a socket"),
            Stat(label="Capacity ceiling", value="3 TB"),
        ],
    ),
    UseCase(
        id="cpu-inference",
        title="CPU inference where every token reads the weights",
        summary="Token generation reads the whole model each step; bandwidth a socket sets the rate.",
        narrative=[
            L(
                novice=(
                    "A language model answering one question at a time has "
                    "to read all of its weights from memory for every word "
                    "it writes. With no graphics card, the answer comes "
                    "only as fast as the processor reads. The AP's extra "
                    "memory paths make each processor read the model faster."
                ),
                standard=(
                    f"At small batch, each generated token streams the "
                    f"weights once, so tokens a second scale with GB/s a "
                    f"socket: {_PEAK} here against {_R770} on the R770. "
                    f"Dell lists GPU as N/A on this server, so the CPU is "
                    f"the accelerator. Token rates are not modelled."
                ),
                expert=f"Decode is weight-streaming: rate ~ GB/s/socket, {_PEAK} vs {_R770}.",
            ),
            L(
                novice=(
                    "The faster MRDIMM memory sticks Intel mentions would "
                    "help here most, but Dell does not list them for this "
                    "server, so the twin does not count on them."
                ),
                standard=(
                    "MRDIMM 8,800 would lift the ceiling to 844.8 GB/s a "
                    "socket on Intel's figures, but Dell's R770AP page lists "
                    "RDIMM only; plan on 6,400 MT/s."
                ),
                expert="Plan on RDIMM 6,400; MRDIMM 8800 is not on Dell's page.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="xeon-6-128c", qty=2,
                        rationale="128 cores with two AVX-512 FMA units each (Intel)."),
            UseCaseItem(category_id="memory", option_id="rdimm-full", qty=1,
                        rationale="Every channel populated for the weight stream."),
        ],
        outcomes=[
            Stat(label="Ceiling a socket", value=f"{_PEAK} GB/s"),
        ],
    ),
]
