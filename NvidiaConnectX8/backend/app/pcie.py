"""The slot sets the rate: a ceiling for each hop of the path (TI-066, DCI-359).

The trace moves 64 GB at the port's 800 Gb/s. The same bytes also cross PCIe
on both servers, between the GPU and the adapter, so the path runs at the
slowest of five hops: A's GPU link, A's adapter link, the network port, B's
adapter link, B's GPU link. Same purity rule as the engine: no FastAPI, no IO,
no timers, no randomness. The trace itself is untouched.

What is read and what is assumed:

* 16 GT/s and 32 GT/s with 128b/130b encoding (PCIe 4.0 and 5.0), 64 GT/s
  with 256-byte FLITs of which 236 bytes carry transaction packets (PCIe
  6.0): a PCI-SIG board member's presentation (``SOURCES``).
* The card's edge connector is "Gen6 (5.0 and 4.0 compatible)": NVIDIA's user
  manual, so a Gen4 slot is a real case and it is modelled (DCI-359).
* Dell lists the PowerEdge XE9780's card slots as Gen5 x16 (its product
  page), so a plug-in card there links at Gen5. No GPU is named anywhere:
  which GPUs link at Gen6 is not stated by a source this twin has read.
* Socket Direct splits the card's 32 lanes into two x16 buses, the second one
  Gen5 through an auxiliary card, and the two can act as separate PCIe cards:
  NVIDIA's user manual. That one GPU's single flow therefore uses one of the
  two is this twin's reading, not an NVIDIA statement.
* The packet header sizes behind the payload-size input are estimates.

Every figure is a ceiling. Real throughput is lower (flow control,
acknowledgement packets, read requests), and a processor root complex between
GPU and adapter can cost more than the link. Neither is modelled.
"""

from __future__ import annotations

from .anatomy import LINK_GBPS
from .engine import TENSOR_GB
from .leveling import L
from .models import PathHop, PathInputs, PathPlan, PathRow, SourceLink

LANES = 16
#: Giga-transfers per second per lane.
GT_PER_S = {4: 16, 5: 32, 6: 64}
#: The share of the raw bits left for packets. Specification values, read
#: from the PCI-SIG presentation: 128b/130b line code on Gen4 and Gen5; on
#: Gen6, 236 transaction-packet bytes of each 256-byte FLIT (the rest is
#: data link, CRC and error-correction bytes).
ENCODING = {4: (128, 130), 5: (128, 130), 6: (236, 256)}
#: ESTIMATES, not specification values read from a source: the bytes each
#: transaction packet adds to its payload. Gen4 and Gen5: a 16 byte header
#: plus 8 bytes of framing and link CRC. Gen6: the header only, since the
#: FLIT carries the CRC.
HEADER_BYTES = {4: 24, 5: 24, 6: 16}

#: The generations of the links each adapter option gives, one entry a link.
ADAPTER_LINKS = {"gen4": (4,), "gen5": (5,), "gen6": (6,), "gen5-aux": (5, 5)}
ADAPTER_LABEL = {
    "gen4": "Gen4 x16",
    "gen5": "Gen5 x16",
    "gen6": "Gen6 x16",
    "gen5-aux": "Gen5 x16 plus auxiliary x16",
}
#: Short forms for the drawing, where the long label does not fit.
ADAPTER_SHORT = {**ADAPTER_LABEL, "gen5-aux": "Gen5 x16 + aux"}
GPU_GEN = {"gen4": 4, "gen5": 5, "gen6": 6}
GPU_LABEL = {"gen4": "Gen4 x16", "gen5": "Gen5 x16", "gen6": "Gen6 x16"}

SOURCES = [
    SourceLink(
        label="PCI-SIG board member D. Das Sharma, PCIe 6.0 specification, OFA Virtual Workshop 2022 (rates and encodings of PCIe 4.0, 5.0 and 6.0; 236 packet bytes in a 256-byte FLIT)",
        url="https://www.openfabrics.org/wp-content/uploads/2022-workshop/2022-workshop-presentations/206_DDasSharma.pdf",
    ),
    SourceLink(
        label="NVIDIA, ConnectX-8 SuperNIC user manual, PCIe Auxiliary Card Kit (Socket Direct, two x16 buses)",
        url="https://networking-docs.nvidia.com/connectx8hw/pcie-auxiliary-card-kit",
    ),
    SourceLink(
        label="NVIDIA, ConnectX-8 SuperNIC user manual, Specifications (auxiliary card link is PCIe Gen5 x16)",
        url="https://networking-docs.nvidia.com/connectx8hw/specifications",
    ),
    SourceLink(
        label="NVIDIA, ConnectX-8 SuperNIC user manual, Supported Interfaces (the edge connector is PCIe Gen6, 5.0 and 4.0 compatible)",
        url="https://networking-docs.nvidia.com/connectx8hw/supported-interfaces",
    ),
    SourceLink(
        label="Dell, PowerEdge XE9780 product page (card slots listed as Gen5 x16)",
        url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9780",
    ),
]


def pcie_gbps(gen: int, lanes: int = LANES) -> float:
    """Ceiling of one link in one direction, Gb/s, before packet headers."""
    carried, sent = ENCODING[gen]
    return GT_PER_S[gen] * lanes * carried / sent


def link_gbps(gen: int, payload_bytes: int = 0, lanes: int = LANES) -> float:
    """``pcie_gbps``, less an estimated header per packet when a payload size
    is given (0 leaves headers out)."""
    rate = pcie_gbps(gen, lanes)
    if payload_bytes:
        rate *= payload_bytes / (payload_bytes + HEADER_BYTES[gen])
    return rate


def adapter_gbps(adapter: str, payload_bytes: int = 0) -> tuple[float, float]:
    """``(one flow, all links together)`` for an adapter option. One queue
    pair lives on one PCIe function, so one flow gets one link."""
    rates = [link_gbps(g, payload_bytes) for g in ADAPTER_LINKS[adapter]]
    return max(rates), sum(rates)


def path_gbps(rates: list[float]) -> float:
    """A path runs at its slowest hop."""
    return min(rates)


def path_ms(gbps: float, gigabytes: int = TENSOR_GB) -> int:
    return round(gigabytes * 8 * 1000 / gbps)


def hops(inputs: PathInputs) -> list[PathHop]:
    """The five hops, in the order the payload crosses them."""
    p = inputs.payload_bytes

    def gpu(server: str, choice: str) -> tuple[str, str, float, str, str]:
        return (
            f"gpu-{server.lower()}",
            f"Server {server}: GPU link, {GPU_LABEL[choice]}",
            link_gbps(GPU_GEN[choice], p),
            "GPU link",
            GPU_LABEL[choice],
        )

    def adapter(server: str, choice: str) -> tuple[str, str, float, str, str]:
        which = "one of two links" if len(ADAPTER_LINKS[choice]) > 1 else "one link"
        return (
            f"adapter-{server.lower()}",
            f"Server {server}: adapter link, {ADAPTER_LABEL[choice]} ({which})",
            adapter_gbps(choice, p)[0],
            "Adapter link",
            ADAPTER_SHORT[choice],
        )

    raw = [
        gpu("A", inputs.gpu_a),
        adapter("A", inputs.adapter_a),
        ("port", "Network port and cable", float(LINK_GBPS), "Port and cable", f"{LINK_GBPS} Gb/s"),
        adapter("B", inputs.adapter_b),
        gpu("B", inputs.gpu_b),
    ]
    slowest = path_gbps([rate for _, _, rate, _, _ in raw])
    return [
        PathHop(
            id=i, label=label, gbps=round(rate, 1), limiting=rate == slowest,
            role=role, link=link,
        )
        for i, label, rate, role, link in raw
    ]


def _exact_path(inputs: PathInputs) -> float:
    p = inputs.payload_bytes
    return path_gbps([
        float(LINK_GBPS),
        link_gbps(GPU_GEN[inputs.gpu_a], p),
        link_gbps(GPU_GEN[inputs.gpu_b], p),
        adapter_gbps(inputs.adapter_a, p)[0],
        adapter_gbps(inputs.adapter_b, p)[0],
    ])


def table(payload_bytes: int = 0) -> list[PathRow]:
    """Every adapter and GPU link pair, the same at both servers."""
    rows = []
    for adapter in ADAPTER_LINKS:
        for gpu in GPU_GEN:
            inputs = PathInputs(
                adapter_a=adapter, gpu_a=gpu, adapter_b=adapter, gpu_b=gpu,
                payload_bytes=payload_bytes,
            )
            rate = _exact_path(inputs)
            rows.append(PathRow(
                adapter=adapter,
                gpu=gpu,
                adapter_label=ADAPTER_LABEL[adapter],
                gpu_label=GPU_LABEL[gpu],
                path_gbps=round(rate, 1),
                transfer_ms=path_ms(rate),
            ))
    return rows


def path_plan(inputs: PathInputs | None = None) -> PathPlan:
    inputs = inputs or PathInputs()
    rate = _exact_path(inputs)
    aux = "gen5-aux" in (inputs.adapter_a, inputs.adapter_b)
    both = path_gbps([
        float(LINK_GBPS),
        adapter_gbps(inputs.adapter_a, inputs.payload_bytes)[1],
        adapter_gbps(inputs.adapter_b, inputs.payload_bytes)[1],
    ])
    return PathPlan(
        inputs=inputs,
        hops=hops(inputs),
        path_gbps=round(rate, 1),
        transfer_ms=path_ms(rate),
        tensor_gb=TENSOR_GB,
        port_gbps=LINK_GBPS,
        port_ms=path_ms(LINK_GBPS),
        line_rate_used_percent=round(100 * rate / LINK_GBPS),
        gen_four_gbps=round(pcie_gbps(4), 1),
        gen_five_gbps=round(pcie_gbps(5), 1),
        gen_six_gbps=round(pcie_gbps(6), 1),
        both_links_gbps=round(both, 1) if aux else None,
        table=table(inputs.payload_bytes),
        title="The slot sets the rate",
        explanation=L(
            novice=(
                "The network card can send 800 billion bits a second, but "
                "the data first has to get from the graphics chip to the "
                "card inside the server, and again at the far end. Those "
                "inside connections are called PCIe links, and each has its "
                "own top speed. The whole journey goes only as fast as its "
                "slowest part. A fifth-generation (Gen5) link with 16 lanes "
                "carries about 504 billion bits a second, so it is slower "
                "than the network. It does not help if only the card is "
                "sixth generation: the graphics chip's own link must be too. "
                "An older fourth-generation (Gen4) link carries half of that "
                "again, about 252. The card fits such older slots, and Dell "
                "lists the card slots of one of its eight-GPU servers, the "
                "XE9780, as Gen5."
            ),
            standard=(
                "The payload crosses PCIe twice on the way: GPU to adapter on "
                "server A, adapter to GPU on server B. The path runs at the "
                "slowest of the port, the adapter's link and the GPU's link "
                "at each end. A Gen5 x16 link is a ceiling of about 504 Gb/s, "
                "below the 800 Gb/s port. A Gen5 GPU behind a Gen6 adapter is "
                "still about 504 Gb/s, whatever slot the adapter is in. A "
                "Gen4 x16 link is about 252 Gb/s. NVIDIA gives the edge "
                "connector as Gen6, compatible with 5.0 and 4.0, and Dell "
                "lists the PowerEdge XE9780's card slots as Gen5 x16, so the "
                "slower cases are real ones. The trace's 640 ms assumes a "
                "Gen6 x16 link at both the GPU and the adapter on both "
                "servers; the share of the port's 800 Gb/s a path can fill is "
                "shown as line rate used."
            ),
            expert=(
                "Path = min(port, adapter host link, GPU link), both ends. "
                "Gen4 x16: 252 Gb/s ceiling. Gen5 x16: 504. Gen6 x16: 944 "
                "after FLIT. The 640 ms trace assumes Gen6 at all four PCIe "
                "hops."
            ),
        ),
        aux_note=L(
            novice=(
                "An extra card and cable give the network card a second "
                "16-lane link. Together the two can carry about 1,008 billion "
                "bits a second, more than the network needs, but only for "
                "data that travels over both. One graphics chip with one "
                "link, sending one stream of data, still moves at about 504."
            ),
            standard=(
                "The auxiliary card adds a second Gen5 x16 link. The two "
                "together clear 800 Gb/s only for traffic that can use both. "
                "One GPU on one link cannot: a Gen5 GPU is still about 504 "
                "Gb/s. NVIDIA describes the two buses as serving two processor "
                "sockets and able to function as separate x16 cards; that one "
                "queue pair uses only one of them is this twin's reading."
            ),
            expert=(
                "Socket Direct: two x16 functions, 1,008 Gb/s aggregate. A "
                "single QP from one GPU link gets one of them (twin's "
                "reading); a Gen5 GPU stays at 504."
            ),
        ),
        basis=L(
            novice=(
                "The PCIe speeds come from the group that writes the PCIe "
                "standard, as shown by one of its board members. All of them "
                "are upper limits and real transfers are slower. The extra "
                "bytes each packet carries are an estimate. If the data has to "
                "pass through the main processor's wiring on the way, that can "
                "slow it more than the link does, and this panel leaves it out."
            ),
            standard=(
                "Ceilings, per direction: transfer rate x 16 lanes x the "
                "encoding (128b/130b on Gen4 and Gen5; 236 packet bytes of "
                "each 256-byte FLIT on Gen6). The payload-size input takes "
                "off an estimated header per packet (24 bytes on Gen4 and "
                "Gen5, 16 on Gen6): rate x payload / (payload + header). "
                "With 256-byte payloads that is about 230, 461 and 889 Gb/s. "
                "A switch between GPU and adapter that a second device "
                "shares is not modelled either. "
                "Flow control and acknowledgements are not counted, network "
                "headers are ignored as in the trace, and a processor root "
                "complex between GPU and adapter, which can cost more than "
                "the link, is not modelled."
            ),
            expert=(
                "Ceilings: GT/s x 16 x (128/130 | 236/256); header estimate "
                "24/16 B. No DLLP, flow control or root-complex cost."
            ),
        ),
        sources=SOURCES,
    )
