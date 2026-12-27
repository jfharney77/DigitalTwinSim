"""Pure power-on engine for the PowerEdge XE9685L, with a heat ledger.

``simulate()`` returns the deterministic trace of what happens inside a 4U
liquid-cooled 8-GPU server from dark to full load. Same purity rule as every
other twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock; each ``PowerOnState`` is plain data.
``cycle_cost`` marks the long stage (GPU init and HBM training) so the UI
dwells on it.

What separates this twin from its siblings is the ledger. Each step carries
a table of watts by region (``_LOADS``). ``heat_ledger`` routes each
region's watts by where the region sits in the anatomy drawing: a region
lying between the coolant supply and the coolant return has a cold plate,
and its heat goes to liquid; every other region's heat goes to air. So
``liquid_watts + air_watts == power_watts`` on every step by construction of
the sum, and the split between them is computed, not typed in. At full load
the split lands on the 70% liquid capture Dell's spec sheet states, because
the illustrative per-part watts were chosen to be consistent with it; the
70% is Dell's, the watts are this twin's.

The XE8812 twin has the same ledger with the air term identically zero (no
fans). Here the air term exists to be above zero on every powered step.

``rack_arithmetic`` multiplies the last step into one IR5000 rack: Dell's
96 GPUs is twelve servers, 48 rack units, and twelve air shares.
"""

from __future__ import annotations

from twinkit import fluids

from .anatomy import ANATOMY
from .leveling import L
from .models import PowerOnState, RackArithmetic, ServerAnatomy

GPUS = ["g1", "g2", "g3", "g4", "g5", "g6", "g7", "g8"]
FANS = ["fans-cpu", "fans-gpu"]
COOLANT = ["coolant-supply", "coolant-return"]
CPUS = ["cpu-1", "cpu-2"]

GPUS_PER_SERVER = len(GPUS)
#: Dell's technical guide: 1,000 W per HGX B200 GPU.
GPU_FULL_WATTS = 1000
#: Dell's spec sheet: the direct liquid cooling system captures 70% of
#: generated heat. Tests check the computed share against this.
DELL_LIQUID_CAPTURE_PERCENT = 70
#: Dell: up to 96 GPUs per IR5000 rack.
DELL_GPUS_PER_RACK = 96
SERVER_RACK_UNITS = 4
#: The air-cooled XE9680 (the XE9680 twin) is 6U for the same eight GPUs.
AIR_COOLED_SERVER_RACK_UNITS = 6

#: Illustrative coolant flow through the server's cold plates. Dell does
#: not publish the flow or name the coolant in the sources opened.
FLOW_LPM = 20.0
#: Fluid properties for the temperature-rise arithmetic, for a coolant of
#: the PG25 class. They are read from the shared table: Dow's typical
#: properties for DOWFROST at 30 % propylene glycol by volume
#: (``twinkit.fluids.DOWFROST_30V``), the nearest table to PG25 that was
#: opened.
COOLANT_FLUID = fluids.DOWFROST_30V
#: Temperature the properties are read at. Illustrative: a mid-loop coolant
#: temperature, and a printed row of the table (so nothing is interpolated).
COOLANT_DESIGN_TEMP_C = 40.0
COOLANT_DENSITY_KG_PER_L = fluids.rho(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) / 1000.0
COOLANT_CP_J_PER_KG_K = fluids.cp(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) * 1000.0


def _gpus() -> list[str]:
    return [f"gpu-{g}" for g in GPUS]


def _nics() -> list[str]:
    return [f"nic-{g}" for g in GPUS]


def _each(ids: list[str], watts: int) -> dict[str, int]:
    return {rid: watts for rid in ids}


#: Watts by region at each step (illustrative). Every watt the server draws
#: is in exactly one row, so the wall draw is the sum of the table. Fan power
#: and power-supply conversion loss are rows too: both end up as heat in air.
_LOADS: list[dict[str, int]] = [
    # 0 off
    {},
    # 1 coolant: flow, no power
    {},
    # 2 standby: the BMC and the supplies' standby rail
    {"idrac": 40, "vr-pcie": 30, "psu-bank": 30},
    # 3 post: the host is up, GPUs still in reset
    {
        **_each(CPUS, 150),
        "memory": 200, "nvme-bay": 80, **_each(FANS, 60),
        "vr-pcie": 150, "psu-bank": 110, "idrac": 40,
    },
    # 4 gpuinit: eight GPUs out of reset, near idle power
    {
        **_each(_gpus(), 250), **_each(CPUS, 200), "nvswitch": 100,
        "memory": 250, "nvme-bay": 100, **_each(FANS, 150),
        "vr-pcie": 350, "psu-bank": 260, "idrac": 40,
    },
    # 5 fuse: NVLink switches and links up
    {
        **_each(_gpus(), 280), **_each(CPUS, 200), "nvswitch": 260,
        "memory": 250, "nvme-bay": 100, **_each(FANS, 150),
        "vr-pcie": 400, "psu-bank": 260, "idrac": 40,
    },
    # 6 fabric: NICs and their optics, all air cooled
    {
        **_each(_gpus(), 280), **_each(CPUS, 200), "nvswitch": 260,
        "memory": 250, "nvme-bay": 100, **_each(FANS, 150),
        "vr-pcie": 400, "psu-bank": 290, "idrac": 40,
        **_each(_nics(), 40), "extra-slots": 100,
    },
    # 7 load: every GPU at its 1,000 W
    {
        **_each(_gpus(), GPU_FULL_WATTS), **_each(CPUS, 400), "nvswitch": 300,
        "memory": 480, "nvme-bay": 200, **_each(FANS, 360),
        "vr-pcie": 960, "psu-bank": 780, "idrac": 40,
        **_each(_nics(), 50), "extra-slots": 300,
    },
]


def liquid_cooled_ids(anatomy: ServerAnatomy) -> frozenset[str]:
    """Regions drawn between the coolant supply and the coolant return.

    That box is the liquid loop's reach: a region wholly inside it has a
    cold plate. ``tests/test_anatomy.py`` pins that the regions found this
    way are exactly the GPUs, the processors and the NVLink switches."""
    supply = next(r for r in anatomy.regions if r.id == "coolant-supply")
    ret = next(r for r in anatomy.regions if r.id == "coolant-return")
    x0, x1 = max(supply.x, ret.x), min(supply.x + supply.w, ret.x + ret.w)
    y0, y1 = supply.y + supply.h, ret.y
    return frozenset(
        r.id
        for r in anatomy.regions
        if r.kind != "coolant"
        and x0 <= r.x and r.x + r.w <= x1
        and y0 <= r.y and r.y + r.h <= y1
    )


def heat_ledger(load: dict[str, int], on_cold_plate: frozenset[str]) -> tuple[int, int, int]:
    """(power_watts, liquid_watts, air_watts) for one table of watts by region.

    A region's watts go to liquid if the region is in ``on_cold_plate`` and
    to air otherwise. Nothing is dropped and nothing is counted twice, so
    liquid + air is the draw."""
    liquid = sum(w for rid, w in load.items() if rid in on_cold_plate)
    air = sum(w for rid, w in load.items() if rid not in on_cold_plate)
    return liquid + air, liquid, air


def liquid_share_percent(power: int, liquid: int) -> float:
    return round(100.0 * liquid / power, 1) if power else 0.0


def coolant_rise_c(liquid_watts: int, flow_lpm: float) -> float:
    """Return minus supply temperature: Q = m_dot * cp * dT, solved for dT."""
    if flow_lpm == 0:
        return 0.0
    m_dot = flow_lpm / 60.0 * COOLANT_DENSITY_KG_PER_L
    return round(liquid_watts / (m_dot * COOLANT_CP_J_PER_KG_K), 1)


def rack_arithmetic(full_load: PowerOnState) -> RackArithmetic:
    """One IR5000 rack at Dell's quoted 96 GPUs, from one server's full load.

    Dell gives the GPU count. Servers, rack units and the rack's heat split
    follow by multiplication. The air-cooled comparison asks how many 6U
    XE9680-class servers the same rack units would hold."""
    servers = DELL_GPUS_PER_RACK // GPUS_PER_SERVER
    units = servers * SERVER_RACK_UNITS
    air_servers = units // AIR_COOLED_SERVER_RACK_UNITS
    return RackArithmetic(
        gpus_per_server=GPUS_PER_SERVER,
        gpus_per_rack=servers * GPUS_PER_SERVER,
        servers_per_rack=servers,
        server_rack_units=SERVER_RACK_UNITS,
        rack_units_of_servers=units,
        rack_watts=servers * full_load.power_watts,
        rack_liquid_watts=servers * full_load.liquid_watts,
        rack_air_watts=servers * full_load.air_watts,
        air_cooled_server_rack_units=AIR_COOLED_SERVER_RACK_UNITS,
        air_cooled_servers_in_same_units=air_servers,
        air_cooled_gpus_in_same_units=air_servers * GPUS_PER_SERVER,
    )


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    extra_active: list[str],
    flow: float,
    fan: int,
    domain: int,
    nics: int,
    elapsed: int,
    cost: int = 1,
) -> PowerOnState:
    load = _LOADS[step]
    power, liquid, air = heat_ledger(load, liquid_cooled_ids(ANATOMY))
    # A region is lit when it is drawing power, plus the coolant bands
    # whenever there is flow (they carry heat, they do not make it).
    active = sorted({*load, *extra_active})
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        power_watts=power,
        liquid_watts=liquid,
        air_watts=air,
        liquid_share_percent=liquid_share_percent(power, liquid),
        coolant_lpm=flow,
        coolant_rise_c=coolant_rise_c(liquid, flow),
        fan_percent=fan,
        gpus_in_domain=domain,
        nics_up=nics,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


def simulate() -> list[PowerOnState]:
    """The server's journey from dark to full load, with the heat split, as pure data."""
    return [
        _state(
            step=0,
            phase="off",
            label="Racked in the IR5000, dark",
            description=L(
                novice=(
                    "The server sits in its rack, switched off. The rack is "
                    "the ordinary kind found in almost every data center, 19 "
                    "inches wide. The server is four rack units tall, about "
                    "18 centimetres, yet it holds eight of the most "
                    "power-hungry chips made. Two sets of connections run "
                    "to its back: power cords, like any server, and a pair "
                    "of hoses, one to bring cool liquid in and one to take "
                    "warm liquid out. Nothing is flowing and nothing is on "
                    "yet, so every counter reads zero."
                ),
                plain=(
                    "The XE9685L sits in Dell's IR5000 rack, dark. The "
                    "IR5000 is a standard 19-inch rack, the width most data "
                    "centers already use. The server is 4U tall and carries "
                    "eight GPUs, where the air-cooled XE9680 needs 6U for "
                    "the same eight. At the rear it has power cords to its "
                    "six supplies and coolant hoses to the rack's manifold. "
                    "No flow yet, no power, and the heat ledger reads zero "
                    "on both sides."
                ),
                standard=(
                    "The XE9685L sits in an IR5000 rack, dark. The IR5000 "
                    "is Dell's standard 19-inch integrated rack, the width "
                    "most data halls are already built around, in contrast "
                    "to the 21-inch IR7000 that the XE9785L twin's node "
                    "needs. The server is 4U and carries an eight-GPU HGX "
                    "board; the air-cooled XE9680 twin's chassis is 6U for "
                    "the same board. Two kinds of connection reach the "
                    "rear: power cords to six supplies inside the chassis, "
                    "and coolant hoses to the rack manifold. Nothing flows "
                    "and nothing is powered, so the ledger this twin keeps, "
                    "watts to liquid plus watts to air, reads zero plus "
                    "zero."
                ),
                technical=(
                    "4U DLC server in an IR5000 (EIA 19-inch). Six in-chassis "
                    "PSUs on rack PDUs, coolant hoses to the rack manifold. "
                    "XE9680 (air) is 6U for the same HGX board. Dark, no "
                    "flow; liquidWatts = airWatts = 0."
                ),
                expert=(
                    "4U DLC, 19-inch IR5000, in-chassis PSUs, hoses to "
                    "manifold. Dark. Ledger 0 + 0."
                ),
            ),
            extra_active=[],
            flow=0.0, fan=0, domain=0, nics=0, elapsed=0,
        ),
        _state(
            step=1,
            phase="coolant",
            label=L(
                standard="Coolant flows before any GPU draws power",
                novice="Coolant starts flowing before any AI chip gets power",
            ),
            description=L(
                novice=(
                    "The first thing that happens is not electrical. The "
                    "rack's cooling system sends liquid through this "
                    "server and checks that it is really flowing through "
                    "the metal plates pressed against the hottest chips, "
                    "and that nothing is leaking. Each AI chip can use "
                    "about a thousand watts, as much as a small space "
                    "heater, and a plate with no liquid moving through it "
                    "could not keep such a chip cool for more than "
                    "moments. So liquid comes first and electricity "
                    "second. This order is how this simulation tells the "
                    "story; Dell does not publish the exact sequence."
                ),
                plain=(
                    "The rack's coolant loop opens to this server and "
                    "verifies flow through every cold plate, and the leak "
                    "sensors report dry, before a GPU draws a watt. Each "
                    "GPU can dissipate 1,000 W, and a cold plate with no "
                    "flow behind it cannot hold that. Flow here is about "
                    "20 litres per minute, an illustrative figure: Dell "
                    "does not publish one in the material this twin "
                    "opened. Flow before power is the order the XE9712 and "
                    "XE9785L twins use too. Dell's rack controller does "
                    "leak detection; the exact interlock is not published."
                ),
                standard=(
                    "Liquid before silicon, the same order the XE9712 and "
                    "XE9785L twins keep. The rack's coolant loop opens to "
                    "this server and verifies flow through the cold plates "
                    "on both processors, all eight GPUs and the NVLink "
                    "switches, and the leak sensors report dry, before any "
                    "GPU draws power. It has to be this way round: each "
                    "GPU dissipates up to 1,000 W by Dell's technical "
                    "guide, and a cold plate with nothing flowing behind "
                    "it cannot carry that for more than moments. The flow "
                    "shown, about 20 litres per minute, is illustrative; "
                    "Dell does not publish a figure or name the coolant in "
                    "the sources this twin opened. Dell's Integrated Rack "
                    "Controller provides rack-level leak detection, but "
                    "the exact interlock sequence is this twin's reading, "
                    "not a documented one. The server is still dark and "
                    "the ledger still reads zero."
                ),
                technical=(
                    "Loop flow verified through CPU, GPU and NVLink-switch "
                    "cold plates (~20 L/min, illustrative; coolant and "
                    "flow unpublished), leak sensing dry. 0 W. Flow "
                    "strictly precedes the first watt (asserted); the "
                    "interlock order is the twin's reading."
                ),
                expert=(
                    "Flow verified (~20 L/min, illustrative), leak-dry. "
                    "0 W. Flow before first watt."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=0, domain=0, nics=0, elapsed=30,
        ),
        _state(
            step=2,
            phase="standby",
            label=L(
                standard="Power supplies on standby, iDRAC9 wakes",
                novice="Power reaches the supplies, and the management chip (iDRAC) wakes",
            ),
            description=L(
                novice=(
                    "Now electricity arrives at the server's six power "
                    "supplies. They do not start the whole machine. They "
                    "give a trickle, about a hundred watts, to the "
                    "server's built-in management computer, called the "
                    "iDRAC. It is a little always-on computer whose job "
                    "is looking after the big one: it counts what "
                    "hardware is present, watches every temperature and "
                    "leak sensor, and decides when the main processors "
                    "may start. Look at the heat counters. All of that "
                    "hundred watts is in the air pile. The liquid is "
                    "flowing, but none of the parts that are switched on "
                    "has a liquid plate on it."
                ),
                plain=(
                    "AC power reaches the six 3,000 W supplies and they "
                    "bring up the standby rail. The iDRAC9, the server's "
                    "baseboard management controller (a small always-on "
                    "computer that supervises the big one), boots, "
                    "inventories the hardware, and starts watching "
                    "temperatures and leak sensors. The server draws "
                    "about 100 W (illustrative). All of it is air heat: "
                    "the BMC, the standby regulators and the supplies "
                    "have no cold plates. The liquid share is 0%."
                ),
                standard=(
                    "AC reaches the six 3,000 W supplies and the standby "
                    "rail comes up. The iDRAC9 (integrated Dell Remote "
                    "Access Controller: the BMC, a small always-on "
                    "computer that supervises the server; this repo has a "
                    "twin about it) boots, inventories the hardware, and "
                    "starts watching temperatures and leak sensors. Note "
                    "where power comes from. This server carries its own "
                    "supplies and plugs into ordinary rack power strips; "
                    "the XE9785L twin's node has none and clips onto a "
                    "rack busbar. That is part of what a standard 19-inch "
                    "rack means. The ledger has its first entry, about "
                    "100 W (illustrative), and it is all on the air side: "
                    "nothing that is on yet sits under a cold plate. "
                    "Coolant is flowing past silicon that is still cold."
                ),
                technical=(
                    "AC on, 6x 3,000 W PSUs on standby rail; iDRAC9 up, "
                    "inventory, thermal and leak watch. ~100 W "
                    "(illustrative), all air: liquidWatts 0, share 0%. "
                    "In-chassis PSUs on PDUs, no busbar."
                ),
                expert=(
                    "Standby rail, iDRAC9 up. ~100 W, all air. Liquid "
                    "share 0%."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=0, domain=0, nics=0, elapsed=45,
        ),
        _state(
            step=3,
            phase="post",
            label="The EPYC host boots and the fans start",
            description=L(
                novice=(
                    "The two main processors, AMD EPYC chips, start up and "
                    "run their self-test: they check themselves, tune "
                    "their 24 memory modules, and take a roll call of "
                    "everything attached. The twelve fans start turning "
                    "too. That may seem odd in a liquid-cooled machine, "
                    "but only the processors have liquid plates. The "
                    "memory beside them, the drives and the power "
                    "circuits do not, and they need moving air. The "
                    "server now uses about a thousand watts. The liquid "
                    "carries away 300 of them, the processors' share, and "
                    "the fans handle the other 700."
                ),
                plain=(
                    "The two EPYC 9005 processors boot and run POST: "
                    "BIOS, training the 24 DDR5 memory modules, and "
                    "enumerating PCIe devices. The twelve fans spin up to "
                    "about 30%. The processors are under cold plates, so "
                    "their 300 W goes to liquid. The memory, drives, "
                    "regulators, fans and supply losses add up to 700 W "
                    "of air heat. The server draws about 1 kW and the "
                    "liquid share is 30% (illustrative). At this point "
                    "the machine is mostly air cooled."
                ),
                standard=(
                    "The two AMD EPYC 9005 processors boot and run POST "
                    "(power-on self-test): BIOS, DDR5 training across 24 "
                    "RDIMMs, and PCIe enumeration, the roll call of "
                    "attached devices. The eight GPUs show up as PCIe "
                    "endpoints and stay in reset. The twelve fans start, "
                    "six on the processor tray and six on the GPU tray, "
                    "and from here to the end of the trace they never "
                    "stop. That is the difference from the fanless XE8812 "
                    "twin in one observation. The ledger now has both "
                    "sides: the processors sit under cold plates, so "
                    "their 300 W is liquid heat, and the memory, drives, "
                    "regulators, fan motors and supply losses make 700 W "
                    "of air heat. At about 1 kW (illustrative) the liquid "
                    "share is 30%. With only the host running, this "
                    "liquid-cooled server is mostly air cooled."
                ),
                technical=(
                    "Dual EPYC 9005 POST: DDR5 training across 24 RDIMMs, "
                    "PCIe Gen5 enumeration; GPUs held in reset. 12 fans "
                    "up (~30%). ~1,000 W: 300 liquid (CPU plates), 700 "
                    "air (DIMMs, drives, VRs, fans, PSU loss). Share "
                    "30.0% (illustrative)."
                ),
                expert=(
                    "Dual-socket POST, fans on. ~1 kW: 300 liquid, 700 "
                    "air. Share 30%."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=30, domain=0, nics=0, elapsed=165, cost=2,
        ),
        _state(
            step=4,
            phase="gpuinit",
            label=L(
                standard="Eight GPUs wake and train their memory",
                novice="The eight AI chips wake up and tune their fast memory",
            ),
            description=L(
                novice=(
                    "The longest stage. The eight AI chips come out of "
                    "reset together, load their own software, and tune "
                    "the connection to their stacked high-speed memory, "
                    "thousands of tiny adjustments per chip. When they "
                    "finish, each has 180 gigabytes of that memory ready. "
                    "The chips are awake but not yet working, so each "
                    "uses only a quarter of its full power. Even so, the "
                    "heat counters change character here. Every one of "
                    "these chips has a liquid plate, so almost all of the "
                    "new heat goes into the liquid, and its share jumps "
                    "from 30% to about 66%."
                ),
                plain=(
                    "The longest stage. The eight GPUs come out of reset "
                    "in lockstep, load firmware, and train their HBM, "
                    "tuning the interface to each stack of "
                    "high-bandwidth memory: 180 GB per GPU on the HGX "
                    "B200 board, 1,440 GB across the eight. They idle at "
                    "about 250 W each (illustrative). All eight are under "
                    "cold plates, so the liquid side of the ledger grows "
                    "from 300 W to 2,500 W while the air side grows from "
                    "700 W to 1,300 W. The liquid share is now about 66%."
                ),
                standard=(
                    "The longest stage, so playback dwells here. The "
                    "eight GPUs come out of reset in lockstep: firmware "
                    "loads, then HBM training, each GPU tuning the "
                    "interface to its stacks of high-bandwidth memory, "
                    "the accelerator's version of the host's DIMM "
                    "training eight times over. On the HGX B200 board "
                    "that is 180 GB per GPU, 1,440 GB in the server. The "
                    "GPUs are awake and idle, about 250 W each in this "
                    "illustrative trace. This is the step where the "
                    "ledger changes character. Every GPU is under a cold "
                    "plate, so the liquid side grows from 300 W to "
                    "2,500 W; the air side grows too, from 700 W to "
                    "1,300 W, because the regulators feeding the GPUs "
                    "and the fans working harder are air-side loads. The "
                    "liquid share goes from 30% to about 66%. The GPUs "
                    "are not yet joined to each other."
                ),
                technical=(
                    "Max-dwell stage. 8x GPU out of reset, firmware, "
                    "per-stack HBM training (8 x 180 GB = 1,440 GB on "
                    "B200). ~250 W per GPU idle (illustrative). 3,800 W: "
                    "2,500 liquid, 1,300 air; share 65.8%. VR loss and "
                    "fan power scale on the air side. Not yet fused."
                ),
                expert=(
                    "Max dwell: 8x GPU reset, HBM train. 3.8 kW: 2,500 "
                    "liquid, 1,300 air, 65.8%. Unfused."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=40, domain=0, nics=0, elapsed=405, cost=5,
        ),
        _state(
            step=5,
            phase="fuse",
            label="NVSwitch fuses the eight GPUs into one NVLink domain",
            description=L(
                novice=(
                    "Now the eight AI chips are joined together. On the "
                    "same board sits a set of switch chips, and through "
                    "them every AI chip gets a fast private connection to "
                    "every other. The counter of joined chips goes from "
                    "zero to eight in one move; there is never a moment "
                    "with five or six. From now on software can treat the "
                    "eight almost as one large chip. The group stops at "
                    "eight, though: it does not extend to the server "
                    "above or below. The switch chips run hot as well, "
                    "and they have their own liquid plate, so their heat "
                    "also goes into the liquid."
                ),
                plain=(
                    "The NVLink switch chips on the HGX board bring up "
                    "their links and the eight GPUs become one NVLink "
                    "domain: any GPU can reach any other's memory "
                    "directly. The GPUs-in-domain counter goes 0 to 8 at "
                    "once. As in the XE9680 twin, the domain stops at the "
                    "chassis wall. Dell's technical guide gives the "
                    "NVLink switches their own cold plate, so their heat "
                    "is liquid heat. Draw is about 4.25 kW, 2,900 W to "
                    "liquid and 1,350 W to air, a liquid share of about "
                    "68% (illustrative)."
                ),
                standard=(
                    "The scale-up fabric comes up. NVLink is NVIDIA's "
                    "GPU-to-GPU interconnect, and the NVSwitch chips on "
                    "the HGX baseboard join the eight GPUs into one "
                    "domain in which any GPU reads another's memory "
                    "directly. The GPUs-in-domain counter goes from 0 to "
                    "8 in one step and never reads anything in between. "
                    "It also never reads more than eight: as the XE9680 "
                    "twin argues, on an HGX board NVLink stops at the "
                    "chassis wall, and the XE9712 twin is what it looks "
                    "like when the wall is moved out to the rack. For "
                    "this twin's ledger the detail that matters is that "
                    "Dell gives the NVLink switches their own cold-plate "
                    "loop, so the fuse adds to the liquid side. Draw is "
                    "about 4.25 kW (illustrative): 2,900 W to liquid, "
                    "1,350 W to air, a share of about 68%."
                ),
                technical=(
                    "NVSwitch links train; gpusInDomain 0 to 8, atomic, "
                    "ceiling 8 (chassis-bounded, as XE9680). NVLink "
                    "switches are cold-plated (Dell: own loop), so the "
                    "delta is liquid-side. 4,250 W: 2,900 liquid, 1,350 "
                    "air; share 68.2% (illustrative)."
                ),
                expert=(
                    "NVLink domain 0 to 8, atomic. Switches cold-plated. "
                    "4.25 kW, 68.2% liquid."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=40, domain=8, nics=0, elapsed=435, cost=2,
        ),
        _state(
            step=6,
            phase="fabric",
            label=L(
                standard="Eight NICs train, one per GPU, and the liquid share falls",
                novice="Eight network cards (NICs) connect, one per chip, and the air pile grows",
            ),
            description=L(
                novice=(
                    "Now the box reaches outward. Eight network cards, "
                    "called NICs, one for each AI chip, connect to the "
                    "network switch in the rack. Inside the box the chips "
                    "talk through their own switch chips; to reach chips "
                    "in other servers, each uses its own network card. "
                    "Now look at the heat counters, because something "
                    "unexpected happens: the liquid's share goes down, "
                    "from about 68% to about 62%. Network cards and the "
                    "laser modules plugged into them get warm, and none "
                    "of them has a liquid plate. Every watt they use "
                    "lands in the air pile. A real server does not wait "
                    "for one of these stages before starting the other; "
                    "the timeline separates them so you can see each."
                ),
                plain=(
                    "Eight NICs, one per GPU, train their links to the "
                    "leaf switch and the NICs counter reaches eight. The "
                    "server has twelve PCIe Gen5 slots; this twin gives "
                    "eight to the GPU fabric and leaves four for storage "
                    "networking or DPUs. Past the server, GPUs reach each "
                    "other by RDMA through their own NIC. NICs and their "
                    "optics are air cooled, so all of the roughly 450 W "
                    "this step adds goes to the air side: 2,900 W liquid, "
                    "1,800 W air, and the liquid share drops from about "
                    "68% to about 62% (illustrative). The step order is "
                    "for clarity, not a dependency."
                ),
                standard=(
                    "Now the server reaches outward. Eight NICs, one "
                    "dedicated to each GPU, train links to the leaf "
                    "switch and the NICs counter reaches eight. Dell "
                    "quotes twelve PCIe Gen5 slots for this server, "
                    "which is one per GPU with four left for storage "
                    "networking or DPUs (data processing units); the "
                    "eight-and-four split is this twin's reading of a "
                    "figure Dell states only as twelve. Each GPU gets a "
                    "private on-ramp: remote GPUs do RDMA (remote direct "
                    "memory access, where the NIC moves data without the "
                    "host CPU) into its memory without queueing behind "
                    "seven siblings. The ledger does something worth "
                    "noticing here. NICs and their optical transceivers "
                    "have no cold plates, so every watt this step adds, "
                    "about 450 W, is air heat, and the liquid share "
                    "falls from about 68% to about 62%. More hardware "
                    "online does not always mean more heat in the loop. "
                    "The order of this step after the fuse is this "
                    "twin's drawing of inside-then-outside; real NIC "
                    "links train when their drivers load."
                ),
                technical=(
                    "8x NIC train to the leaf, 1:1 with GPUs; 12 PCIe "
                    "Gen5 x16 slots (Dell), 8 + 4 split is the twin's. "
                    "NICs and optics are air cooled: +450 W all air-side. "
                    "4,700 W: 2,900 liquid, 1,800 air; share falls 68.2 "
                    "to 61.7% (illustrative). Fuse-then-fabric is "
                    "illustrative ordering."
                ),
                expert=(
                    "8 NICs up, 1:1. +450 W, all air. 4.7 kW, share "
                    "down to 61.7%."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=45, domain=8, nics=8, elapsed=495, cost=2,
        ),
        _state(
            step=7,
            phase="load",
            label="Full load: 70% of the heat in liquid, 30% still in air",
            description=L(
                novice=(
                    "The work arrives. All eight AI chips run flat out at "
                    "a thousand watts each, and the server's power climbs "
                    "to about thirteen kilowatts, as much as several "
                    "homes. This is the moment the simulation is about. "
                    "Look at the two heat piles. The liquid carries 9,100 "
                    "watts: the eight AI chips, the two processors and "
                    "the switch chips. That is 70% of the total, the "
                    "share Dell states for this server. The other 3,880 "
                    "watts, 30%, comes from the memory, the network "
                    "cards, the drives, the power circuits and the fans "
                    "themselves, and it leaves as hot air, with the fans "
                    "at about 80%. Now multiply. Dell says twelve of "
                    "these servers, 96 AI chips, fit in one rack. "
                    "Twelve times 3,880 watts is about 47 kilowatts of "
                    "hot air from one rack, several times what an "
                    "ordinary rack of servers gives off. Liquid cooling "
                    "made the rack possible. It did not make the air "
                    "problem go away."
                ),
                plain=(
                    "A training job starts and every GPU goes to its "
                    "1,000 W. The server draws about 13 kW "
                    "(illustrative). The ledger settles: 9,100 W into "
                    "the coolant from the GPUs, processors and NVLink "
                    "switches, and 3,880 W into air from the memory, "
                    "regulators, PCIe cards, drives, supply losses and "
                    "the fans themselves. That is 70.1% liquid, matching "
                    "the 70% capture Dell's spec sheet states. The fans "
                    "run at about 80%. At Dell's 96 GPUs per rack, which "
                    "is twelve servers in 48U, the rack sends about "
                    "109 kW to liquid and still puts about 47 kW into "
                    "air. That air needs a rear-door heat exchanger or a "
                    "room built for it."
                ),
                standard=(
                    "A job arrives and every GPU goes to its 1,000 W. "
                    "The server draws 12,980 W in this illustrative "
                    "trace, and the ledger settles where Dell's spec "
                    "sheet says it does. On the liquid side: eight GPUs, "
                    "two processors and the NVLink switches, 9,100 W, "
                    "raising the coolant about 7 °C at the flow shown. "
                    "On the air side: 24 DIMMs, the voltage regulators "
                    "and PCIe switches, twelve PCIe cards, eight drives, "
                    "the power supplies' conversion loss and the twelve "
                    "fans' own power, 3,880 W. Liquid plus air is the "
                    "draw, exactly, and the liquid share is 70.1% "
                    "against Dell's stated 70% capture. The per-part "
                    "watts are this twin's; the split is Dell's. Now the "
                    "rack. Dell quotes up to 96 GPUs per IR5000, which "
                    "is twelve of these servers and 48 rack units. "
                    "Twelve liquid shares are about 109 kW. Twelve air "
                    "shares are about 47 kW, in one 19-inch rack, which "
                    "is several times what an air-cooled rack of general "
                    "servers gives off. That is the honest reading of "
                    "70%: cold plates are what let twelve of these share "
                    "a standard rack, where the same 48U holds eight of "
                    "the 6U air-cooled XE9680, and the 30% that remains "
                    "is still a cooling design of its own, usually a "
                    "rear-door heat exchanger. The XE8812 twin is what "
                    "it takes to make that term zero."
                ),
                technical=(
                    "Full load, 8 x 1,000 W GPUs. 12,980 W: 9,100 liquid "
                    "(8 GPU + 2 CPU + NVSwitch), 3,880 air (DIMMs 480, "
                    "VR/PCIe switches 960, cards 700, drives 200, PSU "
                    "loss 780, fans 720, BMC 40). liquid + air == draw; "
                    "share 70.1% vs Dell's 70%. dT ~6.9 °C at 20 L/min "
                    "(illustrative). Rack at Dell's 96 GPUs: 12 servers, "
                    "48U, 155.8 kW, 109.2 kW liquid, 46.6 kW air; same "
                    "48U holds 8 air-cooled 6U XE9680 (64 GPUs). Fans "
                    "~80%."
                ),
                expert=(
                    "12,980 W: 9,100 liquid, 3,880 air, 70.1% (Dell: "
                    "70%). x12 per rack: 96 GPUs, 109 kW liquid, 47 kW "
                    "air."
                ),
            ),
            extra_active=COOLANT,
            flow=FLOW_LPM, fan=80, domain=8, nics=8, elapsed=660, cost=3,
        ),
    ]
