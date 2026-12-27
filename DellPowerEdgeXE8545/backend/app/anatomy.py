"""Server-anatomy data: the Dell PowerEdge XE8545 as a block map.

A side view with the front on the LEFT, top up. The upper band is the
processor side: ten drive bays, six fans behind them, the two EPYC sockets
with their DIMM banks and the rear PCIe risers. The lower band is the GPU
side: twelve fans pointed at the four A100 SXM4 modules, the NVLink wiring
between them, and the four power supplies. Arranged after ServeTheHome's
photographs; a logical drawing, not millimetres.
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import A100_URL, ANNOUNCE_URL, STH_URL, TECH_GUIDE_URL

__all__ = ["ANATOMY", "ROOM_INTRO", "ROOM_INTRO_TITLE"]


def _gpu(n: int, x: float, y: float) -> ServerRegion:
    cpu = 1 if n <= 2 else 2
    return ServerRegion(
        id=f"gpu{n}", kind="gpu", label=f"A100 {n}", x=x, y=y, w=18, h=12,
        description=L(
            novice=(
                f"GPU {n} of four, an NVIDIA A100 on a module that lies flat on the GPU "
                f"board. It is wired straight to the other three GPUs, and to processor "
                f"{cpu}. Dell sells it in two sizes: 40 GB of memory at 400 W, or 80 GB at "
                f"500 W. The bigger one is the reason the whole server must stay in a cooler "
                f"room."
            ),
            standard=(
                f"A100 SXM4 module {n}: 40 GB at 400 W or 80 GB at 500 W (Table 1). Direct "
                f"NVLink to the other three, and a direct PCIe Gen4 link to CPU {cpu}, two "
                f"GPUs per CPU (ServeTheHome). Table 33 supports the 40 GB module at ASHRAE A2 "
                f"(35 °C) and the 80 GB module only to 28 °C."
            ),
            expert=f"GPU{n}: A100 SXM4, 40 GB/400 W or 80 GB/500 W; PCIe Gen4 to CPU{cpu}; A2 vs 28 °C.",
        ),
    )


def _cpu(n: int, x: float) -> list[ServerRegion]:
    banks = "E to H" if n == 1 else "A to D"
    return [
        ServerRegion(
            id=f"dimms{n}", kind="dimm", label="DIMMs", x=x, y=1, w=16, h=3.6,
            description=L(
                novice=(
                    f"Sixteen memory slots for processor {n}, two on each of its eight "
                    f"channels. With two sticks on a channel the memory runs a little slower: "
                    f"2933 instead of 3200 million transfers a second."
                ),
                standard=(
                    f"Sixteen DDR4 RDIMM slots for CPU {n} (banks {banks}), eight channels at "
                    f"two DIMMs per channel; 32 or 64 GB RDIMMs, 3200 MT/s at 1DPC and 2933 at "
                    f"2DPC (Table 10). Table 1 says up to 32 DIMMs in the server."
                ),
                expert=f"CPU{n}: 8 ch x 2 DPC, 32/64 GB RDIMM; 3200 (1DPC) / 2933 (2DPC).",
            ),
        ),
        ServerRegion(
            id=f"cpu{n}", kind="cpu", label=f"EPYC {n}", x=x, y=5.4, w=16, h=8.6,
            description=L(
                novice=(
                    f"Processor {n} of two, an AMD EPYC with up to 64 cores. Dell's table "
                    f"supports every processor it sells here in the normal room range, so the "
                    f"processors never set the room. The GPUs do."
                ),
                standard=(
                    f"AMD EPYC 7003 (Milan) socket {n}: 24 to 64 cores, 180 to 280 W (Table 7). "
                    f"Table 32 marks the processors Supported and Table 34's 2U HPR heat sink "
                    f"\"Supports all TDP\": no processor sets the room. Two of the four GPUs hang "
                    f"off this socket's PCIe lanes."
                ),
                expert=f"CPU{n}: EPYC 7003, 180-280 W; T32 supported; 2 GPUs on its PCIe.",
            ),
        ),
    ]


ANATOMY = ServerAnatomy(
    id="poweredge-xe8545",
    name="Dell PowerEdge XE8545",
    vendor="Dell Technologies",
    form_factor="4U two-socket air-cooled GPU server",
    generation="AMD EPYC 7003 with NVIDIA A100 SXM4",
    year=2021,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="drives", kind="storage", label="10 drive bays", x=1, y=1, w=13, h=13,
            description=L(
                novice=(
                    "Ten small drive bays at the top of the front. Eight can take fast NVMe "
                    "flash drives, two take ordinary SAS or SATA drives."
                ),
                standard=(
                    "Up to 10 x 2.5-inch: SAS or SATA SSDs, or up to 8 NVMe (Table 2); "
                    "ServeTheHome counts eight NVMe and two SAS/SATA bays."
                ),
                expert="10 x 2.5-inch; up to 8 NVMe.",
            ),
        ),
        ServerRegion(
            id="cpu-fans", kind="cooling", label="6 fans", x=15, y=1, w=4, h=13,
            description=L(
                novice="Six fans behind the drives that cool the processors and memory.",
                standard="A fan partition of six hot-swap fans behind the drive bays (ServeTheHome).",
                expert="6 hot-swap fans, CPU side.",
            ),
        ),
        *_cpu(1, 21),
        *_cpu(2, 41),
        ServerRegion(
            id="risers", kind="riser", label="PCIe slots, OCP", x=60, y=1, w=39, h=13,
            description=L(
                novice=(
                    "The slots at the back for network cards, plus a smaller slot for a "
                    "network card built to the OCP standard. In a normal data-center room Dell "
                    "allows no card here that uses more than 25 W."
                ),
                standard=(
                    "Up to four PCIe 4.0 slots (Table 2): slot 2 x16 on CPU 1, slot 6 x16 and "
                    "slots 7 and 8 (x8 + x8 or one x16) on CPU 2 (Tables 17 and 18), plus one "
                    "OCP 3.0 NIC. \"PCIe card TDP > 25 W is not supported\" in ASHRAE A2 (Thermal "
                    "air restrictions)."
                ),
                expert="Slots 2 (CPU1 x16), 6, 7, 8 (CPU2); OCP 3.0; A2: PCIe card <= 25 W.",
            ),
        ),
        ServerRegion(
            id="gpu-fans", kind="cooling", label="12 GPU fans", x=1, y=16, w=13, h=27,
            description=L(
                novice=(
                    "Twelve fans at the front of the GPU side, blowing straight at the four "
                    "GPUs. They breathe the room's air, so the room's temperature is what the "
                    "GPUs are cooled with. That is why Dell's table limits the room, not just the "
                    "chips."
                ),
                standard=(
                    "Twelve GPU fans across the lower front (Table 3), pointed at the GPU board "
                    "(ServeTheHome). Air only: the room's inlet temperature is the coolant, which "
                    "is why Table 33 limits the room per GPU module."
                ),
                expert="12 GPU fans; air-cooled; inlet temperature = coolant.",
            ),
        ),
        _gpu(1, 16, 16),
        _gpu(2, 36, 16),
        _gpu(3, 16, 31),
        _gpu(4, 36, 31),
        ServerRegion(
            id="nvlink", kind="fabric", label="NVLink", x=56, y=16, w=6, h=27,
            description=L(
                novice=(
                    "The wiring that links the four GPUs. Each GPU has its own direct "
                    "connection to each of the other three, with no switch chip in between."
                ),
                standard=(
                    "\"NVIDIA A100 4-way SXM4 NVLINK GPU without switches\" (Table 2): each GPU "
                    "has direct NVLink to the other three (ServeTheHome). NVIDIA gives an A100 "
                    "SXM 600 GB/s of NVLink; how it splits per pair is not read, so not claimed."
                ),
                expert="4-way NVLink, no NVSwitch; 600 GB/s per GPU (NVIDIA); per-pair split not read.",
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="4 x 2,400 W PSUs", x=64, y=16, w=35, h=27,
            description=L(
                novice=(
                    "Four power supplies of 2,400 W each. A loaded server uses more than one "
                    "supply can give, so Dell lets you run them as two pairs, one pair on "
                    "each of two power feeds, so that losing a feed loses half the supplies "
                    "and not the server."
                ),
                standard=(
                    "4 x 2,400 W Platinum, 100 to 240 V (Table 2), with three policies: not "
                    "redundant, PSU redundant and A/B grid redundant (Table 1). ServeTheHome "
                    "measured \"over 2.5kW under load\" with 400 W GPUs and two 7763s, more than "
                    "one supply delivers."
                ),
                expert="4 x 2400 W Platinum; no-redundancy / PSU / A-B grid; >2.5 kW load (STH).",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="4U, two sockets, air-cooled (Technical Guide)"),
        Stat(label="Processors", value="Two AMD EPYC 7003, 24 to 64 cores, up to 280 W"),
        Stat(label="GPUs", value="4 x NVIDIA A100 SXM4: 40 GB at 400 W or 80 GB at 500 W"),
        Stat(label="GPU interconnect", value="NVLink, each GPU direct to the other three, no switch"),
        Stat(label="Room", value="ASHRAE A2, 35 °C, with 40 GB GPUs; 28 °C with 80 GB (Table 33)"),
        Stat(label="Power", value="4 x 2,400 W Platinum supplies"),
        Stat(label="Announced", value="15 March 2021 (StorageReview)"),
    ],
    sources=[
        SourceLink(label="Dell EMC PowerEdge XE8545 Technical Guide, Rev. A02 (PDF)", url=TECH_GUIDE_URL),
        SourceLink(label="ServeTheHome: Dell EMC PowerEdge XE8545 review", url=STH_URL),
        SourceLink(label="StorageReview: XE8545 announced", url=ANNOUNCE_URL),
        SourceLink(label="NVIDIA A100 product page", url=A100_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge XE8545 is a 4U server built around four NVIDIA A100 GPUs, "
            "cooled by air alone. Dell sold it with two versions of the GPU: 40 GB of memory "
            "at 400 W, or 80 GB at 500 W. The 80 GB version doubles the GPU memory, but its "
            "extra heat has to leave in the same room air, and Dell's thermal table supports "
            "it only in rooms up to 28 °C, against 35 °C for the 40 GB version. The twin follows "
            "both versions through one warming data hall."
        ),
        standard=(
            "A 4U, two-socket AMD EPYC 7003 server with four A100 SXM4 GPUs on switchless "
            "NVLink, air-cooled, on four 2,400 W supplies. The GPU module is the choice that "
            "matters: 40 GB at 400 W is supported to ASHRAE A2's 35 °C, and 80 GB at 500 W "
            "only to 28 °C, where iDRAC also moves its warning from 38 °C (Table 33). Twice "
            "the GPU memory costs seven degrees of room."
        ),
        expert=(
            "XE8545: 2S EPYC 7003, 4x A100 SXM4 NVLink (no NVSwitch), air; 40 GB/400 W A2 "
            "35 °C, 80 GB/500 W 28 °C; iDRAC warn 38 -> 28 °C."
        ),
    ),
)

ROOM_INTRO_TITLE = L(
    novice="Twice the GPU memory, seven degrees less room",
    standard="The 80 GB A100 doubles the GPU memory and takes the room from 35 °C to 28 °C",
    expert="XE8545: 80 GB A100 = 28 °C ceiling",
)

ROOM_INTRO = L(
    novice=(
        "Two copies of the same server stand in one data hall: one with the 40 GB GPUs, "
        "one with the 80 GB GPUs. As the afternoon warms the hall, watch which one leaves "
        "what Dell supports first, and when its management chip starts to warn. Below the "
        "story you can pick your own GPU, processor, room and altitude."
    ),
    standard=(
        "One hall, both builds: 160 or 320 GB of GPU memory, 35 or 28 °C of room. The hall "
        "warms through 25, 28, 30 and 35 °C, then moves to 1,800 m. Pick your own GPU, "
        "processor, inlet and altitude below."
    ),
    expert="Both builds through 22-35 °C and 1,800 m; build your own below.",
)
