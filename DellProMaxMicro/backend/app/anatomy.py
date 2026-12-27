"""The Pro Max Micro, its adapter and what it feeds, annotated.

Regions in a 100 x 64 space, a stylised side elevation: a mental model, not
a board layout. Each region carries a ``zone``. Outside: the wall, the
adapter and the devices the ports charge. Inside the 2.91-litre chassis:
the front intake and the rear exhaust that both chips share, the processor
and its cooler, the card in its slot, memory, two M.2 slots, the board and
the DC-in jack. No adapter region is in the chassis zone, and the engine
counts that rather than declaring it.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat

DELL_URL = "https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-micro-desktop/spd/dell-pro-max-fcm2250-micro"

SOURCES = [
    SourceLink(label="Dell US: Dell Pro Max Micro Desktop (FCM2250) product page", url=DELL_URL),
    SourceLink(
        label="Intel: Core Ultra 5 processor 235 specifications",
        url="https://www.intel.com/content/www/us/en/products/sku/241674/intel-core-ultra-5-processor-235-24m-cache-up-to-5-00-ghz/specifications.html",
    ),
    SourceLink(
        label="NVIDIA: RTX PRO 4000 Blackwell SFF Edition",
        url="https://www.nvidia.com/en-au/products/workstations/professional-desktop-gpus/rtx-pro-4000-sff/",
    ),
]

ANATOMY = DeskAnatomy(
    id="pro-max-micro",
    name="Dell Pro Max Micro · two chips, one brick",
    vendor="Dell Technologies",
    form_factor="Micro desktop workstation, 206 x 79.3 x 178 mm (2.91 L), 2.34 to 2.54 kg",
    generation="FCM2250, Intel Core Ultra 200S, optional NVIDIA RTX PRO Blackwell",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is the Dell Pro Max Micro, a full workstation in a box under three litres, "
            "small enough to sit behind a monitor. It can hold a desktop processor and a "
            "graphics card for design and rendering work. There is no power supply inside "
            "it: all its electricity comes from one brick on the desk, rated at 280 watts "
            "(a 180-watt brick is an option). The graphics card can use 70 watts and the "
            "processor can sprint well past its normal 65. When both want everything at "
            "once, they are sharing one brick and one small breath of air, and the twin "
            "shows which one gives way."
        ),
        plain=(
            "A 2.91-litre workstation with a desktop Core Ultra 200S processor and, as an "
            "option, a 70 W NVIDIA RTX PRO workstation card. Its only power supply is an "
            "external adapter: 280 W by default, 180 W as an option. The processor's 65 W "
            "base power can burst to 121 W, so both chips can ask for more than the brick "
            "gives at the same moment, and both blow their heat into the same small box."
        ),
        standard=(
            "The Dell Pro Max Micro (FCM2250): a desktop Core Ultra 200S processor (65 W "
            "base parts), up to 96 GB of DDR5 on CSoDIMMs, two M.2 2280 slots, and up to an "
            "NVIDIA RTX PRO 4000 Blackwell SFF card at 70 W, in 206 x 79.3 x 178 mm. It runs "
            "from one external adapter, 280 W or 180 W, with no supply inside. Two chips, one "
            "brick, one breath of air: the processor bursts to 121 W (Intel) while the card "
            "holds 70 W, and both exhaust into the same 2.91 litres. The twin shows which one "
            "gives way, by heat or by the ledger, under each adapter."
        ),
        technical=(
            "FCM2250: Core Ultra 5 235 (65 W PBP, 121 W MTP), RTX PRO 4000 SFF (70 W), "
            "280 W or 180 W 7.4 mm adapter, 2.91 L. Six-load ledger against the adapter, a "
            "labelled sharing rule (cpu-first, gpu-first, proportional), and a two-node "
            "shared-air model with an estimated mixing coefficient."
        ),
        expert="2.91 L, 65/121 W CPU + 70 W GPU on 280 or 180 W; sharing rule assumed; shared air.",
    ),
    regions=[
        DeskRegion(
            id="mains", kind="mains", label="Wall outlet", zone="outside", x=2, y=3, w=22, h=8,
            description="AC from the wall. Nothing inside the chassis ever sees it.",
        ),
        DeskRegion(
            id="adapter", kind="adapter", label="Adapter · 280 W or 180 W", zone="outside", x=2, y=15, w=22, h=16,
            description=(
                "The external adapter, the machine's only AC-to-DC conversion. Dell's page "
                "lists a 280 W 7.4 mm adapter as the default and a 180 W 7.4 mm, 19.5 V "
                "adapter as an option. Its rating is the budget for all six loads."
            ),
        ),
        DeskRegion(
            id="devices", kind="peripheral", label="Devices charging", zone="outside", x=2, y=44, w=22, h=14,
            description=(
                "Whatever the ports feed. In the ports-loaded run a laptop and a phone charge "
                "from the front 20 Gbps Type-C and the PowerShare port (27 W in all, "
                "illustrative: Dell does not publish per-port power for this model)."
            ),
        ),
        DeskRegion(
            id="intake", kind="cooling", label="Front intake", zone="chassis", x=30, y=3, w=6, h=58,
            description=(
                "One intake for both chips. Dell's page does not describe the cooling; the "
                "twin's drawing of a shared intake and exhaust is its own model."
            ),
        ),
        DeskRegion(
            id="usb-front", kind="usb", label="Front USB-C 20 Gbps · PowerShare", zone="chassis", x=38, y=3, w=44, h=7,
            description=(
                "Front: one USB 20 Gbps Type-C, two 10 Gbps ports (one PowerShare) and a "
                "headset jack (Dell). What these ports hand on is a line in the ledger."
            ),
        ),
        DeskRegion(
            id="cpu", kind="cpu", label="Core Ultra 5 235 + cooler", zone="chassis", x=38, y=13, w=26, h=19,
            description=(
                "Intel Core Ultra 5 235: 65 W processor base power, 121 W maximum turbo power, "
                "105 °C maximum operating temperature (Intel). The twin holds PL2 for 28 s, an "
                "estimate; Dell does not publish this chassis's limits. Its cooler breathes air "
                "the card has already warmed by an estimated 20% of the card's exhaust rise."
            ),
        ),
        DeskRegion(
            id="memory", kind="memory", label="2 x DDR5 CSoDIMM", zone="chassis", x=66, y=13, w=16, h=8,
            description="Up to 96 GB (2 x 48 GB DDR5-6400 CSoDIMM) is the largest option listed (Dell). 6 W, estimated.",
        ),
        DeskRegion(
            id="storage-a", kind="storage", label="M.2 Gen4", zone="chassis", x=66, y=23, w=16, h=4,
            description="One M.2 2280 Gen4 NVMe slot (Dell). The pair draws 8 W, estimated.",
        ),
        DeskRegion(
            id="storage-b", kind="storage", label="M.2 Gen5", zone="chassis", x=66, y=28, w=16, h=4,
            description="One M.2 2280 Gen5 NVMe slot, up to 4 TB SED (Dell).",
        ),
        DeskRegion(
            id="gpu", kind="gpu", label="RTX PRO 4000 SFF · 70 W", zone="chassis", x=38, y=35, w=44, h=13,
            description=(
                "NVIDIA RTX PRO 4000 Blackwell SFF Edition, 24 GB GDDR7, 70 W (Dell and NVIDIA), "
                "dual-slot, active cooling (NVIDIA). In a PCIe Gen4 slot; Dell lists '2 x PCIe "
                "Gen4 x8 slots (x8 and x1 electrically)' and the twin does not model slot power."
            ),
        ),
        DeskRegion(
            id="regulator", kind="regulator", label="Board, regulators, NIC", zone="chassis", x=38, y=51, w=30, h=10,
            description="The board, regulators, fans and network: 15 W in the twin, an estimate.",
        ),
        DeskRegion(
            id="dc-in", kind="dcin", label="DC in", zone="chassis", x=70, y=51, w=12, h=10,
            description="Where the adapter's DC enters. Everything the ledger counts passes here.",
        ),
        DeskRegion(
            id="exhaust", kind="cooling", label="Shared exhaust", zone="chassis", x=85, y=3, w=12, h=58,
            description="One exhaust for both chips: the card's heat and the processor's leave together.",
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Max Micro Desktop, FCM2250 (Dell US)"),
        Stat(label="Size · weight", value="206 x 79.3 x 178 mm (2.91 L computed) · 2.34 to 2.54 kg (Dell)"),
        Stat(label="Adapter", value="280 W 7.4 mm default; 180 W 7.4 mm 19.5 V option (Dell)"),
        Stat(label="Processor", value="Core Ultra 5 235 default, up to Ultra 9 285; all listed at 65 W (Dell)"),
        Stat(label="Core Ultra 5 235", value="65 W base, 121 W maximum turbo, 105 °C (Intel)"),
        Stat(label="Graphics", value="Integrated by default; up to RTX PRO 4000 Blackwell SFF, 24 GB, 70 W (Dell)"),
        Stat(label="Memory · storage", value="Up to 96 GB DDR5 CSoDIMM · one Gen4 and one Gen5 M.2 2280 (Dell)"),
        Stat(label="Price shown", value="$1,417.00 default configuration (Dell, 2026-12-10)"),
        Stat(label="Not published", value="Cooling layout, PL1/PL2 in this chassis, power sharing, which cards ship with 180 W"),
    ],
    sources=SOURCES,
)

INTRO_TITLE = L(
    novice="Two chips, one power brick, one small box of air",
    standard="Two chips, one brick, one breath of air",
    expert="Two chips, one brick",
)

INTRO = L(
    novice=(
        "Follow a ten-minute render on a tiny workstation. Pick the power brick and the "
        "rule for sharing it, and watch the processor and the graphics card ask for power "
        "at the same time. On the big brick nothing runs short; on the small one, "
        "something has to give."
    ),
    standard=(
        "One render, five stretches: idle, viewport, the processor's burst, the sustained "
        "render, done. Six loads share one adapter. On 280 W the ledger never runs over and "
        "the shared air trims the burst; on 180 W the sharing rule takes watts back, and you "
        "choose whose. The rule is the twin's assumption, not Dell's published behaviour."
    ),
    expert="Six-load ledger on 280 or 180 W; heat caps first, then a labelled sharing rule.",
)
