"""One mixture-of-experts all-to-all on the mesh, and on a switch (DCI-270).

Pure arithmetic over an 8 x 8 matrix of bytes. Each GPU holds the same number
of token bytes, keeps the share routed to its own experts and sends the rest.

* On the mesh every directed pair has its own link, so the exchange ends when
  the fullest directed link does: ``LINK_GBPS / 2`` each way.
* The comparison is a HYPOTHETICAL switch that gives each GPU the same total
  bandwidth, ``GPU_FABRIC_GBPS / 2`` each way. It ends when the busiest sender
  or receiver does. It is not the XE9680's NVSwitch or any product.

Both bandwidths are the engine's constants; halving the two-way figures is
this twin's arithmetic. Times are estimates of a lower bound: no latency, no
protocol overhead, and no relaying of one pair's bytes through a third GPU.
"""

from __future__ import annotations

from .engine import GPU_FABRIC_GBPS, LINK_GBPS
from .leveling import L
from .models import AllToAllCase, AllToAllPattern, AllToAllResponse

GPU_COUNT = 8
KINDS = ("permutation", "hot_expert")
SKEWS = (0.0, 0.10, 0.25, 0.50, 1.00)
BYTES_PER_GPU = 1e9  # a scale, illustrative: the ratios do not depend on it

Matrix = list[list[float]]


def traffic(kind: str, s: float, bytes_per_gpu: float = BYTES_PER_GPU) -> Matrix:
    """``T[i][j]``: bytes GPU i has for experts on GPU j; the diagonal stays home.

    A fraction ``s`` of every GPU's tokens is skewed, the rest is uniform over
    all eight GPUs. ``permutation`` skews GPU i to its neighbour, a different
    one each; ``hot_expert`` skews every GPU to GPU 1, whose own skewed tokens
    stay home."""
    if kind not in ("uniform", *KINDS):
        raise ValueError(f"unknown traffic kind {kind!r}")
    if not 0.0 <= s <= 1.0:
        raise ValueError(f"skew must be between 0 and 1, got {s}")
    if kind == "uniform":
        s = 0.0
    even = (1 - s) * bytes_per_gpu / GPU_COUNT
    rows = [[even] * GPU_COUNT for _ in range(GPU_COUNT)]
    for i in range(GPU_COUNT):
        target = (i + 1) % GPU_COUNT if kind == "permutation" else 0
        rows[i][target] += s * bytes_per_gpu
    return rows


def mesh_seconds(t: Matrix) -> float:
    """The fullest directed link's bytes over one link's one-way rate."""
    fullest = max(t[i][j] for i in range(len(t)) for j in range(len(t)) if i != j)
    return fullest / (LINK_GBPS / 2 * 1e9)


def switch_seconds(t: Matrix) -> float:
    """The busiest port's bytes over one GPU's whole one-way rate (hypothetical switch)."""
    n = range(len(t))
    sent = max(sum(t[i][j] for j in n if j != i) for i in n)
    received = max(sum(t[i][j] for i in n if i != j) for j in n)
    return max(sent, received) / (GPU_FABRIC_GBPS / 2 * 1e9)


def case(kind: str, s: float, bytes_per_gpu: float = BYTES_PER_GPU) -> AllToAllCase:
    t = traffic(kind, s, bytes_per_gpu)
    mesh, switch = mesh_seconds(t), switch_seconds(t)
    return AllToAllCase(
        skew=s,
        megabytes=[[round(v / 1e6, 1) for v in row] for row in t],
        mesh_ms=round(mesh * 1e3, 2),
        switch_ms=round(switch * 1e3, 2),
        ratio=round(mesh / switch, 2),
    )


def table(bytes_per_gpu: float = BYTES_PER_GPU) -> list[AllToAllPattern]:
    return [
        AllToAllPattern(
            id=kind,
            label=_LABELS[kind],
            explanation=_EXPLANATIONS[kind],
            cases=[case(kind, s, bytes_per_gpu) for s in SKEWS],
        )
        for kind in KINDS
    ]


_LABELS = {"permutation": "Hot pairs", "hot_expert": "Hot expert"}

_EXPLANATIONS = {
    "permutation": L(
        novice=(
            "Each GPU sends its extra tokens to one other GPU, and each picks "
            "a different one. Every GPU sends and receives the same amount, so "
            "the work looks perfectly fair. But each pair of GPUs here shares "
            "one link, and that link is a seventh of what a GPU can send in "
            "total. The extra tokens queue on one link while the other six run "
            "out of work."
        ),
        standard=(
            "Each GPU sends its skewed tokens to a different peer. The load per "
            "GPU is perfectly even, but a pair has one link, a seventh of the "
            "GPU's bandwidth, and the other six links finish early. A switch "
            "would give the pair the whole port. Balancing load per GPU is not "
            "enough on a mesh: place experts so that no GPU's tokens "
            "concentrate on one other GPU."
        ),
        expert=(
            "Permutation skew: row and column sums balanced, one directed link "
            "per row saturated. Ratio tends to 7x at s = 1. Per-GPU balance "
            "does not bound it; per-pair balance does."
        ),
    ),
    "hot_expert": L(
        novice=(
            "Every GPU sends its extra tokens to GPU 1, where a popular expert "
            "lives. GPU 1 is swamped, but it takes the tokens in on all seven "
            "of its links at once, which is everything it has. A switch could "
            "not get them into GPU 1 any faster, so the mesh loses nothing by "
            "comparison. Both are slow."
        ),
        standard=(
            "Every GPU sends its skewed tokens to GPU 1. GPU 1 receives on all "
            "seven links at once, which is its whole port, and a switch cannot "
            "deliver into one GPU faster than its port. Both fabrics slow down "
            "by the same amount."
        ),
        expert=(
            "Incast to one GPU: all seven ingress links equally loaded, so the "
            "mesh equals the port-limited switch. Ratio 1.00 at every s."
        ),
    ),
}

_ASSUMPTION = L(
    novice=(
        "These times are estimates. The switch is imaginary: it gives each GPU "
        "the same total bandwidth as this mesh, and is not a product. Each GPU "
        "starts with 1 GB of tokens, a round number chosen for illustration. "
        "Real software can also pass data through a third GPU to use idle "
        "links, which would narrow the gap and is not counted here."
    ),
    standard=(
        "Estimates from link rates alone. The switch is hypothetical, with the "
        "same bandwidth per GPU as this mesh, and is not the XE9680's NVSwitch. "
        "1 GB of tokens per GPU is illustrative; the ratios do not depend on "
        "it. Relaying through a third GPU would use the idle links and narrow "
        "the gap; it is not modelled."
    ),
    expert=(
        "Bandwidth-only lower bounds; hypothetical equal-port switch, not "
        "NVSwitch. B = 1 GB illustrative, ratios scale-free. Two-hop relaying "
        "not modelled."
    ),
)

ALLTOALL = AllToAllResponse(
    link_gbps_each_way=round(LINK_GBPS / 2, 1),
    gpu_gbps_each_way=round(GPU_FABRIC_GBPS / 2, 1),
    gigabytes_per_gpu=BYTES_PER_GPU / 1e9,
    patterns=table(),
    assumption=_ASSUMPTION,
)
