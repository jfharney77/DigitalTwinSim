"""Pair-anatomy data: two Dell Pro Max with GB10 units and the cable between them.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map, not a photograph of the boards — favor a correct mental model
over millimetres (project scope guardrail).

Read it left to right. Two identical boxes, mirror images of each other:
each has one 128 GB memory pool spanning its own CPU and GPU, one NVMe
drive, one ConnectX-7 at its inner edge, and its own power adapter. Between
the boxes there is exactly one thing, the cable, running straight from one
ConnectX-7 to the other. Geometry lessons, all pinned by tests: the units
are identical twins; each memory pool stops at its own box wall and nothing
spans both boxes (two address spaces, unlike the GB300 twin's one band); the
cable is the only region in the gap, so there is nowhere a switch could be;
and the cable is drawn thin, in proportion to how little it carries beside a
memory pool's bandwidth.
"""

from __future__ import annotations

from .leveling import L
from .models import PairAnatomy, Photo, SourceLink, Stat, UnitRegion

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell or NVIDIA product image — with an honest credit line.
PAIR_ILLO = Photo(
    url="/gb10-pair.svg",
    caption=(
        "Two GB10 units, schematically: one 128 GB pool in each box, one "
        "cable between the ConnectX-7 ports, and no switch."
    ),
    credit="Schematic illustration by this project — not a Dell or NVIDIA product image",
)

# Published figures (NVIDIA's DGX Spark page; Dell's configuration page).
UNIT_MEMORY_GB = 128
MEMORY_BW_GBPS = 273      # LPDDR5X bandwidth, GB/s (NVIDIA's figure)
PORT_GBPS = 200           # each QSFP port, Gb/s (NVIDIA's stacking guide)
PORT_GBYTES_PER_S = PORT_GBPS / 8  # 25 GB/s at the nominal wire rate


def _unit(suffix: str, mirror: bool) -> list[UnitRegion]:
    """One unit's regions. The second unit is the first, mirrored about the
    centre line, so the two ConnectX-7 cards face each other across the gap."""
    name = "First unit" if suffix == "a" else "Second unit"

    def x(left: float, w: float) -> float:
        return 100 - left - w if mirror else left

    return [
        UnitRegion(
            id=f"memory-{suffix}", kind="memory",
            label="LPDDR5X · 128 GB · one pool",
            x=x(4, 40), y=4, w=40, h=12,
            description=L(
                standard=(
                    f"{name}: 128 GB of LPDDR5X (low-power DDR5X memory, soldered "
                    "to the board) at about 273 GB/s, NVIDIA's figure. NVIDIA "
                    "calls it coherent unified system memory: the CPU and the "
                    "GPU share this one pool, so inside a box there is no "
                    "separate graphics memory and nothing to copy between the "
                    "two processors. It is drawn spanning both of them for that "
                    "reason, and it stops at the box wall for an equally "
                    "important one: the other unit's memory is a different pool "
                    "with its own addresses. A program in this box cannot "
                    "dereference a byte in that one."
                ),
                novice=(
                    f"{name}: 128 GB of LPDDR5X memory. This is a low-power kind of "
                    "memory that is soldered to the board, so it cannot be added to "
                    "later. It can deliver about 273 GB of data every second, by "
                    "NVIDIA's figure. NVIDIA calls it coherent unified system "
                    "memory. That means the main processor (CPU) and the graphics "
                    "processor (GPU) share this one pool. Inside a box there is no "
                    "separate memory for graphics, and nothing has to be copied "
                    "from one processor to the other. That is why the memory is "
                    "drawn stretching across both of them. It is also drawn "
                    "stopping at the wall of the box, and that matters just as "
                    "much. The other unit's memory is a separate pool with its own "
                    "numbering. A program running in this box cannot simply reach "
                    "out and read a byte that is in the other one."
                ),
                expert=(
                    f"{name}: 128 GB soldered LPDDR5X at about 273 GB/s (NVIDIA). "
                    "Coherent unified system memory: one pool for CPU and GPU, "
                    "nothing copied between them. It stops at the box wall; the "
                    "other unit's pool is a separate address space."
                ),
            ),
        ),
        UnitRegion(
            id=f"cpu-{suffix}", kind="cpu", label="Arm CPU · 20 cores",
            x=x(4, 19), y=18, w=19, h=12,
            description=L(
                standard=(
                    f"{name}: the CPU half of the NVIDIA GB10, 20 Arm cores (ten "
                    "Cortex-X925 performance cores and ten Cortex-A725 "
                    "efficiency cores). It boots DGX OS, reads models off the "
                    "drive, and runs the networking stack that feeds the "
                    "ConnectX-7. While tokens are being generated it mostly "
                    "waits."
                ),
                novice=(
                    f"{name}: the main-processor (CPU) half of the NVIDIA GB10 chip. "
                    "It has 20 cores of a design called Arm. Ten are Cortex-X925 "
                    "cores, built for speed, and ten are Cortex-A725 cores, built "
                    "to use little power. The CPU starts the operating system, DGX "
                    "OS. It reads AI models from the storage drive, and it runs the "
                    "networking software that passes data to the ConnectX-7 network "
                    "adapter. While the model is writing out its answer, the CPU "
                    "mostly has nothing to do."
                ),
                expert=(
                    f"{name}: the GB10's CPU half, 20 Arm cores (ten Cortex-X925, "
                    "ten Cortex-A725). Boots DGX OS, reads models off the drive, "
                    "runs the network stack for the ConnectX-7. Mostly idle during "
                    "decode."
                ),
            ),
        ),
        UnitRegion(
            id=f"gpu-{suffix}", kind="gpu", label="Blackwell GPU",
            x=x(25, 19), y=18, w=19, h=12,
            description=L(
                standard=(
                    f"{name}: the GPU half of the GB10, a Blackwell-generation "
                    "GPU on the same chip as the CPU. NVIDIA quotes up to 1 "
                    "petaFLOP of 4-bit (FP4) AI compute, and footnotes it as a "
                    "theoretical figure using sparsity. It has no memory of its "
                    "own; it reads weights from the shared 128 GB pool, and for "
                    "a large model the speed of that pool, not the GPU's "
                    "arithmetic, sets the token rate."
                ),
                novice=(
                    f"{name}: the graphics-processor (GPU) half of the GB10. It "
                    "belongs to NVIDIA's Blackwell generation and is on the same "
                    "chip as the main processor. NVIDIA says it can do up to 1 "
                    "petaFLOP, a million billion calculations a second, of AI work "
                    "on numbers stored in 4 bits (FP4). A footnote says the figure "
                    "is theoretical and relies on skipping values that are zero. "
                    "The GPU has no memory of its own. It reads the model's weights "
                    "from the shared 128 GB pool. For a large model, how fast the "
                    "model answers is set by how fast that memory can be read, not "
                    "by how fast the GPU can calculate."
                ),
                expert=(
                    f"{name}: the GB10's Blackwell-generation GPU, on the same die "
                    "as the CPU. Up to 1 petaFLOP FP4 per NVIDIA, footnoted as "
                    "theoretical with sparsity. No memory of its own; for large "
                    "models pool bandwidth sets the token rate."
                ),
            ),
        ),
        UnitRegion(
            id=f"nvme-{suffix}", kind="storage", label="NVMe SSD",
            x=x(4, 14), y=34, w=14, h=8,
            description=L(
                standard=(
                    f"{name}: one M.2 NVMe SSD on PCIe Gen4. Dell lists 1 TB, "
                    "2 TB and a 4 TB self-encrypting drive. Models live here at "
                    "rest. In the trace the model file sits on the first unit's "
                    "drive and the second unit's half is pushed to it over the "
                    "cable; that is this twin's reading of one common runtime, "
                    "not the only way to do it."
                ),
                novice=(
                    f"{name}: one solid-state storage drive. It is a small M.2 card "
                    "that connects by NVMe over PCIe Gen4, a fast internal link. "
                    "Dell lists drives of 1 TB and 2 TB, and a 4 TB drive that "
                    "encrypts everything stored on it. AI models are kept here when "
                    "they are not running. In the trace, the model's file is on the "
                    "first unit's drive, and the second unit's half of the model is "
                    "sent to it over the cable. That is how this twin understands "
                    "one commonly used piece of software to work. It is not the "
                    "only way to do it."
                ),
                expert=(
                    f"{name}: one M.2 NVMe SSD on PCIe Gen4; Dell lists 1 TB, 2 TB "
                    "and a 4 TB SED. In the trace the file sits on the first unit "
                    "and the second unit's half is pushed over the cable, one "
                    "runtime's behaviour as this twin reads it."
                ),
            ),
        ),
        UnitRegion(
            id=f"nic-{suffix}", kind="nic", label="ConnectX-7",
            x=x(30, 14), y=34, w=14, h=8,
            description=L(
                standard=(
                    f"{name}: an NVIDIA ConnectX-7 network adapter with two QSFP "
                    "ports, each up to 200 Gb/s, Ethernet only (NVIDIA's "
                    "stacking guide). Dell's configuration page says one port is "
                    "required to connect to another unit. NVIDIA documents that "
                    "the adapter reaches the GB10 over two PCIe Gen5 x4 links, "
                    "which is why one community measurement found about 14 GB/s "
                    "per port, somewhat under the 25 GB/s the wire rate implies. "
                    "It supports RDMA (remote direct memory access: the adapter "
                    "writes into the other machine's memory without that "
                    "machine's operating system copying the data). The unit "
                    "also has a 10 GbE RJ-45 port and Wi-Fi 7 for ordinary "
                    "networking; they are not drawn."
                ),
                novice=(
                    f"{name}: an NVIDIA ConnectX-7 network adapter. It has two "
                    "sockets of a type called QSFP. Each can carry up to 200 "
                    "gigabits a second, and they carry Ethernet only, according to "
                    "NVIDIA's guide to connecting units. Dell's configuration page "
                    "says one of the ports is needed to connect to another unit. "
                    "NVIDIA's documents say the adapter is joined to the GB10 chip "
                    "by two PCIe Gen5 x4 links, the internal wiring between them. "
                    "That explains why one measurement by a member of the user "
                    "community found about 14 GB a second on each port, somewhat "
                    "less than the 25 GB a second that the port's rated speed works "
                    "out to. The adapter supports RDMA, remote direct memory "
                    "access. With RDMA the adapter writes data straight into the "
                    "other machine's memory, and that machine's operating system "
                    "does not have to copy it. The unit also has an ordinary "
                    "10-gigabit network socket and Wi-Fi 7 for everyday networking. "
                    "They are not drawn."
                ),
                expert=(
                    f"{name}: NVIDIA ConnectX-7, two QSFP ports at up to 200 Gb/s, "
                    "Ethernet only; one is required for pairing (Dell). Two PCIe "
                    "Gen5 x4 links to the GB10, hence a community-measured 14 GB/s "
                    "per port against a nominal 25. RDMA capable. 10 GbE RJ-45 and "
                    "Wi-Fi 7 are not drawn."
                ),
            ),
        ),
        UnitRegion(
            id=f"power-{suffix}", kind="power", label="280 W USB-C adapter",
            x=x(4, 20), y=46, w=20, h=6,
            description=L(
                standard=(
                    f"{name}: Dell's 280 W USB-C power adapter (NVIDIA's own DGX "
                    "Spark ships with a 240 W one). NVIDIA gives the GB10's "
                    "thermal design power as 140 W for CPU and GPU together. "
                    "Each unit has its own adapter and its own wall socket; "
                    "power is not shared across the cable."
                ),
                novice=(
                    f"{name}: Dell's 280 W power adapter, which plugs in through a "
                    "USB-C connector like a large laptop charger. NVIDIA's own "
                    "version of the machine, the DGX Spark, comes with a 240 W "
                    "adapter. NVIDIA says the GB10 chip is designed to give off up "
                    "to 140 W of heat, counting its main processor and its graphics "
                    "processor together. Each unit has its own adapter and needs "
                    "its own wall socket. The cable between the units carries data "
                    "only, and no power."
                ),
                expert=(
                    f"{name}: Dell's 280 W USB-C adapter (DGX Spark: 240 W). GB10 "
                    "TDP is 140 W for CPU and GPU together (NVIDIA). One adapter "
                    "and one socket per unit; no power crosses the cable."
                ),
            ),
        ),
    ]


ANATOMY = PairAnatomy(
    id="promax-gb10-pair",
    name="Dell Pro Max with GB10 · two units, one cable",
    vendor="Dell Technologies + NVIDIA",
    form_factor="150 × 150 × 51 mm per unit, from 1.31 kg (Dell's figures)",
    generation="NVIDIA GB10 (Dell's build of NVIDIA DGX Spark, model FCM1253)",
    year=2025,
    width=100,
    height=56,
    overview=L(
        novice=(
            "This is a small computer, about the size of a thick paperback, "
            "built to run AI models on a desk. Inside is one chip that holds "
            "both an ordinary processor (the CPU) and an AI processor (the "
            "GPU), and both share one bank of memory: 128 gigabytes, several "
            "times what a good laptop has. A model has to fit in memory to "
            "run, so 128 gigabytes is the limit for one box. The interesting "
            "part is what happens when a model is too big. You buy a second "
            "box, put it beside the first, and join them with one short, "
            "thick cable plugged straight from one to the other. There is no "
            "network switch in between. Software then cuts the model in two "
            "and puts half in each box. Dell says the pair acts as a single "
            "machine for models twice as large. The honest catch is that the "
            "two memories do not become one: every word the model produces "
            "has to make a trip across the cable and back, the two boxes "
            "take turns instead of working at once, and a bigger model is "
            "slower to begin with. So the pair runs something a single box "
            "cannot run at all, and runs it more slowly than a single box "
            "runs a model that fits."
        ),
        plain=(
            "The Dell Pro Max with GB10 is Dell's build of NVIDIA DGX Spark: "
            "a 150 mm desktop box on the NVIDIA GB10 chip, which puts a "
            "20-core Arm CPU and a Blackwell GPU on one piece of silicon "
            "sharing 128 GB of LPDDR5X memory. One pool, used by both "
            "processors, is what lets a single box hold models that no "
            "ordinary graphics card can. When a model is larger than one "
            "pool, two units are joined directly, port to port, with one "
            "QSFP cable between their ConnectX-7 network adapters at up to "
            "200 Gb/s, and no switch. Dell describes the result as a single "
            "node and quotes models up to 200 billion parameters on one "
            "unit and 400 billion on two. Those are Dell's claims, and they "
            "work out at about 4 bits per weight. The cost: the two pools "
            "stay separate, the model is split by software, and each token "
            "passes through one box, across the cable, and through the "
            "other, so the boxes take turns."
        ),
        standard=(
            "The Dell Pro Max with GB10 (model FCM1253) is Dell's build of "
            "NVIDIA DGX Spark: a 150 mm box on the NVIDIA GB10 "
            "system-on-chip, a 20-core Arm CPU (ten Cortex-X925, ten "
            "Cortex-A725) and a Blackwell GPU sharing 128 GB of LPDDR5X at "
            "about 273 GB/s, with an NVMe drive, a ConnectX-7 adapter with "
            "two 200 Gb/s QSFP ports, DGX OS and a 280 W USB-C adapter. The "
            "idea this twin draws: two boxes on one cable become one node. "
            "A model that does not fit in 128 GB is split across two units "
            "joined port to port by a single direct-attach cable, with no "
            "switch on the path; Dell says one unit handles models up to "
            "200 billion parameters and two linked units 400 billion (Dell's "
            "claims, which hold at roughly 4-bit weights). The honest cost "
            "is the contrast with the Pro Max with GB300 twin, where two "
            "memories form one coherent address space. Here they do not: "
            "the pair is two address spaces and software splits the model "
            "by layer. Every token's activations cross the cable and the "
            "result comes back, the boxes work in turn rather than at once, "
            "and the larger model reads more memory per token. The cable "
            "itself turns out to be nearly idle; memory bandwidth sets the "
            "pace. Dell has sold the unit since October 2025, and its US "
            "store page now titles it Dell Pro Precision with GB10."
        ),
        technical=(
            "Dell Pro Max with GB10 (FCM1253, DGX Spark class): GB10 SoC, "
            "20 Arm cores + Blackwell GPU, 128 GB LPDDR5X unified at "
            "273 GB/s, ConnectX-7 with 2 × QSFP at 200 Gb/s (two PCIe Gen5 "
            "x4 links to the SoC), DGX OS 7, 280 W USB-C. Pairing is a "
            "direct QSFP cable, Ethernet with RDMA, no switch; NVIDIA "
            "documents up to three units cabled directly and four through a "
            "switch. Asserted: switchesBetweenUnits = 0 on every step; "
            "memoryPoolGb 128 → 256 exactly when the link is up; "
            "addressSpaces 1 → 2 and never 1 again; the 141 GB model is "
            "refused by one unit and resident across two; half of it "
            "crosses the cable once (the longest stage); decode is "
            "sequential across the split, so the pair's rate is below the "
            "single-box rate for a fitting model and no higher than the "
            "same model in one hypothetical pool. Per-token cable traffic "
            "is tens of kB; the link sits near 0.002% utilization in decode."
        ),
        expert=(
            "Two GB10 units (128 GB unified LPDDR5X each, 273 GB/s) on one "
            "direct QSFP cable at 200 Gb/s, no switch. 256 GB pooled, two "
            "address spaces, layer split. Sequential decode: memory-bound, "
            "cable near idle, slower per token than a model that fits one "
            "box. 200B/400B are Dell's claims at ~4-bit."
        ),
    ),
    regions=[
        *_unit("a", mirror=False),
        UnitRegion(
            id="cable", kind="cable", label="QSFP cable · 200 Gb/s · direct",
            x=44, y=37.5, w=12, h=1,
            description=L(
                standard=(
                    "One passive direct-attach copper cable, QSFP to QSFP, from "
                    "a ConnectX-7 port on the first unit to the same port on "
                    "the second. NVIDIA's approved cables are 400 to 500 mm "
                    "long, and Dell sells a 50 cm one as an option. Each port "
                    "is capped at 200 Gb/s, so a faster cable buys nothing. "
                    "There is no switch, router or other device on this path: "
                    "the cable is the whole network between the two boxes. It "
                    "is drawn as the thinnest thing on the map on purpose. At "
                    "200 Gb/s it moves about 25 GB/s, less than a tenth of "
                    "what either memory pool delivers to its own GPU, and the "
                    "trace shows the pair works anyway because very little "
                    "has to cross per token."
                ),
                novice=(
                    "One copper cable with a QSFP plug on each end. It runs from a "
                    "port on the first unit's ConnectX-7 network adapter to the "
                    "same port on the second unit's. It is passive, which means it "
                    "has no electronics of its own to boost the signal. The cables "
                    "NVIDIA approves are 400 to 500 mm long, and Dell sells one of "
                    "50 cm as an option. Each port is limited to 200 gigabits a "
                    "second, so a cable rated for more gains nothing. There is no "
                    "switch, no router and no other device along the way. The cable "
                    "is the entire network between the two boxes. It is drawn as "
                    "the thinnest thing on the map on purpose. At 200 gigabits a "
                    "second it moves about 25 GB a second. That is less than a "
                    "tenth of what either unit's memory delivers to its own "
                    "graphics processor. The trace shows that the pair works all "
                    "the same, because very little data has to cross the cable for "
                    "each token, each small piece of text the model writes."
                ),
                expert=(
                    "One passive QSFP DAC, ConnectX-7 to ConnectX-7; NVIDIA "
                    "approves 400-500 mm cables and Dell sells 50 cm. Ports cap at "
                    "200 Gb/s. No switch or router: the cable is the network. About "
                    "25 GB/s, under a tenth of either pool's bandwidth, and enough "
                    "because little crosses per token."
                ),
            ),
        ),
        *_unit("b", mirror=True),
    ],
    stats=[
        Stat(label="Chip", value="NVIDIA GB10: 20-core Arm CPU (10 Cortex-X925 + 10 Cortex-A725) + Blackwell GPU"),
        Stat(label="Memory per unit", value="128 GB LPDDR5X, shared by CPU and GPU, 273 GB/s (NVIDIA's figure); a 64 GB option exists"),
        Stat(label="Pair", value="256 GB pooled across two address spaces"),
        Stat(label="Link", value="ConnectX-7, 2× QSFP at up to 200 Gb/s each; one port and one cable join two units"),
        Stat(label="Switches between the two units", value="0"),
        Stat(label="Model size", value="Up to 200B parameters on one unit, 400B on two (Dell's claims; about 4 bits per weight)"),
        Stat(label="AI compute", value="Up to 1 PFLOP FP4, theoretical, with sparsity (NVIDIA's footnote)"),
        Stat(label="Storage", value="1, 2 or 4 TB M.2 NVMe (PCIe Gen4)"),
        Stat(label="Power", value="280 W USB-C adapter per unit; GB10 TDP 140 W (NVIDIA)"),
        Stat(label="Software", value="NVIDIA DGX OS 7 (Ubuntu-based)"),
        Stat(label="Availability", value="On sale since October 2025; Dell's US store now titles it Dell Pro Precision with GB10"),
    ],
    photo=PAIR_ILLO,
    sources=[
        SourceLink(
            label="Dell — FCM1253 configuration page (128 GB LPDDR5X, ConnectX-7 2× 200G QSFP \"1 required to connect to another\", 280 W USB-C, DGX OS 7; now titled Dell Pro Precision with GB10)",
            url="https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-with-gb10/spd/dell-pro-max-fcm1253-micro",
        ),
        SourceLink(
            label="Dell blog — How Dell Pro Max with GB10 transforms AI development (October 14, 2025; 200B on one unit, two units \"a single node\" for 400B)",
            url="https://www.dell.com/en-us/blog/how-dell-pro-max-with-gb10-transforms-ai-development",
        ),
        SourceLink(
            label="NVIDIA — DGX Spark (20-core Arm, 273 GB/s, 140 W TDP, 1 PFLOP FP4 footnote, 2× 128 GB up to 400B)",
            url="https://www.nvidia.com/en-us/products/workstations/dgx-spark/",
        ),
        SourceLink(
            label="NVIDIA docs — Spark Stacking (QSFP ports capped at 200 Gb/s, Ethernet only, approved cables, two PCIe Gen5 x4 links, three direct or four through a switch)",
            url="https://docs.nvidia.com/dgx/dgx-spark/spark-clustering.html",
        ),
        SourceLink(
            label="NVIDIA — Connect Two Sparks playbook overview (direct QSFP link, RDMA, larger models span nodes)",
            url="https://build.nvidia.com/spark/connect-two-sparks/overview.md",
        ),
        SourceLink(
            label="StorageReview — Dell Pro Max with GB10 review (273 GB/s, ports, 280 W adapter, measured GPU power, single-unit token rates)",
            url="https://www.storagereview.com/review/dell-pro-max-with-gb10-review",
        ),
        SourceLink(
            label="llama_cpp_ex — DGX Spark runbook (community measurements: one node vs two, per-port throughput, a 142 GB model that only runs on two)",
            url="https://llama-cpp-ex.hexdocs.pm/dgx-spark.md",
        ),
        SourceLink(
            label="IT Brief — Dell unveils Pro Max with GB10 (October 14, 2025; launch coverage)",
            url="https://itbrief.co.uk/story/dell-unveils-pro-max-with-gb10-for-on-site-large-scale-ai-work",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
PAIR_INTRO_TITLE = L(
    novice="What happens when an AI model is too big for one small box, and you add a second",
    plain="A model too big for one box, split across two joined by one cable",
    standard="Two boxes on one cable become one node",
    technical="GB10 pair: fit check against 128 GB, direct 200 Gb/s link, layer split, sequential decode",
    expert="GB10 two-unit trace",
)

PAIR_INTRO = L(
    novice=(
        "One small box is switched on and runs an AI model that fits in its "
        "memory, answering quickly. Then someone asks for a much bigger "
        "model, and the box says no: it does not fit. So a second, identical "
        "box is set beside the first and the two are joined by one cable, "
        "plugged straight from one into the other with nothing in between. "
        "The big model is cut in half, one half in each box, and now it "
        "runs. Watch three numbers. The count of network switches between "
        "the boxes never leaves zero. The memory available goes from 128 to "
        "256 gigabytes at the moment the cable comes alive. And the speed "
        "of the answers is lower for the big model than for the small one, "
        "which is the price."
    ),
    plain=(
        "One unit powers on, boots DGX OS and runs a model that fits in its "
        "128 GB pool. A larger model, about 141 GB, is checked against that "
        "pool and refused. A second unit is cabled to the first, ConnectX-7 "
        "port to ConnectX-7 port, and when the link trains the memory a "
        "model can use goes from 128 GB to 256 GB. The model is split, half "
        "of it crosses the cable once, and tokens flow. The switch counter "
        "stays at zero throughout. The token rate for the split model is "
        "lower than for the model that fitted, and the trace computes why."
    ),
    standard=(
        "One unit boots and runs an illustrative 60 GB model from its single "
        "128 GB pool. An illustrative 141 GB model is then checked against "
        "that pool and refused, by arithmetic the engine actually performs. "
        "A second unit is cabled port to port; when the 200 Gb/s link trains, "
        "memoryPoolGb goes from 128 to 256 while addressSpaces goes from 1 "
        "to 2, and switchesBetweenUnits stays at zero. The model is split by "
        "layer, half of it crosses the cable once, and decode runs through "
        "both boxes in turn. The pair runs a model one box cannot, slower "
        "per token than the model that fitted: more memory is read per "
        "token, the boxes do not work in parallel, and each token pays two "
        "cable crossings. Play the trace and watch each stage light the "
        "hardware it uses."
    ),
    technical=(
        "Boot one unit (pool 128 GB, one address space), run a 60 GB model, "
        "refuse a 141 GB one (141 + reserve > 128), cable and boot a second "
        "unit, train the direct link (pool 256 GB, two address spaces, zero "
        "switches), split 71/70 with 70 GB crossing the cable once, then "
        "prefill and sequential decode. Token rates come from bytes read "
        "per token over 273 GB/s plus two crossings per token."
    ),
    expert=(
        "One unit: 60 GB fits, 141 GB refused. Add a unit on a direct "
        "200 Gb/s cable: 256 GB pooled, two address spaces, layer split, "
        "sequential decode, zero switches."
    ),
)
