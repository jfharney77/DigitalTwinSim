"""Pure power-on engine for the PowerEdge XE9780.

``simulate()`` returns the deterministic trace of what happens inside an
air-cooled 8-GPU HGX B300 server from dark to accepting work. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock; each ``PowerOnState`` is
plain data. ``cycle_cost`` marks the long stage (the GPU tray's bring-up)
so the UI dwells on it.

The storytelling beat that separates this twin from the XE9680: at the
``ports`` step the eight scale-out ports that come up are on the GPU
baseboard. ``pcie_slots_used_for_gpu_networking`` reads zero on every step,
and it is not a constant typed in here: ``slots_on_gpu_fabric_paths()``
walks the anatomy's wiring from each GPU to its port and counts the PCIe
slots it passes through.

Wattage, fan power, fan duty and timing are illustrative but plausible for
a server with eight 1,100 W modules; the counts (GPUs, SuperNICs, ports,
slots, fans, supplies) and the per-GPU memory are Dell's. The step that
proves the GPU fans before the tray gets power, and the order of ``nvlink``
before ``ports``, are this twin's reading of a sensible sequence, not a
published Dell interlock.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import NodeAnatomy, PowerOnState, ScenarioState
from .scenarios import DEAD_GPU, PORT_DOWN, port_down_rows

GPUS = ["g1", "g2", "g3", "g4", "g5", "g6", "g7", "g8"]
GPU_FANS = ["gpu-fans-a", "gpu-fans-b", "gpu-fans-c"]
PSUS = ["psu-a", "psu-b"]

#: Dell's product-page figures for the B300 build.
HBM_PER_GPU_GB = 270
GPU_WATTS = 1100
HBM_TOTAL_GB = HBM_PER_GPU_GB * len(GPUS)  # 2,160
#: Dell's PCIe card-slot counts for the two builds of this chassis.
SLOTS_B300 = 4
SLOTS_B200 = 12
#: Dell: twelve 3,200 W supplies. One bank of six, if split six and six.
PSU_WATTS = 3200
PSU_COUNT = 12


def _ids(prefix: str) -> list[str]:
    return [f"{prefix}-{g}" for g in GPUS]


def fabric_path(anatomy: NodeAnatomy, gpu_id: str) -> list[str]:
    """The regions a GPU's scale-out traffic passes through on its way out,
    in order, following the anatomy's ``fabric`` links from the GPU until a
    ``fabricport`` region is reached. Raises if the wiring does not lead to
    one."""
    kind = {r.id: r.kind for r in anatomy.regions}
    nxt: dict[str, list[str]] = {}
    for link in anatomy.links:
        if link.kind == "fabric":
            nxt.setdefault(link.a, []).append(link.b)
    path = [gpu_id]
    here = gpu_id
    while kind[here] != "fabricport":
        onward = nxt.get(here, [])
        if len(onward) != 1 or onward[0] in path:
            raise ValueError(f"{gpu_id}: no single fabric path from {here}")
        here = onward[0]
        path.append(here)
    return path


def slots_on_gpu_fabric_paths(anatomy: NodeAnatomy) -> int:
    """How many PCIe card slots carry a GPU's scale-out port: the number of
    distinct ``slot`` regions on any GPU-to-port path. On HGX B300 the path
    is GPU, SuperNIC, OSFP cage, all on the baseboard, so this is zero."""
    kind = {r.id: r.kind for r in anatomy.regions}
    used: set[str] = set()
    for region in anatomy.regions:
        if region.kind == "gpu":
            used.update(r for r in fabric_path(anatomy, region.id) if kind[r] == "slot")
    return len(used)


def port_loads(dead: list[str], split: str) -> dict[str, float]:
    """The cross-server payload each live port carries, in healthy shares
    (one GPU's payload is one share), when the GPUs in ``dead`` have lost
    their own port.

    ``fixed``: each stranded share is handed whole to one other GPU's port,
    the least loaded one, nearest after the dead GPU. ``even``: the whole
    payload is cut afresh over the live ports."""
    live = [g for g in GPUS if g not in dead]
    if not live:
        raise ValueError("no live port: the cross-server phase cannot run")
    if split == "even":
        return {g: len(GPUS) / len(live) for g in live}
    if split != "fixed":
        raise ValueError(f"unknown split {split!r}")
    loads = {g: 1.0 for g in live}
    for d in dead:
        loads[neighbour_for(d, loads)] += 1.0
    return loads


def neighbour_for(dead_gpu: str, loads: dict[str, float]) -> str:
    """The live GPU that takes a stranded share under the fixed split."""
    at = GPUS.index(dead_gpu)
    return min(
        loads, key=lambda g: (loads[g], (GPUS.index(g) - at) % len(GPUS))
    )


def cross_time_factor(ports_up: int, split: str) -> float:
    """Time of the cross-server phase with ``ports_up`` ports, over its time
    with all eight: the load on the busiest port. A bandwidth bound only; it
    ignores latency and the NVLink hop."""
    if not 0 < ports_up <= len(GPUS):
        raise ValueError(f"ports_up must be 1 to {len(GPUS)}, not {ports_up}")
    return max(port_loads(GPUS[ports_up:], split).values())


def detour_path(anatomy: NodeAnatomy, from_gpu: str, to_gpu: str) -> list[str]:
    """The road a GPU's traffic takes through another GPU's port: over NVLink
    to that GPU, then out along that GPU's own path. Raises if either GPU has
    no NVLink wire to the switches."""
    wired = {l.a: l.b for l in anatomy.links if l.kind == "nvlink"}
    if from_gpu not in wired or wired.get(to_gpu) != wired[from_gpu]:
        raise ValueError(f"no NVLink route from {from_gpu} to {to_gpu}")
    return [from_gpu, wired[from_gpu], *fabric_path(anatomy, to_gpu)]


def _simulate_port_down() -> list[ScenarioState]:
    """GPU 5's port fails on a server that is doing its job. Everything not
    about the ports is the default trace's last step, unchanged."""
    ready = simulate()[-1]
    kind = {r.id: r.kind for r in ANATOMY.regions}
    states = []
    for i, row in enumerate(port_down_rows()):
        down = [DEAD_GPU] if row["down"] else []
        live = [g for g in GPUS if g not in down]
        paths = [fabric_path(ANATOMY, f"gpu-{g}") for g in live]
        detours: list[list[str]] = []
        shares = None
        if row["split"] is not None:
            loads = port_loads(down, row["split"])
            shares = max(loads.values())
            if row["split"] == "fixed":
                takers = [neighbour_for(d, {g: 1.0 for g in live}) for d in down]
            else:
                takers = live if down else []
            detours = [
                detour_path(ANATOMY, f"gpu-{d}", f"gpu-{t}")
                for d in down
                for t in takers
            ]
        elif not down:
            shares = 1.0
        dead_regions = [f"{part}-{g}" for g in down for part in ("supernic", "port")]
        states.append(
            ScenarioState(
                **ready.model_dump(
                    exclude={
                        "step", "phase", "label", "description",
                        "active_regions", "gpu_fabric_ports_up",
                        "pcie_slots_used_for_gpu_networking",
                        "elapsed_seconds", "cycle_cost",
                    }
                ),
                step=i,
                phase=row["phase"],
                label=row["label"],
                description=row["description"],
                active_regions=[
                    r for r in ready.active_regions if r not in dead_regions
                ],
                gpu_fabric_ports_up=len(live),
                pcie_slots_used_for_gpu_networking=len(
                    {r for p in [*paths, *detours] for r in p if kind[r] == "slot"}
                ),
                elapsed_seconds=ready.elapsed_seconds + i,
                cycle_cost=row.get("cost", 1),
                dead_regions=dead_regions,
                detour_paths=detours,
                shares_on_busiest_port=shares,
                cross_time_factor=shares,
            )
        )
    return states


def simulate(scenario: str | None = None) -> list[PowerOnState]:
    """The server's journey from dark to eight GPUs on the fabric, as pure data.

    ``scenario="port-down"`` plays one port failing on the running server
    instead. An unknown id is a ``ValueError``."""
    if scenario == PORT_DOWN:
        return _simulate_port_down()
    if scenario is not None:
        raise ValueError(f"unknown scenario {scenario!r}")
    slots_used = slots_on_gpu_fabric_paths(ANATOMY)
    dark = dict(
        hbm_gb_online=0, gpus_in_domain=0, gpu_fabric_ports_up=0,
        pcie_slots_used_for_gpu_networking=slots_used,
    )
    return [
        PowerOnState(
            step=0,
            phase="off",
            label="Racked and cabled, dark",
            description=L(
                novice=(
                    "The server sits in its rack, switched off. It is big: "
                    "about 44 centimetres tall, the space ten ordinary "
                    "servers would take, and it can weigh as much as two "
                    "adults. Most of that height is room for air to move, "
                    "because this machine is cooled only by fans. Eight "
                    "network cables are already plugged in. Notice where "
                    "they go: not into add-in cards belonging to the main "
                    "computer, but into eight sockets that are part of the "
                    "board the AI chips sit on. Nothing is powered yet."
                ),
                plain=(
                    "The XE9780 sits in a standard rack, dark. It is 439.5 mm "
                    "tall, a 10U space, and up to 156 kg, and it is cooled by "
                    "air alone, which is what the height is for. Eight fabric "
                    "cables are already seated in eight OSFP cages. Those "
                    "cages belong to the GPU tray, not to cards in the "
                    "host's PCIe slots. The counter for slots used by GPU "
                    "networking reads zero now and will read zero at the "
                    "end. No power yet."
                ),
                standard=(
                    "The XE9780 sits in a standard 19-inch rack, dark. It is "
                    "439.5 mm tall, which is a 10U space, and up to 156 kg "
                    "(Dell's figures), and it is cooled by air alone: the "
                    "height buys heatsink volume and a straight path for "
                    "air. Its liquid-cooled sibling, the XE9780L, fits the "
                    "same HGX B300 baseboard into 3 OU (Open Rack units). "
                    "Eight fabric cables are already seated in eight OSFP "
                    "cages, and the cages are part of the GPU tray. No "
                    "network card had to be fitted to a PCIe slot to give "
                    "the GPUs a way out, so the counter this twin is built "
                    "around, PCIe slots used for GPU networking, reads zero "
                    "before anything has happened. Nothing is powered."
                ),
                technical=(
                    "10U-class air-cooled chassis (439.5 mm, up to 156 kg), "
                    "19-inch rack, static rails. Eight OSFP cages on the HGX "
                    "tray are cabled; pcieSlotsUsedForGpuNetworking = 0, "
                    "derived from the anatomy's GPU-to-port paths. XE9780L "
                    "is the 3 OU DLC sibling. Dark."
                ),
                expert=(
                    "10U-class air chassis, cabled on 8 tray OSFP cages. "
                    "Slots for GPU fabric = 0. Dark."
                ),
            ),
            active_regions=[],
            power_watts=0,
            fan_watts=0,
            fan_percent=0,
            elapsed_seconds=0,
            **dark,
        ),
        PowerOnState(
            step=1,
            phase="standby",
            label=L(
                standard="AC reaches the supplies, iDRAC10 wakes on standby",
                novice="Mains power arrives, and the management chip (iDRAC) wakes",
            ),
            description=L(
                novice=(
                    "Mains electricity reaches the server's twelve power "
                    "supplies. They do not switch the whole machine on. They "
                    "feed a small trickle to the built-in management "
                    "computer, called the iDRAC. It is a little always-on "
                    "computer whose job is looking after the big one: it "
                    "counts what hardware is present, reads every "
                    "temperature sensor, and controls every fan. It also "
                    "decides when each part of the machine may start. "
                    "Everything else is still off."
                ),
                plain=(
                    "AC power reaches the twelve 3,200 W supplies and they "
                    "bring up standby power only. On it, the iDRAC10 boots: "
                    "the baseboard management controller, a small always-on "
                    "computer that supervises the server. It inventories the "
                    "hardware, starts reading temperatures and takes charge "
                    "of the fans. Draw is about 120 W (illustrative). No "
                    "processor and no GPU has power."
                ),
                standard=(
                    "AC reaches the twelve 3,200 W Titanium power supplies, "
                    "and they bring up standby power only. On it the iDRAC10 "
                    "(integrated Dell Remote Access Controller: the BMC, a "
                    "small always-on computer that supervises the server) "
                    "boots, inventories the hardware, and takes over the "
                    "thermal sensors and the fan controller. In an "
                    "air-cooled server at this power that fan loop is not "
                    "housekeeping; it is the thing that will keep eight "
                    "1,100 W GPUs inside their limits. Draw is about 120 W "
                    "(illustrative). No compute silicon is on, and the "
                    "supplies are drawn as two banks of six, one per feed, "
                    "which is this twin's assumption about the redundancy "
                    "split."
                ),
                technical=(
                    "12x 3,200 W Titanium PSUs on standby rail; iDRAC10 up: "
                    "inventory, thermal sensors, fan control. ~120 W "
                    "(illustrative). 6 + 6 bank split is assumed, not "
                    "Dell-published in what this twin opened. No compute on."
                ),
                expert=(
                    "Standby rail, iDRAC10 up: inventory, thermals, fan "
                    "control. ~120 W. No compute on."
                ),
            ),
            active_regions=["idrac", *PSUS],
            power_watts=120,
            fan_watts=0,
            fan_percent=0,
            elapsed_seconds=20,
            **dark,
        ),
        PowerOnState(
            step=2,
            phase="post",
            label="The Xeon 6 host boots first",
            description=L(
                novice=(
                    "The two main processors, Intel Xeon chips, start up and "
                    "run their power-on self-test: they check themselves, "
                    "tune their 32 memory sticks (the slowest part of any "
                    "server's start-up), and take a roll call of everything "
                    "attached. The five fans that cool this part of the "
                    "machine start with them. In the roll call, look at the "
                    "expansion slots. This build has four, and not one holds "
                    "a network card for the AI chips, because that hardware "
                    "is somewhere else: on the AI chips' own board, which is "
                    "still switched off."
                ),
                plain=(
                    "The two Xeon 6 processors boot and run POST: BIOS, "
                    "training the 32 DDR5 memory modules (the slow part of "
                    "any server boot), and enumerating PCIe devices. The "
                    "five CPU fans start with them. A B300 build has four "
                    "PCIe card slots where a B200 build of this chassis has "
                    "up to twelve, and none of the four holds a GPU's "
                    "network card. The GPU tray is still unpowered. Draw is "
                    "about 1.5 kW (illustrative)."
                ),
                standard=(
                    "The two Intel Xeon 6 processors boot and run POST "
                    "(power-on self-test): BIOS, DDR5 training across 32 "
                    "RDIMMs, and PCIe enumeration, the roll call of attached "
                    "devices. The five CPU fans start with the host. This is "
                    "a good moment to count card slots. Dell lists four "
                    "Gen5 x16 slots on a B300 build and up to twelve on a "
                    "B200 build of the same chassis: eight 75 W slots and "
                    "four 150 W ones. Reading those eight as the per-GPU NIC "
                    "slots is this twin's inference, in line with how the "
                    "XE9680 is built, and it fits the arithmetic: eight "
                    "slots fewer here, eight ports on the GPU board. The "
                    "four that remain are for storage networking or a DPU "
                    "(data processing unit). The GPU tray is still dark. "
                    "Draw is about 1.5 kW (illustrative)."
                ),
                technical=(
                    "Dual Xeon 6 POST: DDR5 training across 32 RDIMMs, PCIe "
                    "Gen5 enumeration; 5 CPU fans on. Card slots: 4x x16 "
                    "FHHL 150 W (B300) against up to 12 (B200: 8x 75 W + 4x "
                    "150 W); 12 - 4 = 8 = on-board ports. Tray unpowered. "
                    "~1.5 kW (illustrative)."
                ),
                expert=(
                    "Dual-socket POST, DDR5 train, Gen5 enumerate. 4 host "
                    "slots (B200: 12). Tray dark. ~1.5 kW."
                ),
            ),
            active_regions=["host-cpus", "nvme-bay", "cpu-fans", "idrac", *PSUS],
            power_watts=1500,
            fan_watts=120,
            fan_percent=30,
            elapsed_seconds=140,
            cycle_cost=2,
            **dark,
        ),
        PowerOnState(
            step=3,
            phase="airflow",
            label=L(
                standard="Fifteen GPU fans prove airflow before the tray gets power",
                novice="The fifteen fans for the AI chips spin up and are checked first",
            ),
            description=L(
                novice=(
                    "Before the AI chips are allowed any electricity, their "
                    "fans have to be turning. There are fifteen of them, and "
                    "the management computer spins them up and checks that "
                    "each one reports a speed. The reason is simple. Each of "
                    "the eight AI chips can use about as much power as a "
                    "small electric heater, all of it turning into heat, and "
                    "the only thing carrying that heat away in this machine "
                    "is moving air. A chip that hot with still air around it "
                    "would overheat in seconds. So: air first, then power. "
                    "The fans themselves use a noticeable amount of "
                    "electricity, and that amount will grow."
                ),
                plain=(
                    "The iDRAC10 spins up the fifteen GPU fans and checks "
                    "that every one reports a speed before the GPU tray is "
                    "given power. Eight GPUs at 1,100 W each put about 8.8 kW "
                    "of heat into one tray, and air is the only thing "
                    "removing it. All twenty fans now run at about 45% and "
                    "draw about 400 W (illustrative). The order shown, fans "
                    "proven and then tray power, is this twin's reading of a "
                    "sensible sequence; Dell does not publish the interlock."
                ),
                standard=(
                    "The second lesson of this twin. The iDRAC10 brings the "
                    "fifteen GPU fans up to a starting speed and confirms a "
                    "tachometer reading from each before the HGX tray is "
                    "released from reset. It has to be this way round: eight "
                    "GPUs at 1,100 W each will put about 8.8 kW into one "
                    "tray, and in this chassis air is the only coolant. "
                    "Where the liquid-cooled twins in this repo verify "
                    "coolant flow before silicon, this one verifies airflow. "
                    "All twenty fans now run at about 45% and draw about "
                    "400 W; both numbers are illustrative, since Dell "
                    "publishes fan counts and not fan power. The ordering is "
                    "this twin's reading of a sensible sequence, not a "
                    "published Dell interlock. The fan share only grows "
                    "from here, because fan power rises with roughly the "
                    "cube of speed."
                ),
                technical=(
                    "15 GPU fans to start duty, tach verified per fan, "
                    "before tray reset release; 5 CPU fans already on. ~45% "
                    "duty, ~400 W fan power (both illustrative; Dell "
                    "publishes counts only). Air is the only coolant for "
                    "~8.8 kW of GPU heat. Sequence is the twin's reading, "
                    "not a documented interlock."
                ),
                expert=(
                    "GPU fans up and tach-verified before tray power. ~45%, "
                    "~400 W (illustrative). Twin's sequencing."
                ),
            ),
            active_regions=[*GPU_FANS, "cpu-fans", "idrac", "host-cpus", *PSUS],
            power_watts=1900,
            fan_watts=400,
            fan_percent=45,
            elapsed_seconds=170,
            **dark,
        ),
        PowerOnState(
            step=4,
            phase="gpuinit",
            label=L(
                standard="The HGX tray wakes as one board: GPUs and SuperNICs together",
                novice="The AI board wakes: eight AI chips and their eight network chips together",
            ),
            description=L(
                novice=(
                    "The longest stage. The board that holds the eight AI "
                    "chips gets power, and everything on it wakes together. "
                    "That includes the eight network chips, because they are "
                    "part of this board now and no longer separate cards. "
                    "The AI chips load their own software and tune the "
                    "connection to their stacked high-speed memory, "
                    "thousands of tiny adjustments per chip. When they "
                    "finish, each has 270 gigabytes of that memory ready, "
                    "2,160 gigabytes across the eight. Power use jumps from "
                    "about two kilowatts to more than eight, and the fans "
                    "speed up to match. There is a price for putting the "
                    "network on this board: it is one large part now. If a "
                    "network chip fails, the repair involves the same tray "
                    "as the AI chips."
                ),
                plain=(
                    "The longest stage. The HGX B300 tray gets power and "
                    "wakes as one board: eight GPUs come out of reset, load "
                    "firmware and train their HBM3E memory, and the eight "
                    "ConnectX-8 SuperNICs on the same board power up with "
                    "them. When training finishes, 8 x 270 GB = 2,160 GB of "
                    "GPU memory is online (270 GB is Dell's figure). Draw "
                    "goes from about 1.9 kW to about 8.4 kW (illustrative) "
                    "and the fans climb to about 60%. The cost of the "
                    "integration shows here: GPUs and network are one unit "
                    "to bring up, and one unit to service."
                ),
                standard=(
                    "The longest stage, so playback dwells here. The HGX "
                    "B300 tray is released and wakes as one board. Eight "
                    "Blackwell Ultra GPUs come out of reset in lockstep, "
                    "load firmware and train HBM3E, each tuning the "
                    "interface to its stacks of high-bandwidth memory. The "
                    "eight ConnectX-8 SuperNICs power up in the same step, "
                    "because they are on the same baseboard: there is no "
                    "separate moment at which a network card in a slot is "
                    "found and started. When training finishes, 8 x 270 GB "
                    "= 2,160 GB of HBM is online. That uses Dell's 270 GB "
                    "per GPU, which agrees with the 2.1 TB on NVIDIA's HGX "
                    "page; NVIDIA's reference architecture says 288 GB. "
                    "Draw jumps from about 1.9 kW to about 8.4 kW and fan "
                    "duty to about 60% (illustrative). This is also where "
                    "the idea's cost sits. One board now carries GPUs, "
                    "NVLink switches and NICs, so it is one thing to wake, "
                    "one thing to qualify, and one thing to pull if any "
                    "part of it fails. The ports are powered but not yet "
                    "linked."
                ),
                technical=(
                    "Max-dwell stage. HGX B300 tray out of reset as a unit: "
                    "8x SXM6 firmware load and HBM3E training, 8x ConnectX-8 "
                    "powered on the same baseboard. hbmGbOnline 0 to 2,160 "
                    "(8 x 270, Dell; NVIDIA RA: 288). Largest power step, "
                    "~1.9 to ~8.4 kW, fans ~60% (illustrative). "
                    "gpuFabricPortsUp still 0. Integration cost: one FRU "
                    "path for GPUs, switches and NICs (twin's reading)."
                ),
                expert=(
                    "Max dwell: tray up as a unit, 8x HBM3E train, 2,160 GB "
                    "online, CX-8 powered with it. Largest power step. "
                    "Ports down."
                ),
            ),
            active_regions=[
                *_ids("gpu"), *_ids("supernic"), *GPU_FANS, "cpu-fans",
                "host-cpus", *PSUS,
            ],
            power_watts=8400,
            fan_watts=700,
            fan_percent=60,
            hbm_gb_online=HBM_TOTAL_GB,
            gpus_in_domain=0,
            gpu_fabric_ports_up=0,
            pcie_slots_used_for_gpu_networking=slots_used,
            elapsed_seconds=400,
            cycle_cost=5,
        ),
        PowerOnState(
            step=5,
            phase="nvlink",
            label="NVLink joins the eight GPUs inside the tray",
            description=L(
                novice=(
                    "The eight AI chips now connect to each other. They do "
                    "it through switch chips that sit on their own board, "
                    "using a very fast private link called NVLink. Once the "
                    "links are up, software can treat the eight chips "
                    "almost as one large one. The counter goes from zero to "
                    "eight in a single move; there is no in-between. This "
                    "group never grows past eight. To work with AI chips in "
                    "other servers, each chip needs a road out of the box, "
                    "and that is the next step."
                ),
                plain=(
                    "The NVLink switches on the baseboard train their links "
                    "and join the eight GPUs into one domain: the counter "
                    "goes from 0 to 8 at once. NVLink is NVIDIA's "
                    "GPU-to-GPU interconnect, here at 1.8 TB/s per GPU "
                    "(NVIDIA's figure). The domain is eight GPUs wide and "
                    "stays that wide, which is the XE9680 twin's subject. "
                    "Everything past it has to leave through the SuperNICs."
                ),
                standard=(
                    "The scale-up fabric comes up. The NVLink switch chips "
                    "on the baseboard train their links and join the eight "
                    "GPUs into one domain, and GPUs in domain goes from 0 "
                    "to 8 in one move with no partial state. This is "
                    "fifth-generation NVLink at 1.8 TB/s per GPU and "
                    "14.4 TB/s across the eight, by NVIDIA's figures. The "
                    "domain stops at eight, as it does in the XE9680 twin, "
                    "whose whole subject is that boundary. What this twin "
                    "adds is the next sentence: the way past the boundary "
                    "is on this same board. Showing NVLink before the "
                    "ports is this twin's drawing of inside first and "
                    "outside second, not a hardware gate."
                ),
                technical=(
                    "NVLink 5 switches train; gpusInDomain 0 to 8, atomic. "
                    "1.8 TB/s per GPU, 14.4 TB/s total (NVIDIA). Domain is "
                    "tray-bounded. Ordering before ports is illustrative, "
                    "not a gate."
                ),
                expert=(
                    "NVLink 5 up: domain of 8, atomic, 1.8 TB/s per GPU. "
                    "Order illustrative."
                ),
            ),
            active_regions=[*_ids("gpu"), "nvswitch", *GPU_FANS, "cpu-fans", *PSUS],
            power_watts=8900,
            fan_watts=700,
            fan_percent=60,
            hbm_gb_online=HBM_TOTAL_GB,
            gpus_in_domain=8,
            gpu_fabric_ports_up=0,
            pcie_slots_used_for_gpu_networking=slots_used,
            elapsed_seconds=420,
            cycle_cost=2,
        ),
        PowerOnState(
            step=6,
            phase="ports",
            label="Eight on-board ports train: the network leaves from the GPU board",
            description=L(
                novice=(
                    "This is the moment the simulation is about. Eight "
                    "network connections come up, one for each AI chip, and "
                    "the ports counter goes from zero to eight. Look at "
                    "where they are. Each AI chip's traffic goes to a "
                    "network chip on the same board, and from there to a "
                    "cable socket that is also part of that board. It never "
                    "visits the main computer's expansion slots. The "
                    "counter for slots used by this networking still reads "
                    "zero, and it reads zero because of how the machine is "
                    "wired, not because someone chose not to count. In the "
                    "previous generation the same job took eight separate "
                    "cards in eight slots. The trade is that you no longer "
                    "choose the network chip. It comes with the board."
                ),
                plain=(
                    "The eight OSFP ports on the GPU tray train their links "
                    "to the leaf switch, and GPU fabric ports up goes from "
                    "0 to 8. Each GPU's road out is GPU, then its own "
                    "ConnectX-8 SuperNIC, then its own OSFP cage, all on "
                    "the HGX baseboard. No PCIe card slot is on that path, "
                    "so slots used for GPU networking stays 0. NVIDIA rates "
                    "each SuperNIC at up to 800 Gb/s. The cost: the NIC is "
                    "fixed by the baseboard, and a B300 build has four card "
                    "slots where a B200 build has up to twelve."
                ),
                standard=(
                    "Now the server reaches outward, and this is where the "
                    "XE9780 parts company with the XE9680. There, eight NIC "
                    "cards in eight PCIe slots carried the GPUs' scale-out "
                    "traffic. Here the eight OSFP cages on the GPU tray "
                    "train their links to the leaf switch and GPU fabric "
                    "ports up goes from 0 to 8. Each GPU's path out is "
                    "short and entirely on the HGX baseboard: GPU, its own "
                    "ConnectX-8 SuperNIC, its own OSFP cage. NVIDIA's "
                    "reference architecture describes the ConnectX-8 as "
                    "integrated onto the HGX B300 baseboard at one per GPU, "
                    "up to 800 Gb/s each; Dell's specification lists the "
                    "eight embedded OSFP cages as the B300 default. PCIe "
                    "slots used for GPU networking reads 0, as it has on "
                    "every step, and the number is computed by walking "
                    "those paths. The costs are real. The NIC is not a "
                    "choice any more, the port count is eight and fixed, "
                    "and a network fault is a GPU-tray service event. What "
                    "speed a port runs at depends on the optics and the "
                    "switch at the other end, which this twin does not "
                    "model."
                ),
                technical=(
                    "8 embedded OSFP cages (Dell) driven by 8 on-board "
                    "ConnectX-8 (NVIDIA: integrated, 1:1 with GPUs, up to "
                    "800 Gb/s each) train to the leaf. gpuFabricPortsUp 0 "
                    "to 8; pcieSlotsUsedForGpuNetworking 0, computed from "
                    "the anatomy's GPU-to-port paths. Host card slots: 4 "
                    "(B200: 12). Trade: fixed NIC, fixed port count, NIC "
                    "service is tray service. Link speed not modelled."
                ),
                expert=(
                    "8 on-board CX-8 OSFP ports up, 1:1 with GPUs. Slots "
                    "for GPU fabric = 0 (B200: 8 of 12). NIC fixed by the "
                    "baseboard."
                ),
            ),
            active_regions=[
                *_ids("supernic"), *_ids("port"), *_ids("gpu"), *GPU_FANS,
                "cpu-fans", *PSUS,
            ],
            power_watts=9300,
            fan_watts=800,
            fan_percent=65,
            hbm_gb_online=HBM_TOTAL_GB,
            gpus_in_domain=8,
            gpu_fabric_ports_up=8,
            pcie_slots_used_for_gpu_networking=slots_used,
            elapsed_seconds=450,
            cycle_cost=2,
        ),
        PowerOnState(
            step=7,
            phase="ready",
            label="Burn-in passed, the server joins the cluster",
            description=L(
                novice=(
                    "Health checks sweep the whole machine: every AI chip, "
                    "every link between them, every network port and every "
                    "memory stack, all tested under full load. Then the "
                    "server reports to the cluster's job scheduler and "
                    "starts accepting work. At full load it draws about "
                    "thirteen kilowatts in this illustrative timeline, and "
                    "about one and a half of those go to the fans alone. "
                    "That is the price of cooling with air. Look at the "
                    "counters one last time: eight chips joined, eight "
                    "network ports up, and zero expansion slots used to get "
                    "them there."
                ),
                plain=(
                    "Burn-in sweeps the server: every GPU, the NVLink "
                    "domain, all eight on-board ports and every HBM stack "
                    "under load. Then the server registers with the "
                    "scheduler at about 13 kW, of which about 1.6 kW is "
                    "fans (both illustrative), so roughly an eighth of the "
                    "power goes to moving air. One bank of six supplies is "
                    "19.2 kW, so either bank could carry it. Final "
                    "counters: 8 GPUs in the domain, 8 fabric ports up, 0 "
                    "slots used for GPU networking."
                ),
                standard=(
                    "Health checks and a burn-in workload sweep the server: "
                    "every GPU, the NVLink domain, all eight on-board ports "
                    "and every HBM stack, exercised at full heat. Then it "
                    "registers with the cluster scheduler and accepts work "
                    "at about 13 kW. About 1.6 kW of that, roughly 12%, is "
                    "fans running near 90%; both figures are illustrative, "
                    "but the shape is the point. Air cooling eight 1,100 W "
                    "GPUs costs a rack of ten units and a double-digit "
                    "share of the power, which is the case for the 3 OU "
                    "liquid-cooled XE9780L wherever a facility can feed "
                    "it. The peak stays under 19.2 kW, one bank of six "
                    "3,200 W supplies. The counters tell the rest: 2,160 GB "
                    "of HBM, 8 GPUs in the domain, 8 fabric ports up, and 0 "
                    "PCIe slots used for GPU networking. The four card "
                    "slots are still free for what the host itself needs."
                ),
                technical=(
                    "Burn-in across GPUs, NVLink, 8 on-board ports, HBM3E "
                    "at thermal load; joins the scheduler at ~13 kW, fans "
                    "~1.6 kW at ~90% (~12%, illustrative). Peak under "
                    "6 x 3,200 W = 19.2 kW. Final: hbmGbOnline 2,160, "
                    "gpusInDomain 8, gpuFabricPortsUp 8, "
                    "pcieSlotsUsedForGpuNetworking 0."
                ),
                expert=(
                    "Burn-in, join scheduler, ~13 kW, ~12% fans. 8 in "
                    "domain, 8 ports, 0 slots for GPU fabric."
                ),
            ),
            active_regions=[
                *_ids("gpu"), "nvswitch", *_ids("supernic"), *_ids("port"),
                *GPU_FANS, "cpu-fans", "host-cpus", "nvme-bay", "idrac", *PSUS,
            ],
            power_watts=13000,
            fan_watts=1600,
            fan_percent=90,
            hbm_gb_online=HBM_TOTAL_GB,
            gpus_in_domain=8,
            gpu_fabric_ports_up=8,
            pcie_slots_used_for_gpu_networking=slots_used,
            elapsed_seconds=620,
        ),
    ]
