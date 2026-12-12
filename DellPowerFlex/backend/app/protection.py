"""Mirroring against PowerFlex 5.0's erasure coding (DCI-114).

PowerFlex through 4.x keeps two copies of every chunk (mesh mirroring).
PowerFlex 5.0 replaces that with dual-parity erasure coding: 2+2 or 8+2
strips per stripe. This module works out, for each scheme at ``n`` nodes,
what the change buys and what it costs, as arithmetic:

* ``usable_fraction``: 1/2, 2/4, 8/10 (Dell's 50 and 80 percent).
* ``min_nodes``: 3 for mirroring (the twin's existing text), 5 for 2+2 and
  11 for 8+2 (Dell's). ``check`` refuses anything smaller with Dell's
  sentence.
* ``rebuild_bytes_read``: after one node fails, the ``C`` bytes it held are
  rebuilt on the ``n - 1`` survivors. Mirroring reads one surviving copy per
  lost chunk, ``C`` in all. ``N + 2`` coding reads ``N`` strips for each lost
  strip (any ``N`` of the ``N + 2`` rebuild a stripe), ``N * C`` in all.
* ``rebuild_seconds``: every survivor both serves reads and rebuilds its
  share at the twin's per-node rebuild budget ``b``, so
  ``T = N * C / ((n - 1) * b)``. It still falls as ``1 / (n - 1)``: the
  many-to-many rule survives the change of scheme.
* ``failures_to_loss``: during the rebuild, one more node failure loses data
  in a mirrored pool and two more in a dual-parity one.
* ``loss_probability``: the chance that those failures arrive before the
  rebuild finishes, solved on DCI-008's Markov chain
  (``twinkit.durability.absorb``): nodes fail independently at the rate an
  annual failure rate gives, one rebuild runs at a time at rate ``1 / T``,
  and the first return to zero failed nodes is "repaired".

Dell's figures (PowerFlex 5.0.x technical overview, read 2026-12-10): the
minimum node counts, 50 and 80 percent usable, "two disk or two node
failures" tolerated, 64 KiB strips, and spare capacity "to rebuild a full
node". Dell's rebuild page says the rebuild "recovers and rebuilds data from
parity strips" and writes it to spare capacity; it says nothing of how much
is read, where reconstruction runs or how fast it is. So the read volume
follows from the stripe layout (if every strip held data), and every speed,
size and failure rate here is the twin's illustration.

Pure: arithmetic only (plus ``twinkit.durability``, itself pure).
"""

from __future__ import annotations

from twinkit.durability import HOURS_PER_YEAR, absorb, failure_rate_per_hour

from .models import ProtectionResponse, ProtectionRow

# --- schemes ------------------------------------------------------------------

#: scheme id -> (data units per stripe N, units the stripe tolerates losing)
SCHEMES: dict[str, tuple[int, int]] = {
    "mirror": (1, 1),
    "ec22": (2, 2),
    "ec82": (8, 2),
}
SCHEME_LABELS: dict[str, str] = {
    "mirror": "Mesh mirroring (two copies)",
    "ec22": "Erasure coding 2+2",
    "ec82": "Erasure coding 8+2",
}
MIN_NODES: dict[str, int] = {"mirror": 3, "ec22": 5, "ec82": 11}
#: Dell's own sentence for each minimum (technical overview, erasure coding).
DELL_MINIMUM: dict[str, str] = {
    "ec22": (
        "This protection scheme requires a minimum of five nodes and provides "
        "50 percent usable storage capacity."
    ),
    "ec82": "This protection scheme requires a minimum of 11 nodes.",
}
#: The 64 KiB strip, Dell's figure.
STRIP_KIB = 64

# --- illustrative inputs (the spec's) ---------------------------------------------

#: Raw terabytes per node that held data. Illustrative.
NODE_TB = 30
#: Per-node rebuild budget, GB/s (decimal). Illustrative: Dell publishes no
#: rebuild rate, and real rebuilds are throttled against client I/O.
REBUILD_GB_S = 2.5
#: Annual node failure rate. Illustrative.
NODE_AFR = 0.02

#: The node count the compare strip uses: the smallest at which 8+2 is legal.
COMPARE_NODES = 11

REPAIRED = "repaired"
LOSS = "loss"


class Refused(ValueError):
    """A scheme asked for on too few nodes; the message is Dell's sentence."""


def check(scheme: str, nodes: int) -> None:
    if scheme not in SCHEMES:
        raise ValueError(f"unknown scheme {scheme!r}")
    if nodes < MIN_NODES[scheme]:
        raise Refused(DELL_MINIMUM.get(
            scheme, f"Mirroring needs at least {MIN_NODES[scheme]} nodes."))


def data_units(scheme: str) -> int:
    return SCHEMES[scheme][0]


def usable_fraction(scheme: str) -> float:
    n, m = SCHEMES[scheme]
    return n / (n + (1 if scheme == "mirror" else m))


def min_nodes(scheme: str) -> int:
    return MIN_NODES[scheme]


def spare_fraction(nodes: int, spares: int = 1) -> float:
    """Raw share held back as spare: one node's worth by default (Dell:
    enough "to rebuild a full node", optionally two)."""
    return spares / nodes


def rebuild_bytes_read(scheme: str, node_bytes: float = NODE_TB * 1e12) -> float:
    """Bytes read to rebuild one failed node, if every strip held data."""
    return data_units(scheme) * node_bytes


def rebuild_seconds(scheme: str, nodes: int, node_bytes: float = NODE_TB * 1e12,
                    budget_b_s: float = REBUILD_GB_S * 1e9) -> float:
    """T = N * C / ((n - 1) * b)."""
    check(scheme, nodes)
    return rebuild_bytes_read(scheme, node_bytes) / ((nodes - 1) * budget_b_s)


def failures_to_loss(scheme: str, rebuilding: bool) -> int:
    """More node failures it takes to lose data: during a rebuild (one node
    already out) or at full protection."""
    tolerated = SCHEMES[scheme][1]
    return tolerated if rebuilding else tolerated + 1


def loss_chain(scheme: str, nodes: int, afr: float = NODE_AFR, **kw) -> dict:
    """DCI-008's chain from the moment one node has failed. State ``k`` is
    nodes out; a node fails at ``(nodes - k) * lam``; one rebuild runs at a
    time at ``1 / T``. ``k = 0`` is absorbing (repaired), and one failure past
    what the scheme tolerates is loss."""
    lam = failure_rate_per_hour(afr)
    mu = 3600.0 / rebuild_seconds(scheme, nodes, **kw)
    tolerated = SCHEMES[scheme][1]
    rates: dict = {}
    for k in range(1, tolerated + 1):
        rates[k] = {
            (k + 1 if k < tolerated else LOSS): (nodes - k) * lam,
            (k - 1 if k > 1 else REPAIRED): mu,
        }
    return rates


def loss_probability(scheme: str, nodes: int, afr: float = NODE_AFR, **kw) -> float:
    """P(data is lost before the rebuild that one node failure started has
    put the pool back to full protection)."""
    _, where = absorb(loss_chain(scheme, nodes, afr, **kw), start=1)
    return where.get(LOSS, 0.0)


def loss_probability_first_order(scheme: str, nodes: int, afr: float = NODE_AFR, **kw) -> float:
    """The same with a fixed window W = T, to first order: (n-1) lam W for a
    mirror, (n-1) lam W * (n-2) lam W / 2 for dual parity. Kept to check the
    chain; the chain's exponential rebuild time doubles the dual-parity
    figure, because a long rebuild is likelier to meet two failures."""
    lam_h = failure_rate_per_hour(afr)
    w = rebuild_seconds(scheme, nodes, **kw) / 3600.0
    first = (nodes - 1) * lam_h * w
    if SCHEMES[scheme][1] == 1:
        return first
    return first * (nodes - 2) * lam_h * w / 2


def compare(nodes: int = COMPARE_NODES) -> list[dict]:
    """One row per scheme at ``nodes``: legal or refused, and the numbers."""
    rows = []
    for scheme in SCHEMES:
        try:
            check(scheme, nodes)
        except Refused as e:
            rows.append({"scheme": scheme, "label": SCHEME_LABELS[scheme], "nodes": nodes,
                         "legal": False, "refusal": str(e)})
            continue
        rows.append({
            "scheme": scheme,
            "label": SCHEME_LABELS[scheme],
            "nodes": nodes,
            "legal": True,
            "refusal": "",
            "usable_percent": round(100 * usable_fraction(scheme), 1),
            "spare_percent": round(100 * spare_fraction(nodes) * usable_fraction(scheme), 1),
            "rebuild_read_tb": round(rebuild_bytes_read(scheme) / 1e12),
            "rebuild_minutes": round(rebuild_seconds(scheme, nodes) / 60, 1),
            "failures_to_loss": failures_to_loss(scheme, rebuilding=True),
            "loss_probability": float(f"{loss_probability(scheme, nodes):.3g}"),
        })
    return rows


NOTE = (
    "Illustrative: 30 TB per node, a 2.5 GB/s rebuild budget per node and a 2 % "
    "annual node failure rate are the twin's numbers, and the bytes read assume "
    "every strip held data. Dell's: the node minimums, 50 and 80 percent usable, "
    "two failures tolerated, 64 KiB strips, one spare node's worth of capacity. "
    "Node failures are taken as independent; a rack losing power is not."
)


def response(nodes: int = COMPARE_NODES) -> ProtectionResponse:
    return ProtectionResponse(
        nodes=nodes, node_tb=NODE_TB, rebuild_gb_s=REBUILD_GB_S, node_afr=NODE_AFR,
        strip_kib=STRIP_KIB, rows=[ProtectionRow(**r) for r in compare(nodes)], note=NOTE,
    )


__all__ = [
    "COMPARE_NODES", "DELL_MINIMUM", "HOURS_PER_YEAR", "NODE_AFR", "NODE_TB",
    "REBUILD_GB_S", "Refused", "SCHEMES", "check", "compare", "failures_to_loss",
    "loss_probability", "loss_probability_first_order", "min_nodes",
    "rebuild_bytes_read", "rebuild_seconds", "spare_fraction", "usable_fraction",
]
