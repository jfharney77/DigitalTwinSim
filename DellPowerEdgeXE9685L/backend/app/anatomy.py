"""Server-anatomy data: a PowerEdge XE9685L (8-GPU HGX, direct liquid cooled), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a top-down plan, front at the left. The real chassis stacks two
trays (the host on top, the GPU baseboard below, each with its own six
fans); this drawing lays them side by side so that one thing can be read at
a glance: which parts sit inside the liquid loop and which do not. The
coolant supply runs along the top and the return along the bottom, and
between them sits everything with a cold plate: two processors, eight GPUs
and the NVLink switches. Everything outside that box is cooled by air: the
drives at the front, and the memory, voltage regulators, PCIe slots, power
supplies and iDRAC at the rear. Two fan banks stand in front of all of it.

Two geometry lessons, both pinned by tests: every part the heat ledger sends
to liquid lies between the supply and the return and nothing else does, and
the fans span the chassis because air still passes through every part of it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, ServerAnatomy, ServerRegion, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell or NVIDIA product image, with an honest credit line.
SERVER_ILLO = Photo(
    url="/xe9685l-heat-split.svg",
    caption=(
        "Where the heat goes, schematically: the parts under cold plates send "
        "theirs to the coolant, and everything else still needs the fans."
    ),
    credit="Schematic illustration by this project, not a Dell or NVIDIA product image",
)

GPU_W = 9.0
GPU_H = 15.0

_GPU_DESC = L(
    standard=(
        "One of the eight GPUs on the NVIDIA HGX baseboard. HGX is "
        + term(
            "HGX",
            "NVIDIA's standard eight-GPU board, which server makers build "
            "a chassis around",
        )
        + ". Dell's technical guide lists the HGX B200 here: eight "
          "Blackwell GPUs with 180 GB of HBM3e ("
          + term("HBM3e", "high-bandwidth memory stacked beside the GPU die")
          + ") and 1,000 W each. Dell's launch announcement also named the "
          "HGX H200. Each GPU sits under a cold plate, a metal block with "
          "coolant channels pressed onto the chip, so its heat goes into "
          "the liquid loop, not the air. In this twin's ledger, all of a "
          "GPU's watts are liquid watts."
    ),
    novice=(
        "One of the server's eight GPUs. A GPU is a chip built to do huge "
        "numbers of simple calculations at once, which is what artificial "
        "intelligence work needs. All eight sit on one large circuit board "
        "that NVIDIA designs, called HGX, and server makers such as Dell "
        "build the rest of the machine around it. Dell's technical guide "
        "lists the HGX B200 version here: eight GPUs of NVIDIA's Blackwell "
        "generation, each with 180 GB of very fast memory right next to "
        "the chip and each using 1,000 watts. Dell's launch announcement "
        "also named an older version, the HGX H200. Every GPU sits under a "
        "cold plate. That is a metal block with channels for liquid, "
        "pressed onto the chip, so the chip's heat goes into the liquid "
        "and not into the air. In this twin's count, every watt a GPU uses "
        "is taken away by liquid."
    ),
    expert=(
        "One of eight GPUs on the HGX baseboard. Dell's technical guide "
        "lists the HGX B200: Blackwell, 180 GB HBM3e and 1,000 W per GPU; "
        "the launch announcement also named the HGX H200. Each is under a "
        "cold plate, so in this ledger all GPU watts are liquid watts."
    ),
)

_NIC_DESC = L(
    standard=(
        "One of the eight PCIe Gen5 x16 slots this twin assigns to the scale-out "
        "network, one NIC per GPU. Dell's technical guide lists 400 Gb/s "
        "InfiniBand or Ethernet adapters and 400 Gb/s DPUs among the options, up "
        "to twelve of them. Past the server, GPU-to-GPU traffic uses RDMA "
        "(remote direct memory access: the NIC moves data without the host CPU). "
        "A NIC has no cold plate. Its heat, and the heat of its optical "
        "transceiver, leaves in the air the fans push through the chassis."
    ),
    novice=(
        "One of eight slots for network cards, one card for each GPU. This "
        "is this twin's own way of dividing up the slots. A network card, "
        "or NIC, is what connects the server to other servers. Dell's "
        "technical guide lists very fast cards among the choices, 400 "
        "gigabits a second, using either of two networking standards, "
        "InfiniBand or Ethernet, and allows up to twelve. When a GPU in "
        "this server needs to exchange data with a GPU in another server, "
        "the card moves the data directly, without making the server's "
        "main processor handle it. That method is called RDMA. A network "
        "card has no cold plate. Its heat, and the heat of the small "
        "optical part that turns its signals into light for the cable, is "
        "blown out by the fans."
    ),
    expert=(
        "One of the eight PCIe Gen5 x16 slots this twin assigns to "
        "scale-out, one NIC per GPU. The guide lists 400 Gb/s InfiniBand "
        "or Ethernet adapters and 400 Gb/s DPUs, up to twelve. Off-chassis "
        "GPU traffic is RDMA. No cold plate: NIC and transceiver heat "
        "leaves in air."
    ),
)


def _gpu(idx: int) -> ServerRegion:
    col = (idx - 1) % 4
    row = (idx - 1) // 4
    return ServerRegion(
        id=f"gpu-g{idx}", kind="gpu", label=f"GPU {idx}",
        x=17 + 10 * col, y=21 + 17 * row, w=GPU_W, h=GPU_H,
        description=_GPU_DESC,
    )


def _nic(idx: int) -> ServerRegion:
    return ServerRegion(
        id=f"nic-g{idx}", kind="network", label=f"NIC · GPU {idx}",
        x=88, y=0.5 + 5 * (idx - 1), w=12, h=4,
        description=_NIC_DESC,
    )


ANATOMY = ServerAnatomy(
    id="xe9685l",
    name="PowerEdge XE9685L · 8-GPU liquid-cooled server",
    vendor="Dell Technologies + AMD + NVIDIA",
    form_factor="4U direct-liquid-cooled rack server for the 19-inch IR5000 rack",
    generation="Dell AI Factory with NVIDIA (HGX B200, AMD EPYC 9005)",
    year=2024,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is one of Dell's AI servers. It holds eight graphics "
            "processors, the chips that do the arithmetic behind modern AI, "
            "and each of them can use as much electricity as a small space "
            "heater. To get rid of that heat, liquid is piped onto metal "
            "plates pressed against the hottest chips. That is why the box is "
            "only four rack units tall, about 18 centimetres, and why twelve "
            "of them, 96 graphics processors, fit in one ordinary rack. But "
            "the liquid does not reach everything. Dell says it carries away "
            "70% of the heat. The other 30% comes from parts with no plate on "
            "them, such as memory, network cards and power supplies, and it "
            "still has to be blown out by twelve fans. In the drawing, the "
            "parts between the two blue pipes are cooled by liquid and "
            "everything outside them is cooled by air. Thirty percent sounds "
            "small until you multiply it by twelve servers: a full rack still "
            "puts out more hot air than several ordinary racks of servers."
        ),
        plain=(
            "The XE9685L is Dell's liquid-cooled eight-GPU server with AMD "
            "processors: two EPYC chips host an NVIDIA HGX board of eight "
            "GPUs in a 4U box that fits a standard 19-inch rack. Cold plates "
            "on the GPUs, the processors and the NVLink switches carry their "
            "heat into a coolant loop. Dell says that loop captures 70% of "
            "the server's heat. The remaining 30% comes from parts without "
            "cold plates, such as memory, NICs, voltage regulators and power "
            "supplies, and twelve fans still have to move it. Twelve of "
            "these servers fill 48 rack units and give Dell's quoted 96 GPUs "
            "per rack. By this twin's arithmetic that rack also leaves about "
            "47 kW in air, which the room or a rear-door cooler must take."
        ),
        standard=(
            "The PowerEdge XE9685L is Dell's 4U direct-liquid-cooled 8-GPU "
            "server on AMD hosts: two AMD EPYC 9005 processors and an NVIDIA "
            "HGX baseboard of eight GPUs, built for the standard 19-inch "
            "IR5000 rack, where Dell quotes up to 96 GPUs per rack. That "
            "figure is twelve servers, 48 rack units. The idea this twin is "
            "built around is that liquid cooling here is a majority, not a "
            "totality. Cold plates sit on the GPUs, the processors and the "
            "NVLink switches, and Dell's spec sheet says the loop captures "
            "70% of the heat the server generates. The other 30% comes from "
            "everything without a plate (memory, voltage regulators, PCIe "
            "switches, NICs, drives, power-supply losses and the fans' own "
            "power), and twelve fans push it out as hot air. So the twin "
            "keeps a ledger on every step: watts into liquid plus watts into "
            "air equals watts drawn, exactly, with each part routed by its "
            "kind. The drawing says the same thing in space: the parts "
            "between the coolant supply and return are the liquid's, and "
            "the rest are the fans'. This is the opposite end from the "
            "XE8812 twin, which has no fans at all, and the consequence "
            "shows at rack scale: by this twin's illustrative numbers, 96 "
            "GPUs in one rack still leave about 47 kW in air."
        ),
        technical=(
            "4U DLC, EIA 19-inch (IR5000). 2x EPYC 9005 (up to 192 cores "
            "each), 24 DDR5 RDIMM (3 TB max), 8x HGX B200 (180 GB HBM3e, "
            "1,000 W each; launch material also named H200), NVLink via "
            "on-board NVSwitch. 12x PCIe Gen5 x16 FHHL behind four PCIe "
            "switches, 8x U.2 NVMe, BOSS-N1, 6x 3,000 W Titanium PSUs, 12 "
            "fans (6 CPU tray, 6 GPU tray). Cold plates on CPUs, GPUs and "
            "NVLink switches; Dell: 70% heat capture. Ledger asserted per "
            "step: liquidWatts + airWatts == powerWatts, routed by region "
            "kind; airWatts > 0 on every powered step; share at full load "
            "70.1% (illustrative watts, 9,100 / 12,980). Rack: 96 GPUs = 12 "
            "servers = 48U; ~109 kW liquid, ~47 kW air (twin's arithmetic). "
            "Geometry pinned: cold-plate kinds lie between supply and "
            "return, nothing else does."
        ),
        expert=(
            "4U DLC 8x HGX B200, 2x EPYC 9005, 19-inch IR5000. 70% liquid "
            "capture (Dell); 12 fans take the rest. 12 per rack = 96 GPUs, "
            "~47 kW still in air (illustrative)."
        ),
    ),
    regions=[
        ServerRegion(
            id="nvme-bay", kind="storage", label="NVMe bay",
            x=0, y=0, w=7, h=60,
            description=L(
                standard=(
                    "The front drive bay: eight 2.5-inch U.2 NVMe SSDs wired "
                    "straight to the host with no RAID controller (Dell's "
                    "technical guide), plus a BOSS-N1 module (Boot Optimized "
                    "Storage Solution: two mirrored M.2 drives) for the "
                    "operating system. Datasets and model checkpoints stage here "
                    "on their way into GPU memory. Drives have no cold plates. "
                    "They sit at the front, in the coolest air the fans draw in."
                ),
                novice=(
                    "The drive bay at the front. It holds eight fast "
                    "solid-state drives, each connected straight to the "
                    "server. Dell's technical guide says there is no "
                    "controller card in between to combine them. There is "
                    "also a small module called BOSS-N1, which holds two "
                    "more small drives that keep identical copies of the "
                    "operating system, so the server still starts if one "
                    "of them fails. The big drives are a staging area. "
                    "Training data and saved copies of a model wait here "
                    "on their way into the GPUs' memory. Drives have no "
                    "cold plates. They sit at the very front, where the "
                    "air the fans pull in is coolest."
                ),
                expert=(
                    "Front bay: eight 2.5-inch U.2 NVMe SSDs "
                    "direct-attached with no RAID controller (Dell's "
                    "technical guide), plus a BOSS-N1 mirrored M.2 boot "
                    "module. Staging for datasets and checkpoints. Air "
                    "cooled, in the coolest inlet air."
                ),
            ),
        ),
        ServerRegion(
            id="fans-cpu", kind="airflow", label="6 fans · CPU",
            x=8, y=0, w=6, h=19,
            description=L(
                standard=(
                    "Six of the server's twelve fans. Dell's technical guide "
                    "puts six on the upper tray with the processors and six on "
                    "the lower tray with the GPU baseboard. This is what "
                    "separates the XE9685L from the fanless XE8812 twin: the "
                    "cold plates take the processors' heat, but the 24 memory "
                    "modules beside them, the voltage regulators and the PCIe "
                    "cards behind them have no plates, and this bank moves "
                    "their heat out the back."
                ),
                novice=(
                    "Six of the server's twelve fans. Dell's technical "
                    "guide puts six on the upper tray, where the "
                    "processors are, and six on the lower tray, where the "
                    "GPU board is. These fans are the difference between "
                    "this server and the XE8812 twin in this repo, which "
                    "has no fans at all. Here the cold plates take away "
                    "the heat of the processors. But the 24 memory modules "
                    "beside them, the parts that convert electrical power "
                    "for the chips, and the add-in cards behind them have "
                    "no cold plates. This row of fans pushes their heat "
                    "out of the back of the server."
                ),
                expert=(
                    "Six of twelve fans; the guide puts six on the CPU "
                    "tray and six on the GPU tray. Unlike the fanless "
                    "XE8812, the 24 DIMMs, the VRs and the PCIe cards here "
                    "have no plates, and this bank exhausts their heat."
                ),
            ),
        ),
        ServerRegion(
            id="fans-gpu", kind="airflow", label="6 fans · GPU tray",
            x=8, y=21, w=6, h=39,
            description=L(
                standard=(
                    "The other six fans, on the GPU tray. The GPUs themselves "
                    "are under cold plates, but the baseboard around them is "
                    "not: the voltage regulators that feed eight 1,000 W GPUs "
                    "lose a few percent of that power as heat, and that heat "
                    "goes into air. Watch the fan duty in playback. It is above "
                    "zero on every step where the host is powered, and it "
                    "climbs with the load even though most of the new heat goes "
                    "to liquid."
                ),
                novice=(
                    "The other six fans, on the tray that holds the GPUs. "
                    "The GPUs are under cold plates, but the circuit board "
                    "around them is not. That board carries voltage "
                    "regulators, the parts that turn the incoming "
                    "electricity into the exact form a chip needs. Feeding "
                    "eight GPUs of 1,000 watts each, they lose a few "
                    "percent of that power as heat, and that heat goes "
                    "into the air. Watch how hard the fans work as the "
                    "story plays. They are running on every step where the "
                    "main server is powered. They speed up as the server "
                    "works harder, even though most of the extra heat goes "
                    "into the liquid."
                ),
                expert=(
                    "Six fans on the GPU tray. The GPUs are plated, the "
                    "baseboard is not: VR loss on eight 1,000 W GPUs goes "
                    "to air. Fan duty is non-zero on every host-powered "
                    "step and rises with load even though most added heat "
                    "goes to liquid."
                ),
            ),
        ),
        ServerRegion(
            id="coolant-supply", kind="coolant", label="Coolant supply",
            x=16, y=0, w=46, h=4,
            description=L(
                standard=(
                    "The supply side of the direct-liquid loop. Cool liquid "
                    "arrives from the rack's manifold through hoses at the rear "
                    "and is distributed to a cold plate on each processor, each "
                    "GPU and the NVLink switches. Dell's technical guide "
                    "describes separate rear tubes for the processor loop and "
                    "the GPU loop; the drawing shows one supply for both. Dell "
                    "does not name the coolant in the material this twin could "
                    "open, and the flow shown in the trace is illustrative. The "
                    "IR7000 twin tells a rack loop's story from the rack's side."
                ),
                novice=(
                    "Where the cooling liquid comes in. Cool liquid "
                    "arrives through hoses at the back of the server from "
                    "a pipe that runs up the rack, called a manifold. "
                    "Inside, it is shared out to a cold plate on each "
                    "processor, each GPU and the chips that link the GPUs "
                    "together. Dell's technical guide describes separate "
                    "tubes at the back for the processors and for the "
                    "GPUs. The drawing keeps things simple and shows one "
                    "supply for both. The material this twin could open "
                    "does not say what the liquid is, and the amount of "
                    "flow shown in the story is an illustration. The "
                    "IR7000 twin in this repo tells the story of a cooling "
                    "loop from the rack's point of view."
                ),
                expert=(
                    "DLC supply: from the rack manifold through rear hoses "
                    "to cold plates on each CPU, each GPU and the NVLink "
                    "switches. The guide describes separate rear tubes for "
                    "CPU and GPU loops; one supply is drawn. Coolant is "
                    "unnamed in the material opened, and the trace's flow "
                    "is illustrative. See the IR7000 twin."
                ),
            ),
        ),
        ServerRegion(
            id="coolant-return", kind="coolant", label="Coolant return",
            x=16, y=56, w=46, h=4,
            description=L(
                standard=(
                    "The return side: warmed liquid carries the cold-plate heat "
                    "back to the rack manifold and on to the CDU (coolant "
                    "distribution unit), which hands it to the building's "
                    "water. At full load in this twin that is 9,100 W, 70% of "
                    "what the server draws. Everything drawn between this band "
                    "and the supply band has a cold plate. Nothing drawn "
                    "outside them does."
                ),
                novice=(
                    "Where the cooling liquid goes out. The liquid has "
                    "passed through the cold plates and is now warm. It "
                    "carries that heat back to the pipe on the rack, and "
                    "from there to a unit called the CDU, or coolant "
                    "distribution unit, which passes the heat on to the "
                    "building's water. When the server in this twin is "
                    "working flat out, the liquid carries away 9,100 "
                    "watts, which is 70% of all the power the server uses. "
                    "The drawing follows a simple rule. Every part drawn "
                    "between this band and the supply band has a cold "
                    "plate. No part drawn outside them has one."
                ),
                expert=(
                    "DLC return: cold-plate heat back to the manifold and "
                    "the CDU, then facility water. 9,100 W at full load "
                    "here, 70% of draw. Everything between the two bands "
                    "is plated; nothing outside is."
                ),
            ),
        ),
        ServerRegion(
            id="cpu-1", kind="cpu", label="EPYC 9005 · 1",
            x=18, y=6, w=18, h=12,
            description=L(
                standard=(
                    "The first of two 5th-generation AMD EPYC 9005 processors, "
                    "up to 192 cores each. The host boots the operating system, "
                    "prepares data and launches work on the GPUs. Dell's "
                    "technical guide lists parts with a default TDP (thermal "
                    "design power) of 300 to 500 W. The processor has its own "
                    "cold plate, so its heat is liquid heat."
                ),
                novice=(
                    "The first of the server's two main processors. It is "
                    "an AMD EPYC 9005, from the fifth generation of that "
                    "family, and each one can have up to 192 cores, a core "
                    "being a part of the chip that can run its own task. "
                    "The processors are the host: they start the operating "
                    "system, get the data ready and hand work to the GPUs. "
                    "Dell's technical guide lists models rated from 300 to "
                    "500 watts. That rating is the amount of heat the "
                    "cooling has to be able to remove. The processor has "
                    "its own cold plate, so its heat is carried away by "
                    "liquid."
                ),
                expert=(
                    "First of two 5th Gen AMD EPYC 9005, up to 192 cores "
                    "each. Boots the OS, prepares data, launches GPU work. "
                    "The guide lists 300 to 500 W default TDP parts. "
                    "Cold-plated: liquid heat."
                ),
            ),
        ),
        ServerRegion(
            id="cpu-2", kind="cpu", label="EPYC 9005 · 2",
            x=40, y=6, w=18, h=12,
            description=L(
                standard=(
                    "The second EPYC 9005, also under a cold plate. Two sockets "
                    "give up to 384 cores for eight GPUs, a high ratio of host "
                    "cores to GPUs, which matters for workloads where data "
                    "preparation on the CPU would otherwise leave the GPUs "
                    "waiting. The same eight-GPU board with Intel hosts is the "
                    "XE9680L, the liquid-cooled sibling of the XE9680 twin."
                ),
                novice=(
                    "The second processor, also under a cold plate. With "
                    "two processors the server has up to 384 cores to "
                    "serve eight GPUs. That is a lot of ordinary computing "
                    "power for each GPU. It matters for jobs where the "
                    "data has to be prepared on the processors first. If "
                    "the processors cannot keep up, the GPUs sit and wait. "
                    "Dell also sells the same eight-GPU board with Intel "
                    "processors in place of AMD. That server is the "
                    "XE9680L, the liquid-cooled relative of the XE9680, "
                    "which has its own twin in this repo."
                ),
                expert=(
                    "Second EPYC 9005, cold-plated. Up to 384 host cores "
                    "for eight GPUs, a high ratio for CPU-bound data "
                    "preparation. The Intel-hosted equivalent is the "
                    "XE9680L, liquid-cooled sibling of the XE9680 twin."
                ),
            ),
        ),
        *[_gpu(i) for i in range(1, 9)],
        ServerRegion(
            id="nvswitch", kind="nvswitch", label="NVLink switches",
            x=57, y=21, w=5, h=32,
            description=L(
                standard=(
                    "The NVLink switch chips on the HGX baseboard. NVLink is "
                    "NVIDIA's GPU-to-GPU interconnect, and these switches join "
                    "the eight GPUs into one domain in which any GPU can read "
                    "another's memory directly. As in the XE9680 twin, that "
                    "domain stops at eight: past the chassis, traffic leaves "
                    "through the NICs. Dell's technical guide gives the NVLink "
                    "switch its own cold-plate loop, so this strip is inside "
                    "the liquid box."
                ),
                novice=(
                    "The chips that link the GPUs to each other. NVLink is "
                    "NVIDIA's own very fast connection between GPUs. These "
                    "switch chips, which sit on the GPU board, join all "
                    "eight GPUs into one group, and inside the group any "
                    "GPU can read another's memory directly. The group "
                    "ends at eight, as it does in the XE9680 twin. To "
                    "reach a GPU in another server, data has to leave "
                    "through the network cards. Dell's technical guide "
                    "gives these switch chips their own cold plate and "
                    "their own liquid circuit, which is why this strip is "
                    "drawn inside the liquid-cooled area."
                ),
                expert=(
                    "NVLink switch chips on the HGX baseboard, joining "
                    "eight GPUs into one domain with direct peer memory "
                    "access. As in the XE9680 twin the domain stops at "
                    "eight; beyond the chassis traffic uses the NICs. The "
                    "guide gives the NVLink switch its own cold-plate "
                    "loop."
                ),
            ),
        ),
        ServerRegion(
            id="memory", kind="memory", label="24× DDR5 RDIMM",
            x=64, y=0, w=22, h=14,
            description=L(
                standard=(
                    "The host's memory: 24 DDR5 RDIMM slots, twelve per "
                    "processor, up to 3 TB. Dell's technical guide says all 24 "
                    "must be populated with the B200 board. In the real chassis "
                    "the modules flank the processors; they are drawn here, "
                    "outside the coolant bands, because they have no cold "
                    "plates. Memory is one of the reasons the server still has "
                    "fans."
                ),
                novice=(
                    "The memory the main processors work in. There are 24 "
                    "slots, twelve for each processor, for a type of "
                    "memory module called DDR5, and they can hold up to 3 "
                    "TB in total. Dell's technical guide says every one of "
                    "the 24 has to be filled when the server has the B200 "
                    "GPU board. In the real machine the modules stand on "
                    "either side of the processors. They are drawn here "
                    "outside the two coolant bands for a reason: they have "
                    "no cold plates. The memory is one of the reasons this "
                    "server still needs fans."
                ),
                expert=(
                    "24 DDR5 RDIMM slots, twelve per socket, up to 3 TB; "
                    "the guide requires all 24 populated with the B200 "
                    "board. Physically beside the CPUs, drawn outside the "
                    "coolant bands because unplated. One reason the fans "
                    "remain."
                ),
            ),
        ),
        ServerRegion(
            id="vr-pcie", kind="board", label="Regulators + PCIe switches",
            x=64, y=16, w=22, h=14,
            description=L(
                standard=(
                    "The parts of the boards that no cold plate covers: the "
                    "voltage regulators that step power down for the GPUs and "
                    "processors, and the four PCIe switch chips that Dell's "
                    "technical guide puts in front of the twelve expansion "
                    "slots. A regulator feeding a 1,000 W GPU loses a few "
                    "percent as heat, and eight of them add up. In this twin's "
                    "illustrative ledger this region is the largest single "
                    "source of air heat after the power supplies."
                ),
                novice=(
                    "The parts of the circuit boards that no cold plate "
                    "covers. There are two kinds. Voltage regulators turn "
                    "the incoming electricity into the exact form the GPUs "
                    "and processors need. And four switch chips, which "
                    "Dell's technical guide places in front of the twelve "
                    "slots for add-in cards, share out the connections to "
                    "those slots. A regulator feeding a GPU of 1,000 watts "
                    "loses a few percent of that power as heat. With eight "
                    "GPUs that adds up. In this twin's count, which is "
                    "illustrative, this area gives off more heat into the "
                    "air than anything except the power supplies."
                ),
                expert=(
                    "The unplated board areas: GPU and CPU voltage "
                    "regulators and the four PCIe switch chips the guide "
                    "puts ahead of the twelve slots. VR loss at a few "
                    "percent of eight 1,000 W GPUs adds up; in this "
                    "illustrative ledger it is the largest air-heat source "
                    "after the PSUs."
                ),
            ),
        ),
        ServerRegion(
            id="idrac", kind="management", label="iDRAC9",
            x=64, y=32, w=22, h=8,
            description=L(
                standard=(
                    "The iDRAC9 (integrated Dell Remote Access Controller), the "
                    "server's BMC (baseboard management controller): a small "
                    "always-on computer with its own network port that wakes on "
                    "standby power, sequences the power-on, runs the fans and "
                    "watches every temperature and leak sensor. This repo has a "
                    "whole twin about it."
                ),
                novice=(
                    "A small computer inside the server that never "
                    "switches off. Dell calls it the iDRAC9, short for "
                    "integrated Dell Remote Access Controller, and the "
                    "general name for such a part is a baseboard "
                    "management controller. It has its own network "
                    "connection. It starts up on a trickle of standby "
                    "power, before the main server is on. It decides the "
                    "order in which the server's parts are powered on, "
                    "controls the fans, and watches every temperature "
                    "sensor and every leak sensor. This repo has a whole "
                    "twin about it."
                ),
                expert=(
                    "iDRAC9, the BMC: always on with its own port, wakes "
                    "on standby power, sequences power-on, runs the fans "
                    "and monitors every temperature and leak sensor. See "
                    "the iDRAC twin."
                ),
            ),
        ),
        ServerRegion(
            id="psu-bank", kind="power", label="6× 3,000 W PSU",
            x=64, y=42, w=22, h=18,
            description=L(
                standard=(
                    "Six 3,000 W Titanium-rated power supplies (Dell's technical "
                    "guide). Unlike the XE9785L twin's node, which clips onto a "
                    "rack busbar, this server carries its own supplies and "
                    "plugs into ordinary rack power strips, which is part of "
                    "what fitting a standard 19-inch rack means. Five supplies "
                    "carry full performance with one spare; three and three "
                    "tolerates losing a whole feed but may throttle. A supply "
                    "that is 94 to 96% efficient turns the rest into heat, and "
                    "that heat leaves in air through the supplies' own fans."
                ),
                novice=(
                    "The server's six power supplies, each able to deliver "
                    "3,000 watts and each with the top efficiency rating, "
                    "called Titanium. These facts come from Dell's "
                    "technical guide. This server carries its own power "
                    "supplies and plugs into the ordinary power strips "
                    "found in any rack. That is part of what it means for "
                    "it to fit a standard rack, 19 inches wide. The "
                    "XE9785L twin in this repo shows the other approach, "
                    "where a server clips onto a metal power bar built "
                    "into a special rack. The six supplies can be used in "
                    "two ways. Five can run the server at full performance "
                    "with one as a spare. Or three can be connected to "
                    "each of two separate power feeds, so the server "
                    "survives losing a whole feed, though it may have to "
                    "slow down. A supply that is 94 to 96% efficient turns "
                    "the remaining few percent into heat. That heat is "
                    "blown out by the supplies' own fans."
                ),
                expert=(
                    "Six 3,000 W Titanium PSUs (Dell's technical guide), "
                    "in-chassis on standard rack PDUs, unlike the "
                    "busbar-fed XE9785L node. 5+1 carries full "
                    "performance; 3+3 survives a feed loss but may "
                    "throttle. At 94 to 96% efficiency the loss leaves in "
                    "air through the PSU fans."
                ),
            ),
        ),
        *[_nic(i) for i in range(1, 9)],
        ServerRegion(
            id="extra-slots", kind="network", label="4 more slots",
            x=88, y=41, w=12, h=19,
            description=L(
                standard=(
                    "The other four of the twelve PCIe Gen5 x16 slots. Twelve "
                    "slots for eight GPUs is a figure Dell quotes often for "
                    "this server: after one NIC per GPU there are four left for "
                    "storage networking or DPUs (data processing units, NICs "
                    "with their own processors). How the twelve are split is "
                    "the buyer's choice; eight and four is this twin's reading. "
                    "These cards are air cooled like the NICs above them."
                ),
                novice=(
                    "The remaining four of the server's twelve slots for "
                    "add-in cards. Dell often points out that this server "
                    "has twelve slots for eight GPUs. Give each GPU one "
                    "network card and there are four slots left. They can "
                    "hold cards that connect to storage, or DPUs. A DPU, "
                    "or data processing unit, is a network card with a "
                    "processor of its own. The buyer decides how to divide "
                    "the twelve. Eight and four is how this twin reads it. "
                    "These cards are cooled by air, like the network cards "
                    "drawn above them."
                ),
                expert=(
                    "The other four of twelve PCIe Gen5 x16 slots. After "
                    "one NIC per GPU, four remain for storage networking "
                    "or DPUs. The split is the buyer's; eight and four is "
                    "this twin's reading. Air cooled."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="GPUs", value="8x NVIDIA HGX B200, 180 GB HBM3e and 1,000 W each (Dell technical guide); launch also named HGX H200"),
        Stat(label="Host", value="2x AMD EPYC 9005 (up to 192 cores each), 24 DDR5 RDIMM, up to 3 TB"),
        Stat(label="Expansion", value="12x PCIe Gen5 x16 slots behind four PCIe switches, plus one OCP 3.0 slot"),
        Stat(label="Liquid cooling", value="Cold plates on CPUs, GPUs and NVLink switches; Dell: captures 70% of generated heat"),
        Stat(label="Air cooling", value="12 fans (6 CPU tray, 6 GPU tray) for everything without a cold plate"),
        Stat(label="Power", value="6x 3,000 W Titanium PSUs; 5+1 full performance, 3+3 fault tolerant"),
        Stat(label="Storage", value="8x 2.5-inch U.2 NVMe, direct attached, plus BOSS-N1 (2x M.2)"),
        Stat(label="Form factor", value="4U, 19-inch, about 1,038 mm deep and 92 to 95 kg (Dell documents differ)"),
        Stat(label="GPUs per rack", value="Dell: up to 96 in an IR5000, which is 12 servers and 48U (twin's arithmetic)"),
        Stat(label="Heat per rack", value="About 109 kW to liquid and 47 kW to air at 12 servers (illustrative)"),
        Stat(label="Availability", value="Announced Nov 18, 2024; Dell said Q1 2025. Spec sheet and technical guide are published"),
    ],
    photo=SERVER_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerEdge XE9685L spec sheet (8x HGX B200, 12 PCIe Gen5 slots, 70% heat capture)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9685l-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell PowerEdge XE9685L product page",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe9685l",
        ),
        SourceLink(
            label="ServnetUK datasheet summarising Dell's XE9685L Technical Guide Rev. A03 (PSUs, fans, loops, slots)",
            url="https://www.servnetuk.com/datasheet/dell-poweredge-xe9685l",
        ),
        SourceLink(
            label="SiliconANGLE, Nov 18, 2024: Dell launch coverage (96 GPUs per rack, 19-inch IR5000, Q1 2025)",
            url="https://siliconangle.com/2024/11/18/dell-expands-ai-factory-new-high-powered-servers-dense-racks/",
        ),
        SourceLink(
            label="StorageReview: Dell PowerEdge XE9685L and XE7740 (H200 or B200, up to 12 PCIe Gen5 slots)",
            url="https://www.storagereview.com/news/dell-enhances-ai-infrastructure-with-poweredge-xe9685l-and-xe7740-servers",
        ),
        SourceLink(
            label="Dell Integrated Rack Scalable Systems (IR5000, rear-door heat exchangers, rack CDUs)",
            url="https://www.dell.com/en-us/dt/servers/integrated-rack-scalable-systems.htm",
        ),
    ],
)


# The Power-on page's landing prose, leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What happens inside when this liquid-cooled AI server is switched on, and where its heat goes",
    plain="What happens when a liquid-cooled eight-GPU server powers on, and where the heat goes",
    standard="What happens when a liquid-cooled 8-GPU server powers on, and where each watt leaves",
    technical="XE9685L power-on with a per-step heat ledger: liquid plus air equals draw",
    expert="XE9685L power-on trace and heat ledger",
)

POWERON_INTRO = L(
    novice=(
        "Before this machine may switch on, liquid has to be flowing over "
        "its hottest chips. Then its ordinary computer starts and its fans "
        "begin to turn. Next, eight AI chips wake up and are joined into one "
        "team, and eight network cards connect them to the rest of the data "
        "center. Last, the work arrives and the power climbs to about "
        "thirteen kilowatts. At every stage the counters on the right split "
        "that power into two piles: heat the liquid carries away, and heat "
        "the fans must blow out. Watch the two piles. The liquid ends up "
        "with 70%, the share Dell quotes, and the air pile never reaches "
        "zero."
    ),
    plain=(
        "The XE9685L is a liquid-cooled server with eight GPUs. Coolant "
        "flow is checked first, then the host boots and the fans start, "
        "then the eight GPUs wake, the NVLink switches join them into one "
        "domain, and eight network cards join the data-center fabric. Last "
        "comes full load. On every step the telemetry splits the server's "
        "power into heat carried off by liquid and heat left for the fans. "
        "The liquid share rises as the GPUs load and settles at 70%, Dell's "
        "figure. The air share never reaches zero."
    ),
    standard=(
        "The XE9685L is eight GPUs on an NVIDIA HGX board, two AMD EPYC "
        "hosts, a cold-plate loop and twelve fans in 4U. Coolant flow is "
        "verified before a GPU draws a watt, the host boots, the GPUs wake "
        "and train their memory, NVSwitch fuses them into one NVLink "
        "domain, eight NICs join the scale-out fabric, and then the load "
        "arrives. The trace keeps a heat ledger the whole way: every watt "
        "drawn is assigned to liquid or to air by the kind of part that "
        "dissipates it, and the two always sum to the draw. The liquid "
        "share starts at zero, climbs as the cold-plated parts take over "
        "the load, and settles at 70%, the capture Dell's spec sheet "
        "states. The watts are illustrative; the split is Dell's."
    ),
    technical=(
        "Power-on of a 4U DLC server: loop flow verified, PSUs and iDRAC9 "
        "on standby, dual-EPYC POST with fans up, eight GPUs out of reset "
        "with HBM training (max dwell), NVSwitch fuse (gpusInDomain 0 to "
        "8), eight NICs 1:1 with GPUs, then full load. Per-step ledger: "
        "liquidWatts + airWatts == powerWatts, routed by region kind; "
        "liquid share 0, 30, 66, 68, 62, then 70.1% at 12,980 W "
        "(illustrative watts, Dell's 70% capture)."
    ),
    expert=(
        "DLC bring-up: flow, standby, POST, gpuinit, NVLink fuse, 8 NICs, "
        "load. liquid + air == draw every step; 70.1% liquid at load."
    ),
)


# --- Flow paths (future_enhancements/11, adopted under 52) -------------------
# Where the coolant travels on this drawing, for the moving markers on the
# power-on page: from the supply bar, down past the cold plates, to the
# return bar. The lines run in the gaps beside the processors and GPUs, clear
# of their labels (the drawing is stylized, and so are these lines). The rate
# is never stated here: it is the trace's ``coolant_lpm``. The lines share
# one label because it is one loop: the legend gives the server's flow once
# and no line claims a share of it.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_TOP = _R["coolant-supply"].y + _R["coolant-supply"].h - 0.4
_BOTTOM = _R["coolant-return"].y + 0.4
_LOOP = dict(kind="coolant", label="Server coolant loop", rate_field="coolant_lpm", unit="L/min")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(id=f"loop-{name}", **_LOOP, points=[(x, _TOP), (x, _BOTTOM)])
    for name, x in (
        ("left", _R["gpu-g1"].x - 0.5),
        ("middle", (_R["gpu-g2"].x + _R["gpu-g2"].w + _R["gpu-g3"].x) / 2),
        ("right", (_R["gpu-g4"].x + _R["gpu-g4"].w + _R["nvswitch"].x) / 2),
    )
]})
