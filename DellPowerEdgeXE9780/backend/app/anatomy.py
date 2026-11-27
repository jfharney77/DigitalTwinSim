"""Server-map data: a PowerEdge XE9780 (8x HGX B300, air cooled), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG, plus the baseboard
wiring as ``BoardLink`` records the frontend draws as lines. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The map is a logical one, three bands stacked top to bottom, and it is not a
tracing of the chassis. The top band is the host: drives, CPU fans, the two
Xeon 6 with their memory, iDRAC10, and the four PCIe card slots a B300 build
has. The middle band is the HGX B300 GPU tray: the GPU fans, eight GPUs, the
NVLink switches, then eight ConnectX-8 SuperNICs and the eight OSFP cages
they drive. The bottom band is the twelve power supplies. Dell's pages give
the parts and their counts; where each sits inside the sheet metal, and
which face the OSFP cages come out of, is not stated in the sources this
twin opened, so the drawing does not claim it.

One geometry lesson, pinned by tests: every scale-out port sits in the GPU
tray's band, on the far side of its own SuperNIC from its own GPU, and no
PCIe slot sits in that band or on any GPU's path to its port.
"""

from __future__ import annotations

from .leveling import L
from .models import BoardLink, NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell or NVIDIA product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/xe9780-gpu-board-network.svg",
    caption=(
        "One GPU's road out, schematically: GPU, SuperNIC and OSFP cage are "
        "all on the GPU baseboard, and the host's card slots are not on the "
        "path."
    ),
    credit="Schematic illustration by this project, not a Dell or NVIDIA product image",
)

#: The GPU tray's band, in map units. Everything on the HGX baseboard is
#: drawn inside it; the host band is above and the power band below.
TRAY_Y0 = 24.0
TRAY_Y1 = 58.0
HOST_Y0 = 1.0
HOST_Y1 = 19.0

_GPU_W = 11.5
_GPU_H = 15.5
_ROW_PITCH = 4.3
_ROW_H = 3.9

_GPU_DESC = (
    "One of the eight NVIDIA Blackwell Ultra GPUs on the HGX B300 baseboard. "
    "Each is an SXM module (NVIDIA's socketed form factor for HGX boards, "
    "not a PCIe card). Dell lists each at 270 GB of HBM3E (high-bandwidth "
    "memory stacked beside the GPU die) and 1,100 W, and this chassis cools "
    "all eight with air alone. Inside the tray the GPU reaches its seven "
    "siblings through the NVLink switches; to reach GPUs in other servers "
    "it uses the ConnectX-8 SuperNIC that sits on the same board, a few "
    "centimetres away, and never a card in a host slot."
)

_NIC_DESC = (
    "One of the eight NVIDIA ConnectX-8 SuperNICs, and the reason for this "
    "twin. A SuperNIC is a network adapter built for GPU-to-GPU traffic: it "
    "does RDMA (remote direct memory access, moving data between machines "
    "without the host CPU touching it). On the previous generation this "
    "part was a card in a PCIe slot. On HGX B300, NVIDIA's reference "
    "architecture says the ConnectX-8 is integrated onto the baseboard at "
    "one per GPU, each up to 800 Gb/s. It arrives, powers on and is "
    "serviced with the GPU tray."
)

_PORT_DESC = (
    "One of the eight OSFP cages (OSFP is the pluggable optical-module "
    "format used for 400 and 800 Gb/s links). Dell's specification lists "
    "'Embedded OSFP: 8 x CX8' as the default on a B300 build. The cable to "
    "the leaf switch plugs in here, so this GPU's traffic to the rest of "
    "the cluster leaves from the GPU tray. The drawing puts the cage at the "
    "tray's edge; which face of the chassis it opens on is not stated in "
    "the sources this twin opened."
)

_SLOT_DESC = (
    "One of the four PCIe Gen5 x16 card slots a B300 build has (full "
    "height, half length, up to 150 W each, by Dell's specification). The "
    "B200 build of the same chassis lists up to twelve: these four plus "
    "eight 75 W slots. Eight slots fewer, eight on-board ports more. With "
    "GPU networking on the GPU board, what goes here is the rest: storage "
    "networking, a DPU (data processing unit) for the north-south network, "
    "or nothing."
)


def _gpu(idx: int) -> NodeRegion:
    col = (idx - 1) % 4
    row = (idx - 1) // 4
    return NodeRegion(
        id=f"gpu-g{idx}", kind="gpu", label=f"B300 GPU {idx}",
        x=10 + 12.5 * col, y=TRAY_Y0 + 18.5 * row, w=_GPU_W, h=_GPU_H,
        description=_GPU_DESC,
    )


def _row_y(idx: int) -> float:
    return round(TRAY_Y0 + _ROW_PITCH * (idx - 1), 2)


def _nic(idx: int) -> NodeRegion:
    return NodeRegion(
        id=f"supernic-g{idx}", kind="supernic", label=f"CX-8 · GPU {idx}",
        x=69, y=_row_y(idx), w=13, h=_ROW_H,
        description=_NIC_DESC,
    )


def _port(idx: int) -> NodeRegion:
    return NodeRegion(
        id=f"port-g{idx}", kind="fabricport", label=f"OSFP {idx}",
        x=86, y=_row_y(idx), w=13, h=_ROW_H,
        description=_PORT_DESC,
    )


def _slot(idx: int) -> NodeRegion:
    return NodeRegion(
        id=f"slot-{idx}", kind="slot", label=f"PCIe {idx}",
        x=70 + 7.5 * (idx - 1), y=HOST_Y0, w=6.5, h=HOST_Y1 - HOST_Y0,
        description=_SLOT_DESC,
    )


def _links() -> list[BoardLink]:
    """The baseboard wiring: each GPU to the NVLink switches (scale-up), and
    each GPU to its own SuperNIC and on to its own OSFP cage (scale-out)."""
    links: list[BoardLink] = []
    for i in range(1, 9):
        links.append(BoardLink(id=f"nvl-g{i}", kind="nvlink", a=f"gpu-g{i}", b="nvswitch"))
        links.append(BoardLink(id=f"nic-g{i}", kind="fabric", a=f"gpu-g{i}", b=f"supernic-g{i}"))
        links.append(BoardLink(id=f"osfp-g{i}", kind="fabric", a=f"supernic-g{i}", b=f"port-g{i}"))
    return links


ANATOMY = NodeAnatomy(
    id="xe9780",
    name="PowerEdge XE9780 · 8-GPU HGX B300 server, air cooled",
    vendor="Dell Technologies + NVIDIA",
    form_factor="439.5 mm tall rack server (10U class), air cooled; XE9780L is the 3 OU liquid-cooled sibling",
    generation="Dell AI Factory with NVIDIA (HGX B300, Intel Xeon 6)",
    year=2025,
    width=100,
    height=70,
    overview=L(
        novice=(
            "This is one of Dell's large AI servers. It holds eight graphics "
            "processors, the chips that do the arithmetic behind modern AI, "
            "and it is cooled only by moving air, which is why it is so tall: "
            "about 44 centimetres, the space of ten ordinary servers. The "
            "thing to notice is where its network connections are. A server "
            "like this needs one fast network connection for each AI chip, so "
            "the chips can work together with chips in other servers. In the "
            "previous generation, each of those connections was a separate "
            "card plugged into the main computer's expansion slots. Here the "
            "eight network chips are built onto the same board as the eight "
            "AI chips, and the eight cable sockets are part of that board "
            "too. No expansion slot is used for it, and the counter that "
            "tracks this reads zero from start to finish. The second thing "
            "to notice is the fans. Twenty of them move the air, and they "
            "must be turning before the AI chips are allowed any power."
        ),
        plain=(
            "The XE9780 is Dell's air-cooled eight-GPU server for NVIDIA's "
            "HGX B300 board: two Intel Xeon 6 processors host eight Blackwell "
            "Ultra GPUs in a chassis about 44 cm tall. What changed from the "
            "last generation is where the network lives. Each GPU needs its "
            "own fast network adapter to reach GPUs in other servers. Those "
            "used to be eight cards in eight PCIe slots. On HGX B300 the "
            "eight adapters, ConnectX-8 SuperNICs, are part of the GPU board, "
            "and the eight sockets for their cables come out of the GPU "
            "tray. So a B300 build has four card slots where the B200 build "
            "of the same chassis has up to twelve, and none of the four "
            "carries GPU networking. The other lesson is air: 15 GPU fans "
            "and 5 CPU fans cool eight 1,100 W GPUs, and they run before the "
            "GPUs get power."
        ),
        standard=(
            "The PowerEdge XE9780 is Dell's air-cooled 8-GPU server for the "
            "NVIDIA HGX B300 baseboard: two Intel Xeon 6 processors and eight "
            "Blackwell Ultra GPUs (Dell lists 270 GB of HBM3E and 1,100 W "
            "each) in a chassis 439.5 mm tall, a 10U rack space. Its "
            "liquid-cooled sibling, the XE9780L, carries the same baseboard "
            "in 3 OU for IR7000-class racks. The idea this twin is built "
            "around is that the network has moved onto the GPU board. In the "
            "XE9680 twin, every GPU's scale-out NIC is a separate card in a "
            "PCIe slot. On HGX B300, NVIDIA integrates eight ConnectX-8 "
            "SuperNICs onto the baseboard, one per GPU, and Dell's "
            "specification lists eight embedded OSFP cages as the default. "
            "The scale-out ports therefore come out of the GPU tray, and "
            "the count of PCIe slots spent on GPU networking is zero. Dell's "
            "own slot counts show the move: up to twelve card slots on a "
            "B200 build, four on a B300 build, eight fewer for eight ports "
            "that went on board. The costs are honest ones. The NIC is no "
            "longer a choice, and it is serviced with the GPU tray. The "
            "second lesson is that this is air cooling near its limit: 15 "
            "GPU fans and 5 CPU fans, which take a real share of the "
            "server's power and must be running before the GPUs draw any."
        ),
        technical=(
            "10U-class air-cooled chassis (439.5 mm, up to 156 kg). 2x Xeon 6 "
            "(up to 86 cores each), 32 DDR5 RDIMM (4 TB max), HGX B300 NVL8: "
            "8x Blackwell Ultra SXM6, 270 GB HBM3E and 1,100 W each per Dell "
            "(NVIDIA: 2.1 TB total, NVLink 5 at 1.8 TB/s per GPU). Scale-out "
            "is on the baseboard: 8x ConnectX-8, 1:1 with GPUs, up to "
            "800 Gb/s each per NVIDIA, on 8 embedded OSFP cages per Dell. "
            "Host slots: 4x Gen5 x16 FHHL 150 W on B300 against up to 12 on "
            "B200, plus one OCP 3.0. 15 hot-swap GPU fans, 5 cold-swap CPU "
            "fans, 12x 3,200 W Titanium PSUs. Asserted: "
            "pcieSlotsUsedForGpuNetworking equals the slot count on the "
            "drawn GPU-to-port paths, which is 0, on every step; "
            "gpuFabricPortsUp in {0, 8}; fans draw power before any GPU "
            "does; tray bring-up holds max dwell. Fan watts are illustrative."
        ),
        expert=(
            "HGX B300 NVL8, air, 439.5 mm. 8x CX-8 on the baseboard, 8 "
            "embedded OSFP; 4 host slots (B200: 12), none for GPU fabric. "
            "15 + 5 fans, 12x 3,200 W. XE9780L: 3 OU DLC."
        ),
    ),
    regions=[
        NodeRegion(
            id="nvme-bay", kind="storage", label="NVMe bay",
            x=0, y=HOST_Y0, w=8, h=HOST_Y1 - HOST_Y0,
            description=(
                "The front drive bay: up to sixteen E3.S NVMe drives or up to "
                "ten U.2 NVMe drives (Dell's specification), directly attached "
                "with no RAID controller, plus a BOSS-N1 module (Boot "
                "Optimized Storage Subsystem: two mirrored M.2 drives) for the "
                "operating system. Model weights and checkpoints stage here "
                "on their way into GPU memory; in a cluster the bulk of the "
                "data lives on external storage."
            ),
        ),
        NodeRegion(
            id="cpu-fans", kind="airflow", label="CPU fans",
            x=10, y=HOST_Y0, w=6, h=HOST_Y1 - HOST_Y0,
            description=(
                "The five CPU fans. Dell lists them as cold swap, meaning the "
                "server must be powered down to replace one. They cool the "
                "host: the two Xeon 6, 32 memory modules, drives and cards. "
                "They start with the host, before the GPU tray has power."
            ),
        ),
        NodeRegion(
            id="host-cpus", kind="compute", label="2× Xeon 6 + 32 DIMM",
            x=18, y=HOST_Y0, w=36, h=HOST_Y1 - HOST_Y0,
            description=(
                "The x86 host: two Intel Xeon 6 processors, up to 86 cores "
                "each, and 32 DDR5 RDIMM slots at up to 6,400 MT/s, 4 TB at "
                "most (Dell's specification). The host boots the operating "
                "system, stages data into GPU memory and launches work. "
                "NVIDIA's reference architecture gives the baseboard eight "
                "PCIe Gen5 x16 links to the host. GPU-to-GPU traffic does "
                "not pass through here: inside the tray it rides NVLink, and "
                "beyond the server it leaves through the on-board SuperNICs."
            ),
        ),
        NodeRegion(
            id="idrac", kind="management", label="iDRAC10",
            x=56, y=HOST_Y0, w=12, h=HOST_Y1 - HOST_Y0,
            description=(
                "The iDRAC10 (integrated Dell Remote Access Controller), the "
                "server's BMC (baseboard management controller): a small "
                "always-on computer with its own Ethernet ports that wakes on "
                "standby power, sequences the power-on, reads every "
                "temperature sensor and sets every fan speed. In an "
                "air-cooled server at this power, the fan loop it runs is "
                "what keeps the GPUs inside their limits. This repo has a "
                "whole twin about its iDRAC9 predecessor."
            ),
        ),
        *[_slot(i) for i in range(1, 5)],
        NodeRegion(
            id="gpu-fans-a", kind="airflow", label="GPU fans A",
            x=0, y=24, w=8, h=11,
            description=(
                "Five of the fifteen GPU fans, drawn as one of three banks. "
                "Dell lists all fifteen as hot swap: one can be replaced "
                "while the server runs. They push air through the heatsinks "
                "of eight 1,100 W GPUs, about 8.8 kW in one tray, and through "
                "the NVLink switches and SuperNICs that share the board."
            ),
        ),
        NodeRegion(
            id="gpu-fans-b", kind="airflow", label="GPU fans B",
            x=0, y=35.5, w=8, h=11,
            description=(
                "Five more of the fifteen GPU fans. Watch the three banks in "
                "playback: they are lit one step before the GPUs, and on "
                "every step after it. Air is the only coolant in this "
                "chassis, so airflow is a condition of the GPUs having power "
                "at all."
            ),
        ),
        NodeRegion(
            id="gpu-fans-c", kind="airflow", label="GPU fans C",
            x=0, y=47, w=8, h=11,
            description=(
                "The last five GPU fans. The fan power shown in the counters "
                "is illustrative: Dell publishes how many fans there are, not "
                "what they draw. Fan power rises with roughly the cube of "
                "speed, which is why the fan share of the server's power is "
                "largest exactly when the GPUs are busiest."
            ),
        ),
        *[_gpu(i) for i in range(1, 9)],
        NodeRegion(
            id="nvswitch", kind="nvswitch", label="NVLink switches",
            x=61, y=TRAY_Y0, w=6, h=TRAY_Y1 - TRAY_Y0,
            description=(
                "The NVLink switch chips on the HGX baseboard. NVLink is "
                "NVIDIA's GPU-to-GPU interconnect; this is its fifth "
                "generation, at 1.8 TB/s per GPU and 14.4 TB/s across the "
                "eight (NVIDIA's figures). The switches join the eight GPUs "
                "into one domain in which any GPU reaches any other at full "
                "rate. That domain is eight GPUs wide and stays that wide: "
                "the XE9680 twin is about that boundary. Everything past it "
                "goes out through the SuperNICs to the right."
            ),
        ),
        *[_nic(i) for i in range(1, 9)],
        *[_port(i) for i in range(1, 9)],
        NodeRegion(
            id="psu-a", kind="power", label="PSUs 1–6",
            x=0, y=61, w=49, h=8,
            description=(
                "Six of the twelve power supplies. Dell lists twelve 3,200 W "
                "Titanium supplies, hot swap and redundant, for 200 to 240 V "
                "AC or 240 V DC. Titanium is the highest 80 PLUS efficiency "
                "grade. This twin draws them as two banks of six, one per "
                "power feed; the six-plus-six split comes from reseller "
                "listings the twin did not open, so treat it as an "
                "assumption. One bank is 19.2 kW, more than the server's "
                "illustrative full load."
            ),
        ),
        NodeRegion(
            id="psu-b", kind="power", label="PSUs 7–12",
            x=51, y=61, w=49, h=8,
            description=(
                "The other six power supplies. If the two banks are fed from "
                "separate circuits, either can carry the server alone: the "
                "trace's peak draw stays under one bank's 19.2 kW, and a "
                "test checks that. The XE9780L has no supplies of its own; "
                "it takes DC from a rack power shelf."
            ),
        ),
    ],
    links=_links(),
    stats=[
        Stat(label="GPUs", value="8x NVIDIA HGX B300 NVL8 (Blackwell Ultra, SXM6), 270 GB and 1,100 W each (Dell)"),
        Stat(label="GPU memory", value="8 x 270 GB = 2,160 GB by Dell's figure; NVIDIA's HGX page says 2.1 TB; NVIDIA's reference architecture says 288 GB per GPU"),
        Stat(label="Scale-up", value="NVLink 5 through on-board switches: 1.8 TB/s per GPU, 14.4 TB/s total (NVIDIA)"),
        Stat(label="Scale-out", value="8x ConnectX-8 SuperNIC on the GPU baseboard, 8 embedded OSFP cages (Dell); up to 800 Gb/s each (NVIDIA)"),
        Stat(label="PCIe card slots", value="B300: 4x Gen5 x16 FHHL 150 W. B200: up to 12 (8x 75 W + 4x 150 W). Plus 1x OCP 3.0 (Dell)"),
        Stat(label="Host", value="2x Intel Xeon 6, up to 86 cores each; 32 DDR5 RDIMM, 4 TB max (Dell)"),
        Stat(label="Cooling", value="Air: 15 hot-swap GPU fans + 5 cold-swap CPU fans (Dell). Fan power is illustrative"),
        Stat(label="Power", value="12x 3,200 W Titanium, hot swap redundant (Dell)"),
        Stat(label="Chassis", value="439.5 mm high, 482.3 mm wide, 1,023 mm deep without bezel, up to 156 kg (Dell)"),
        Stat(label="Availability", value="Announced May 19, 2025 for 2H 2025; on Dell's site as a contact-sales product"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerEdge XE9780 product page (GPUs, embedded OSFP, slots, fans, PSUs, dimensions)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9780",
        ),
        SourceLink(
            label="Dell PowerEdge XE9780L product page (3 OU, liquid cooling, power shelf)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9780l",
        ),
        SourceLink(
            label="Dell press release, May 19, 2025 (XE9780 and XE9780L announced; availability)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~05~dell-technologies-and-nvidia-unveil-next-generation-enterprise-ai-solutions.htm",
        ),
        SourceLink(
            label="NVIDIA HGX AI Factory reference architecture: components (ConnectX-8 integrated on the HGX B300 baseboard, 1:1 with GPUs)",
            url="https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html",
        ),
        SourceLink(
            label="NVIDIA HGX platform page (HGX B300: 2.1 TB memory, NVLink 5 bandwidth)",
            url="https://www.nvidia.com/en-us/data-center/hgx/",
        ),
    ],
)


# The Power-on page's landing prose, leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What happens inside when this air-cooled AI server is switched on",
    plain="What happens when an eight-GPU air-cooled server powers on",
    standard="What happens when an 8-GPU server with its network on the GPU board powers on",
    technical="XE9780 power-on: standby, host, airflow, the HGX tray, NVLink, then on-board ports",
    expert="XE9780 power-on trace",
)

POWERON_INTRO = L(
    novice=(
        "This machine starts in a careful order. A small management computer "
        "wakes first. Then the ordinary computer inside starts, the way any "
        "server does. Then the fans that cool the AI chips spin up and are "
        "checked, because those chips may not have power until air is "
        "moving. Then the board holding the eight AI chips wakes, and the "
        "eight network chips built onto that same board wake with it. The "
        "AI chips join each other, and last the eight cable sockets on that "
        "board connect to the wider network. Watch the counter for "
        "expansion slots used for this networking: it stays at zero the "
        "whole way. Play the timeline and watch each stage light up the "
        "part of the machine it runs on."
    ),
    plain=(
        "The XE9780 is an air-cooled server with eight NVIDIA GPUs. The "
        "management controller wakes first, then the host computer boots, "
        "then the GPU fans spin up and are checked before the GPU tray gets "
        "power. The tray wakes as one board: eight GPUs and the eight "
        "network adapters built onto it. NVLink joins the GPUs, and last the "
        "eight on-board ports connect to the data-center network. The "
        "counter for PCIe slots used by GPU networking reads zero "
        "throughout. Play the trace and watch each stage light up the "
        "hardware it runs on."
    ),
    standard=(
        "The XE9780 is eight Blackwell Ultra GPUs on an HGX B300 baseboard, "
        "two Xeon 6 hosts and twenty fans in a 10U-class chassis. iDRAC10 "
        "wakes on standby power, the host boots, and the GPU fans are "
        "proven before the tray gets a watt. Then the tray wakes as one "
        "board, GPUs and ConnectX-8 SuperNICs together, NVLink joins the "
        "eight GPUs, and the eight on-board OSFP ports train to the "
        "scale-out fabric. PCIe slots used for GPU networking reads zero on "
        "every step. Play the trace and watch each stage light up the "
        "hardware it runs on."
    ),
    technical=(
        "Power-on of an air-cooled HGX B300 server: AC and iDRAC10 standby, "
        "dual Xeon 6 POST, GPU fan verification, HGX tray bring-up with "
        "HBM3E training (max dwell, 2,160 GB online, SuperNICs powered with "
        "the GPUs), NVLink domain of 8, then 8 on-board ConnectX-8 OSFP "
        "ports train (gpuFabricPortsUp 0 to 8, "
        "pcieSlotsUsedForGpuNetworking 0). Play the trace and watch each "
        "phase light its regions."
    ),
    expert=(
        "Air-cooled HGX B300 bring-up: standby, POST, fans, tray (2,160 GB "
        "HBM), NVLink x8, 8 on-board OSFP. Slots for GPU fabric = 0."
    ),
)
