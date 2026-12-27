"""Pure power-on engine for the PowerEdge XE8640: a heat ledger.

``simulate()`` returns the deterministic trace of a 4U server with four 700 W
H100 GPUs from dark to full load. No FastAPI, no IO, no timers, no
randomness; the frontend owns the playback clock.

The one idea is **liquid inside, air out**. Each step has an electrical
budget by region. Heat is routed by the kind of region it is made in: GPU
heat goes into a closed liquid loop, travels to a radiator inside the chassis
and leaves as air; everything else is cooled by the fans' air directly. No
region on the map takes heat to building water, so ``facility_water_watts``
is computed as zero and ``air_watts`` equals ``it_watts``.

What is Dell's and what is not. Dell's: 4 x 700 W H100 SXM, processors up to
350 W each, four 2,800 W supplies in 3+1, LAAC cooling with no facility
water, 35 °C inlet derated 1 °C per 300 m above 900 m, and what the server
does when a loop pump fails or a leak is detected. **Every other watt, the
pump count, the air rise and every timing is an illustrative estimate.**

Air pressure falls with altitude by the ISA tropospheric barometric formula,
so at the same inlet temperature the air is thinner and the same heat needs
more volume of it. The twin reports that volume, not fan power.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import HEAT_KINDS, PowerOnState

# --- Dell figures -----------------------------------------------------------
GPU_COUNT = 4
GPU_TDP_W = 700
CPU_COUNT = 2
CPU_TDP_MAX_W = 350
PSU_W = 2800
PSU_COUNT = 4
#: 3+1: one supply is spare.
PSU_USABLE_W = (PSU_COUNT - 1) * PSU_W
INLET_BASE_C = 35.0
DERATE_ABOVE_M = 900
DERATE_M_PER_C = 300
MAX_ALTITUDE_M = 3048

# --- Illustrative estimates (none of these are Dell figures) ----------------
#: One pump per GPU loop is this twin's assumption; Dell states no count.
PUMP_COUNT = 4
PUMP_W = 20
AIR_RISE_K = 15.0
#: Density of the inlet air at sea level.
AIR_DENSITY_KG_M3 = 1.15
AIR_CP_J_PER_KG_K = 1005.0
M3S_TO_CFM = 2118.88

# --- ISA troposphere (standard atmosphere, not an estimate) -----------------
#: Temperature lapse rate over sea-level temperature, per metre.
ISA_LAPSE_PER_M = 2.25577e-5
ISA_PRESSURE_EXPONENT = 5.2559

GPUS = ["g1", "g2", "g3", "g4"]
GPU_REGIONS = [f"gpu-{g}" for g in GPUS]
PUMP_REGIONS = [f"pump-{g}" for g in GPUS]
FANS = ["mid-fans", "front-fans"]
PSUS = ["psu-bank"]
SCENARIO_ID = "pump-out"

_BY_ID = {r.id: r for r in ANATOMY.regions}


def inlet_limit_c(altitude_m: int) -> float:
    """Dell's A2 limit: 35 °C to 900 m, then 1 °C lower per 300 m."""
    above = max(0, altitude_m - DERATE_ABOVE_M)
    return round(INLET_BASE_C - above / DERATE_M_PER_C, 1)


def heat_ledger(budget: dict[str, int]) -> tuple[int, int, int, int, int]:
    """(it, liquid, direct air, air, facility water) watts for one budget.

    A heat source's route is decided by the map: a GPU sits under a cold
    plate on a closed loop whose other end is the radiator, so its heat is
    liquid first and air at the end. Anything else inside the chassis is in
    the air stream. A load on a region that is not inside the chassis would
    be neither, and the only such region is the facility-water pipe."""
    liquid = direct = facility = 0
    for region_id, watts in budget.items():
        kind = _BY_ID[region_id].kind
        if kind == "gpu":
            liquid += watts
        elif kind in HEAT_KINDS:
            direct += watts
        else:
            facility += watts
    return liquid + direct + facility, liquid, direct, liquid + direct, facility


def air_density(altitude_m: int) -> float:
    """Inlet air density, kg/m3: the sea-level figure scaled by ISA pressure.

    The inlet temperature is held the same at every altitude, so density
    follows pressure alone: p/p0 = (1 - 2.25577e-5 h) ^ 5.2559."""
    ratio = (1 - ISA_LAPSE_PER_M * altitude_m) ** ISA_PRESSURE_EXPONENT
    return AIR_DENSITY_KG_M3 * ratio


def airflow_cfm(air_watts: int, altitude_m: int = 0) -> int:
    """Volume of air needed to carry ``air_watts`` at the illustrative rise."""
    m3s = air_watts / (air_density(altitude_m) * AIR_CP_J_PER_KG_K * AIR_RISE_K)
    return round(m3s * M3S_TO_CFM)


def air_rise_at_sea_level_flow_k(air_watts: int, altitude_m: int = 0) -> float:
    """Temperature rise if the fans moved only the volume that would carry
    ``air_watts`` at sea level. With no heat there is no air and no rise."""
    if not air_watts:
        return 0.0
    return round(AIR_RISE_K * AIR_DENSITY_KG_M3 / air_density(altitude_m), 1)


def _budget(*, gpu: int = 0, cpu: int = 0, memory: int = 0, fans: int = 0,
            pumps: int = 0, drives: int = 0, nics: int = 0, board: int = 0,
            running: tuple[str, ...] = tuple(GPUS)) -> dict[str, int]:
    """Watts by region id. ``gpu`` is per module; ``fans`` the whole set."""
    out: dict[str, int] = {}
    if gpu:
        out.update({r: gpu for r in GPU_REGIONS})
    if cpu:
        out["host-cpus"] = cpu
    if memory:
        out["dimms"] = memory
    if fans:
        out["mid-fans"] = fans // 2
        out["front-fans"] = fans - fans // 2
    if pumps:
        out.update({f"pump-{g}": pumps for g in running})
    if drives:
        out["drive-bay"] = drives
    if nics:
        out["pcie-nics"] = nics
    if board:
        out["idrac"] = board
    return out


# Everything but the GPU and processor figures is illustrative.
_STANDBY = _budget(board=30)
_SPINUP = _budget(fans=150, pumps=PUMP_W, board=30)
_POST = _budget(cpu=300, memory=150, fans=250, pumps=PUMP_W, drives=60,
                nics=60, board=100)
_ENUM = _budget(gpu=70, cpu=300, memory=150, fans=250, pumps=PUMP_W, drives=60,
                nics=100, board=100)
_LOAD = _budget(gpu=GPU_TDP_W, cpu=CPU_COUNT * CPU_TDP_MAX_W, memory=250,
                fans=450, pumps=PUMP_W, drives=80, nics=120, board=120)
_STEADY = _budget(gpu=GPU_TDP_W, cpu=CPU_COUNT * CPU_TDP_MAX_W, memory=250,
                  fans=700, pumps=PUMP_W, drives=80, nics=120, board=120)
#: One pump gone: Dell says all fans go to full.
_ONE_PUMP_OUT = _budget(gpu=GPU_TDP_W, cpu=CPU_COUNT * CPU_TDP_MAX_W, memory=250,
                        fans=1000, pumps=PUMP_W, drives=80, nics=120, board=120,
                        running=("g1", "g2", "g4"))

_CHASSIS_AIR = ["radiator", "mid-fans", "front-fans"]


def _state(step: int, phase: str, label: str, description: str,
           budget: dict[str, int], active: list[str], elapsed: int,
           altitude_m: int, cost: int = 1) -> PowerOnState:
    it, liquid, direct, air, facility = heat_ledger(budget)
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        it_watts=it,
        gpu_watts=sum(budget.get(r, 0) for r in GPU_REGIONS),
        liquid_loop_watts=liquid,
        direct_air_watts=direct,
        air_watts=air,
        facility_water_watts=facility,
        psu_usable_watts=PSU_USABLE_W,
        psu_headroom_watts=PSU_USABLE_W - it,
        pumps_running=sum(1 for p in PUMP_REGIONS if budget.get(p, 0) > 0),
        airflow_cfm=airflow_cfm(air, altitude_m),
        air_rise_at_sea_level_flow_k=air_rise_at_sea_level_flow_k(air, altitude_m),
        inlet_limit_c=inlet_limit_c(altitude_m),
        altitude_m=altitude_m,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


_HOST = ["host-cpus", "dimms"]
_REAR = ["psu-bank", "idrac"]


def simulate(altitude_m: int = 0, scenario: str | None = None) -> list[PowerOnState]:
    """Dark to full load. ``scenario="pump-out"`` then stops a loop pump, and
    a second one. ``altitude_m`` lowers the inlet limit and raises the volume of air needed;
    no watt moves."""
    a = altitude_m
    trace = [
        _state(0, "off", "Racked, cabled, and dark", L(
            novice=(
                "The server sits in its rack, switched off. It is four rack "
                "units tall, weighs about 61 kilograms, and is plugged into "
                "power and the network. It has no water pipes running to it, "
                "and it never will. Four very powerful chips for artificial "
                "intelligence sit inside, each able to make as much heat as "
                "a small electric heater. They will be cooled by liquid, "
                "but that liquid stays inside this box for its whole life."
            ),
            plain=(
                "The XE8640 is racked, cabled and dark: a 4U server with four "
                "700 W H100 GPUs. It is sold as liquid-assisted air cooled, "
                "which means the liquid is sealed inside the chassis. No "
                "water connection to the building exists."
            ),
            standard=(
                "The XE8640 sits racked and dark: 4U, two Xeon sockets and an "
                "NVIDIA HGX H100 board with four 700 W GPUs. Dell cools the "
                "GPUs with what it calls liquid-assisted air cooling (LAAC): "
                "a closed liquid loop takes the heat off the GPUs to a "
                "radiator in front of the fans. No facility water is needed, "
                "so this server installs like any air-cooled one, and it "
                "asks the room for the same thing: enough cold air."
            ),
            technical=(
                "4U, 2S Xeon, HGX H100 4-GPU (4 x 700 W SXM5 per the product "
                "page). LAAC: closed GPU loops to an in-chassis radiator; "
                "facility water 0. All heat leaves as air."
            ),
            expert="4U, 4 x 700 W, LAAC, no facility water. Dark.",
        ), {}, [], 0, a),
        _state(1, "power", "AC on: the supplies come up and iDRAC wakes", L(
            novice=(
                "Electricity arrives. The four power supplies, the boxes "
                "that turn wall power into the voltages the parts need, "
                "switch on. Three of them together can deliver 8,400 watts, "
                "and the fourth is a spare, so the server keeps running if "
                "one fails. A small management computer called iDRAC wakes "
                "first and watches everything that follows."
            ),
            plain=(
                "Power arrives. Four 2,800 W supplies energize, set as three "
                "plus one spare, so 8,400 W is usable. iDRAC, the always-on "
                "management controller, wakes and takes charge of the "
                "sequence."
            ),
            standard=(
                "AC arrives and the four 2,800 W Titanium supplies come up in "
                "3+1 redundancy: 8,400 W usable, with one supply free to "
                "fail or be swapped. The iDRAC (integrated Dell Remote Access "
                "Controller) wakes on standby power. These supplies need 200 "
                "to 240 V, so an ordinary 120 V outlet is not an option. Dell "
                "also offers a 2+2 arrangement, which would leave 5,600 W."
            ),
            technical=(
                "4 x 2,800 W Titanium, 3+1: 8,400 W usable (2+2: 5,600 W). "
                "200-240 VAC or 240 VDC. iDRAC up on standby."
            ),
            expert="PSUs 3+1, 8.4 kW usable. iDRAC up.",
        ), _STANDBY, [*_REAR], 20, a),
        _state(2, "cooling", "Fans and loop pumps spin up and are checked", L(
            novice=(
                "Before any powerful chip gets power, the cooling starts. "
                "Fans begin to spin, pulling air from the front of the server "
                "to the back. Small pumps begin to push liquid round its "
                "closed loops, from the chips to a radiator, which works like "
                "the radiator of a car. Only when the pumps are seen to be "
                "turning will the graphics chips be allowed to start. The "
                "number of pumps here, one for each chip, is our own guess: "
                "Dell does not say how many there are."
            ),
            plain=(
                "Fans and loop pumps start and are checked before the GPUs "
                "get power. The liquid runs from the GPU cold plates to a "
                "radiator in front of the fans. Four pumps, one per GPU, is "
                "an illustrative count; Dell publishes none."
            ),
            standard=(
                "The fans start, up to six in the mid tray and five "
                "high-performance ones at the front, and the loop pumps with "
                "them. The twin holds the GPUs until every pump reports "
                "turning: a cold plate with no flow is a heat sink that "
                "cannot sink heat. Four pumps, one per GPU, is this twin's "
                "assumption, and the ordering of this check is its model; "
                "Dell states that the loops need no facility water and that "
                "the server watches the pumps."
            ),
            technical=(
                "Fans (6 mid, 5 front per the manual) and LAAC pumps start; "
                "GPU release gated on pumpsRunning == 4 (count and gate "
                "illustrative)."
            ),
            expert="Fans, pumps; GPU release gated on flow (modeled).",
        ), _SPINUP, [*_REAR, *PUMP_REGIONS, *_CHASSIS_AIR], 35, a),
        _state(3, "post", "The two Xeons POST and boot", L(
            novice=(
                "Now the ordinary computer inside the server starts: two main "
                "processors run their start-up checks, test their memory and "
                "load the operating system. For all the special hardware, "
                "this is still a server and it boots like one. The graphics "
                "chips are still waiting."
            ),
            plain=(
                "The two Xeon processors run their power-on self test, train "
                "their memory and boot the operating system. The GPUs are "
                "still held. These processors are cooled by air, not liquid."
            ),
            standard=(
                "The two Xeons POST: firmware, memory training across up to "
                "32 DDR5 DIMMs, PCIe enumeration, then the operating system. "
                "The processors can draw up to 350 W each and are cooled by "
                "air alone, so their heat joins the air stream directly, "
                "with no liquid on the way."
            ),
            technical=(
                "Dual Xeon POST, up to 32 DDR5 DIMMs, PCIe enumeration, OS. "
                "CPUs air-cooled: heat goes to directAirWatts."
            ),
            expert="Host POST. CPUs air-cooled.",
        ), _POST, [*_REAR, *PUMP_REGIONS, *_CHASSIS_AIR, *_HOST,
                   "drive-bay", "pcie-nics"], 240, a, cost=2),
        _state(4, "gpu", "The four-GPU baseboard is released and enumerated", L(
            novice=(
                "The four graphics chips get power and the server finds them. "
                "They are wired to one another directly with fast links "
                "called NVLink, so that each can read the others' memory "
                "without going through the main processor. There is no "
                "switch chip between them, because with only four, each can "
                "have its own link to each of the other three."
            ),
            plain=(
                "The HGX baseboard is released and the four H100s are "
                "enumerated. They are connected to each other directly by "
                "NVLink, with no switch chip: with four GPUs, every pair can "
                "have its own links."
            ),
            standard=(
                "The HGX H100 board is released and the operating system "
                "enumerates four GPUs. Dell describes them as fully "
                "interconnected with NVLink. NVIDIA's own description of the "
                "four-GPU board is point-to-point NVLink between the GPUs, "
                "with no NVSwitch and 300 GB/s in both directions together "
                "between any two. That is the contrast with the eight-GPU "
                "XE9680, which needs switch chips to join its eight."
            ),
            technical=(
                "HGX H100 4-GPU enumerated: direct NVLink4, no NVSwitch, 300 "
                "GB/s bidirectional per pair (NVIDIA developer blog)."
            ),
            expert="4 x H100, direct NVLink, 300 GB/s/pair bidir.",
        ), _ENUM, [*_REAR, *PUMP_REGIONS, *_CHASSIS_AIR, *_HOST, "drive-bay",
                   "pcie-nics", *GPU_REGIONS], 270, a, cost=2),
        _state(5, "load", "GPUs go to load and the loops fill with heat", L(
            novice=(
                "A training job starts and the four chips go to full power, "
                "700 watts each. That is 2,800 watts of heat from a few "
                "palm-sized squares. Air alone would struggle to take it "
                "away that quickly, so the liquid does the first few "
                "centimetres: it picks the heat up at the chips and carries "
                "it to the radiator. The fans are still speeding up."
            ),
            plain=(
                "The GPUs ramp to 700 W each. The closed loops now carry "
                "2,800 W from the cold plates to the radiator, where the "
                "fans' air takes it over. The fans are still ramping."
            ),
            standard=(
                "A job lands and each H100 climbs to its 700 W limit: 2,800 W "
                "now rides the closed loops. The liquid's job is short and "
                "specific. It moves heat off a very small, very hot surface "
                "to a radiator with far more area, where air can take it. It "
                "removes nothing from the building's point of view: the "
                "radiator is inside the chassis, and the fans are ramping to "
                "blow its heat out of the back."
            ),
            technical=(
                "GPUs at 700 W TDP: 2,800 W in the loops to the in-chassis "
                "radiator; fans ramping."
            ),
            expert="2.8 kW into the loops; fans ramping.",
        ), _LOAD, [*_REAR, *PUMP_REGIONS, *_CHASSIS_AIR, *_HOST, "drive-bay",
                   "pcie-nics", *GPU_REGIONS], 330, a, cost=2),
        _state(6, "steady", "Full load: liquid inside, air out", L(
            novice=(
                "Everything is running flat out, and this is the whole idea "
                "of the machine. The server uses about 4,850 watts. All of "
                "it becomes heat, and all of that heat leaves the back of "
                "the server as warm air. The liquid moved 2,800 watts of it "
                "a short distance inside the box, and then handed it to the "
                "air. So although it is sold with liquid cooling, the room "
                "it sits in has to cool it exactly like an air-cooled "
                "server. No water leaves the box: the counter for building "
                "water reads zero, and it always has. Most of the wattage "
                "figures apart from the chips are our own estimates."
            ),
            plain=(
                "Full load: about 4,850 W, of which 2,800 W travels through "
                "the liquid loops. All 4,850 W leaves as air. Facility water "
                "stays at zero. The supplies have about 3,550 W to spare. "
                "Power figures other than the GPU and processor limits are "
                "estimates."
            ),
            standard=(
                "Steady state, and the step this twin exists for. About "
                "4,850 W goes in, 2,800 W of it through the liquid loops, and "
                "4,850 W comes out of the back as air: air watts equal "
                "server watts, exactly, and facility water is zero. A server "
                "bought as liquid-cooled puts its whole load into the hot "
                "aisle. What the liquid buys is the ability to get 700 W off "
                "each GPU inside 4U, not a smaller bill for the room. At an "
                "estimated 15 K rise that is roughly 590 CFM of air at sea "
                "level; higher up the air is thinner and the same heat "
                "needs more of it. The "
                "supplies are at about 58% of their 3+1 capacity. Only the "
                "GPU, processor and supply figures are Dell's."
            ),
            technical=(
                "~4,850 W (GPU 2,800 and CPU 700 at TDP; 1,350 W estimated). "
                "airWatts == itWatts, liquidLoopWatts == gpuWatts, "
                "facilityWaterWatts == 0. ~590 CFM at 15 K at sea level "
                "(estimate; scales with 1/density); 58% "
                "of 8,400 W."
            ),
            expert="4.85 kW in, 4.85 kW out as air; 2.8 via liquid; no water.",
        ), _STEADY, [*_REAR, *PUMP_REGIONS, *_CHASSIS_AIR, *_HOST, "drive-bay",
                     "pcie-nics", *GPU_REGIONS], 600, a, cost=6),
    ]
    if scenario != SCENARIO_ID:
        return trace
    survivors = [p for p in PUMP_REGIONS if p != "pump-g3"]
    trace += [
        _state(7, "fault", "One loop pump stops: the fans go to full", L(
            novice=(
                "One of the little pumps stops. The server notices, records "
                "the failure for whoever looks after it, and turns every fan "
                "to full speed. Dell's manual says the server can carry on "
                "with one pump or one fan failed. Dell does not say how the "
                "loops are plumbed, so we do not know exactly how the heat "
                "from that chip still gets to the radiator, or whether the "
                "chips slow down. We draw the heat still leaving, and claim "
                "nothing about speed."
            ),
            plain=(
                "A loop pump fails. iDRAC logs it and all fans go to full "
                "speed, as Dell's manual describes; the server keeps "
                "running. How the affected loop keeps flowing is not "
                "published, and this twin makes no claim about GPU speed."
            ),
            standard=(
                "A pump in the liquid loop fails. Dell's installation and "
                "service manual says the power board records it, iDRAC logs "
                "the failure and all fans are driven to full; the design "
                "allows one fan or one pump to be out. The heat still "
                "reaches the radiator in this drawing, which is illustrative: "
                "Dell publishes no loop diagram, pump count or performance "
                "figure for this state, so the twin makes no throughput "
                "claim. The fans cost more power and move more air."
            ),
            technical=(
                "One LAAC pump failed: logged by CPLD/iDRAC, all fans full "
                "(Dell manual). Continues (N+1). Loop behaviour and GPU "
                "performance unpublished; fan watts estimated."
            ),
            expert="One pump out: log, fans 100%, keeps running (N+1).",
        ), _ONE_PUMP_OUT, [*_REAR, *survivors, *_CHASSIS_AIR, *_HOST,
                           "drive-bay", "pcie-nics", *GPU_REGIONS], 900, a, cost=4),
        _state(8, "shutdown", "A second pump stops: the server shuts itself down", L(
            novice=(
                "A second pump stops. Now the server does not try to carry "
                "on: it cuts power to protect the expensive chips, and the "
                "heat stops being made. Dell's manual describes this. A "
                "leak of the liquid inside, if detected, ends the same way. "
                "Someone has to repair the server before it starts again."
            ),
            plain=(
                "A second pump fails and the server shuts itself down to "
                "protect the GPUs. Dell's manual gives the same response to "
                "a detected coolant leak. Only standby power remains."
            ),
            standard=(
                "A second pump fails. Dell's manual says the system is shut "
                "down by a power fault to protect it, and that a detected "
                "coolant leak does the same. Power falls to standby, with "
                "iDRAC still awake to say what happened. This is the other "
                "side of putting liquid in a server: the loops are part of "
                "what has to be working for the machine to run."
            ),
            technical=(
                "Second LAAC pump failure: pFAULT shutdown (same for leak "
                "detect). Standby only; iDRAC logs."
            ),
            expert="Two pumps out or leak: pFAULT shutdown.",
        ), _STANDBY, [*_REAR], 960, a),
    ]
    return trace
