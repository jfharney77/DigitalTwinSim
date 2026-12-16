"""Pure engine for the Dell Pro Max with GB10 pair.

``simulate()`` returns the deterministic trace of one GB10 unit running a
model that fits, refusing one that does not, and then running it anyway
once a second unit is cabled directly to the first. Same purity rule as
every other twin in this repo: no FastAPI, no IO, no timers, no randomness —
the frontend owns the playback clock, and each ``PairState`` is plain data.

The one idea is **two boxes on one cable become one node**:
``switches_between_units`` is zero on every step (by model constraint as
well as by test) and ``memory_pool_gb`` goes 128 then 256 exactly when the
link is up.

The honest counterweight is computed here, not asserted. The two pools are
two address spaces, so the model is split by layer and each token runs
through the first box, crosses the cable, runs through the second and
comes back. ``seconds_per_token()`` adds the pieces: bytes read from each
unit's memory over that memory's bandwidth, plus two crossings. Three
things follow from the arithmetic, and the tests pin each: the split model
is slower per token than the model that fitted in one box; a second box
does not speed a single stream up, because the boxes take turns; and the
cable is not the bottleneck — it carries tens of kilobytes per token on a
200 Gb/s link, so memory bandwidth sets the pace.

Capacities, the memory bandwidth and the port rate are NVIDIA's and Dell's
published figures (see anatomy.py sources). The two models, the bytes read
per token, the per-crossing overhead, the drive rate, wattages and timings
are illustrative; the constants were chosen so the rates land near one
community runbook's measurements, which is calibration, not validation.
"""

from __future__ import annotations

from .leveling import L
from .models import PairState, PeerState, TokenSegment, TokenSegments, TokenStrip

# Published figures.
UNIT_MEMORY_GB = 128      # LPDDR5X per unit, shared by CPU and GPU
MEMORY_BW_GBPS = 273      # GB/s, NVIDIA's figure
PORT_GBPS = 200           # Gb/s per QSFP port, NVIDIA's stacking guide
ADAPTER_WATTS = 280       # Dell's USB-C adapter, per unit

# Illustrative constants.
# Memory each unit keeps back for DGX OS, the runtime and the KV cache.
RESERVE_GB_PER_UNIT = 8
# Fraction of peak memory bandwidth a real decode loop achieves.
ACHIEVED_FRACTION = 0.6
# What one port carried in a community measurement, GB/s: under the 25 GB/s
# wire rate because each port reaches the SoC over PCIe Gen5 x4.
PORT_MEASURED_GBYTES_PER_S = 14.0
# Sustained sequential read of the NVMe drive, GB/s.
NVME_GBYTES_PER_S = 3.0
# One activation row crossing the cable: 8,192 values at 2 bytes each.
ACTIVATION_KB = 16.0
# Per token the activations go out and the result comes back.
CROSSINGS_PER_TOKEN = 2
# Software cost of one crossing (the waiting side waking up), seconds.
CROSSING_OVERHEAD_S = 0.0005
# Prompt tokens per second during prefill on the pair.
PREFILL_TOKENS_PER_S = 400


def weights_gb(parameters_billion: float, bits_per_weight: float) -> float:
    """Size of a model's weights in GB: parameters times bits, over eight."""
    return parameters_billion * bits_per_weight / 8


def fits(model_gb: float, units: int) -> bool:
    """Whether a model fits in ``units`` linked boxes, each keeping its
    reserve. The check the trace's refusal step performs."""
    return model_gb + RESERVE_GB_PER_UNIT * units <= UNIT_MEMORY_GB * units


def token_segments(read_gb_per_unit: list[float], crossings: int) -> list[TokenSegment]:
    """One token's time in order (DCI-266): each unit reads its share of the
    weights at its own memory's achieved bandwidth, one unit after the other,
    with a cable crossing after each unit. One or two units; a crossing costs
    its bytes over the port rate plus a fixed software overhead."""
    units = len(read_gb_per_unit)
    if units not in (1, 2) or crossings not in (0, units):
        raise ValueError("one or two units, with no crossing or one after each unit")
    wire = ACTIVATION_KB * 1e3 * 8 / (PORT_GBPS * 1e9)
    segments: list[TokenSegment] = []
    for who, gb in zip(("a", "b"), read_gb_per_unit):
        read_s = gb / (MEMORY_BW_GBPS * ACHIEVED_FRACTION)
        segments.append(TokenSegment(who=who, ms=read_s * 1e3))
        if crossings:
            segments.append(TokenSegment(who="cable", ms=(wire + CROSSING_OVERHEAD_S) * 1e3))
    return segments


def seconds_per_token(read_gb_per_unit: list[float], crossings: int) -> float:
    """Time for one generated token: the sum of ``token_segments``, so the
    turn strip and the rate counter cannot disagree."""
    return sum(s.ms for s in token_segments(read_gb_per_unit, crossings)) / 1e3


def token_rate(read_gb_per_unit: list[float], crossings: int) -> float:
    return round(1 / seconds_per_token(read_gb_per_unit, crossings), 1)


# The model that fits: illustrative, a 120-billion-parameter
# mixture-of-experts at 4 bits per weight. A mixture-of-experts reads only
# the experts a token routes to, so it touches about 3 GB per token.
SMALL_GB = int(weights_gb(120, 4))            # 60
SMALL_READ_GB = [3.0]

# The model that does not: illustrative, a 235-billion-parameter
# mixture-of-experts at about 4.8 bits per weight (a common "4-bit" file
# format averages a little over four), reading about 12 GB per token.
BIG_GB = int(weights_gb(235, 4.8))            # 141
BIG_FIRST_GB = 71
BIG_SECOND_GB = BIG_GB - BIG_FIRST_GB         # 70
BIG_READ_GB = [6.0, 6.0]

SINGLE_TPS = token_rate(SMALL_READ_GB, 0)
PAIR_TPS = token_rate(BIG_READ_GB, CROSSINGS_PER_TOKEN)


def _strip(model_gb: int, read_gb_per_unit: list[float], crossings: int) -> TokenStrip:
    return TokenStrip(
        model_gb=model_gb,
        read_gb_per_unit=read_gb_per_unit,
        segments=[
            TokenSegment(who=s.who, ms=round(s.ms, 4))
            for s in token_segments(read_gb_per_unit, crossings)
        ],
        token_ms=round(seconds_per_token(read_gb_per_unit, crossings) * 1e3, 4),
        tokens_per_second=token_rate(read_gb_per_unit, crossings),
    )


def token_turns() -> TokenSegments:
    """Both of the trace's token costs as strips: one box with the model that
    fits, and the pair with the model that does not."""
    return TokenSegments(
        single=_strip(SMALL_GB, SMALL_READ_GB, 0),
        pair=_strip(BIG_GB, BIG_READ_GB, CROSSINGS_PER_TOKEN),
        unit_memory_gb=UNIT_MEMORY_GB,
        reserve_gb_per_unit=RESERVE_GB_PER_UNIT,
    )


CABLE_KB_PER_TOKEN = ACTIVATION_KB * CROSSINGS_PER_TOKEN
# Wire rate in decode: kilobytes per token, at the token rate, in Gb/s.
DECODE_CABLE_GBPS = round(
    CABLE_KB_PER_TOKEN * 1e3 * 8 / seconds_per_token(BIG_READ_GB, CROSSINGS_PER_TOKEN) / 1e9, 4
)
PREFILL_CABLE_GBPS = round(PREFILL_TOKENS_PER_S * ACTIVATION_KB * 1e3 * 8 / 1e9, 4)
# The split is disk-bound: the cable carries the second unit's half as fast
# as the first unit's drive supplies it.
SPLIT_CABLE_GBPS = round(min(NVME_GBYTES_PER_S, PORT_MEASURED_GBYTES_PER_S) * 8, 1)

_PAIR_GENERATING = [
    "gpu-a", "memory-a", "nic-a", "cable", "nic-b", "memory-b", "gpu-b",
    "power-a", "power-b",
]


def _pool(units_booted: int, link_up: bool) -> int:
    """Memory a model can be placed in: the second unit's pool counts only
    once the link is up."""
    if units_booted == 0:
        return 0
    return UNIT_MEMORY_GB * (2 if link_up and units_booted == 2 else 1)


def simulate() -> list[PairState]:
    """One box, then two on one cable, as pure data."""
    return [
        PairState(
            step=0,
            phase="off",
            label="One box on the desk, dark",
            description=L(
                novice=(
                    "A small black box sits on a desk, about fifteen "
                    "centimetres square and five high, switched off. It is "
                    "a whole computer made for running AI models, with one "
                    "chip doing the work and 128 gigabytes of memory. A "
                    "second, identical box is drawn on the right, but it is "
                    "not here yet: for now there is one. Every counter "
                    "reads zero. One of them, the number of network "
                    "switches between the two boxes, will still read zero "
                    "at the end."
                ),
                plain=(
                    "One Dell Pro Max with GB10 on a desk, dark: a 150 mm "
                    "box with an NVIDIA GB10 chip and 128 GB of memory. The "
                    "second unit drawn on the right is not connected yet. "
                    "Nothing is powered and every counter is zero."
                ),
                standard=(
                    "One Dell Pro Max with GB10 on a desk, plugged in and "
                    "dark: a 150 mm box holding an NVIDIA GB10 chip, 128 GB "
                    "of LPDDR5X, one NVMe drive and a ConnectX-7 adapter "
                    "whose two QSFP ports have nothing in them. The second "
                    "unit on the right of the map is not part of the story "
                    "yet. The counters all read zero, and one will stay "
                    "there on every step: switches between the two units."
                ),
                technical=(
                    "One GB10 unit, dark: 128 GB LPDDR5X, NVMe, ConnectX-7 "
                    "with both QSFP ports empty. Second unit absent. All "
                    "counters zero; switchesBetweenUnits is constrained to "
                    "stay there."
                ),
                expert="One GB10 unit, dark. QSFP ports empty. Counters zero.",
            ),
            active_regions=[],
            units_powered=0,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(0, False),
            address_spaces=0,
            requested_model_gb=0,
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=0,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=0,
            elapsed_seconds=0,
        ),
        PairState(
            step=1,
            phase="power",
            label="Power on — one USB-C adapter, one unit",
            description=L(
                novice=(
                    "Someone presses the power button. Electricity comes in "
                    "through a USB-C cable, the same kind of plug a laptop "
                    "charger uses, from a power brick rated at 280 watts. "
                    "That is very little for an AI machine: a gaming PC's "
                    "graphics card alone can draw more. The chip is waking "
                    "up but has not started any software yet."
                ),
                plain=(
                    "The power button energizes the unit through its 280 W "
                    "USB-C adapter. The whole machine runs from a laptop-"
                    "style power brick; NVIDIA rates the GB10 chip at 140 W "
                    "for CPU and GPU together. The chip is coming out of "
                    "reset and nothing has booted."
                ),
                standard=(
                    "The first unit powers on from its 280 W USB-C adapter "
                    "(Dell's; NVIDIA's own DGX Spark ships with 240 W). "
                    "NVIDIA gives the GB10's thermal design power as 140 W "
                    "for CPU and GPU together, which is why a box this "
                    "small can be cooled by its own fans and powered like a "
                    "laptop. The wattages the trace shows are illustrative "
                    "and stay under the adapter's rating."
                ),
                technical=(
                    "Unit A up on a 280 W USB-C adapter (GB10 TDP 140 W, "
                    "NVIDIA). SoC out of reset; nothing booted. Trace power "
                    "is illustrative and bounded by 280 W per unit."
                ),
                expert="Unit A powered, 280 W USB-C. Pre-boot.",
            ),
            active_regions=["power-a"],
            units_powered=1,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(0, False),
            address_spaces=0,
            requested_model_gb=0,
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=0,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=15,
            elapsed_seconds=2,
        ),
        PairState(
            step=2,
            phase="boot",
            label="DGX OS boots — one pool of 128 GB, shared by CPU and GPU",
            description=L(
                novice=(
                    "The operating system starts. It is a version of Linux "
                    "that NVIDIA prepares, called DGX OS, with the AI "
                    "software already installed. When it is up, the memory "
                    "counter reads 128 gigabytes. In most computers the AI "
                    "chip has its own separate memory, usually much "
                    "smaller, and a model must fit in that. Here the "
                    "ordinary processor and the AI processor are on one "
                    "chip and share all 128 gigabytes, which is why a box "
                    "this small can hold models that a large graphics card "
                    "cannot."
                ),
                plain=(
                    "DGX OS, NVIDIA's Ubuntu-based Linux, boots from the "
                    "NVMe drive. The memory pool reads 128 GB and the "
                    "address-space counter reads 1: the CPU and the GPU are "
                    "on the same chip and use the same memory, so there is "
                    "no separate graphics memory to run out of first."
                ),
                standard=(
                    "DGX OS 7 boots from the NVMe drive. The pool counter "
                    "goes to 128 GB and the address-space counter to 1. "
                    "Inside one unit, memory is unified: the 20 Arm cores "
                    "and the Blackwell GPU sit on one chip and share one "
                    "pool of LPDDR5X at about 273 GB/s (NVIDIA's figure), "
                    "so a model has all 128 GB to fit in, less what the "
                    "system keeps. That is the single-box version of what "
                    "the Pro Max with GB300 twin does with two memories and "
                    "a coherent link. Remember the 1; it is about to become "
                    "a 2, and it will not go back."
                ),
                technical=(
                    "DGX OS 7 boots from NVMe. memoryPoolGb = 128, "
                    "addressSpaces = 1: unified LPDDR5X (273 GB/s) shared by "
                    "the CPU and GPU of one SoC. The trace reserves 8 GB "
                    "per unit for OS, runtime and KV cache (illustrative)."
                ),
                expert="Booted. 128 GB unified, one address space.",
            ),
            active_regions=["power-a", "cpu-a", "memory-a", "nvme-a"],
            units_powered=1,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(1, False),
            address_spaces=1,
            requested_model_gb=0,
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=0,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=45,
            elapsed_seconds=40,
            cycle_cost=2,
        ),
        PairState(
            step=3,
            phase="fits",
            label="A model that fits is read from the drive",
            description=L(
                novice=(
                    "An AI model is loaded. A model is a very large table "
                    "of numbers, and its size is counted in parameters; "
                    "this one has 120 billion of them. Stored at four bits "
                    "each, a compact format, that comes to 60 gigabytes. "
                    "The box has 128, so it fits with room to spare. The "
                    "model is read off the drive into memory, which takes "
                    "about twenty seconds."
                ),
                plain=(
                    "A model of 120 billion parameters at 4 bits per "
                    "weight, 60 GB (illustrative), is read from the NVMe "
                    "drive into the 128 GB pool. The fit check is simple "
                    "arithmetic: 60 GB plus the 8 GB the system keeps is "
                    "well under 128. The CPU does the reading; the GPU has "
                    "nothing to do yet."
                ),
                standard=(
                    "An illustrative 120-billion-parameter mixture-of-"
                    "experts model at 4 bits per weight, 60 GB, is read "
                    "from NVMe into the pool. It fits: 60 GB plus an 8 GB "
                    "reserve is under 128. Because CPU and GPU share the "
                    "memory, reading it in is the whole load; nothing is "
                    "then copied to a graphics card. Dell says one unit "
                    "handles models up to 200 billion parameters. That is "
                    "Dell's claim, and the same arithmetic shows what it "
                    "assumes: 200 billion parameters is 100 GB at 4 bits "
                    "and 200 GB at 8."
                ),
                technical=(
                    "Load 60 GB (120B parameters × 4 bits, illustrative "
                    "MoE) from NVMe into the unified pool: 60 + 8 ≤ 128. "
                    "No host-to-device copy exists to make. Dell's 200B "
                    "single-unit figure is 100 GB at 4-bit, 200 GB at "
                    "8-bit."
                ),
                expert="60 GB model read from NVMe; fits 128 GB.",
            ),
            active_regions=["power-a", "cpu-a", "memory-a", "nvme-a"],
            units_powered=1,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(1, False),
            address_spaces=1,
            requested_model_gb=SMALL_GB,
            weights_first_gb=SMALL_GB,
            weights_second_gb=0,
            storage_read_gb=SMALL_GB,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=60,
            elapsed_seconds=60,
            cycle_cost=3,
        ),
        PairState(
            step=4,
            phase="single",
            label="Tokens from one box — the QSFP ports are dark",
            description=L(
                novice=(
                    "A question is typed in and the answer streams out, "
                    "one word-piece (a token) at a time, about 55 of them "
                    "a second, faster than anyone reads. For each token "
                    "the AI processor reads the part of the model it needs "
                    "from memory, and how fast memory can hand over those "
                    "numbers is what sets the speed. Everything happens "
                    "inside this one box. The two large network sockets on "
                    "its back are empty, and nothing leaves it."
                ),
                plain=(
                    "Tokens stream at about 55 per second (illustrative). "
                    "Generating one token means reading the weights it "
                    "needs, about 3 GB for this model, out of memory that "
                    "delivers 273 GB/s at best, so memory speed sets the "
                    "rate. All of it happens in one box: the ConnectX-7's "
                    "QSFP ports are empty and the cable counter reads zero."
                ),
                standard=(
                    "Decode on one unit. Each token reads about 3 GB of "
                    "weights (illustrative: a mixture-of-experts model "
                    "touches only the experts a token routes to) from "
                    "LPDDR5X at 273 GB/s, of which a real loop achieves "
                    "about 60%. That is 18 ms a token, about 55 tokens per "
                    "second, and it is the memory-bound regime the GPU "
                    "twin's roofline describes: the GPU waits on bytes, "
                    "not arithmetic. Hold on to this rate. It is the "
                    "baseline the pair will be compared against. The QSFP "
                    "ports are empty; nothing crosses a cable."
                ),
                technical=(
                    "Single-unit decode, memory-bound: 3 GB/token over "
                    "273 GB/s × 0.6 ⇒ 18.3 ms ⇒ ~54.6 tok/s (illustrative; "
                    "near community measurements for a 120B-class MoE). "
                    "cableKbPerToken = 0; QSFP ports unused."
                ),
                expert="One-box decode ~55 tok/s, memory-bound. No cable traffic.",
            ),
            active_regions=["power-a", "gpu-a", "memory-a"],
            units_powered=1,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(1, False),
            address_spaces=1,
            requested_model_gb=SMALL_GB,
            weights_first_gb=SMALL_GB,
            weights_second_gb=0,
            storage_read_gb=SMALL_GB,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=SINGLE_TPS,
            power_watts=110,
            elapsed_seconds=62,
        ),
        PairState(
            step=5,
            phase="refused",
            label=f"A larger model is refused — {BIG_GB} GB does not fit in {UNIT_MEMORY_GB}",
            description=L(
                novice=(
                    "Now someone asks for a bigger model: 235 billion "
                    "parameters, which comes to 141 gigabytes. The box "
                    "checks before loading anything, and the answer is no. "
                    "141 is more than 128, and that is the end of it. "
                    "Memory is not like a suitcase you can sit on. A model "
                    "that does not fit cannot be squeezed in, and running "
                    "it partly from the drive would be hundreds of times "
                    "slower. The first model has been unloaded, so the box "
                    "is holding nothing."
                ),
                plain=(
                    "A model of 235 billion parameters, 141 GB "
                    "(illustrative), is requested. The first model is "
                    "unloaded and the new one is checked against the pool: "
                    "141 GB plus the 8 GB reserve is more than 128, so it "
                    "is refused before a byte is read. A single unit has "
                    "no way around this. There is one pool and the model "
                    "is bigger than it."
                ),
                standard=(
                    "An illustrative 235-billion-parameter model at about "
                    "4.8 bits per weight, 141 GB, is requested. The engine "
                    "runs the same check as before and this time it fails: "
                    "141 + 8 > 128. Nothing is read from the drive and "
                    "nothing is resident; the refusal is computed, not "
                    "scripted. (One community runbook reports what happens "
                    "without such a check: a 142 GB model on one unit runs "
                    "out of memory and the kernel starts killing "
                    "processes.) Unified memory made the pool large. It "
                    "did not make it elastic."
                ),
                technical=(
                    "Request 141 GB (235B × ~4.8 bits, illustrative). "
                    "fits(141, 1) is false: 141 + 8 > 128. loadRefused = "
                    "true; weights 0 + 0; storageReadGb unchanged at 60. "
                    "A single pool has no overflow path."
                ),
                expert="141 GB requested; 141 + 8 > 128. Refused, nothing read.",
            ),
            active_regions=["power-a", "cpu-a", "memory-a"],
            units_powered=1,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(1, False),
            address_spaces=1,
            requested_model_gb=BIG_GB,
            load_refused=not fits(BIG_GB, 1),
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=SMALL_GB,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=45,
            elapsed_seconds=70,
        ),
        PairState(
            step=6,
            phase="cable",
            label="A second unit is cabled port to port — no switch",
            description=L(
                novice=(
                    "A second, identical box is set down beside the first "
                    "and switched on. One short cable, about as thick as a "
                    "finger and half a metre long, is plugged into the "
                    "large socket on the back of each. That is the entire "
                    "network. In a data center, machines are joined "
                    "through a switch, a separate device that passes "
                    "traffic between many computers. Here there are only "
                    "two computers, so the cable goes straight from one to "
                    "the other. The second box is starting up; the cable "
                    "is not carrying anything yet."
                ),
                plain=(
                    "A second unit is placed beside the first, powered "
                    "from its own adapter, and joined to it with one QSFP "
                    "direct-attach cable between the two ConnectX-7 "
                    "adapters. There is no switch: the cable runs port to "
                    "port. The second unit boots DGX OS. The pool counter "
                    "still reads 128 GB, because the second unit's memory "
                    "cannot be used until the link is up; the address-"
                    "space counter reads 2."
                ),
                standard=(
                    "A second unit is powered from its own 280 W adapter "
                    "and cabled to the first: one passive QSFP copper "
                    "cable, 40 to 50 cm, from a ConnectX-7 port on one to "
                    "the same port on the other. Dell's configuration page "
                    "says one port is required to connect to another unit "
                    "and sells the cable as an option. No switch is on the "
                    "path. (NVIDIA documents up to three units cabled "
                    "directly and four through a switch; Dell's pairing "
                    "claim is for two, which is what this twin draws.) The "
                    "second unit boots. addressSpaces is now 2, one per "
                    "booted box; memoryPoolGb is still 128, because a "
                    "cable that has not trained pools nothing."
                ),
                technical=(
                    "Unit B powered and booting; one passive QSFP DAC, "
                    "ConnectX-7 to ConnectX-7, no switch. unitsPowered = 2, "
                    "addressSpaces = 2, linkUp = false, memoryPoolGb = 128. "
                    "NVIDIA: three direct, four via a switch."
                ),
                expert="Unit B up, direct QSFP DAC, link not yet trained. Pool still 128.",
            ),
            active_regions=[
                "power-a", "cpu-a", "memory-a",
                "power-b", "cpu-b", "memory-b", "nvme-b",
            ],
            units_powered=2,
            switches_between_units=0,
            link_up=False,
            memory_pool_gb=_pool(2, False),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=SMALL_GB,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=90,
            elapsed_seconds=180,
            cycle_cost=3,
        ),
        PairState(
            step=7,
            phase="linktrain",
            label="The link trains — 256 GB pooled, still two address spaces",
            description=L(
                novice=(
                    "The two boxes notice each other. The network chips at "
                    "each end of the cable agree on a speed, 200 gigabits "
                    "per second, about two hundred times a fast home "
                    "connection, and each box gets an address. At that "
                    "moment the memory counter jumps from 128 to 256 "
                    "gigabytes. Read the counter beside it too. It says "
                    "there are two separate memories, and it will keep "
                    "saying so. The boxes can now send each other data "
                    "very quickly, but neither can reach into the other's "
                    "memory as if it were its own."
                ),
                plain=(
                    "The link trains at 200 Gb/s and both ends are given "
                    "addresses. The pool counter goes from 128 GB to 256 "
                    "GB: a model can now be placed across both units. The "
                    "address-space counter stays at 2. The cable carries "
                    "messages between two computers; it does not turn "
                    "their memories into one."
                ),
                standard=(
                    "The link comes up at 200 Gb/s, Ethernet, with RDMA "
                    "available (remote direct memory access: the adapters "
                    "move data between the two machines' memories without "
                    "either operating system copying it). memoryPoolGb "
                    "goes from 128 to 256 on this step and on no other. "
                    "addressSpaces stays at 2, and that is the line "
                    "between this twin and the Pro Max with GB300 twin. "
                    "There, NVLink-C2C makes two memories one coherent "
                    "address space and the GPU dereferences either. Here, "
                    "256 GB is a capacity a runtime can plan across, and "
                    "every byte that one box needs from the other has to "
                    "be sent."
                ),
                technical=(
                    "Link up: 200 Gb/s Ethernet, RDMA-capable, no switch. "
                    "memoryPoolGb 128 → 256 exactly here; addressSpaces "
                    "remains 2. Pooling is a placement fact, not an "
                    "addressing one: no coherence across the cable."
                ),
                expert="Link up at 200 Gb/s. Pool 256 GB; address spaces 2.",
            ),
            active_regions=[
                "power-a", "cpu-a", "memory-a", "nic-a", "cable",
                "nic-b", "memory-b", "cpu-b", "power-b",
            ],
            units_powered=2,
            switches_between_units=0,
            link_up=True,
            memory_pool_gb=_pool(2, True),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            weights_first_gb=0,
            weights_second_gb=0,
            storage_read_gb=SMALL_GB,
            cable_transferred_gb=0,
            cable_kb_per_token=0,
            cable_gbps=0,
            tokens_per_second=0,
            power_watts=95,
            elapsed_seconds=190,
            cycle_cost=2,
        ),
        PairState(
            step=8,
            phase="split",
            label="The model is split across both boxes — half crosses the cable once",
            description=L(
                novice=(
                    "The big model is asked for again, and this time the "
                    "check passes: 141 gigabytes fits in 256. A model is "
                    "built in layers, like floors of a building, and data "
                    "passes through them in order. The software puts the "
                    "lower floors in the first box and the upper floors in "
                    "the second. The whole file is read from the first "
                    "box's drive, and the second box's half, 70 gigabytes, "
                    "is sent over the cable. This is the slowest step in "
                    "the story, about three quarters of a minute, and the "
                    "cable is not what makes it slow: the drive hands data "
                    "over more slowly than the cable can carry it. It only "
                    "happens once."
                ),
                plain=(
                    "The 141 GB model is requested again and now fits: "
                    "141 GB plus two reserves is under 256. It is split by "
                    "layer, 71 GB staying in the first unit and 70 GB "
                    "going to the second. In this trace the file is read "
                    "from the first unit's drive and the second unit's "
                    "half crosses the cable, once. It is the longest "
                    "stage, and it is limited by the drive at about 3 GB/s "
                    "(illustrative), not by the cable."
                ),
                standard=(
                    "The 141 GB model now passes the check (141 + 16 ≤ 256) "
                    "and is split by layer: the first 71 GB of layers in "
                    "the first unit, the remaining 70 GB in the second. "
                    "The file is read from the first unit's NVMe once, and "
                    "the second unit's half crosses the cable once, at "
                    "about 24 Gb/s because the drive supplies only about "
                    "3 GB/s (illustrative); the 200 Gb/s port is not the "
                    "limit. This is the twin's reading of how one common "
                    "runtime, llama.cpp's RPC backend, distributes a "
                    "model; other runtimes have each unit read its own "
                    "copy. It is the longest stage and the first honest "
                    "cost of pairing: before the pair can act as one node, "
                    "half the model has to move to the other box. The "
                    "switch counter still reads zero."
                ),
                technical=(
                    "fits(141, 2): 141 + 16 ≤ 256. Layer split 71 / 70 GB. "
                    "storageReadGb 60 → 201; cableTransferredGb 0 → 70, "
                    "once, at ~24 Gb/s (NVMe-bound at ~3 GB/s, "
                    "illustrative; port 200 Gb/s). Max dwell. Weight "
                    "distribution over the wire is the twin's reading of "
                    "llama.cpp RPC."
                ),
                expert="Split 71/70 GB; 70 GB over the cable once, disk-bound. Max dwell.",
            ),
            active_regions=[
                "power-a", "nvme-a", "cpu-a", "memory-a", "nic-a", "cable",
                "nic-b", "memory-b", "cpu-b", "power-b",
            ],
            units_powered=2,
            switches_between_units=0,
            link_up=True,
            memory_pool_gb=_pool(2, True),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            load_refused=not fits(BIG_GB, 2),
            weights_first_gb=BIG_FIRST_GB,
            weights_second_gb=BIG_SECOND_GB,
            storage_read_gb=SMALL_GB + BIG_GB,
            cable_transferred_gb=BIG_SECOND_GB,
            cable_kb_per_token=0,
            cable_gbps=SPLIT_CABLE_GBPS,
            tokens_per_second=0,
            power_watts=130,
            elapsed_seconds=190 + int(BIG_GB / NVME_GBYTES_PER_S),
            cycle_cost=6,
        ),
        PairState(
            step=9,
            phase="prefill",
            label="Prefill — the prompt runs through one box, then the other",
            description=L(
                novice=(
                    "A question arrives. Before answering, the model reads "
                    "the whole question. The first box runs its half of "
                    "the layers and produces a set of intermediate "
                    "numbers, called activations. Those are sent across "
                    "the cable, and the second box runs its half on them. "
                    "Notice what crosses the cable now: not the model, "
                    "which stays put, but only the small results one half "
                    "hands to the other. This is the most power the pair "
                    "draws, and it is still less than a hair dryer."
                ),
                plain=(
                    "A prompt arrives and prefill runs: the first unit "
                    "processes the prompt through its layers, sends the "
                    "activations (the intermediate results) across the "
                    "cable, and the second unit finishes. The weights do "
                    "not move again. This is the power peak for the pair, "
                    "about 190 W across both units (illustrative), under "
                    "either adapter's 280 W on its own."
                ),
                standard=(
                    "Prefill. The prompt's tokens run through the first "
                    "unit's layers, their activations cross the cable, and "
                    "the second unit's layers finish the pass. At an "
                    "illustrative 400 prompt tokens per second and 16 kB "
                    "of activations per token, the cable carries about "
                    "0.05 Gb/s: the link is 200 Gb/s and nearly idle. "
                    "Prefill is the pair's power peak (about 190 W across "
                    "both, illustrative), and because the two halves can "
                    "work on different parts of a long prompt at once, it "
                    "is the one place a second box can add throughput."
                ),
                technical=(
                    "Prefill across the split: unit A layers → activations "
                    "over the cable → unit B layers. ~400 prompt tok/s × "
                    "16 kB ⇒ ~0.05 Gb/s on a 200 Gb/s port (illustrative). "
                    "Power peak ~190 W for the pair. Weights static."
                ),
                expert="Prefill A → cable → B. ~0.05 Gb/s on the link. Power peak.",
            ),
            active_regions=list(_PAIR_GENERATING),
            units_powered=2,
            switches_between_units=0,
            link_up=True,
            memory_pool_gb=_pool(2, True),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            weights_first_gb=BIG_FIRST_GB,
            weights_second_gb=BIG_SECOND_GB,
            storage_read_gb=SMALL_GB + BIG_GB,
            cable_transferred_gb=BIG_SECOND_GB,
            cable_kb_per_token=CABLE_KB_PER_TOKEN,
            cable_gbps=PREFILL_CABLE_GBPS,
            tokens_per_second=0,
            power_watts=190,
            elapsed_seconds=240,
        ),
        PairState(
            step=10,
            phase="decode",
            label="Decode — every token crosses the cable and comes back",
            description=L(
                novice=(
                    "The answer streams out, and here is the price of the "
                    "arrangement. For every token, the first box does its "
                    "half, the result goes across the cable, the second "
                    "box does its half, and the finished token comes back. "
                    "The boxes take turns; they are never both working on "
                    "the same token. So two boxes do not make one answer "
                    "come faster. And this model is bigger, so each token "
                    "means reading four times as many numbers from memory. "
                    "The result is about 13 tokens a second where the "
                    "small model gave 55. One surprise: the cable is "
                    "almost empty. What crosses it per token would fit in "
                    "a small photo. Memory, not the cable, sets the speed."
                ),
                plain=(
                    "Decode on the pair runs at about 13.5 tokens per "
                    "second (illustrative), against about 55 for the model "
                    "that fitted in one box. Each token reads about 6 GB "
                    "of weights in the first unit, crosses the cable as "
                    "16 kB of activations, reads about 6 GB in the second "
                    "unit, and the result returns. The units work one "
                    "after the other, so a second box adds capacity, not "
                    "speed. The cable carries about 32 kB per token and is "
                    "almost idle."
                ),
                standard=(
                    "Decode, and the honest cost in numbers. Each token "
                    "reads about 6 GB of weights in the first unit, sends "
                    "16 kB of activations across the cable, reads about "
                    "6 GB in the second unit, and returns the result: two "
                    "crossings and 32 kB per token. The arithmetic gives "
                    "about 74 ms a token, 13.5 tokens per second "
                    "(illustrative), against 55 for the model that fitted. "
                    "Of those 74 ms, 73 are memory reads and about 1 is "
                    "the two crossings. So three things are true together. "
                    "The pair runs a model one box refused. It runs it "
                    "about four times slower per token than the smaller "
                    "model, mostly because a bigger model reads more per "
                    "token. And the second box buys no speed for one "
                    "stream, because the halves run in turn. The cable is "
                    "at about 0.003 Gb/s of its 200."
                ),
                technical=(
                    "Sequential decode across the split: 6 GB + 6 GB read "
                    "at 273 GB/s × 0.6 ⇒ 73.3 ms; 2 crossings × (16 kB + "
                    "0.5 ms overhead) ⇒ ~1.0 ms; ~13.5 tok/s vs 54.6 "
                    "single-unit (illustrative). cableKbPerToken = 32, "
                    "cableGbps ≈ 0.003 (~0.002% of the port). Memory-"
                    "bound; the link is not the bottleneck."
                ),
                expert=(
                    "Pair decode ~13.5 tok/s vs ~55 single. 98.7% memory "
                    "reads, 1.3% crossings. Link ~0.002% used."
                ),
            ),
            active_regions=list(_PAIR_GENERATING),
            units_powered=2,
            switches_between_units=0,
            link_up=True,
            memory_pool_gb=_pool(2, True),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            weights_first_gb=BIG_FIRST_GB,
            weights_second_gb=BIG_SECOND_GB,
            storage_read_gb=SMALL_GB + BIG_GB,
            cable_transferred_gb=BIG_SECOND_GB,
            cable_kb_per_token=CABLE_KB_PER_TOKEN,
            cable_gbps=DECODE_CABLE_GBPS,
            tokens_per_second=PAIR_TPS,
            power_watts=150,
            elapsed_seconds=242,
        ),
        PairState(
            step=11,
            phase="steady",
            label="An hour later — same split, same rate, zero switches",
            description=L(
                novice=(
                    "An hour of answers later, nothing has changed. The "
                    "model's two halves are where they were put, so no "
                    "more of it has crossed the cable, and the answers "
                    "come at the same speed as the first one did. The two "
                    "boxes are still two computers with two memories, "
                    "working as one machine because software passes the "
                    "work between them. And the count of switches between "
                    "them still reads zero, as it has since the start: one "
                    "cable was the whole network."
                ),
                plain=(
                    "An hour on, the token rate is unchanged. The split is "
                    "the same 71 and 70 GB, the cable has carried 70 GB of "
                    "weights in total and only kilobytes per token since, "
                    "and nothing has been re-read from the drive. Two "
                    "units, two address spaces, 256 GB pooled, zero "
                    "switches."
                ),
                standard=(
                    "An hour later the pair is where decode left it: the "
                    "same 71 / 70 GB split, the same 13.5 tokens per "
                    "second, 70 GB of weights carried by the cable once "
                    "and 32 kB per token since. That is the product in one "
                    "line. Two boxes on one cable hold a model that one "
                    "box refused, with no switch between them, and they "
                    "pay for it in tokens per second and in being two "
                    "address spaces that software has to stitch together. "
                    "If a model fits in one box, one box is faster; the "
                    "pair is for the model that does not."
                ),
                technical=(
                    "Steady state: tok/s equal to first decode; split "
                    "fixed; cableTransferredGb = 70 (once); storageReadGb "
                    "= 201; addressSpaces = 2; switchesBetweenUnits = 0 on "
                    "every step."
                ),
                expert="Steady: 13.5 tok/s, 71/70 split, 2 address spaces, 0 switches.",
            ),
            active_regions=list(_PAIR_GENERATING),
            units_powered=2,
            switches_between_units=0,
            link_up=True,
            memory_pool_gb=_pool(2, True),
            address_spaces=2,
            requested_model_gb=BIG_GB,
            weights_first_gb=BIG_FIRST_GB,
            weights_second_gb=BIG_SECOND_GB,
            storage_read_gb=SMALL_GB + BIG_GB,
            cable_transferred_gb=BIG_SECOND_GB,
            cable_kb_per_token=CABLE_KB_PER_TOKEN,
            cable_gbps=DECODE_CABLE_GBPS,
            tokens_per_second=PAIR_TPS,
            power_watts=150,
            elapsed_seconds=3842,
            cycle_cost=2,
        ),
    ]


# --- the second box drops out (TI-012) --------------------------------------

PEER_LOST = "peer-lost"
#: Illustrative: how long the pair runs on after the steady step before the
#: second unit drops, and how long after recovering it drops a second time.
_UNTIL_DROP_S = 1
_UNTIL_SECOND_DROP_S = 600
#: Illustrative: how long after the drop the next request is seen to fail.
_REQUEST_FAILS_AFTER_S = 2


def recovery_seconds() -> tuple[int, int, int]:
    """``(boot, link training, split load)`` in seconds, read off the default
    trace's own clock."""
    at = {s.phase: s.elapsed_seconds for s in simulate()}
    return (
        at["boot"] - at["power"],
        at["linktrain"] - at["cable"],
        at["split"] - at["linktrain"],
    )


def tokens_not_produced(seconds: int) -> int:
    return round(seconds * PAIR_TPS)


def simulate_peer_lost() -> list[PeerState]:
    """The pair from steady state: the second unit drops, comes back, and the
    model is loaded again; then it drops for good and a smaller model is
    served. The serving software is assumed (see the response's
    ``assumptions``); ``fits`` and the token rates are the trace's own."""
    boot_s, train_s, load_s = recovery_seconds()
    outage = boot_s + train_s + load_s
    cable_only = train_s + load_s
    fallback_read_s = int(SMALL_GB / NVME_GBYTES_PER_S)

    steady = simulate()[-1]
    t0 = steady.elapsed_seconds
    drop = t0 + _UNTIL_DROP_S
    second_drop = drop + outage + 1 + _UNTIL_SECOND_DROP_S
    read_so_far = steady.storage_read_gb
    reread = read_so_far + BIG_GB

    def state(step: int, phase: str, label: str, description: str, *, out_s: int,
              **changes) -> PeerState:
        base = steady.model_dump()
        base.update(step=step, phase=phase, label=label, description=description,
                    cycle_cost=2, outage_seconds=out_s,
                    tokens_lost=tokens_not_produced(out_s), **changes)
        return PeerState(**base)

    # One unit, its half still resident, nothing on the cable.
    alone = dict(
        units_powered=1, link_up=False, memory_pool_gb=_pool(1, False),
        address_spaces=1, weights_second_gb=0, cable_kb_per_token=0,
        cable_gbps=0, tokens_per_second=0, units_able_to_serve=0,
        partial_model_gb=BIG_FIRST_GB,
    )
    survivor = ["power-a", "cpu-a", "memory-a"]

    return [
        state(
            0, "steady", "Steady — both boxes generating",
            L(
                novice=(
                    "This is where the pairing story ended: two boxes, one "
                    "cable, a big model cut in half between them, and answers "
                    f"arriving at about {PAIR_TPS:g} word-pieces (tokens) a "
                    "second. Each box holds only its own half. Nothing is kept "
                    "twice. That was fine while both were there, and it is the "
                    "reason for everything that happens next."
                ),
                plain=(
                    f"The pair is generating at {PAIR_TPS:g} tokens a second "
                    f"(illustrative). The first unit holds {BIG_FIRST_GB} GB "
                    f"of the {BIG_GB} GB model and the second holds the other "
                    f"{BIG_SECOND_GB} GB. There is one copy of each half."
                ),
                standard=(
                    f"Steady state, as the pairing trace left it: {BIG_GB} GB "
                    f"split {BIG_FIRST_GB} / {BIG_SECOND_GB} GB by layer, "
                    f"{PAIR_TPS:g} tokens a second (illustrative), one cable, "
                    "no switch. A layer split keeps one copy of each half and "
                    "no spare. A token needs every layer, so the two boxes are "
                    "one node and also one failure domain."
                ),
                technical=(
                    f"Baseline: layer split {BIG_FIRST_GB} / {BIG_SECOND_GB} "
                    f"GB, {PAIR_TPS:g} tok/s, one replica of each half, one "
                    "link. No redundancy at any layer of this topology."
                ),
                expert=f"Split {BIG_FIRST_GB}/{BIG_SECOND_GB}, {PAIR_TPS:g} tok/s, no replica.",
            ),
            out_s=0, units_able_to_serve=2, partial_model_gb=0,
        ),
        state(
            1, "peerlost",
            f"The second box drops off — {BIG_FIRST_GB} GB of a {BIG_GB} GB model is left",
            L(
                novice=(
                    "The second box restarts, taking its end of the cable with "
                    "it. A pulled cable or a tripped power brick would look "
                    "the same from here. The first box is perfectly healthy "
                    f"and still has its {BIG_FIRST_GB} gigabytes of the model "
                    "in memory. That is half a model, and half a model cannot "
                    "write a single word: every word has to pass through all "
                    "the floors of the building, and the upper floors just "
                    "left."
                ),
                plain=(
                    "The second unit restarts, so its half of the model and "
                    "the cable go with it. The first unit keeps "
                    f"{BIG_FIRST_GB} GB of the {BIG_GB} GB in memory and can "
                    "generate nothing with it. The memory a model can use is "
                    "back to 128 GB."
                ),
                standard=(
                    "The second unit restarts and the link goes down with it. "
                    "The pool falls from 256 GB to 128 and the address spaces "
                    f"from 2 to 1. The survivor holds {BIG_FIRST_GB} GB of "
                    f"layers out of {BIG_GB} GB: the first half of every "
                    "token's path and none of the second. It serves nothing. "
                    "A switch between the two would not have helped, because "
                    "a switch adds a path and no copy of the weights. There "
                    "was no second path here either."
                ),
                technical=(
                    "Peer restart; link down. memoryPoolGb 256 → 128, "
                    f"addressSpaces 2 → 1. {BIG_FIRST_GB} GB of layers "
                    "resident and unservable. A switched fabric would add a "
                    "path, not a replica."
                ),
                expert=f"Peer gone. {BIG_FIRST_GB}/{BIG_GB} GB resident, unservable.",
            ),
            out_s=0, active_regions=survivor, elapsed_seconds=drop,
            power_watts=45, **alone,
        ),
        state(
            2, "failed", "The request fails — no half can serve alone",
            L(
                novice=(
                    "The answer that was being written stops in the middle, "
                    "and the next question gets an error instead of an answer. "
                    "The first box does not slow down or give a worse answer. "
                    "It gives none. A counter starts: the words that would "
                    f"have been written, about {PAIR_TPS:g} of them every "
                    "second, and are not."
                ),
                plain=(
                    "The reply in progress stops and new requests fail. There "
                    "is no slower mode with one box: the token rate is zero. "
                    "The counter of tokens not produced starts climbing at "
                    f"{PAIR_TPS:g} a second."
                ),
                standard=(
                    "The reply in flight is lost and new requests fail. A "
                    "layer split does not degrade to half speed: with one "
                    "half missing the token rate is zero. The tokens not "
                    f"produced are counted against the healthy {PAIR_TPS:g} a "
                    "second. This assumes the serving software cannot go on "
                    "without its peer, which is the claim that holds for any "
                    "runtime: no half can serve alone."
                ),
                technical=(
                    "In-flight generation lost; new requests error. Rate 0, "
                    f"not {PAIR_TPS / 2:g}: the split has no degraded mode. "
                    f"Loss accrues at {PAIR_TPS:g} tok/s."
                ),
                expert=f"Requests fail. 0 tok/s; loss accrues at {PAIR_TPS:g}/s.",
            ),
            out_s=_REQUEST_FAILS_AFTER_S, active_regions=survivor,
            elapsed_seconds=drop + _REQUEST_FAILS_AFTER_S, power_watts=45,
            **alone,
        ),
        state(
            3, "rejoin", "The second box boots again — the pool is still 128 GB",
            L(
                novice=(
                    "The second box starts itself up again, which takes about "
                    f"{boot_s} seconds. It comes back with empty memory, "
                    "because memory forgets everything when the power or the "
                    "system restarts. The two boxes are not talking yet, so "
                    "the first one still has half a model and still cannot "
                    "use it."
                ),
                plain=(
                    f"The second unit is booted again after about {boot_s} "
                    "seconds, with nothing of the model in its memory. The "
                    "link has not trained, so the pool is still 128 GB and "
                    "nothing is answering."
                ),
                standard=(
                    f"The second unit has booted, about {boot_s} seconds "
                    "after the drop, the same boot the pairing trace shows. "
                    "Its memory is empty. The cable is in place but the link "
                    "is not up, so the pool is 128 GB and there are two "
                    f"address spaces again. The survivor's {BIG_FIRST_GB} GB "
                    "is still resident and still useless."
                ),
                technical=(
                    f"Peer booted (+{boot_s} s, trace boot duration), DRAM "
                    "cold, link untrained. memoryPoolGb 128, addressSpaces 2."
                ),
                expert=f"Peer up at +{boot_s} s, cold. Link down.",
            ),
            out_s=boot_s, units_powered=2, link_up=False,
            memory_pool_gb=_pool(2, False), address_spaces=2,
            weights_second_gb=0, cable_kb_per_token=0, cable_gbps=0,
            tokens_per_second=0, units_able_to_serve=0,
            partial_model_gb=BIG_FIRST_GB,
            active_regions=survivor + ["power-b", "cpu-b", "memory-b", "nvme-b"],
            elapsed_seconds=drop + boot_s, power_watts=90,
        ),
        state(
            4, "retrain", "The link retrains — 256 GB again, and still no answers",
            L(
                novice=(
                    "The network chips at the two ends of the cable find each "
                    "other again and agree a speed, which takes about "
                    f"{train_s} seconds. Nobody has to do anything. The memory "
                    "counter goes back to 256 gigabytes. But room for a model "
                    "is not the same as having one loaded, so there are still "
                    "no answers."
                ),
                plain=(
                    f"The link comes up again about {train_s} seconds after "
                    "the boot, on its own. The pool is 256 GB. The model has "
                    "not been loaded yet, so the token rate is still zero."
                ),
                standard=(
                    f"The link retrains, {train_s} seconds more, and the pool "
                    "reads 256 GB. The boot and the link come back by "
                    "themselves. A model does not: something has to start the "
                    "server again. The trace assumes a supervisor does that "
                    "at once and that the server loads both halves afresh, "
                    "the survivor's included."
                ),
                technical=(
                    f"Link up (+{train_s} s). Pool 256 GB. Server restart and "
                    "reload of both halves assumed, supervisor latency zero."
                ),
                expert=f"Link up +{train_s} s. Model not loaded.",
            ),
            out_s=boot_s + train_s, units_powered=2, link_up=True,
            memory_pool_gb=_pool(2, True), address_spaces=2,
            weights_second_gb=0, cable_kb_per_token=0, cable_gbps=0,
            tokens_per_second=0, units_able_to_serve=0,
            partial_model_gb=BIG_FIRST_GB,
            active_regions=survivor + ["nic-a", "cable", "nic-b", "memory-b", "cpu-b", "power-b"],
            elapsed_seconds=drop + boot_s + train_s, power_watts=95,
        ),
        state(
            5, "reload", "The model is read and split again — both halves",
            L(
                novice=(
                    f"The whole {BIG_GB} gigabyte model is read from the first "
                    f"box's drive again and {BIG_SECOND_GB} gigabytes are sent "
                    "over the cable again, exactly as the first time. It takes "
                    f"about {load_s} seconds. Added to the restart and the "
                    f"link, the pair has been silent for about {outage} "
                    "seconds, around a minute and a half."
                ),
                plain=(
                    f"Both halves are loaded again: {BIG_GB} GB from the "
                    f"drive, {BIG_SECOND_GB} GB of it across the cable, about "
                    f"{load_s} seconds. The whole outage is about {outage} "
                    f"seconds, or {tokens_not_produced(outage):,} tokens not "
                    "produced."
                ),
                standard=(
                    f"The split load again: {BIG_GB} GB from NVMe, "
                    f"{BIG_SECOND_GB} GB across the cable, {load_s} seconds. "
                    f"Boot {boot_s} s, link {train_s} s and load {load_s} s "
                    f"make {outage} seconds with nothing answering, and "
                    f"{tokens_not_produced(outage):,} tokens not produced at "
                    f"{PAIR_TPS:g} a second. Had only the cable been pulled, "
                    "the second unit would not need to boot and the wait "
                    f"would be {cable_only} seconds. These are the trace's "
                    "illustrative durations, and they leave out the time it "
                    "takes anyone to notice."
                ),
                technical=(
                    f"Reload {BIG_FIRST_GB} + {BIG_SECOND_GB} GB, NVMe-bound, "
                    f"{load_s} s. Outage {boot_s} + {train_s} + {load_s} = "
                    f"{outage} s ⇒ {tokens_not_produced(outage):,} tok. "
                    f"Cable-only fault: {cable_only} s. Detection time excluded."
                ),
                expert=f"Reload {load_s} s. Outage {outage} s, {tokens_not_produced(outage):,} tok.",
            ),
            out_s=outage, units_powered=2, link_up=True,
            memory_pool_gb=_pool(2, True), address_spaces=2,
            cable_kb_per_token=0, cable_gbps=SPLIT_CABLE_GBPS,
            tokens_per_second=0, units_able_to_serve=0, partial_model_gb=0,
            storage_read_gb=reread,
            cable_transferred_gb=2 * BIG_SECOND_GB,
            active_regions=[
                "power-a", "nvme-a", "cpu-a", "memory-a", "nic-a", "cable",
                "nic-b", "memory-b", "cpu-b", "power-b",
            ],
            elapsed_seconds=drop + outage, power_watts=130,
        ).model_copy(update={"cycle_cost": 6}),
        state(
            6, "recovered", "Steady again — same split, same rate, the same single copy",
            L(
                novice=(
                    "Answers are flowing again at the same speed as before. "
                    "The words that were not written during the outage are not "
                    "made up later. And nothing has been made safer: there is "
                    "still exactly one copy of each half, so the next restart "
                    "of either box does the same thing."
                ),
                plain=(
                    f"The pair is back at {PAIR_TPS:g} tokens a second. The "
                    "lost tokens stay lost, and the arrangement is as fragile "
                    "as before: one copy of each half."
                ),
                standard=(
                    f"Back to {PAIR_TPS:g} tokens a second on the same "
                    f"{BIG_FIRST_GB} / {BIG_SECOND_GB} GB split. The loss "
                    f"counter stops at {tokens_not_produced(outage):,}. Nothing "
                    "about the pair has changed: either unit going away stops "
                    "the big model again."
                ),
                technical=(
                    f"Recovered: {PAIR_TPS:g} tok/s, split unchanged, "
                    "cableTransferredGb doubled. Failure domain unchanged."
                ),
                expert=f"Recovered at {PAIR_TPS:g} tok/s. Same failure domain.",
            ),
            out_s=outage, units_able_to_serve=2, partial_model_gb=0,
            storage_read_gb=reread, cable_transferred_gb=2 * BIG_SECOND_GB,
            elapsed_seconds=drop + outage + 1,
        ),
        state(
            7, "fallback",
            f"Lost again, for good — serve the {SMALL_GB} GB model on this box",
            L(
                novice=(
                    "Ten minutes later the second box drops out again, and "
                    "this time it does not come back. There is a choice. Wait "
                    "with nothing, or load the smaller model from the start of "
                    "the story, which fits in one box. Reading it takes about "
                    f"{fallback_read_s} seconds, and then answers arrive at "
                    f"about {SINGLE_TPS:g} a second, faster than the pair. But "
                    "be clear about what was given up: it is a different, "
                    "smaller model, not the one that was asked for. Its "
                    "answers are not the big model's answers."
                ),
                plain=(
                    "The second unit is lost again and stays away. The first "
                    f"unit drops its {BIG_FIRST_GB} GB half, reads the "
                    f"{SMALL_GB} GB model in about {fallback_read_s} seconds "
                    f"and serves it at {SINGLE_TPS:g} tokens a second. It is "
                    "faster and it is a different, smaller model."
                ),
                standard=(
                    "The other way out, when the second unit stays away: give "
                    "up the half that serves nothing and load a model one box "
                    f"holds. The same check as before passes ({SMALL_GB} + 8 "
                    f"≤ 128), the drive read takes about {fallback_read_s} "
                    f"seconds, and the unit generates at {SINGLE_TPS:g} tokens "
                    "a second, the single-box rate. It is a different model. "
                    f"The {BIG_GB} GB one stays unavailable until there are "
                    "two units again. Nothing here does this by itself: it is "
                    "a choice somebody makes in advance."
                ),
                technical=(
                    f"Fallback: fits({SMALL_GB}, 1); {fallback_read_s} s NVMe "
                    f"read; {SINGLE_TPS:g} tok/s. Model substitution, not "
                    "degraded service of the requested model. Manual or "
                    "pre-scripted."
                ),
                expert=f"Fallback to {SMALL_GB} GB, {fallback_read_s} s, {SINGLE_TPS:g} tok/s. Different model.",
            ),
            out_s=outage + fallback_read_s,
            units_powered=1, link_up=False, memory_pool_gb=_pool(1, False),
            address_spaces=1, requested_model_gb=SMALL_GB,
            load_refused=not fits(SMALL_GB, 1),
            weights_first_gb=SMALL_GB, weights_second_gb=0,
            storage_read_gb=reread + SMALL_GB,
            cable_transferred_gb=2 * BIG_SECOND_GB,
            cable_kb_per_token=0, cable_gbps=0,
            tokens_per_second=SINGLE_TPS, units_able_to_serve=1,
            partial_model_gb=0,
            active_regions=["power-a", "nvme-a", "cpu-a", "gpu-a", "memory-a"],
            elapsed_seconds=second_drop + fallback_read_s, power_watts=110,
        ),
    ]
