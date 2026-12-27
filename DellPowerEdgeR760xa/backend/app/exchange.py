"""One gradient exchange between the cards, timed as a ceiling (TI-105).

Every card holds S bytes of results and every card must end with the sum. Two
ways to do it are timed:

* ``ring``: each card passes S/N to its neighbour, 2(N-1) times. The cards
  are taken in slot order, blind to which link each hop uses, and every step
  waits for the slowest hop.
* ``pair-first``: halve with the bridged partner (or the card on the same
  riser), then across the two pairs, then gather in the reverse order.

There are two link rates, the bridge and PCIe. A hop between processors is
given the PCIe rate, with no further penalty for the processor link. Both
rates are peak figures per direction; latency and protocol cost are left out,
so the times are the shortest the links allow and not measurements. Pure: no
IO, no clock.
"""

from __future__ import annotations

from .builds import BUILDS, Build, Fitted
from .leveling import L
from .models import (
    ExchangeAlgorithm,
    ExchangeCard,
    ExchangeHop,
    ExchangeResponse,
    ExchangeTime,
)

ALGORITHMS = ("ring", "pair-first")

#: Illustrative: the gradient one card holds, in GB (10^9 bytes).
DEFAULT_GB = 10.0

#: NVIDIA H100 PCIe product brief (PB-11133-001), table 6: "Total maximum
#: NVLink bandwidth 600 Gbytes per second", both directions together, with all
#: three bridges. The brief's overview prints 900 GB/s for the same pair; the
#: table's lower figure is used. The card here is "H100 class", an estimate.
BRIDGE_SOURCE = "https://openzeka.com/wp-content/uploads/2023/12/PB-11133-001_v01.pdf"
BRIDGE_GB_PER_S = 600 / 2

#: NVIDIA's A2 page: "Interconnect: PCIe Gen4 x8".
A2_SOURCE = "https://www.nvidia.com/en-us/data-center/products/a2/"


def _pcie_gb_per_s(gt_per_s: int, lanes: int) -> float:
    """Raw link rate one way after 128b/130b encoding (PCIe 3.0 to 5.0)."""
    return gt_per_s * lanes * (128 / 130) / 8


#: card id -> (PCIe rate in GB/s one way, what it is).
PCIE_LINKS: dict[str, tuple[float, str]] = {
    "dw350": (_pcie_gb_per_s(32, 16), "PCIe Gen5 x16"),
    "a2": (_pcie_gb_per_s(16, 8), "PCIe Gen4 x8"),
}

ASSUMPTIONS = [
    "The size of the exchange is illustrative.",
    f"Bridge: {BRIDGE_GB_PER_S:.0f} GB/s each way, half of the 600 GB/s total in NVIDIA's "
    "H100 PCIe product brief. The 350 W card here is only 'H100 class'.",
    "PCIe: the raw rate after 128b/130b encoding, computed from the card's generation and lane count.",
    "A hop between the two processors gets the same PCIe rate; the processor link adds no penalty "
    "and is never shared.",
    "Both rates are ceilings. Latency and protocol cost are left out, so real exchanges take longer.",
    "The ring in slot order is the comparison case. Libraries such as NCCL may already choose a "
    "better order.",
]


def _cards(build: Build) -> list[Fitted]:
    return sorted(build.fitted, key=lambda f: f.slot)


def _joined(build: Build, a: Fitted, b: Fitted) -> bool:
    """Whether a bridge sits between these two cards."""
    return build.bridge and a.front and b.front and a.riser == b.riser


def _hop(build: Build, a: Fitted, b: Fitted, gb: float) -> ExchangeHop:
    bridged = _joined(build, a, b)
    rate = BRIDGE_GB_PER_S if bridged else PCIE_LINKS[build.card.id][0]
    return ExchangeHop(
        from_slot=a.slot, to_slot=b.slot, link="bridge" if bridged else "pcie",
        crosses_sockets=a.cpu != b.cpu, rate_gb_per_s=round(rate, 2),
        gb=gb, seconds=gb / rate, slowest=False,
    )


def _ring_hops(build: Build, gb: float) -> list[ExchangeHop]:
    cards = _cards(build)
    n = len(cards)
    carried = 2 * (n - 1) / n * gb
    # Two cards have one link between them, not a loop of two.
    count = 1 if n == 2 else n
    return [_hop(build, cards[i], cards[(i + 1) % n], carried) for i in range(count)]


def _pair_first_hops(build: Build, gb: float) -> tuple[list[ExchangeHop], list[ExchangeHop]]:
    """(within the pairs, across them) for two or four double-width cards."""
    cards = _cards(build)
    if build.config != "dw" or len(cards) not in (2, 4):
        raise ValueError(f"pair-first is defined for two or four double-width cards, not {build.id}")
    if len(cards) == 2:
        return [_hop(build, cards[0], cards[1], gb)], []
    a, b, c, d = cards  # slots 31, 33 (processor 2) and 36, 38 (processor 1)
    # Half of S there and half back within a pair; a quarter each way across.
    pairs = [_hop(build, a, b, gb), _hop(build, c, d, gb)]
    across = [_hop(build, b, c, gb / 2), _hop(build, d, a, gb / 2)]
    return pairs, across


def _stages(build: Build, gb: float, algorithm: str) -> list[list[ExchangeHop]]:
    """Groups of hops that run together; the groups run one after another."""
    if algorithm == "ring":
        return [_ring_hops(build, gb)]
    if algorithm == "pair-first":
        return [s for s in _pair_first_hops(build, gb) if s]
    raise ValueError(f"unknown algorithm {algorithm!r}")


def exchange_time(build: Build, size_bytes: float, algorithm: str) -> float:
    """Seconds for one exchange of ``size_bytes`` per card, at the link ceilings."""
    stages = _stages(build, size_bytes / 1e9, algorithm)
    return sum(max(h.seconds for h in stage) for stage in stages)


def _algorithm(build: Build, gb: float, algorithm: str) -> ExchangeAlgorithm:
    hops = [h for stage in _stages(build, gb, algorithm) for h in stage]
    worst = max(h.seconds for h in hops)
    for h in hops:
        h.slowest = h.seconds >= worst * (1 - 1e-9)
    return ExchangeAlgorithm(
        id=algorithm,
        label="Ring in slot order" if algorithm == "ring" else "Pair first, then across",
        seconds=exchange_time(build, gb * 1e9, algorithm),
        hops=hops,
    )


def _four_cards(build: Build) -> bool:
    return build.config == "dw" and build.count == 4


def _explain(build: Build) -> str:
    if _four_cards(build) and build.bridge:
        return L(
            novice=(
                "Four cards have to add up their results. If they pass pieces round in a "
                "circle, two of the four steps in the circle still go over the slow road "
                "between the two processors, and everyone waits for the slowest step, so "
                "the connectors between neighbouring cards save no time at all. If instead "
                "each card first shares with its connected neighbour, only half as much has "
                "to cross the slow road, and the job takes less than half as long."
            ),
            standard=(
                "A ring in slot order alternates bridge and PCIe hops, and every step waits "
                "for the slowest, so the bridges buy it nothing. Exchanging inside each "
                "bridged pair first and then across puts half as much on each PCIe hop as on "
                "each bridge and a third of what the ring puts there, and takes under half "
                "the ring's time."
            ),
            expert=(
                "Flat ring is PCIe-bound with or without bridges. Halving-doubling on the "
                "bridged pair first: S/Bb + 0.5 S/Bp against 1.5 S/Bp."
            ),
        )
    if _four_cards(build):
        return L(
            novice=(
                "Four cards have to add up their results, and with no connectors every "
                "step uses the same slow road. Sharing with the card next door first and "
                "then across takes the same time as passing pieces round in a circle. The "
                "order only starts to matter when some roads are faster than others, which "
                "is what fitting a connector does."
            ),
            standard=(
                "With no bridge every hop runs at the PCIe rate, so exchanging in pairs "
                "first takes exactly as long as the ring. The order pays only once some "
                "links are faster than others."
            ),
            expert="All links at Bp: pair-first equals ring, 1.5 S/Bp.",
        )
    if build.config == "dw" and build.bridge:
        return L(
            novice=(
                "Two cards have only one road between them, and the connector is that "
                "road. It is several times faster than the road through the server, so "
                "the exchange is that many times shorter."
            ),
            standard=(
                "Two cards make a single hop, and here it is the bridge: the ring speeds "
                "up by the ratio of the bridge rate to the PCIe rate."
            ),
            expert="One hop on the bridge: S/Bb, faster than PCIe by Bb/Bp.",
        )
    if build.config == "dw":
        return L(
            novice=(
                "Two cards have only one road between them. With no connector it runs "
                "through the server's processors, which is slow. Fitting a connector here "
                "would make the exchange several times shorter."
            ),
            standard=(
                "Two cards make a single hop over PCIe, between the two processors. A "
                "bridge would replace exactly this hop."
            ),
            expert="One PCIe hop, cross-socket: S/Bp.",
        )
    return L(
        novice=(
            "Twelve small cards pass pieces round in a circle. Each has a narrower and "
            "older connection to the server than the large cards, and no connector can be "
            "fitted between them, so every step is slow."
        ),
        standard=(
            "Twelve A2 cards form a ring over PCIe Gen4 x8, about a quarter of the large "
            "cards' PCIe rate, and the A2 takes no bridge."
        ),
        expert="12-card flat ring at Gen4 x8; no bridge.",
    )


def exchange(build_id: str, gb: float = DEFAULT_GB) -> ExchangeResponse:
    build = BUILDS[build_id]
    four = _four_cards(build)
    rate, link = PCIE_LINKS[build.card.id]
    compare: list[ExchangeTime] = []
    if build.config == "dw":
        for bridge in (False, True):
            other = build._replace(bridge=bridge)
            for algorithm in ALGORITHMS if four else ("ring",):
                compare.append(ExchangeTime(
                    algorithm=algorithm, bridge=bridge,
                    seconds=exchange_time(other, gb * 1e9, algorithm),
                ))
    return ExchangeResponse(
        build_id=build.id,
        gb=gb,
        bridge=build.bridge,
        cards=[ExchangeCard(slot=f.slot, cpu=f.cpu) for f in _cards(build)],
        pcie_link=link,
        pcie_gb_per_s=round(rate, 2),
        bridge_gb_per_s=BRIDGE_GB_PER_S,
        explain=_explain(build),
        algorithms=[_algorithm(build, gb, a) for a in (ALGORITHMS if four else ("ring",))],
        compare=compare,
        assumptions=list(ASSUMPTIONS),
    )
