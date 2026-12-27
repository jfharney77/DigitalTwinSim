"""Pure inference engine for the Dell Pro Max with GB300.

``simulate()`` returns the deterministic trace of a deskside GB300 machine
going from dark to generating tokens from a model larger than its GPU's
memory. Same purity rule as every other twin in this repo: no FastAPI, no
IO, no timers, no randomness — the frontend owns the playback clock, and
each ``InferenceState`` is plain data the renderer consumes.

The one idea is **one coherent memory**. The Grace CPU's 496 GB of LPDDR5X
and the Blackwell Ultra GPU's 252 GB of HBM3e form one 748 GB cache-coherent
address space over NVLink-C2C, so an illustrative ~480 GB model is mapped
once, split across both pools, and runs with no explicit host-to-device
copy (``explicit_copies_gb`` is zero on every step, by model constraint as
well as by test).

The honest counterweight is in ``decode_rate()``: the GPU reads LPDDR5X at
LPDDR5X speed, about an eighteenth of HBM's, so the small share of each
token's bytes that live in LPDDR5X takes most of each token's time.
Placement is a speed decision; fit and correctness no longer depend on it.

The long stage is the map: reading ~480 GB off NVMe. Coherence removes the
copy after the read, never the read. Timings, wattages, the model size and
its placement are illustrative; the capacities and bandwidths are NVIDIA's
and Dell's published figures (see anatomy.py sources).
"""

from __future__ import annotations

from .circuits import wall_watts
from .leveling import L
from .models import InferenceState

# Published figures (NVIDIA DGX Station page; Dell tech specs).
LPDDR_GB = 496
HBM_GB = 252
COHERENT_GB = LPDDR_GB + HBM_GB  # 748
HBM_BW_GBPS = 7100      # HBM3e, GB/s
LPDDR_BW_GBPS = 396     # LPDDR5X, GB/s
C2C_BW_GBPS = 900       # NVLink-C2C, GB/s

# The illustrative model: a ~960-billion-parameter mixture-of-experts at
# 4-bit weights, ~480 GB — nearly twice the HBM. Attention, shared layers
# and the most-used experts go to HBM; rarely-routed experts to LPDDR5X.
WEIGHTS_HBM_GB = 220
WEIGHTS_LPDDR_GB = 260
MODEL_GB = WEIGHTS_HBM_GB + WEIGHTS_LPDDR_GB  # 480

# Bytes each generated token reads from each pool (illustrative), and the
# fraction of peak bandwidth a real decode loop achieves.
HBM_GB_PER_TOKEN = 12.0
LPDDR_GB_PER_TOKEN = 3.0
ACHIEVED_FRACTION = 0.6

# The regions every generation step lights: the GPU, both memories, the
# link between them, the address space they form, and the cooling that
# keeps it all at temperature.
_GENERATING = [
    "blackwell-gpu", "hbm3e", "lpddr5x", "nvlink-c2c", "address-space",
    "maxcool", "psu",
]


def decode_rate(hbm_gb_per_token: float, lpddr_gb_per_token: float) -> int:
    """Tokens per second for a memory-bound decode that reads the given
    bytes per token from each pool: each pool's share of the time is its
    bytes over its bandwidth, and the shares add. Pure arithmetic."""
    seconds = hbm_gb_per_token / HBM_BW_GBPS + lpddr_gb_per_token / LPDDR_BW_GBPS
    return int(ACHIEVED_FRACTION / seconds)


DECODE_TPS = decode_rate(HBM_GB_PER_TOKEN, LPDDR_GB_PER_TOKEN)
# GPU loads crossing NVLink-C2C per second of decode: the LPDDR5X share of
# every token, at the token rate.
DECODE_C2C_GBPS = int(LPDDR_GB_PER_TOKEN * DECODE_TPS)
# Prefill is compute-bound: it touches the LPDDR5X experts the prompt routes
# to, but spends most of its time in the Tensor Cores (illustrative).
PREFILL_C2C_GBPS = 120


def simulate() -> list[InferenceState]:
    """Dark to streaming tokens from a model bigger than HBM, as pure data."""
    return [
        s.model_copy(update={"wall_watts": wall_watts(s.power_watts)})
        for s in _steps()
    ]


def _steps() -> list[InferenceState]:
    """The trace as authored; ``power_watts`` is what the supply delivers."""
    return [
        InferenceState(
            step=0,
            phase="off",
            label="Beside the desk, dark",
            description=L(
                novice=(
                    "The machine stands on the floor beside a desk, plugged "
                    "into a wall socket and switched off. It looks like a "
                    "large desktop tower, and it is one: Dell built it in the "
                    "chassis of its Alienware gaming desktops. Inside, though, "
                    "is a chip package NVIDIA designed for AI work, and "
                    "together its two memories hold more than 700 gigabytes, "
                    "about forty times what a well-equipped laptop has. "
                    "Nothing is running yet."
                ),
                plain=(
                    "A deskside tower, dark. Dell reused the Alienware "
                    "Area-51 chassis, and inside it is the GB300 desktop "
                    "superchip: a Grace CPU with 496 GB of LPDDR5X and a "
                    "Blackwell Ultra GPU with 252 GB of HBM3e. NVIDIA asks "
                    "for a 20 A wall circuit for it. Nothing is powered."
                ),
                standard=(
                    "A deskside tower, plugged in and dark. It is a data "
                    "center superchip in a workstation chassis (Dell reused "
                    "its Alienware Area-51 design): the GB300 Grace Blackwell "
                    "Ultra Desktop Superchip, with 496 GB of LPDDR5X on the "
                    "CPU side and 252 GB of HBM3e on the GPU side. The "
                    "counters that matter all read zero, and one of them "
                    "will stay there: explicit copies between the two "
                    "memories."
                ),
                technical=(
                    "Deskside, Area-51-derived chassis, 20 A circuit. GB300 "
                    "desktop superchip: 496 GB LPDDR5X + 252 GB HBM3e. All "
                    "counters zero; explicitCopiesGb is constrained to stay "
                    "there."
                ),
                expert="Dark. GB300 desktop, 496 + 252 GB. Counters zero.",
            ),
            active_regions=[],
            power_watts=0,
            coherent_memory_gb=0,
            weights_hbm_gb=0,
            weights_lpddr_gb=0,
            explicit_copies_gb=0,
            storage_read_gb=0,
            c2c_gbps=0,
            tokens_per_second=0,
            elapsed_seconds=0,
        ),
        InferenceState(
            step=1,
            phase="power",
            label=L(
                standard="Power on — the supply energizes and the liquid loop starts",
                novice="The power button — electricity arrives and the cooling pump starts",
            ),
            description=L(
                novice=(
                    "Someone presses the power button. The power supply, "
                    "which can hand up to 1,600 watts to the parts inside "
                    "(and takes somewhat more than that from the wall), comes "
                    "alive, and the first thing it runs is the pump of the "
                    "liquid cooling loop. The chips will soon make a lot of "
                    "heat, so the liquid starts moving before they do. The "
                    "processors themselves are still asleep."
                ),
                plain=(
                    "The power button energizes the 1,600 W supply, and the "
                    "pump of Dell's MaxCool liquid loop starts circulating "
                    "coolant before the superchip draws real power. 1,600 W "
                    "is the supply's output; flat out it takes about 1,740 W "
                    "from the wall, more than a 15 A, 120 V circuit carries "
                    "continuously (1,440 W), so NVIDIA asks for a 20 A one. "
                    "The CPU and GPU are still in reset."
                ),
                standard=(
                    "The 1,600 W supply energizes and the MaxCool liquid "
                    "loop's pump starts, so coolant is moving before any "
                    "silicon draws real power (Dell claims the loop removes "
                    "heat up to five times more efficiently; that is Dell's "
                    "figure). 1,600 W is what the supply delivers; at that "
                    "load it takes about 1,740 W from the wall (at an "
                    "estimated 92% efficiency), over the 1,440 W a 15 A, 120 V "
                    "circuit carries continuously, so NVIDIA asks for a 20 A "
                    "circuit. The superchip is still held in reset."
                ),
                technical=(
                    "PSU up (1,600 W output, about 1,739 W and 14.5 A at "
                    "120 V from the wall at an estimated 92%; 20 A circuit), "
                    "MaxCool pump running ahead of silicon load. Superchip in "
                    "reset. Trace power is DC load, bounded by the PSU rating."
                ),
                expert="PSU up, pump first, superchip in reset. ≤1,600 W DC.",
            ),
            active_regions=["psu", "maxcool"],
            power_watts=45,
            coherent_memory_gb=0,
            weights_hbm_gb=0,
            weights_lpddr_gb=0,
            explicit_copies_gb=0,
            storage_read_gb=0,
            c2c_gbps=0,
            tokens_per_second=0,
            elapsed_seconds=3,
        ),
        InferenceState(
            step=2,
            phase="post",
            label=L(
                standard="Firmware trains both memories and the link — 748 GB, one space",
                novice="Both memories wake and are joined into one 748 GB space",
            ),
            description=L(
                novice=(
                    "The firmware, the small program that runs before "
                    "anything else, wakes both chips and tests their memory: "
                    "the big bank beside the CPU and the fast bank beside the "
                    "GPU. It also brings up the short, very fast link "
                    "between the two chips. When it finishes, something "
                    "unusual is true: the AI chip can reach all 748 "
                    "gigabytes, both banks, as one space, the way you can "
                    "walk into any room of a house without going outside. "
                    "In an ordinary PC the AI chip can only reach its own "
                    "memory, and everything else has to be carried over."
                ),
                plain=(
                    "Firmware brings up both chips, trains the 496 GB of "
                    "LPDDR5X and the 252 GB of HBM3e, and trains NVLink-C2C, "
                    "the 900 GB/s chip-to-chip link. Because that link keeps "
                    "the two sides' caches consistent in hardware, the "
                    "result is one address space: the counter for memory "
                    "the GPU can address jumps from 0 to 748 GB. A PCIe GPU "
                    "at this point could address only its own memory."
                ),
                standard=(
                    "Firmware brings up the Grace CPU and the Blackwell "
                    "Ultra GPU, trains both memories (496 GB LPDDR5X, 252 GB "
                    "HBM3e) and trains NVLink-C2C, the 900 GB/s "
                    "cache-coherent chip-to-chip link. That last part is "
                    "what matters: coherence means a cache line in either "
                    "memory is correct from either side, so the GPU can "
                    "address all 748 GB with ordinary loads. The "
                    "coherent-memory counter jumps from 0 to 748 here, "
                    "before any model exists. On a PCIe workstation the "
                    "same moment would leave the GPU able to address only "
                    "its own card's memory."
                ),
                technical=(
                    "POST: Grace + Blackwell Ultra out of reset, LPDDR5X "
                    "(SOCAMM) and HBM3e trained, NVLink-C2C trained with "
                    "hardware coherence. coherentMemoryGb 0 → 748 and fixed "
                    "from here: the GPU's reachable memory is set by the "
                    "platform, not by what has been copied to it."
                ),
                expert=(
                    "POST: pools + C2C trained. coherentMemoryGb = 748, "
                    "platform-defined, before any model."
                ),
            ),
            active_regions=[
                "grace-cpu", "lpddr5x", "blackwell-gpu", "hbm3e", "nvlink-c2c",
                "address-space", "psu", "maxcool",
            ],
            power_watts=380,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=0,
            weights_lpddr_gb=0,
            explicit_copies_gb=0,
            storage_read_gb=0,
            c2c_gbps=0,
            tokens_per_second=0,
            elapsed_seconds=75,
            cycle_cost=3,
        ),
        InferenceState(
            step=3,
            phase="boot",
            label="The OS boots from NVMe — the PCIe row wakes",
            description=L(
                novice=(
                    "Now the operating system starts: a version of Linux "
                    "(Ubuntu) with NVIDIA's AI software already installed. "
                    "It loads from the four fast storage drives, and the "
                    "other plug-in parts come alive too: a small graphics "
                    "card that drives the monitors, and a network card fast "
                    "enough to belong in a data center. All of these connect "
                    "through PCIe, the standard slot system every PC uses. "
                    "Notice where PCIe sits in the drawing: below the two "
                    "chips, not between them."
                ),
                plain=(
                    "Ubuntu with NVIDIA's AI developer tools boots from the "
                    "NVMe drives, and the PCIe peripherals come up: the four "
                    "SSDs, the RTX PRO 2000 card that drives the monitors, "
                    "and the ConnectX-8 network card with two 400 Gb/s "
                    "ports. PCIe connects these to the CPU. It does not "
                    "connect the CPU to the AI GPU; that is NVLink-C2C's "
                    "job, and the drawing puts PCIe below the superchip for "
                    "that reason."
                ),
                standard=(
                    "The OS boots from the NVMe drives (Dell ships Ubuntu Pro "
                    "24.04 LTS with NVIDIA's AI developer tools; early "
                    "hands-on coverage called it DGX OS, NVIDIA's "
                    "Ubuntu-based distribution), and the PCIe row comes up: "
                    "four M.2 SSDs, an RTX PRO 2000 card for the monitors, "
                    "and the ConnectX-8 SuperNIC. Everything on PCIe is a "
                    "peripheral. The one GPU in this machine that is a PCIe "
                    "card is the small display card; the Blackwell Ultra is "
                    "not on PCIe at all, which is why no model byte will "
                    "cross a PCIe slot on its way between the two memories."
                ),
                technical=(
                    "OS (Ubuntu Pro 24.04 + NVIDIA AI Developer Tools per "
                    "Dell's spec; reported as DGX OS in hands-on coverage) "
                    "boots from NVMe; PCIe peripherals enumerate: 4× M.2, "
                    "RTX PRO 2000 (display), ConnectX-8. The Blackwell "
                    "Ultra is not a PCIe endpoint of this path."
                ),
                expert=(
                    "Boot from NVMe; PCIe row up (NVMe, display card, CX-8). "
                    "Compute GPU not on PCIe."
                ),
            ),
            active_regions=[
                "grace-cpu", "lpddr5x", "pcie-lanes", "nvme", "display-gpu",
                "supernic", "address-space", "psu", "maxcool",
            ],
            power_watts=420,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=0,
            weights_lpddr_gb=0,
            explicit_copies_gb=0,
            storage_read_gb=0,
            c2c_gbps=0,
            tokens_per_second=0,
            elapsed_seconds=165,
            cycle_cost=4,
        ),
        InferenceState(
            step=4,
            phase="map",
            label="The model is mapped into one address space — nothing copied",
            description=L(
                novice=(
                    "Now the AI model is loaded: about 480 gigabytes of "
                    "numbers, nearly twice as much as the AI chip's own fast "
                    "memory can hold. On an ordinary computer that would be "
                    "a problem with no clean answer. Here the model is read "
                    "from the drives once and laid out across both memories: "
                    "the parts used for every word go in the fast memory, "
                    "and the parts used rarely go in the big one. Nothing "
                    "is copied from one memory to the other afterward, "
                    "because the AI chip can already reach both. This is "
                    "the slowest step, and the reason is simple: reading "
                    "480 gigabytes off even very fast drives takes minutes."
                ),
                plain=(
                    "A model of about 480 GB (illustrative; a roughly "
                    "trillion-parameter mixture-of-experts at 4-bit "
                    "precision, the scale Dell says the machine handles) is "
                    "read from NVMe once and placed across the unified "
                    "space: 220 GB in HBM for the layers every token uses, "
                    "260 GB in LPDDR5X for rarely used experts. The GPU "
                    "needs no copy of the LPDDR5X half; it will read it in "
                    "place. The explicit-copy counter stays at zero. This is "
                    "the longest stage because it is a disk read, and "
                    "coherent memory does nothing to speed up disks."
                ),
                standard=(
                    "The model (illustrative: a ~960-billion-parameter "
                    "mixture-of-experts at 4-bit weights, ~480 GB, nearly "
                    "twice the HBM) is read from NVMe once and mapped into "
                    "the one address space: 220 GB in HBM3e (attention, "
                    "shared layers, the most-routed experts) and 260 GB in "
                    "LPDDR5X (the rarely routed experts). No explicit "
                    "host-to-device copy happens now or later, because the "
                    "GPU can dereference the LPDDR5X pages where they are. "
                    "Compare the Pro Max Plus twin, whose weights cross PCIe "
                    "once into a card's own memory, and a PCIe GPU "
                    "workstation, which could not hold this model at all "
                    "without shuttling layers across the slot on every pass. "
                    "It is the longest stage, honestly: coherence removes "
                    "the copy after the read, never the read itself."
                ),
                technical=(
                    "~480 GB model (illustrative MoE, 4-bit) read once from "
                    "NVMe and placed: 220 GB HBM3e (hot: attention, shared, "
                    "high-frequency experts), 260 GB LPDDR5X (cold experts). "
                    "Model > HBM (252 GB) yet fully resident. "
                    "explicitCopiesGb = 0; storageReadGb 0 → 480, once. Max "
                    "dwell: storage-bound, and C2C does not shorten it."
                ),
                expert=(
                    "Map 480 GB (220 HBM / 260 LPDDR) from NVMe, once. "
                    "Model > HBM, resident. 0 GB copied. Disk-bound max dwell."
                ),
            ),
            active_regions=[
                "nvme", "pcie-lanes", "grace-cpu", "lpddr5x", "hbm3e",
                "nvlink-c2c", "address-space", "psu", "maxcool",
            ],
            power_watts=520,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=WEIGHTS_HBM_GB,
            weights_lpddr_gb=WEIGHTS_LPDDR_GB,
            explicit_copies_gb=0,
            storage_read_gb=MODEL_GB,
            c2c_gbps=0,
            tokens_per_second=0,
            elapsed_seconds=405,
            cycle_cost=6,
        ),
        InferenceState(
            step=5,
            phase="prefill",
            label="Prefill — the prompt is read, and the power peaks",
            description=L(
                novice=(
                    "A question arrives. Before the model can answer, it "
                    "reads the whole question at once, and that is heavy "
                    "arithmetic: the AI chip works flat out and the machine "
                    "draws the most power it will draw all day. The CPU and "
                    "the plug-in parts are quiet now. Notice that the AI "
                    "chip is already reaching into the big, slower memory "
                    "for the model parts stored there, with no copying "
                    "first."
                ),
                plain=(
                    "A prompt arrives and the GPU processes all of it at "
                    "once (prefill). That is compute-bound work for the "
                    "Tensor Cores, so it is the power peak of the trace. The "
                    "GPU already reads the LPDDR5X-resident experts the "
                    "prompt routes to, directly over NVLink-C2C. The PCIe "
                    "row and the CPU cores are idle."
                ),
                standard=(
                    "A prompt arrives and prefill runs: every prompt token "
                    "goes through the model at once, which keeps the Tensor "
                    "Cores busy and makes this the power peak (illustrative "
                    "~1.45 kW, under the 1.6 kW supply). The GPU is already "
                    "reading the LPDDR5X-resident experts the prompt routes "
                    "to, over NVLink-C2C, with plain loads. The PCIe row is "
                    "silent, and so are the CPU's cores; only the CPU's "
                    "memory is working, for the GPU."
                ),
                technical=(
                    "Prefill: compute-bound, power peak (~1.45 kW, "
                    "illustrative). C2C carries GPU loads of routed "
                    "LPDDR5X experts (~120 GB/s, illustrative). PCIe idle; "
                    "Grace cores idle; LPDDR5X serving GPU traffic."
                ),
                expert=(
                    "Prefill, compute-bound, power peak. C2C loads of cold "
                    "experts; PCIe and cores idle."
                ),
            ),
            active_regions=list(_GENERATING),
            power_watts=1450,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=WEIGHTS_HBM_GB,
            weights_lpddr_gb=WEIGHTS_LPDDR_GB,
            explicit_copies_gb=0,
            storage_read_gb=MODEL_GB,
            c2c_gbps=PREFILL_C2C_GBPS,
            tokens_per_second=0,
            elapsed_seconds=407,
        ),
        InferenceState(
            step=6,
            phase="decode",
            label="Decode — tokens stream, and the slower pool sets the pace",
            description=L(
                novice=(
                    "Now the answer comes out, one word-piece (a token) at a "
                    "time. For each one, the AI chip reads the parts of the "
                    "model it needs, from whichever memory they live in. "
                    "Here is the honest part. Only a fifth of those reads "
                    "come from the big, slower memory, but they take most "
                    "of the time, because that memory is about eighteen "
                    "times slower than the fast one. So the machine can run "
                    "a model far too big for its fast memory, which is "
                    "remarkable, and where each piece is placed still "
                    "decides how quickly it answers."
                ),
                plain=(
                    "Decode: tokens stream out one at a time, each one "
                    "reading about 12 GB from HBM and 3 GB from LPDDR5X "
                    "(illustrative). The LPDDR5X reads cross NVLink-C2C as "
                    "loads, not copies. Honest arithmetic: those 3 GB are a "
                    "fifth of the bytes but take about four-fifths of each "
                    "token's time, because LPDDR5X runs at 396 GB/s against "
                    "HBM's 7.1 TB/s. The model fits either way; the "
                    "placement decides the speed."
                ),
                standard=(
                    "Tokens stream. Each one reads about 12 GB from HBM and "
                    "3 GB from LPDDR5X (illustrative), and the LPDDR5X share "
                    "crosses NVLink-C2C as GPU loads, not copies: roughly "
                    "190 GB/s of link traffic, well under both the link's "
                    "900 GB/s and the LPDDR5X's 396 GB/s. The honest part is "
                    "the time split. Those 3 GB are a fifth of the bytes and "
                    "about four-fifths of each token's time, because HBM is "
                    "about eighteen times faster. Put everything in LPDDR5X "
                    "and the model still runs, about four times slower. "
                    "Coherence made fit and correctness free; it did not "
                    "make placement irrelevant."
                ),
                technical=(
                    "Decode, memory-bound: per token ~12 GB from HBM "
                    "(7.1 TB/s) + ~3 GB from LPDDR5X (396 GB/s) at ~60% "
                    "achieved bandwidth ⇒ ~64 tok/s, ~190 GB/s of C2C "
                    "loads (illustrative). LPDDR5X is ~20% of bytes, ~82% "
                    "of time; all-LPDDR placement ⇒ ~15 tok/s. "
                    "explicitCopiesGb = 0."
                ),
                expert=(
                    "Decode ~64 tok/s: 12 GB HBM + 3 GB LPDDR per token, "
                    "LPDDR 20% bytes / 82% time. Zero copies."
                ),
            ),
            active_regions=list(_GENERATING),
            power_watts=1150,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=WEIGHTS_HBM_GB,
            weights_lpddr_gb=WEIGHTS_LPDDR_GB,
            explicit_copies_gb=0,
            storage_read_gb=MODEL_GB,
            c2c_gbps=DECODE_C2C_GBPS,
            tokens_per_second=DECODE_TPS,
            elapsed_seconds=409,
        ),
        InferenceState(
            step=7,
            phase="sustained",
            label="An hour later — nothing paged, nothing copied, same rate",
            description=L(
                novice=(
                    "An hour of answers later, the numbers have not moved. "
                    "The model was read from the drives once and has stayed "
                    "exactly where it was placed; nothing has been shuffled "
                    "between the memories to make room, so the thousandth "
                    "answer comes as fast as the first. The copied-gigabytes "
                    "counter still reads zero, as it has since the power "
                    "button. That zero is the whole idea of this machine."
                ),
                plain=(
                    "An hour on, the token rate is unchanged: the model was "
                    "read from disk once and has not moved since, so there "
                    "is no paging and no eviction to slow later requests. "
                    "Explicit copies: still zero. The drives, the network "
                    "card and the CPU cores are idle; the GPU and both "
                    "memories are doing all the work."
                ),
                standard=(
                    "An hour later the token rate is exactly where it was. "
                    "Nothing was paged, evicted or re-copied: the placement "
                    "made at the map is the placement now, and the NVMe has "
                    "been read once in total. The explicit-copy counter has "
                    "read zero on every step of the trace. That is the "
                    "machine in one line: a model bigger than the GPU's "
                    "memory, resident across one coherent space, served "
                    "without a copy step, at a speed set by where its bytes "
                    "live."
                ),
                technical=(
                    "Steady state: tok/s equal to first decode; placement "
                    "unchanged since map; storageReadGb still 480; "
                    "explicitCopiesGb = 0 on every step. PCIe, NVMe, "
                    "ConnectX-8 and Grace cores idle."
                ),
                expert=(
                    "Steady: same tok/s, same placement, 480 GB read once, "
                    "0 copied."
                ),
            ),
            active_regions=list(_GENERATING),
            power_watts=1150,
            coherent_memory_gb=COHERENT_GB,
            weights_hbm_gb=WEIGHTS_HBM_GB,
            weights_lpddr_gb=WEIGHTS_LPDDR_GB,
            explicit_copies_gb=0,
            storage_read_gb=MODEL_GB,
            c2c_gbps=DECODE_C2C_GBPS,
            tokens_per_second=DECODE_TPS,
            elapsed_seconds=4009,
            cycle_cost=2,
        ),
    ]
