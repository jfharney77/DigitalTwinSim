"""Node-anatomy data: a PowerEdge XE9785L (8x MI355X, direct liquid cooled), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG, plus the 28
Infinity Fabric links as ``MeshLink`` records the frontend draws as lines.
Geometry is stylized; favor a correct mental model over exact millimetres
(project scope guardrail).

The view is a top-down look into the 3 OU node, front at the left. The
front drive bay and a thin wall of residual fans come first; then the GPU
field, where the eight MI355X OAMs sit on a ring with nothing in the middle;
then the rear column: the EPYC host, iDRAC10, the busbar clip, and eight
scale-out NICs, one per GPU. Coolant supply and return run along the top and
bottom edges of the GPU field. Two geometry lessons, both pinned by tests:
the centre of the GPU field is empty (where the XE9680 twin draws its
NVSwitch strip, this drawing has nothing), and the mesh drawn across it has
one line for every pair of GPUs, 28 in all.
"""

from __future__ import annotations

import math

from .leveling import L
from .models import MeshLink, NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell or AMD product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/xe9785l-mesh.svg",
    caption=(
        "Eight GPUs and 28 direct links, schematically: every GPU wired to "
        "every other, and no switch in the middle."
    ),
    credit="Schematic illustration by this project, not a Dell or AMD product image",
)

#: Centre and radius of the GPU ring, in map units. The ring is a drawing
#: device: it puts every GPU the same distance from the centre so no GPU
#: looks privileged, and it leaves the centre empty on purpose.
MESH_CX = 42.0
MESH_CY = 30.0
MESH_R = 20.0
GPU_W = 10.0
GPU_H = 9.0

_GPU_DESC = (
    "One of the eight AMD Instinct MI355X GPUs, each an OAM (OCP Accelerator "
    "Module, the open standard for socketed accelerators) on AMD's UBB 2.0 "
    "baseboard. Each carries 288 GB of HBM3E (high-bandwidth memory stacked "
    "beside the GPU die) at up to 8 TB/s, and in this liquid-cooled node can "
    "draw up to 1,400 W, which is AMD's maximum TBP (total board power) for "
    "the part. Each has seven Infinity Fabric links, one straight to each of "
    "the other seven GPUs, plus one PCIe Gen5 x16 link to the host. Its "
    "traffic to other nodes leaves through its own NIC at the rear."
)

_NIC_DESC = (
    "One of the eight scale-out NICs, dedicated to one GPU. Dell pairs the "
    "XE9785 family with AMD Pensando Pollara 400 AI NICs (400 Gb/s each) and "
    "reserves eight PCIe slots for this compute fabric, four more for "
    "storage networking. Past the node, GPU-to-GPU traffic uses RDMA "
    "(remote direct memory access: the NIC moves data without the host "
    "CPU). At 400 Gb/s a NIC moves about 50 GB/s each way, roughly two "
    "thirds of one Infinity Fabric link's 76.8 GB/s each way."
)


def _gpu(idx: int) -> NodeRegion:
    # Clockwise from the top-left, 45 degrees apart, offset by 22.5 so the
    # ring reads as an octagon with flat top and bottom edges.
    angle = math.radians(-112.5 + 45 * (idx - 1))
    cx = MESH_CX + MESH_R * math.cos(angle)
    cy = MESH_CY + MESH_R * math.sin(angle)
    return NodeRegion(
        id=f"gpu-g{idx}", kind="gpu", label=f"MI355X {idx}",
        x=round(cx - GPU_W / 2, 2), y=round(cy - GPU_H / 2, 2), w=GPU_W, h=GPU_H,
        description=_GPU_DESC,
    )


def _nic(idx: int) -> NodeRegion:
    return NodeRegion(
        id=f"nic-g{idx}", kind="network", label=f"NIC · GPU {idx}",
        x=86, y=round(1 + 7.4 * (idx - 1), 2), w=13, h=6,
        description=_NIC_DESC,
    )


def _links() -> list[MeshLink]:
    """Every unordered pair of the eight GPUs, once: 8 x 7 / 2 = 28."""
    return [
        MeshLink(id=f"if-g{a}-g{b}", a=f"gpu-g{a}", b=f"gpu-g{b}")
        for a in range(1, 9)
        for b in range(a + 1, 9)
    ]


ANATOMY = NodeAnatomy(
    id="xe9785l",
    name="PowerEdge XE9785L · 8-GPU AMD Instinct node",
    vendor="Dell Technologies + AMD",
    form_factor="3 OU direct-liquid-cooled node for the IR7000 rack (XE9785: 10U air-cooled)",
    generation="Dell AI Factory with AMD (Instinct MI355X, EPYC 9005)",
    year=2025,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is one of Dell's AI servers built around AMD chips. It holds "
            "eight graphics processors, the chips that do the arithmetic behind "
            "modern AI, and it is cooled by liquid piped straight onto them "
            "rather than by fans alone, which is why it is only three rack "
            "units tall. The unusual thing is how the eight chips are joined. "
            "Many eight-chip servers connect their chips through a central "
            "switch, like phones through an exchange. This one has no switch "
            "between them: every chip has its own direct cable-like link to "
            "each of the other seven, 28 links in all, so any two chips are "
            "always one step apart. The price is that each individual link is "
            "only a slice of a chip's total connection. The other big number "
            "is memory: 288 gigabytes on each chip, about 2.3 terabytes in the "
            "box, enough to hold some AI models that elsewhere need several "
            "servers."
        ),
        plain=(
            "The XE9785L is Dell's liquid-cooled eight-GPU server built on AMD: "
            "two EPYC processors host eight Instinct MI355X GPUs, each with "
            "288 GB of fast HBM3E memory, in a 3 OU node that slots into Dell's "
            "IR7000 rack. The eight GPUs are joined with no switch in between. "
            "Each has seven direct Infinity Fabric links, one to every other "
            "GPU, making 28 links in a full mesh, so any two GPUs are one hop "
            "apart. The trade is that a single pair talks over one link, about "
            "a seventh of a GPU's total mesh bandwidth; a switch lets any pair "
            "use a GPU's whole connection. The payoff is capacity: about 2.3 TB "
            "of GPU memory in one box."
        ),
        standard=(
            "The PowerEdge XE9785L is Dell's direct-liquid-cooled 8-GPU node "
            "on AMD silicon: two AMD EPYC 9005 hosts and eight AMD Instinct "
            "MI355X GPUs, each an OAM module with 288 GB of HBM3E, in a 3 OU "
            "(Open Rack unit) node that blind-mates into Dell's IR7000 rack. "
            "Its air-cooled sibling, the XE9785, carries the same GPUs in 10U. "
            "The idea this twin is built around is that there is no switch "
            "between the GPUs. Each MI355X has seven Infinity Fabric links, "
            "one wired straight to each of its seven peers, so the eight form "
            "a full mesh of 28 point-to-point links and every pair is one hop "
            "apart. That is the deliberate opposite of the XE9680 twin, where "
            "an NVSwitch complex sits in the middle. The mesh has an honest "
            "cost: a pair talking alone uses one 153.6 GB/s link, a seventh of "
            "the GPU's 1,075 GB/s total, where a switch would let that pair "
            "use all of it. The second lesson is capacity: 8 x 288 GB is "
            "about 2.3 TB of HBM in one box, so a model that elsewhere needs "
            "a multi-node job can fit here. The geometry of the drawing says "
            "both things: the centre of the GPU field is empty, and one line "
            "joins every pair."
        ),
        technical=(
            "3 OU DLC node, IR7000 (ORv3). 2x EPYC 9005 (up to 192 cores "
            "each), 24 DDR5 RDIMM (6 TB max), 8x MI355X OAM on UBB 2.0, 288 GB "
            "HBM3E and up to 1,400 W TBP each. Scale-up is a switchless "
            "Infinity Fabric full mesh: 7 links per GPU x 153.6 GB/s "
            "bidirectional, 28 links, 1,075.2 GB/s aggregate per GPU, 2.3 TB "
            "coherent HBM. Per-pair bandwidth is one link; a switched fabric "
            "gives a pair the full port. Scale-out: 8 PCIe slots for the "
            "compute fabric, Pollara 400 NICs. Asserted: linksTrained in "
            "{0, 28}; switchHops 0 on every step; flow before any watt; GPU "
            "init holds max dwell. Geometry pinned: empty field centre, one "
            "drawn link per pair."
        ),
        expert=(
            "8x MI355X, switchless IF mesh: 7 x 153.6 GB/s per GPU, 28 links, "
            "hops = 1. Pair gets 1/7 of 1,075 GB/s. 2.3 TB HBM3E per node. "
            "3 OU DLC, IR7000."
        ),
    ),
    regions=[
        NodeRegion(
            id="nvme-bay", kind="storage", label="NVMe bay",
            x=0, y=0, w=8, h=60,
            description=(
                L(
                    standard=(
                        "The front drive bay: up to sixteen E1.S or eight U.2 NVMe SSDs "
                        "(Dell's spec sheet), plus an embedded BOSS module with two M.2 "
                        "drives for the operating system. Model weights and checkpoints "
                        "stage here on their way into HBM. With 2.3 TB of GPU memory "
                        "behind it, loading a large model from local flash is a real "
                        "part of start-up time; in a cluster, the bulk of the data "
                        "lives on external storage reached over the four storage "
                        "networking slots."
                    ),
                    novice=(
                        "The front of the server holds its storage "
                        "drives. Dell's spec sheet allows up to sixteen "
                        "drives of a small shape called E1.S, or eight of "
                        "the larger U.2 shape. Both are NVMe solid-state "
                        "drives, the fast kind with no moving parts. "
                        "There is also a built-in BOSS module with two "
                        "small M.2 drives that hold the operating system. "
                        "An AI model is a very large file of numbers, "
                        "called weights, and it is kept here until it is "
                        "copied into the GPUs' own memory, which is "
                        "called HBM. Checkpoints, the saved copies of "
                        "work in progress, land here as well. The GPUs in "
                        "this server have 2.3 TB of memory between them, "
                        "so copying a big model in from these drives "
                        "takes a noticeable part of the time the server "
                        "needs to get going. When many servers work "
                        "together, most of the data is not kept here at "
                        "all. It sits on separate storage systems, and "
                        "the server reaches them through four slots set "
                        "aside for storage network cards."
                    ),
                    expert=(
                        "Front bay: up to sixteen E1.S or eight U.2 NVMe "
                        "(Dell's spec sheet) plus an embedded BOSS with "
                        "two M.2 boot drives. Weights and checkpoints "
                        "stage here on the way into 2.3 TB of HBM, so "
                        "local load time is real; in a cluster the bulk "
                        "sits on external storage behind the four storage "
                        "NIC slots."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="fans-a", kind="airflow", label="Fans A",
            x=9, y=0, w=6, h=29,
            description=(
                L(
                    standard=(
                        "Half of the residual fan set. Cold plates take the heat from "
                        "the GPUs and CPUs, but not from everything: voltage "
                        "regulators, the PCIe interfaces, the drives and the NICs "
                        "still shed heat into air. Dell lists four fans on the GPU "
                        "baseboard and eight on the host board even in this "
                        "liquid-cooled node."
                    ),
                    novice=(
                        "Half of the server's fans. This server is cooled "
                        "mainly by liquid. Metal blocks with liquid "
                        "running through them, called cold plates, sit on "
                        "the GPUs and the processors and carry their heat "
                        "away. But liquid does not reach every part. The "
                        "voltage regulators that feed the chips, the PCIe "
                        "connections, the drives and the network cards "
                        "all still give off heat into the air, and "
                        "something has to move that air. Dell lists four "
                        "fans on the board that holds the GPUs and eight "
                        "on the main board, even in this liquid-cooled "
                        "server."
                    ),
                    expert=(
                        "Half the residual fans. Cold plates cover GPUs "
                        "and CPUs; VRs, PCIe interfaces, drives and NICs "
                        "still reject to air. Dell lists four fans on the "
                        "GPU baseboard and eight on the host board."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="fans-b", kind="airflow", label="Fans B",
            x=9, y=31, w=6, h=29,
            description=(
                L(
                    standard=(
                        "The other half of the residual fans. Watch them in playback: "
                        "they run on every step where the node draws power, because "
                        "even a liquid-cooled server has parts the liquid does not "
                        "reach."
                    ),
                    novice=(
                        "The other half of the fans. Keep an eye on them "
                        "while the trace plays. They are running at every "
                        "step where the server is drawing power. The "
                        "reason is simple: even a server cooled by liquid "
                        "has parts that the liquid never touches, and "
                        "those parts need moving air."
                    ),
                    expert=(
                        "The other half. Running on every powered step: "
                        "the liquid does not reach everything."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="coolant-supply", kind="coolant", label="Coolant supply",
            x=17, y=0, w=50, h=4,
            description=(
                L(
                    standard=(
                        "The supply side of the direct-liquid loop: treated coolant "
                        "(AMD specifies PG25, a 25% propylene-glycol mix, at up to "
                        "43 °C inlet) arrives from the rack manifold through "
                        "blind-mate quick disconnects and feeds a cold plate on each "
                        "GPU and each CPU. AMD recommends 2.1 litres per minute per "
                        "GPU module. The IR7000 twin tells this loop's story from "
                        "the rack's side."
                    ),
                    novice=(
                        "This is where cool liquid comes into the server. "
                        "Cooling chips by running liquid right over them "
                        "is called direct liquid cooling. The liquid is "
                        "coolant, not plain water. AMD, which makes the "
                        "GPUs, specifies a mix called PG25, which is "
                        "water with 25% propylene glycol, and allows it "
                        "to arrive as warm as 43 °C. It comes from the "
                        "rack's manifold, the pipe that shares coolant "
                        "out among the servers. It enters through "
                        "blind-mate quick disconnects, which are "
                        "couplings that join themselves when the server "
                        "is pushed into place and seal themselves when it "
                        "is pulled out. Inside, the coolant goes to a "
                        "cold plate on every GPU and every processor. AMD "
                        "recommends a flow of 2.1 litres per minute for "
                        "each GPU. The IR7000 twin tells the story of "
                        "this same loop as the rack sees it."
                    ),
                    expert=(
                        "DLC supply: PG25 at up to 43 °C inlet (AMD) from "
                        "the rack manifold through blind-mate quick "
                        "disconnects to a cold plate per GPU and CPU. AMD "
                        "recommends 2.1 L/min per GPU module. The IR7000 "
                        "twin covers the rack side."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="coolant-return", kind="coolant", label="Coolant return",
            x=17, y=56, w=50, h=4,
            description=(
                L(
                    standard=(
                        "The return side: warmed coolant carries roughly 11 kW of GPU "
                        "heat (eight modules at up to 1,400 W) back to the rack "
                        "manifold and the CDU (coolant distribution unit). Flow is "
                        "verified here before any silicon powers on, the same "
                        "'liquid before silicon' order as the XE9712 twin."
                    ),
                    novice=(
                        "This is where the warmed liquid leaves the "
                        "server. It carries away roughly 11 kW of heat "
                        "from the GPUs, which is eight GPU modules at up "
                        "to 1,400 W each. It flows back to the rack's "
                        "manifold and on to the CDU, the coolant "
                        "distribution unit, which is the machine that "
                        "pumps the coolant round and passes its heat on "
                        "to the building's water. The server checks here "
                        "that coolant is really flowing before it gives "
                        "power to any chip. A chip that is powered with "
                        "no coolant moving would overheat very quickly. "
                        "The XE9712 twin follows the same order and calls "
                        "it liquid before silicon."
                    ),
                    expert=(
                        "Return: roughly 11 kW of GPU heat (eight modules "
                        "at up to 1,400 W) back to the manifold and CDU. "
                        "Flow is verified here before any silicon powers, "
                        "the XE9712 twin's liquid-before-silicon order."
                    ),
                )
            ),
        ),
        *[_gpu(i) for i in range(1, 9)],
        NodeRegion(
            id="host-cpus", kind="compute", label="2× EPYC + 24 DIMM",
            x=69, y=1, w=15, h=30,
            description=(
                L(
                    standard=(
                        "The x86 host: two 5th-generation AMD EPYC 9005 processors "
                        "(up to 192 cores each) and 24 DDR5 RDIMM slots, up to 6 TB. "
                        "The host boots the operating system, stages data into GPU "
                        "memory and launches work. Each GPU reaches it over its own "
                        "PCIe Gen5 x16 link. GPU-to-GPU traffic does not pass through "
                        "here; it stays on the Infinity Fabric mesh."
                    ),
                    novice=(
                        "This is the ordinary computer inside the server, "
                        "the host. It has two AMD EPYC 9005 processors of "
                        "the fifth generation, each with up to 192 cores, "
                        "and 24 slots for DDR5 memory modules that can "
                        "hold up to 6 TB. The host is not where the AI "
                        "work is done. Its job is to start the operating "
                        "system, copy data into the GPUs' memory and set "
                        "the work going. Each GPU has its own connection "
                        "to the host, a PCIe Gen5 link sixteen lanes "
                        "wide. When one GPU sends data to another GPU, "
                        "that data does not come through the host at all. "
                        "It travels on the GPUs' own direct wiring, which "
                        "AMD calls the Infinity Fabric mesh."
                    ),
                    expert=(
                        "Host: two EPYC 9005 (up to 192 cores each), 24 "
                        "DDR5 RDIMM slots, up to 6 TB. Boots, stages data "
                        "into HBM, launches work. One PCIe Gen5 x16 per "
                        "GPU; GPU-to-GPU traffic stays on the Infinity "
                        "Fabric mesh."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="idrac", kind="management", label="iDRAC10",
            x=69, y=33, w=15, h=9,
            description=(
                L(
                    standard=(
                        "The iDRAC10, the node's BMC (baseboard management controller): "
                        "a small always-on computer with its own network ports that "
                        "wakes on standby power, sequences the power-on, watches every "
                        "temperature and leak sensor, and is the fleet's handle on the "
                        "node. This repo has a whole twin about its iDRAC9 predecessor."
                    ),
                    novice=(
                        "iDRAC10 is the server's BMC, which stands for "
                        "baseboard management controller. It is a small "
                        "computer inside the server that is always on, "
                        "with network ports of its own. It wakes up on "
                        "standby power, the trickle of power that is "
                        "there whenever the server is connected, before "
                        "anything else is running. It switches the "
                        "server's parts on in the right order. It watches "
                        "every temperature sensor and every sensor that "
                        "looks for leaking coolant. And it is how the "
                        "people running hundreds of servers reach and "
                        "control this one. There is a whole twin in this "
                        "repo about the version before it, iDRAC9."
                    ),
                    expert=(
                        "iDRAC10, the BMC: always on, own network ports, "
                        "wakes on standby, sequences power-on, watches "
                        "temperature and leak sensors, the fleet's handle "
                        "on the node. See the iDRAC twin for iDRAC9."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="busbar", kind="power", label="Busbar clip",
            x=69, y=44, w=15, h=15,
            description=(
                L(
                    standard=(
                        "Where power comes in. Unlike a conventional server, this node "
                        "carries no power supplies of its own: it clips onto the "
                        "IR7000's DC busbar, which is fed by shared power shelves "
                        "(Dell's spec: six 5,500 W supplies per 33 kW shelf). The node "
                        "draws on the order of 14 kW at full load (illustrative), most "
                        "of it for the eight GPUs."
                    ),
                    novice=(
                        "This is where electrical power comes in. An "
                        "ordinary server has its own power supplies "
                        "inside it. This one has none. It clips onto a "
                        "busbar, a thick metal bar that runs up the back "
                        "of Dell's IR7000 rack and carries DC power. The "
                        "busbar is fed by power shelves that all the "
                        "servers in the rack share. Dell's specification "
                        "gives each shelf six supplies of 5,500 W, 33 kW "
                        "in all. When the server is working at full load "
                        "it draws something like 14 kW, and most of that "
                        "goes to the eight GPUs. The 14 kW figure is the "
                        "twin's example, not a number from Dell."
                    ),
                    expert=(
                        "Power in. No PSUs in the node: it clips onto the "
                        "IR7000's DC busbar, fed by shared shelves (six "
                        "5,500 W supplies per 33 kW shelf, per Dell). On "
                        "the order of 14 kW at full load (illustrative), "
                        "mostly the eight GPUs."
                    ),
                )
            ),
        ),
        *[_nic(i) for i in range(1, 9)],
    ],
    links=_links(),
    stats=[
        Stat(label="GPUs per node", value="8x AMD Instinct MI355X OAM on UBB 2.0, up to 1,400 W each"),
        Stat(label="Scale-up", value="Infinity Fabric full mesh: 7 links per GPU, 28 links, no switch"),
        Stat(label="Per link / per GPU", value="153.6 GB/s / 1,075.2 GB/s bidirectional (AMD)"),
        Stat(label="HBM per node", value="8 x 288 GB HBM3E = 2,304 GB (about 2.3 TB), 8 TB/s per GPU"),
        Stat(label="Host", value="2x AMD EPYC 9005 (up to 192 cores each), 24 DDR5 RDIMM, up to 6 TB"),
        Stat(label="Scale-out", value="8 PCIe slots for the compute fabric (Pollara 400 AI NICs), 4 for storage"),
        Stat(label="Storage", value="16x E1.S or 8x U.2 NVMe + embedded BOSS (2x M.2)"),
        Stat(label="Form factor", value="3 OU, 95 kg max, IR7000 rack required; power from rack shelves (6x 5,500 W = 33 kW each)"),
        Stat(label="GPUs per rack", value="Dell blog: up to 96; SC25 trade coverage: 128 (sources disagree)"),
        Stat(label="Availability", value="Announced May 2025; Dell said 'globally available now' on Nov 17, 2025"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerEdge XE9785L product page",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785l",
        ),
        SourceLink(
            label="Dell PowerEdge XE series AI spec sheet (XE9785L and XE9785 columns)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell press release, May 19, 2025 (XE9785 and XE9785L announced; 2H 2025)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~05~dell-technologies-fuels-enterprise-ai-innovation-with-infrastructure-solutions-and-services.htm",
        ),
        SourceLink(
            label="Dell press release, Nov 17, 2025 (3 OU vs 10U; Pollara 400 AI NICs; XE9785L available)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~11~dell-technologies-accelerates-enterprise-ai-with-powerful-automated-solutions.htm",
        ),
        SourceLink(
            label="Dell blog: Powering AI with Dell and AMD (IR7000, 8 compute-fabric slots, up to 96 GPUs per rack)",
            url="https://www.dell.com/en-us/blog/powering-ai-from-development-to-deployment-with-dell-and-amd/",
        ),
        SourceLink(
            label="HotHardware: Dell announces PowerEdge AI servers with MI355X (3U, 128 GPUs per rack)",
            url="https://hothardware.com/news/dell-announces-poweredge-ai-servers",
        ),
        SourceLink(
            label="AMD Instinct MI355X platform datasheet (7 links x 153.6 GB/s, mesh, 1,400 W, PG25, 2.1 L/min)",
            url="https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/product-briefs/amd-instinct-miI355x-platform-brochure.pdf",
        ),
        SourceLink(
            label="AMD Instinct MI355X platform page",
            url="https://www.amd.com/en/products/accelerators/instinct/mi350/mi355x/platform.html",
        ),
    ],
)


# The Power-on page's landing prose, leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What happens inside when this liquid-cooled AI server is switched on",
    plain="What happens when an eight-GPU liquid-cooled AMD server powers on",
    standard="What happens when an 8-GPU switchless node powers on",
    technical="XE9785L power-on: flow, host, GPU init, the mesh, then the fabric",
    expert="XE9785L power-on trace",
)

POWERON_INTRO = L(
    novice=(
        "Before this machine may switch on, liquid has to be flowing over its "
        "chips: it is cooled by coolant piped straight onto them. Then its "
        "ordinary computer starts, the way any server does. Next, eight AI "
        "chips wake up and tune their large, fast memories. Then comes the "
        "moment this simulation is about: the chips connect to each other "
        "directly, every chip to every other chip, 28 links and no switch "
        "in between. Last, eight network cards, one per chip, connect to the "
        "wider data-center network. Play the timeline and watch each stage "
        "light up the part of the machine it runs on."
    ),
    plain=(
        "The XE9785L is a liquid-cooled server with eight AMD GPUs. Coolant "
        "flow is checked first, then the host computer boots, then the eight "
        "GPUs wake and train their 288 GB memories. Next the 28 direct links "
        "between the GPUs come up together: every GPU wired to every other, "
        "no switch in between, so any two are one hop apart. Last, eight "
        "network cards, one per GPU, join the data-center fabric. Play the "
        "trace and watch each stage light up the hardware it runs on."
    ),
    standard=(
        "The XE9785L is eight AMD Instinct MI355X GPUs, two EPYC hosts and a "
        "cold-plate loop in a 3 OU node. Coolant flow is verified before a "
        "single watt reaches silicon, then the host boots, then the eight "
        "GPUs wake and train 2.3 TB of HBM3E between them. Next the scale-up "
        "fabric comes up: 28 Infinity Fabric links, one for every GPU pair, "
        "with no switch in between. Last, eight NICs, one per GPU, join the "
        "scale-out fabric. Play the trace and watch each stage light up the "
        "hardware it runs on."
    ),
    technical=(
        "Power-on of a 3 OU DLC node: loop flow verified, busbar and iDRAC10 "
        "up, dual-EPYC POST, eight MI355X out of reset with HBM3E training "
        "(max dwell, 2,304 GB online), then the switchless Infinity Fabric "
        "mesh trains all 28 links (linksTrained 0 to 28, switchHops 0), then "
        "eight 400 GbE NICs train 1:1 with the GPUs. Play the trace and watch "
        "each phase light its regions."
    ),
    expert=(
        "DLC bring-up: flow, busbar, POST, gpuinit (2,304 GB HBM), 28-link "
        "switchless mesh, 8x 400 GbE. switchHops = 0 throughout."
    ),
)
