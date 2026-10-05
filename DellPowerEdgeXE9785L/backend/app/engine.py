"""Pure power-on engine for the PowerEdge XE9785L.

``simulate()`` returns the deterministic trace of what happens inside an
8-GPU AMD Instinct node from dark to accepting work. Same purity rule as
every other twin in this repo: no FastAPI, no IO, no timers, no randomness.
The frontend owns the playback clock; each ``PowerOnState`` is plain data.
``cycle_cost`` marks the long stage (GPU init and HBM3E training) so the UI
dwells on it.

The storytelling beat that separates this twin from the XE9680: at the
``mesh`` step no switch fuses anything. Twenty-eight point-to-point
Infinity Fabric links, one per GPU pair, come up together, and the
``switch_hops`` counter reads zero on every step because there is no switch
chip anywhere on a GPU-to-GPU path. The per-pair and per-GPU bandwidth
counters appear at the same moment so the trade is on screen: one pair gets
one link, 153.6 GB/s, a seventh of the GPU's 1,075.2 GB/s.

Timing, wattage and flow are illustrative but plausible for a node with
eight 1,400 W modules; the link counts and bandwidths are AMD's figures.
The ordering of ``mesh`` after ``gpuinit`` and ``fabric`` after ``mesh`` is
this twin's drawing of the hierarchy (inside first, outside second), not a
hardware gate.
"""

from __future__ import annotations

from .leveling import L
from .models import PowerOnState

GPUS = ["g1", "g2", "g3", "g4", "g5", "g6", "g7", "g8"]
FANS = ["fans-a", "fans-b"]
COOLANT = ["coolant-supply", "coolant-return"]

#: AMD's figures for the MI355X platform.
HBM_PER_GPU_GB = 288
LINKS_PER_GPU = 7
LINK_GBPS = 153.6  # bidirectional, per Infinity Fabric link
MESH_LINKS = len(GPUS) * LINKS_PER_GPU // 2  # 28
HBM_TOTAL_GB = HBM_PER_GPU_GB * len(GPUS)  # 2,304
GPU_FABRIC_GBPS = round(LINKS_PER_GPU * LINK_GBPS, 1)  # 1,075.2

#: Illustrative coolant flow through the node's cold plates (AMD recommends
#: 2.1 L/min per OAM; 8 x 2.1 = 16.8, plus the two CPU plates).
FLOW_LPM = 20.0


def _gpus() -> list[str]:
    return [f"gpu-{g}" for g in GPUS]


def _nics() -> list[str]:
    return [f"nic-{g}" for g in GPUS]


def simulate() -> list[PowerOnState]:
    """The node's journey from dark to eight meshed GPUs on the fabric, as pure data."""
    dark = dict(
        hbm_gb_online=0, links_trained=0, switch_hops=0,
        pair_gbps=0.0, gpu_fabric_gbps=0.0, nics_up=0,
    )
    meshed = dict(
        hbm_gb_online=HBM_TOTAL_GB, links_trained=MESH_LINKS, switch_hops=0,
        pair_gbps=LINK_GBPS, gpu_fabric_gbps=GPU_FABRIC_GBPS,
    )
    return [
        PowerOnState(
            step=0,
            phase="off",
            label="Racked in the IR7000, dark",
            description=L(
                novice=(
                    "The server sits in its rack, switched off. It is only "
                    "three rack units tall, about the height of three pizza "
                    "boxes stacked, yet it holds eight of the most power-hungry "
                    "chips made. That is only possible because it is cooled by "
                    "liquid. When it was pushed into the rack, connectors at "
                    "the back clicked onto two things at once: pipes that "
                    "carry coolant, and a thick metal power rail shared by "
                    "every server in the rack. Nothing is flowing and nothing "
                    "is on yet."
                ),
                plain=(
                    "The XE9785L sits in Dell's IR7000 rack, dark. At 3 OU it "
                    "is a third the height of its air-cooled sibling, the 10U "
                    "XE9785, because cold plates on the GPUs and CPUs replace "
                    "most of the heatsinks and airflow path. Sliding it in "
                    "blind-mated it to the rack's coolant manifold and to the "
                    "DC busbar the rack's power shelves feed. The node has no "
                    "power supplies of its own. No flow yet, no power."
                ),
                standard=(
                    "The XE9785L sits in an IR7000 rack, dark. It is a 3 OU "
                    "(Open Rack unit) node, a third the height of the 10U "
                    "air-cooled XE9785 that carries the same eight GPUs, "
                    "because cold plates on every GPU and CPU take over the "
                    "job the XE9785's fan wall and heatsinks do. Racking it "
                    "blind-mated two connections at the rear: quick "
                    "disconnects onto the rack's coolant manifold, and a clip "
                    "onto the DC busbar fed by the rack's shared power "
                    "shelves. The node carries no power supplies of its own. "
                    "Nothing flows and nothing is powered."
                ),
                technical=(
                    "3 OU DLC node in an IR7000 (ORv3). Blind-mate quick "
                    "disconnects to the manifold, busbar clip to shelf-fed DC "
                    "power; no in-node PSUs. The XE9785 (10U, air) carries "
                    "the same UBB. Dark, no flow."
                ),
                expert=(
                    "3 OU DLC node, IR7000, blind-mated to manifold and "
                    "busbar. No PSUs in the node. Dark, no flow."
                ),
            ),
            active_regions=[],
            power_watts=0,
            coolant_lpm=0.0,
            elapsed_seconds=0,
            **dark,
        ),
        PowerOnState(
            step=1,
            phase="coolant",
            label=L(
                standard="Coolant flows before any silicon powers on",
                novice="Coolant starts flowing before any chip gets power",
            ),
            description=L(
                novice=(
                    "The first thing that happens is not electrical. The "
                    "rack's cooling system opens the valves for this server "
                    "and checks that coolant is really flowing through the "
                    "metal plates pressed against each chip, and that "
                    "nothing is leaking. Only after that check may any chip "
                    "get power. The reason is simple: each of the eight AI "
                    "chips can use about as much electricity as a kettle, "
                    "and without flowing liquid on top of it, it would "
                    "overheat in seconds. Liquid first, then electricity."
                ),
                plain=(
                    "The rack's coolant loop opens to this node and verifies "
                    "flow through every cold plate, and the leak sensors "
                    "report dry, before a single watt reaches silicon. Each "
                    "MI355X can draw up to 1,400 W, and a cold plate with no "
                    "flow behind it cannot hold that for more than moments. "
                    "Flow here is about 20 litres per minute (illustrative; "
                    "AMD recommends 2.1 L/min per GPU module). The node's own "
                    "electronics are still dark: the rack does this work."
                ),
                standard=(
                    "Liquid before silicon, the same order the XE9712 twin "
                    "enforces. The rack's coolant loop opens to this node's "
                    "branch and verifies flow through every cold plate, and "
                    "the leak sensors report dry, before any watt reaches a "
                    "GPU. It has to be this way round: each MI355X can draw "
                    "up to 1,400 W, AMD's maximum for the liquid-cooled part, "
                    "and a cold plate with nothing flowing behind it cannot "
                    "carry that for more than moments. Coolant is PG25 (a "
                    "propylene-glycol mix) at up to 43 °C inlet by AMD's "
                    "datasheet; the flow shown, about 20 litres per minute, "
                    "is illustrative, built from AMD's recommended 2.1 L/min "
                    "per GPU module plus the two CPU plates. The node itself "
                    "is still dark."
                ),
                technical=(
                    "Branch flow verified (~20 L/min illustrative: 8 x 2.1 "
                    "L/min per OAM per AMD, plus CPU plates), leak sensing "
                    "dry, PG25 at <= 43 °C inlet. Zero node power. Flow "
                    "strictly precedes the first watt, asserted."
                ),
                expert=(
                    "Flow verified (~20 L/min, illustrative), leak-dry, PG25. "
                    "0 W. Flow before first watt."
                ),
            ),
            active_regions=COOLANT,
            power_watts=0,
            coolant_lpm=FLOW_LPM,
            elapsed_seconds=30,
            **dark,
        ),
        PowerOnState(
            step=2,
            phase="power",
            label=L(
                standard="Busbar clip energizes, iDRAC10 wakes on standby",
                novice="Power arrives from the rack rail, and the management chip (iDRAC) wakes",
            ),
            description=L(
                novice=(
                    "Now electricity arrives, not from a power supply inside "
                    "the server but from the thick shared power rail running "
                    "up the back of the rack. On a small trickle of it, the "
                    "server's built-in management computer, called the "
                    "iDRAC, starts up. It is a little always-on computer "
                    "whose job is looking after the big one: it counts what "
                    "hardware is present, watches every temperature and "
                    "leak sensor, and decides when the main processors may "
                    "start."
                ),
                plain=(
                    "The busbar clip energizes and the iDRAC10, the node's "
                    "baseboard management controller (a small always-on "
                    "computer that supervises the big one), boots on standby "
                    "power. It inventories the hardware and starts watching "
                    "temperatures and leak sensors. The power shelves that "
                    "feed the busbar sit elsewhere in the rack and are shared: "
                    "six 5,500 W supplies per 33 kW shelf, by Dell's spec."
                ),
                standard=(
                    "The busbar clip energizes and the iDRAC10 (integrated "
                    "Dell Remote Access Controller: the BMC, a small "
                    "always-on computer that supervises the node; this repo "
                    "has a twin about its predecessor) boots on standby "
                    "power, inventories the hardware, and starts watching "
                    "temperatures and leak sensors. Nothing else is on yet. "
                    "Note where the power comes from: this node has no power "
                    "supplies. The IR7000's shelves, six 5,500 W supplies to "
                    "a 33 kW shelf by Dell's spec, feed a DC busbar that "
                    "every node in the rack clips onto."
                ),
                technical=(
                    "Busbar DC up (shelf-fed, 6x 5,500 W = 33 kW per shelf); "
                    "iDRAC10 on standby, inventory, thermal and leak watch. "
                    "No compute silicon on."
                ),
                expert=(
                    "Busbar up, iDRAC10 standby: inventory, thermal and leak "
                    "watch. No compute on."
                ),
            ),
            active_regions=["busbar", "idrac", *COOLANT],
            power_watts=300,
            coolant_lpm=FLOW_LPM,
            elapsed_seconds=45,
            **dark,
        ),
        PowerOnState(
            step=3,
            phase="post",
            label="The EPYC host boots first",
            description=L(
                novice=(
                    "The two main processors, AMD EPYC chips, start up and run "
                    "their power-on self-test: they check themselves, tune "
                    "their 24 memory sticks (the slowest part of any server's "
                    "start-up), and take a roll call of everything attached. "
                    "To them, the eight AI chips are for now just eight more "
                    "devices on the list, each connected by its own ordinary "
                    "expansion link. The small fans start too, because some "
                    "parts of the board are cooled by air even here."
                ),
                plain=(
                    "The two EPYC 9005 processors boot and run POST: BIOS, "
                    "training the 24 DDR5 memory modules (the slow part of "
                    "any server boot), and enumerating PCIe devices. Each GPU "
                    "appears as a PCIe endpoint on its own Gen5 x16 link, no "
                    "different in kind from the NICs and drives. The residual "
                    "fans spin up for the parts the cold plates do not "
                    "cover. A GPU server is still a server."
                ),
                standard=(
                    "The two AMD EPYC 9005 processors boot and run POST "
                    "(power-on self-test): BIOS, DDR5 training across 24 "
                    "RDIMMs, and PCIe enumeration, the roll call of attached "
                    "devices. Each MI355X shows up as a PCIe endpoint on its "
                    "own Gen5 x16 link, addressed no differently than the "
                    "NICs and NVMe drives. The Infinity Fabric links between "
                    "the GPUs are invisible from here; they are the GPUs' "
                    "own business. The residual fans spin up: cold plates "
                    "cover the GPUs and CPUs, but regulators, drives and "
                    "NICs still shed heat into air. A GPU server is still a "
                    "server, and the host always goes first."
                ),
                technical=(
                    "Dual EPYC 9005 POST: DDR5 training across 24 RDIMMs, "
                    "PCIe Gen5 enumeration; each OAM is a x16 endpoint. The "
                    "IF mesh is not on the host bus. Residual fans on "
                    "(Dell: 4 on UBB, 8 on HPM)."
                ),
                expert=(
                    "Dual-socket POST, DDR5 train, Gen5 enumerate; OAMs are "
                    "x16 endpoints. Residual fans on."
                ),
            ),
            active_regions=["host-cpus", "nvme-bay", "idrac", "busbar", *COOLANT, *FANS],
            power_watts=1600,
            coolant_lpm=FLOW_LPM,
            elapsed_seconds=135,
            cycle_cost=2,
            **dark,
        ),
        PowerOnState(
            step=4,
            phase="gpuinit",
            label=L(
                standard="Eight MI355X wake and 2.3 TB of HBM3E comes online",
                novice="The eight AI chips wake up, and 2.3 terabytes of fast memory comes online",
            ),
            description=L(
                novice=(
                    "The longest stage. The eight AI chips come out of reset "
                    "together, load their own software, and tune the "
                    "connection to their stacked high-speed memory, "
                    "thousands of tiny adjustments per chip. When they "
                    "finish, each has 288 gigabytes of that memory ready, "
                    "2,304 gigabytes across the eight, about 2.3 terabytes. "
                    "That number matters: an AI model has to fit in memory "
                    "to run fast, and this much in one box means some models "
                    "that elsewhere must be split across several servers fit "
                    "in this one. Power use jumps from under two kilowatts to "
                    "nearly twelve, and the liquid carries the heat away."
                ),
                plain=(
                    "The longest stage. The eight MI355X GPUs come out of "
                    "reset in lockstep, load firmware, and train HBM3E, "
                    "tuning the interface to each stack of high-bandwidth "
                    "memory. When they finish, 8 x 288 GB = 2,304 GB is "
                    "online, about 2.3 TB. Capacity decides which models fit "
                    "in a box: a 405-billion-parameter model at 16-bit "
                    "precision needs about 810 GB for its weights alone, "
                    "more than an eight-GPU box of 80 GB parts holds, and it "
                    "fits here with room left for working memory. Draw goes "
                    "from about 1.6 kW to about 11.8 kW (illustrative)."
                ),
                standard=(
                    "The longest stage, so playback dwells here. The eight "
                    "MI355X come out of reset in lockstep: firmware loads, "
                    "then HBM3E training, each GPU tuning the interface to "
                    "its stacks of high-bandwidth memory, the accelerator's "
                    "version of the host's DIMM training eight times over. "
                    "When it finishes, 8 x 288 GB = 2,304 GB of HBM is "
                    "online, about 2.3 TB in one node. That is this twin's "
                    "second lesson. Capacity decides where a model can run: "
                    "a 405-billion-parameter model at 16-bit precision needs "
                    "about 810 GB for weights alone (arithmetic, not a "
                    "benchmark), more than the 640 GB of an eight-GPU H100 "
                    "box, so there it becomes a multi-node job; here it fits "
                    "in one node with room for the KV cache. Draw jumps from "
                    "about 1.6 kW to about 11.8 kW (illustrative), and all of "
                    "that new heat goes into the coolant. The GPUs are awake, "
                    "and not yet talking to each other."
                ),
                technical=(
                    "Max-dwell stage. 8x MI355X out of reset, firmware, "
                    "per-stack HBM3E training; hbmGbOnline 0 to 2,304 (8 x "
                    "288). Largest power step, ~1.6 to ~11.8 kW "
                    "(illustrative), heat into the loop. 405B at BF16 is "
                    "~810 GB of weights: one node here, multi-node on 8x "
                    "80 GB. Mesh not yet trained."
                ),
                expert=(
                    "Max dwell: 8x OAM reset, HBM3E train, 2,304 GB online. "
                    "Largest power step. Unmeshed."
                ),
            ),
            active_regions=[*_gpus(), *COOLANT, *FANS, "host-cpus"],
            power_watts=11800,
            coolant_lpm=FLOW_LPM,
            hbm_gb_online=HBM_TOTAL_GB,
            links_trained=0,
            switch_hops=0,
            pair_gbps=0.0,
            gpu_fabric_gbps=0.0,
            nics_up=0,
            elapsed_seconds=345,
            cycle_cost=5,
        ),
        PowerOnState(
            step=5,
            phase="mesh",
            label="28 Infinity Fabric links train: every pair one hop apart",
            description=L(
                novice=(
                    "This is the moment the simulation is about. The eight "
                    "chips connect to each other, and there is no switch in "
                    "the middle. Each chip has seven links, one running "
                    "straight to each of the other seven, so the eight "
                    "together have 28 links, one for every possible pair. "
                    "Any chip can reach any other in a single step, with "
                    "nothing in between: the switch counter reads zero and "
                    "stays there. The links come up as a set; the counter "
                    "goes from 0 to 28 at once. There is a price, though. "
                    "When just two chips talk, they use only their one "
                    "shared link, about a seventh of each chip's total "
                    "connection. The full speed only comes when every chip "
                    "talks to every other at once, which is exactly what AI "
                    "training and serving do most of the time."
                ),
                plain=(
                    "The scale-up fabric comes up, and there is no switch in "
                    "it. Each MI355X has seven Infinity Fabric links, one "
                    "wired straight to each peer, so the eight form a full "
                    "mesh: 28 links, one per pair, every pair one hop apart, "
                    "zero switch chips on any path. The links-trained "
                    "counter goes 0 to 28 at once, and switch hops stays 0. "
                    "The honest trade: a pair talking alone gets one link, "
                    "153.6 GB/s both directions, while a GPU's seven links "
                    "together give 1,075.2 GB/s. A switch would let that one "
                    "pair use the GPU's whole connection. The mesh wins when "
                    "everyone talks to everyone at once, as the collective "
                    "operations in training and inference do."
                ),
                standard=(
                    "The scale-up fabric comes up, and this is where the "
                    "XE9785L parts company with the XE9680. There, NVSwitch "
                    "chips sit between the eight GPUs and fuse them. Here "
                    "there is nothing between them. Each MI355X has seven "
                    "AMD Infinity Fabric links, and each link runs straight "
                    "to one of its seven peers, so the eight GPUs form a full "
                    "mesh: 28 point-to-point links, one for every pair, every "
                    "pair exactly one hop apart, and zero switch chips on "
                    "any path. The links-trained counter goes from 0 to 28 "
                    "as a set, and switch hops reads 0, as it has on every "
                    "step and always will. The mesh has an honest cost, and "
                    "it is the lesson. A single pair talking alone has one "
                    "link, 153.6 GB/s counting both directions, a seventh of "
                    "the GPU's 1,075.2 GB/s. A switched fabric would give "
                    "that pair the GPU's whole port. The mesh reaches its "
                    "full bandwidth only when every GPU talks to every other "
                    "at once, which is what all-reduce and all-to-all, the "
                    "collectives that dominate training and large-model "
                    "serving, do. No switch also means no switch to buy, "
                    "power or cool, and no hop through one."
                ),
                technical=(
                    "Switchless IF mesh up: 7 links/GPU x 153.6 GB/s "
                    "bidirectional, 28 links, diameter 1, switchHops 0 "
                    "(asserted on every step, derived from the anatomy's "
                    "link graph). linksTrained in {0, 28}. Per-pair "
                    "bandwidth is one link (153.6 GB/s, 1/7 of the GPU's "
                    "1,075.2 GB/s); a switched fabric gives a pair the full "
                    "port. Full bandwidth needs all-to-all traffic. Step "
                    "order after gpuinit is illustrative; xGMI links train "
                    "with the GPUs in practice."
                ),
                expert=(
                    "IF full mesh: 28 links, 1 hop, 0 switches. Pair = "
                    "153.6 GB/s = 1/7 of 1,075.2. Wins on all-to-all, loses "
                    "on a lone pair."
                ),
            ),
            active_regions=[*_gpus(), *COOLANT, *FANS],
            power_watts=12300,
            coolant_lpm=FLOW_LPM,
            nics_up=0,
            elapsed_seconds=375,
            cycle_cost=2,
            **meshed,
        ),
        PowerOnState(
            step=6,
            phase="fabric",
            label=L(
                standard="Eight NICs train, one per GPU, onto the scale-out fabric",
                novice="Eight network cards (NICs) connect, one per chip, to the data-center network",
            ),
            description=L(
                novice=(
                    "Now the box reaches outward. Eight network cards, called "
                    "NICs, one for each AI chip, connect to the network "
                    "switch at the top of the rack, each at 400 gigabits per "
                    "second. The data-center network they join is called the "
                    "fabric. Inside the box, the chips talk over their direct "
                    "links; to reach chips in other servers, each uses its "
                    "own network card, so none waits behind the others. "
                    "Mind the units: network speed is counted in bits and "
                    "the in-box links in bytes, eight bits to a byte. "
                    "Counted the same way, one network card carries about "
                    "two thirds of what a single in-box link does. The "
                    "timeline shows this after the in-box links to keep "
                    "inside and outside apart; on a real server neither "
                    "waits for the other."
                ),
                plain=(
                    "Eight 400 GbE NICs, one per GPU, train their links to "
                    "the leaf switch and the NICs counter climbs to eight. "
                    "Dell pairs this family with AMD Pensando Pollara 400 AI "
                    "NICs and reserves eight PCIe slots for this compute "
                    "fabric. Past the node, GPUs reach each other by RDMA "
                    "through their own NIC. Units: 400 Gb/s is about 50 GB/s "
                    "each way, 100 GB/s both ways, against 153.6 GB/s for "
                    "one Infinity Fabric link, so a NIC carries about two "
                    "thirds of one in-box link. The trace shows this after "
                    "the mesh to draw the hierarchy; real NICs train when "
                    "the host loads their drivers."
                ),
                standard=(
                    "Now the node reaches outward. Eight 400 GbE NICs, one "
                    "dedicated to each GPU, train links to the leaf switch "
                    "and the NICs counter reaches eight. Dell's launch "
                    "material pairs the XE9785 family with AMD Pensando "
                    "Pollara 400 AI NICs, and Dell reserves eight PCIe slots "
                    "for this compute fabric and four more for storage. Each "
                    "GPU gets a private on-ramp: remote GPUs do RDMA (remote "
                    "direct memory access, where the NIC moves data without "
                    "the host CPU) into its memory without queueing behind "
                    "seven siblings. Mind the units, because this is where "
                    "the mesh's per-pair figure looks different. 400 Gb/s is "
                    "about 50 GB/s each way, 100 GB/s counted both ways, and "
                    "one Infinity Fabric link is 153.6 GB/s both ways. A "
                    "GPU's own NIC carries about two thirds of what one "
                    "in-box link does, and its seven links together carry "
                    "about ten times the NIC. The order of these two steps "
                    "is this twin's drawing of inside-then-outside, not a "
                    "dependency; real NIC links train when their drivers "
                    "load."
                ),
                technical=(
                    "8x 400 GbE (Pollara 400) train to the leaf, 1:1 with "
                    "GPUs; 8 compute-fabric slots + 4 storage slots per "
                    "Dell. 100 GB/s bidirectional per NIC vs 153.6 per IF "
                    "link and 1,075.2 per GPU in-box (~10.8:1). "
                    "Mesh-then-fabric is illustrative ordering, not a gate."
                ),
                expert=(
                    "8x 400 GbE, 1:1 NIC:GPU. 100 vs 1,075.2 GB/s in-box, "
                    "~1:10.8. Order illustrative."
                ),
            ),
            active_regions=[*_nics(), *COOLANT, *FANS],
            power_watts=12900,
            coolant_lpm=FLOW_LPM,
            nics_up=8,
            elapsed_seconds=435,
            cycle_cost=2,
            **meshed,
        ),
        PowerOnState(
            step=7,
            phase="ready",
            label="Burn-in passed, the node joins the cluster",
            description=L(
                novice=(
                    "Health checks sweep the whole machine: every chip, every "
                    "one of the 28 links between them, every network card and "
                    "every memory stack, all tested under full load while the "
                    "liquid holds the temperature steady. Then the server "
                    "reports to the cluster's job scheduler and starts "
                    "accepting work, drawing about fourteen kilowatts in "
                    "this illustrative timeline. Look at the counters one "
                    "last time: 28 links, 2.3 terabytes of memory, eight "
                    "network cards, and zero switches between any two chips."
                ),
                plain=(
                    "Burn-in sweeps the node: every GPU, all 28 Infinity "
                    "Fabric links, every NIC and HBM stack under load while "
                    "the loop holds temperature. Then the node registers "
                    "with the scheduler at about 14 kW (illustrative). Final "
                    "counters: 28 links, 0 switch hops, 2,304 GB of HBM, "
                    "8 NICs. Eight nodes' worth of mesh never merge into a "
                    "bigger one; past the node, scale is the fabric's job."
                ),
                standard=(
                    "Health checks and a burn-in workload sweep the node: "
                    "every GPU, all 28 Infinity Fabric links, every NIC and "
                    "HBM stack, exercised while the loop holds temperature. "
                    "Then the node registers with the cluster scheduler and "
                    "accepts work at about 14 kW (illustrative). The counters "
                    "tell the whole story: 28 links, 0 switch hops, 2,304 GB "
                    "of HBM, 8 NICs. The mesh is the node, and it does not "
                    "grow when the node joins a cluster; past the sheet "
                    "metal, scale is the fabric's job, as it is for the "
                    "XE9680. What differs is inside: a switchless mesh with "
                    "2.3 TB behind it, so more models fit before the fabric "
                    "has to be involved at all."
                ),
                technical=(
                    "Burn-in across GPUs, 28 IF links, NICs, HBM3E under "
                    "thermal load; node joins the scheduler at ~14 kW "
                    "(illustrative). Final: linksTrained 28, switchHops 0, "
                    "hbmGbOnline 2,304, nicsUp 8. Mesh is node-bounded."
                ),
                expert=(
                    "Burn-in, join scheduler, ~14 kW. 28 links, 0 hops, "
                    "2,304 GB, 8 NICs."
                ),
            ),
            active_regions=[
                *_gpus(), *_nics(), *COOLANT, *FANS,
                "host-cpus", "nvme-bay", "idrac", "busbar",
            ],
            power_watts=14000,
            coolant_lpm=FLOW_LPM,
            nics_up=8,
            elapsed_seconds=600,
            **meshed,
        ),
    ]
