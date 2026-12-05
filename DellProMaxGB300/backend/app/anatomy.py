"""Workstation-anatomy data: the Dell Pro Max with GB300, drawn as a block map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map, not a photograph of the board — favor a correct mental model
over millimetres (project scope guardrail).

Read it top to bottom. Across the top runs one band: the coherent address
space. Beneath it sit the two memories that form it — 496 GB of LPDDR5X over
the Grace CPU on the left, 252 GB of HBM3e over the Blackwell Ultra GPU on
the right — and between the two chips, the NVLink-C2C link that makes them
one. Below the superchip runs the PCIe row: storage, a small display card,
the network card. Three geometry lessons, all pinned by tests: the address
space is the only shape spanning both memories; the memories are drawn in
proportion to their capacity (the fast pool is the small one); and PCIe sits
below the superchip, never between the CPU and the GPU — it is not the path
the model's bytes take.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskAnatomy, DeskRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell or NVIDIA product image — with an honest credit line.
DESK_ILLO = Photo(
    url="/gb300-unified-memory.svg",
    caption=(
        "The GB300 desktop superchip, schematically: LPDDR5X over the Grace "
        "CPU, HBM3e over the Blackwell Ultra GPU, NVLink-C2C between them, "
        "and one address space spanning both."
    ),
    credit="Schematic illustration by this project — not a Dell or NVIDIA product image",
)

# Memory capacities as shipped (Dell's March 2026 release and NVIDIA's DGX
# Station page). The March 2025 announcement quoted up to 288 GB of HBM3e
# and 784 GB in total; the shipping figure is 252 GB and 748 GB.
LPDDR_GB = 496
HBM_GB = 252
COHERENT_GB = LPDDR_GB + HBM_GB  # 748

ANATOMY = DeskAnatomy(
    id="promax-gb300",
    name="Dell Pro Max with GB300 · deskside AI workstation",
    vendor="Dell Technologies + NVIDIA",
    form_factor="Deskside tower, 569 × 232 × 611 mm, up to 38.7 kg",
    generation="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a computer that sits on the floor beside a desk and runs "
            "AI models big enough that, until recently, only a data center "
            "could hold them. Inside it are two main chips on one package: a "
            "general-purpose processor (the CPU) with a large, slower bank of "
            "memory, and an AI processor (the GPU) with a smaller, much faster "
            "bank. In most computers those two memories are separate "
            "countries: data has to be copied across a border, the PCIe slot, "
            "before the GPU can use it, and anything too big for the GPU's own "
            "memory has to be shuttled back and forth. Here a short, very fast "
            "link joins the two chips so that both memories behave like one "
            "748 GB space. A model too big for the GPU's memory simply lives "
            "in both, and the GPU reads whatever it needs with no copying "
            "step. The honest catch: the GPU's own memory is still about "
            "eighteen times faster, so where each piece of the model sits "
            "changes how fast it runs, even though it no longer decides "
            "whether it runs at all."
        ),
        plain=(
            "The Dell Pro Max with GB300 is a deskside workstation built on "
            "NVIDIA's GB300 desktop superchip: a 72-core Grace CPU with 496 GB "
            "of LPDDR5X memory and a Blackwell Ultra GPU with 252 GB of HBM3e, "
            "joined by NVLink-C2C, a chip-to-chip link fast enough and smart "
            "enough to keep both memories consistent. The result is one "
            "748 GB address space: the GPU can read a byte in the CPU's memory "
            "with an ordinary load, no copy first. So a model bigger than the "
            "GPU's memory loads once and runs, with part of it in each pool. "
            "The HBM is still roughly eighteen times faster than the LPDDR5X, "
            "so placement decides speed; it no longer decides fit. Dell "
            "quotes up to 20 petaFLOPS of 4-bit AI compute and models up to "
            "a trillion parameters."
        ),
        standard=(
            "The Dell Pro Max with GB300 puts NVIDIA's GB300 Grace Blackwell "
            "Ultra Desktop Superchip under a desk: a 72-core Grace CPU (Arm "
            "Neoverse V2) with 496 GB of LPDDR5X, and a Blackwell Ultra GPU "
            "with 252 GB of HBM3e, joined by NVLink-C2C (chip-to-chip, "
            "900 GB/s, cache-coherent). The two memories form one 748 GB "
            "coherent address space, which is the whole idea: a model larger "
            "than the GPU's HBM is mapped once and runs, with no explicit "
            "host-to-device copy and no PCIe crossing between CPU memory and "
            "GPU memory. It is the counterpoint to the Pro Max Plus twin, "
            "whose weights cross a PCIe link exactly once into a discrete "
            "card's memory, and to any PCIe GPU workstation, which must "
            "stream whatever does not fit. Honesty about what coherence buys: "
            "HBM3e (7.1 TB/s) is still about eighteen times faster than "
            "LPDDR5X (396 GB/s), so placement matters for speed, not for "
            "correctness or fit. Dell quotes up to 20 petaFLOPS of FP4, "
            "models up to a trillion parameters, ConnectX-8 networking at "
            "2 × 400 Gb/s, a 1,600 W supply and its MaxCool liquid loop; "
            "Dell began shipping it to select customers in March 2026."
        ),
        technical=(
            "GB300 desktop superchip: Grace 72C Neoverse V2 + 496 GB LPDDR5X "
            "(SOCAMM, 396 GB/s) and Blackwell Ultra + 252 GB HBM3e "
            "(7.1 TB/s), NVLink-C2C at 900 GB/s with hardware coherence, so "
            "the GPU dereferences CPU-attached memory directly: 748 GB in one "
            "address space. Asserted: explicitCopiesGb = 0 on every step; "
            "the model (~480 GB, illustrative) exceeds HBM yet is resident "
            "across both pools from the map phase on; it is read from NVMe "
            "exactly once; placement never changes; PCIe is idle while "
            "tokens flow; the map (a disk read) holds the max dwell. Geometry "
            "pinned: one band spans both memories, memory areas scale with "
            "capacity, PCIe sits below the superchip. 20 PF FP4 (Dell), "
            "ConnectX-8 2 × 400G, 1,600 W."
        ),
        expert=(
            "GB300 desktop: Grace + 496 GB LPDDR5X, Blackwell Ultra + 252 GB "
            "HBM3e, C2C 900 GB/s coherent, 748 GB one space. Zero explicit "
            "H2D copies; HBM:LPDDR bandwidth ~18:1, so placement is a speed "
            "knob, not a fit constraint."
        ),
    ),
    regions=[
        DeskRegion(
            id="address-space", kind="addressspace",
            label="One coherent address space · 748 GB",
            x=6, y=2, w=88, h=6,
            description=(
                "Not a chip: the single range of addresses that both "
                "processors share. Every byte of the 496 GB of LPDDR5X and "
                "the 252 GB of HBM3e has one address in it, and either "
                "processor can load or store any of them; the hardware keeps "
                "their caches consistent. That is what 748 GB of coherent "
                "memory means. Drawn as one band spanning both memories "
                "because that is what it is: there is no second copy of the "
                "model on the other side of a border, because there is no "
                "border. (NVIDIA's March 2025 announcement quoted 784 GB with "
                "up to 288 GB of HBM3e; the shipping figure is 748 GB.)"
            ),
        ),
        DeskRegion(
            id="lpddr5x", kind="cpumemory", label="LPDDR5X · 496 GB · 396 GB/s",
            x=6, y=10, w=40, h=10,
            description=(
                "The big pool: 496 GB of LPDDR5X (low-power DDR5X, the memory "
                "type phones use, here with error correction) on SOCAMM "
                "modules attached to the Grace CPU, at about 396 GB/s. It "
                "holds the operating system, the applications, and whatever "
                "share of the model does not fit in the GPU's HBM. The GPU "
                "reads it directly across NVLink-C2C. Drawn about twice the "
                "area of the HBM because it holds about twice as much."
            ),
        ),
        DeskRegion(
            id="hbm3e", kind="gpumemory", label="HBM3e · 252 GB · 7.1 TB/s",
            x=66.8, y=10, w=20.4, h=10,
            description=(
                "The fast pool: 252 GB of HBM3e (high-bandwidth memory, DRAM "
                "dies stacked beside the GPU on the same package) at about "
                "7.1 TB/s, roughly eighteen times the LPDDR5X's bandwidth. "
                "It holds the parts of the model read on every token, plus "
                "the KV cache (the running memory of the conversation). It is "
                "drawn smaller than the LPDDR5X because it is smaller: the "
                "fast memory is the scarce one, which is why placement is "
                "the performance question on this machine."
            ),
        ),
        DeskRegion(
            id="grace-cpu", kind="cpu", label="Grace CPU · 72 cores",
            x=6, y=22, w=40, h=14,
            description=(
                "The NVIDIA Grace CPU: 72 Arm Neoverse V2 cores. It boots the "
                "operating system, runs the developer tools, reads the model "
                "from disk into memory, and drives the PCIe devices. Once "
                "tokens are flowing its cores are mostly idle while its "
                "memory keeps working: the GPU is reading the LPDDR5X "
                "through the CPU's memory controllers without asking the "
                "cores for anything."
            ),
        ),
        DeskRegion(
            id="nvlink-c2c", kind="c2c", label="NVLink-C2C · 900 GB/s",
            x=48, y=22, w=10, h=14,
            description=(
                "NVLink chip-to-chip: the link between the Grace CPU and the "
                "Blackwell Ultra GPU, 900 GB/s and cache-coherent. Coherent "
                "means a cache line written on one side is seen correctly on "
                "the other without software flushing or copying anything. "
                "This link, not raw speed, is what turns two memories into "
                "one address space. It sits between the two chips in the "
                "drawing; PCIe does not."
            ),
        ),
        DeskRegion(
            id="blackwell-gpu", kind="gpu", label="Blackwell Ultra GPU",
            x=60, y=22, w=34, h=14,
            description=(
                "The Blackwell Ultra GPU, with fifth-generation Tensor Cores "
                "and 4-bit floating-point (NVFP4) support; Dell quotes up to "
                "20 petaFLOPS of FP4 AI compute for the machine. It is not a "
                "PCIe card: it shares a package-level link with the CPU, so "
                "it reads weights in the LPDDR5X with ordinary memory loads "
                "rather than waiting for them to be copied into its HBM."
            ),
        ),
        DeskRegion(
            id="pcie-lanes", kind="pcie", label="PCIe · peripherals",
            x=6, y=38, w=64, h=2,
            description=(
                "The PCIe lanes that carry the peripherals: storage, the "
                "display card, the network card. In a conventional AI "
                "workstation the GPU itself hangs off PCIe and every byte of "
                "model crosses it. Here PCIe runs below the superchip and "
                "never between its two halves; it carries the model once, "
                "from the disks, and is otherwise quiet while tokens flow. "
                "Stylized: the drawing does not claim a particular lane map."
            ),
        ),
        DeskRegion(
            id="nvme", kind="storage", label="4× NVMe · 16 TB",
            x=6, y=42, w=20, h=8,
            description=(
                "Four M.2 NVMe SSDs, 4 TB each (PCIe Gen4, self-encrypting) "
                "in the configuration Dell lists. The model lives here at "
                "rest. Reading a few hundred gigabytes off these drives is "
                "the longest stage in the trace, and coherent memory does "
                "nothing to shorten it: it removes the copy after the read, "
                "not the read."
            ),
        ),
        DeskRegion(
            id="display-gpu", kind="display", label="RTX PRO 2000 · display",
            x=28, y=42, w=18, h=8,
            description=(
                "An NVIDIA RTX PRO 2000 Blackwell card (16 GB GDDR7, 75 W) in "
                "a PCIe slot, listed in Dell's configuration for graphics and "
                "the monitors. It is the one GPU in this machine that is a "
                "PCIe card, and it is not the one doing the AI work."
            ),
        ),
        DeskRegion(
            id="supernic", kind="network", label="ConnectX-8 · 2× 400G",
            x=48, y=42, w=22, h=8,
            description=(
                "An NVIDIA ConnectX-8 SuperNIC with two QSFP112 ports at "
                "400 Gb/s (up to 800 Gb/s total), plus ordinary 10 GbE and "
                "1 GbE ports beside it. Data-center-class networking on a "
                "desk: two stations can be linked, or the machine can pull "
                "datasets from shared storage at fabric speed. It sits in "
                "the PCIe row; it is idle during the single-machine run the "
                "trace shows."
            ),
        ),
        DeskRegion(
            id="maxcool", kind="cooling", label="MaxCool liquid loop",
            x=74, y=38, w=20, h=12,
            description=(
                "Dell's MaxCool cooling: a custom liquid loop (ethylene "
                "glycol coolant, as HotHardware reported from the show floor) "
                "that carries the superchip's heat to a radiator. Dell claims "
                "it removes heat up to five times more efficiently; that is "
                "Dell's figure. The pump runs from the moment the supply "
                "energizes, before any silicon draws real power."
            ),
        ),
        DeskRegion(
            id="psu", kind="power", label="1,600 W PSU",
            x=6, y=52, w=30, h=6,
            description=(
                "A 1,600 W power supply. NVIDIA's DGX Station specification "
                "asks for a 20 A circuit, and ServeTheHome notes 1.6 kW is "
                "about what a North American 120 V outlet can sustain, which "
                "is the practical ceiling for anything called a deskside "
                "machine. The trace's wattages are illustrative and stay "
                "under this line."
            ),
        ),
    ],
    stats=[
        Stat(label="Superchip", value="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip"),
        Stat(label="CPU", value="NVIDIA Grace, 72 Arm Neoverse V2 cores"),
        Stat(label="CPU memory", value="496 GB LPDDR5X (SOCAMM, ECC), 396 GB/s"),
        Stat(label="GPU memory", value="252 GB HBM3e, 7.1 TB/s (announced as up to 288 GB)"),
        Stat(label="Coherent memory", value="748 GB over NVLink-C2C at 900 GB/s (announced as 784 GB)"),
        Stat(label="AI compute", value="Up to 20 PFLOPS FP4 (Dell's figure)"),
        Stat(label="Networking", value="ConnectX-8 SuperNIC, 2× QSFP112 400 Gb/s; 10 GbE + 1 GbE RJ45"),
        Stat(label="Storage", value="4× 4 TB M.2 NVMe (16 TB) as configured"),
        Stat(label="Power and cooling", value="1,600 W PSU (20 A circuit); Dell MaxCool liquid loop"),
        Stat(label="Software", value="Ubuntu Pro 24.04 LTS with NVIDIA AI Developer Tools"),
        Stat(label="Availability", value="Announced March 2025; shipping to select customers since March 2026"),
    ],
    photo=DESK_ILLO,
    sources=[
        SourceLink(
            label="Dell — Dell Pro Max with NVIDIA AI developer page (748 GB, 20,000 TFLOPS FP4, up to 1T parameters, MaxCool)",
            url="https://www.dell.com/en-us/learn/lp/dell-pro-max-nvidia-ai-dev",
        ),
        SourceLink(
            label="Dell — Dell Pro Max with GB300 (FCT6263) configuration and tech specs",
            url="https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromaxwithgb300fct6263",
        ),
        SourceLink(
            label="Dell newsroom — first to ship an NVIDIA GB300 desktop (March 16, 2026)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-technologies-first-to-ship-nvidia-gb300-desktop-for-autonomous-ai-agents-with-nvidia-openshell.htm",
        ),
        SourceLink(
            label="Dell newsroom — announcement at GTC (March 18, 2025; quoted 784 GB, up to 288 GB HBM3e)",
            url="https://investors.delltechnologies.com/news-releases/news-release-details/dell-technologies-accelerates-enterprise-ai-innovation-pc-data",
        ),
        SourceLink(
            label="NVIDIA — DGX Station (GB300): 252 GB HBM3e, 496 GB LPDDR5X, NVLink-C2C 900 GB/s, 1,600 W",
            url="https://www.nvidia.com/en-us/products/workstations/dgx-station/",
        ),
        SourceLink(
            label="HotHardware — Dell Pro Max GB300 hands-on (72-core Grace, ConnectX-8, 1,600 W, custom liquid loop)",
            url="https://hothardware.com/news/dell-pro-max-gb300-hands-on",
        ),
        SourceLink(
            label="ServeTheHome — DGX Station systems available (HBM3e cut from 288 GB to 252 GB; 1.6 kW)",
            url="https://www.servethehome.com/nvidia-dgx-station-systems-available-at-last-gb300-gb200-workstations-for-your-desktop/",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
# --- Flow paths (future_enhancements/11) -----------------------------------
# The GPU's reads of the weights that live in LPDDR5X: out of the CPU-side
# memory, through the NVLink-C2C link, into the GPU. One path, the same
# polyline the map already draws dashed on those steps, and its rate is the
# trace's ``c2c_gbps``: zero until the first token is computed.
from twinkit.flow import FlowPath  # noqa: E402


def _centre(region) -> tuple[float, float]:
    return (region.x + region.w / 2, region.y + region.h / 2)


def _flow_paths() -> list[FlowPath]:
    by_kind = {r.kind: r for r in ANATOMY.regions}
    mem, link, gpu = (_centre(by_kind[k]) for k in ("cpumemory", "c2c", "gpu"))
    return [
        FlowPath(
            id="c2c-loads",
            kind="data",
            label="GPU reads of weights held in LPDDR5X, over NVLink-C2C",
            points=[mem, (link[0], mem[1]), link, gpu],
            rate_field="c2c_gbps",
            rate_key="c2cGbps",
            unit="GB/s",
        )
    ]


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})

INFERENCE_INTRO_TITLE = L(
    novice="What happens when this workstation runs a model bigger than its AI chip's memory",
    plain="Running a model bigger than the GPU's memory, with nothing copied",
    standard="One coherent memory: a model larger than HBM, mapped once",
    technical="GB300 desktop: power-on, map into 748 GB coherent, prefill, decode",
    expert="GB300 desktop inference trace",
)

INFERENCE_INTRO = L(
    novice=(
        "Switch the machine on and its two memories wake up together: a big, "
        "slower one beside the ordinary processor and a small, very fast one "
        "beside the AI chip. A fast link between the two chips lets them act "
        "as one space. Then an AI model far too large for the fast memory "
        "alone is read from the disks, once, and laid out across both. The "
        "AI chip starts answering without anything being copied from one "
        "memory to the other. Watch the counter for copied gigabytes: it "
        "never leaves zero. Watch the speed too, because the parts of the "
        "model kept in the slower memory are what set the pace."
    ),
    plain=(
        "Power on, and firmware trains both memories and the NVLink-C2C link "
        "between the chips, producing one 748 GB coherent space. The "
        "operating system boots, then a model of about 480 GB (illustrative), "
        "nearly twice the GPU's 252 GB of HBM, is read from the NVMe drives "
        "once and placed across both pools. The GPU then runs it, reading "
        "the LPDDR5X share directly over the link. The explicit-copy counter "
        "stays at zero throughout. Play the trace and watch each stage light "
        "the part of the machine doing the work."
    ),
    standard=(
        "Power on, and firmware trains the LPDDR5X, the HBM3e and the "
        "NVLink-C2C link between them: from that step on the GPU can address "
        "748 GB. The OS boots from NVMe. Then an illustrative ~480 GB model, "
        "nearly twice the HBM, is mapped once into the unified space, hot "
        "layers in HBM and cold experts in LPDDR5X, and runs with no explicit "
        "host-to-device copy: explicitCopiesGb stays at zero on every step. "
        "What coherence does not change is physics. The LPDDR5X share is "
        "read over the C2C link at LPDDR5X speed, and it, not the HBM, sets "
        "the token rate. Play the trace and watch each stage light the "
        "hardware it runs on."
    ),
    technical=(
        "Firmware trains both pools and C2C (coherentMemoryGb 0 to 748), the "
        "OS boots from NVMe, a ~480 GB model is mapped across HBM (220 GB) and "
        "LPDDR5X (260 GB) in the longest stage, prefill peaks power, decode "
        "streams tokens with the LPDDR5X share read over C2C. "
        "explicitCopiesGb = 0 throughout; storage is read once; PCIe is idle "
        "during generation."
    ),
    expert=(
        "Train pools + C2C, boot, map 480 GB across 748 GB coherent, prefill, "
        "decode. Zero H2D copies; LPDDR5X share bounds tok/s."
    ),
)
