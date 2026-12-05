"""Pure trace engine for the NVIDIA Multi-Instance GPU (MIG) twin.

``simulate()`` returns the deterministic story of one H100 80 GB: MIG mode
enabled, four GPU instances created, four tenants started, one tenant
saturating its instance and then faulting, and the other three unchanged.
Same purity rule as every other twin in this repo: no FastAPI, no IO, no
timers, no randomness. The frontend owns the playback clock; each
``SliceState`` is plain data. ``cycle_cost`` marks the long stage (the
saturated instance working through a backlog its idle neighbours cannot
help with) so the UI dwells on it.

Nothing numeric in a step is typed in twice. Each step is authored as four
instance phases and a list of process demands per tenant. From those and
from the anatomy the engine computes:

* the slice ledger (``slice_ledger``), summed from the map's regions;
* what each instance delivers under MIG (``allocate_mig``): a function of
  that instance's own demand, size and state and of nothing else;
* what each tenant would get under time-slicing (``allocate_timeslice``):
  one equal share of GPU time per process, unused share yielded, and no
  fault isolation;
* ``neighbours_disturbed`` for both (``count_disturbed``): tenants other
  than the acting one that deliver less than they ask for and less than
  their own instance's size;
* ``idle_capacity_stranded_percent`` for both (``stranded_units``): idle
  capacity that unmet demand could have used if it were allowed to.

Work is counted in units of one hundredth of an SM slice, so the GPU in MIG
mode has 700. Demands, watts and timings are illustrative. The slice
arithmetic is NVIDIA's profile table. The time-slicing model takes NVIDIA's
two sentences literally (an equal share of time to all GPU processes; no
memory or fault isolation) and is generous to time-slicing everywhere else:
no context-switch cost, a process may use the whole GPU while it runs, and
a process that needs less than its share yields the rest. That a fault
under time-slicing takes every process down is this twin's reading of "no
fault isolation" for a fault that needs a GPU reset.
"""

from __future__ import annotations

from fractions import Fraction

from .anatomy import ANATOMY, INSTANCES, LAYOUT, MEMORY_SLICES, PROFILES, SM_SLICES
from .leveling import L
from .models import PLANT_KINDS, SliceState

#: One SM slice is 100 units of work per unit time.
UNITS_PER_SLICE = 100
GPU_UNITS = SM_SLICES * UNITS_PER_SLICE
#: The instance the story saturates and then faults.
ACTOR = 2

#: Instance phases in which an instance delivers nothing. "reset" is used
#: only by the uncontained-memory-error scenario (``app/scenarios.py``): the
#: instance exists and its GPU is being reset under it.
DOWN = ("none", "faulted", "reset")
#: Instance phases that mean the whole GPU has stopped under time-slicing.
GPU_STOPPED = ("faulted", "reset")

#: Each instance's size in units, from its profile's SM slices.
SIZES = [PROFILES[LAYOUT[i]["profile"]]["sm"] * UNITS_PER_SLICE for i in INSTANCES]

#: Illustrative: one power budget for the whole GPU.
IDLE_W = 90
MAX_W = 700


def instance_of(region_id: str) -> int | None:
    base, _, suffix = region_id.rpartition("-")
    if base and suffix[:1] == "i" and suffix[1:].isdigit():
        return int(suffix[1:])
    return None


def slice_ledger(regions, phases: list[str]) -> dict[str, int]:
    """Memory and SM slices held by the instances that exist, summed from
    the map. Free is the GPU's total minus what is held."""
    mem = sm = 0
    for r in regions:
        idx = instance_of(r.id)
        if idx is None or phases[idx - 1] == "none":
            continue
        mem += r.memory_slices
        sm += r.sm_slices
    return dict(
        memory_allocated=mem, memory_free=MEMORY_SLICES - mem,
        sm_allocated=sm, sm_free=SM_SLICES - sm,
    )


def allocate_mig(demand: list[int], sizes: list[int], phases: list[str]) -> list[int]:
    """What each GPU instance delivers. Instance ``i`` gets the smaller of
    its own demand and its own size, or nothing if it does not exist or has
    faulted. No term here mentions another instance."""
    return [
        0 if phases[i] in DOWN else min(demand[i], sizes[i])
        for i in range(len(demand))
    ]


def waterfill(demands: list[int], capacity: int) -> list[Fraction]:
    """Equal shares of ``capacity``; a claimant needing less than its share
    takes what it needs and the rest is divided among the others."""
    grant = [Fraction(0)] * len(demands)
    open_ = sorted(range(len(demands)), key=lambda i: demands[i])
    left = Fraction(capacity)
    while open_:
        share = left / len(open_)
        i = open_[0]
        if demands[i] <= share:
            grant[i] = Fraction(demands[i])
            left -= demands[i]
            open_.pop(0)
        else:
            for j in open_:
                grant[j] = share
            break
    return grant


def allocate_timeslice(
    process_demands: list[list[int]], capacity: int, gpu_faulted: bool
) -> list[Fraction]:
    """What each tenant gets when every process takes turns on the whole
    GPU: one equal share of time per process, whoever owns it. With no
    fault isolation, a fault that needs a GPU reset stops them all."""
    if gpu_faulted:
        return [Fraction(0)] * len(process_demands)
    flat = [d for tenant in process_demands for d in tenant]
    grant = waterfill(flat, capacity)
    out, k = [], 0
    for tenant in process_demands:
        out.append(sum(grant[k:k + len(tenant)], Fraction(0)))
        k += len(tenant)
    return out


def count_disturbed(demand, delivered, sizes, actor: int = ACTOR) -> int:
    """Tenants other than ``actor`` that deliver less than they ask for and
    less than their own instance would give them. A tenant limited only by
    its own size is not disturbed; it is full."""
    return sum(
        1
        for i in range(len(demand))
        if i != actor - 1 and delivered[i] < min(demand[i], sizes[i])
    )


def stranded_units(demand, delivered, capacities) -> Fraction:
    """Idle capacity that unmet demand could have used: the smaller of the
    total idle capacity and the total unmet demand."""
    idle = sum((Fraction(c) - d for c, d in zip(capacities, delivered)), Fraction(0))
    unmet = sum((Fraction(q) - d for q, d in zip(demand, delivered)), Fraction(0))
    return max(Fraction(0), min(idle, unmet))


def _exact(value: Fraction) -> int:
    if value.denominator != 1:
        raise ValueError(f"{value} is not a whole number of units")
    return int(value)


def derive_phases(base: list[str], demand: list[int], sizes: list[int]) -> list[str]:
    """A running instance asked for more than its size is saturated."""
    return [
        "saturated" if p == "running" and demand[i] > sizes[i] else p
        for i, p in enumerate(base)
    ]


def regions_for(mig_enabled: bool, phases: list[str], configuring: bool) -> list[str]:
    """The regions a step lights. An instance lights only its own lane; the
    shared strips light whenever MIG is on; the configuration block lights
    only while the partition is being written."""
    if not mig_enabled:
        return []
    lit = [
        r.id for r in ANATOMY.regions
        if r.kind in PLANT_KINDS and r.kind != "control"
    ]
    if configuring:
        lit += [r.id for r in ANATOMY.regions if r.kind == "control"]
    for idx, phase in zip(INSTANCES, phases):
        if phase in DOWN:
            continue
        lit += [f"sm-i{idx}", f"l2-i{idx}", f"mem-i{idx}", f"engine-i{idx}"]
    return lit


def gpu_watts_for(delivered_total: int) -> int:
    """One wattage for the whole GPU (illustrative): idle plus a share of
    the rest in proportion to the work being delivered."""
    return IDLE_W + round((MAX_W - IDLE_W) * delivered_total / GPU_UNITS)


#: The authored part of the trace: phase, the four instance phases, each
#: tenant's processes, the clock, the dwell, and the prose. Everything
#: numeric in a state is derived in simulate().
def _script() -> list[dict]:
    idle = [[], [], [], []]
    return [
        dict(
            phase="whole", mig=False, configuring=False,
            instances=["none"] * 4, procs=idle, elapsed=0,
            label="One whole GPU, MIG mode off",
            description=L(
                novice=(
                    "This is one NVIDIA H100, a graphics chip of the kind "
                    "data centres use for artificial intelligence, sitting "
                    "idle. Right now it is a single GPU, and any program "
                    "that uses it gets all of it. The four rows on the map "
                    "are drawn faintly because they do not exist yet: they "
                    "are the four smaller GPUs this one is about to be cut "
                    "into. Look at the counters at the side before anything "
                    "happens. Neighbours disturbed counts users slowed down "
                    "or stopped by something another user did. It is there "
                    "to stay at zero. Beside it is the same count for the "
                    "ordinary way of sharing, taking turns, worked out from "
                    "the same jobs."
                ),
                plain=(
                    "One H100 with 80 GB of memory, idle, with MIG mode off. "
                    "It is a single device: every process sees all of its "
                    "compute and all of its memory. The four lanes on the "
                    "map are the GPU instances it is about to be divided "
                    "into, drawn dim because none exists yet. Two counters "
                    "matter in what follows. Neighbours disturbed is "
                    "computed on every step for MIG and for time-slicing "
                    "from the same demand. Idle capacity stranded is the "
                    "price MIG pays for the first counter staying at zero."
                ),
                standard=(
                    "One H100 80 GB, idle, MIG mode off. The driver presents "
                    "a single device with all of the streaming "
                    "multiprocessors (SMs, the GPU's compute units), all 80 "
                    "GB and every engine. The four lanes on the map are the "
                    "GPU instances that do not exist yet. The ledger reads "
                    "zero of eight memory slices and zero of seven SM slices "
                    "allocated. The trace will compute two things on every "
                    "step, for MIG and for a time-slicing counterfactual fed "
                    "the same demand: how many neighbours an acting tenant "
                    "disturbs, and how much idle capacity sits stranded "
                    "behind a wall while someone else queues."
                ),
                technical=(
                    "H100 80 GB idle, MIG mode disabled: one device, all "
                    "SMs, 80 GB, all engines. Ledger 0/8 memory slices and "
                    "0/7 SM slices. No instances. Both models' counters "
                    "start at 0; the counterfactual is per-process "
                    "time-slicing on the same GPU with the same demand."
                ),
                expert=(
                    "H100 idle, MIG off. Ledger 0/8, 0/7. No instances."
                ),
            ),
        ),
        dict(
            phase="enable", mig=True, configuring=True,
            instances=["none"] * 4, procs=idle, elapsed=30,
            label="Drained, MIG mode on, nothing created yet",
            description=L(
                novice=(
                    "An administrator switches the chip into MIG mode. This "
                    "cannot be done while anything is running on it, so "
                    "every program using the GPU was stopped first. The "
                    "small block at the top lights up: it is the driver's "
                    "note of how the chip is to be divided. The three tall "
                    "strips on the left light up too. They are the cable to "
                    "the computer, the electricity and the cooling, and "
                    "they will be shared by everyone no matter how the chip "
                    "is cut. Nothing has been cut yet. Switching the mode on "
                    "creates no smaller GPUs by itself, and until some are "
                    "created no program can use the chip at all."
                ),
                plain=(
                    "MIG mode is switched on with nvidia-smi. The GPU has to "
                    "be idle for this, so its workloads were drained first. "
                    "The driver's MIG configuration block lights, and so do "
                    "the three shared strips: the PCIe link to the host, the "
                    "power delivery and the heat sink. No instance exists "
                    "yet. NVIDIA's guide is explicit that enabling the mode "
                    "is not enough: until GPU instances are created, there "
                    "is nothing for a program to run on. On an H100 the "
                    "mode does not survive a reboot."
                ),
                standard=(
                    "The administrator drains the GPU and enables MIG mode "
                    "(nvidia-smi -mig 1). The mode change needs the GPU "
                    "idle; NVIDIA's guide notes that on Hopper and newer "
                    "GPUs it does not need a GPU reset, and that the mode "
                    "is no longer kept across reboots. The driver's "
                    "configuration block is lit because it is being "
                    "written, and the shared strips are lit because they "
                    "serve whatever comes next: one PCIe link, one power "
                    "budget, one heat sink. The ledger still reads zero "
                    "allocated. Enabling the mode creates no instances, and "
                    "with none created CUDA has no device to open."
                ),
                technical=(
                    "GPU drained; nvidia-smi -mig 1. Needs no running "
                    "clients; no reset on Hopper and later, and the mode is "
                    "not persistent across reboot there. Control block and "
                    "shared plant lit. Ledger 0/8, 0/7. No GPU instances, "
                    "so no CUDA-visible device yet."
                ),
                expert=(
                    "Drained, MIG mode enabled. No GIs. Ledger 0/8, 0/7."
                ),
            ),
        ),
        dict(
            phase="partition", mig=True, configuring=True,
            instances=["created", "created", "created", "none"], procs=idle,
            elapsed=40, cost=2,
            label="Three 2g.20gb instances created at positions 0, 2 and 4",
            description=L(
                novice=(
                    "The first three smaller GPUs are created. The chip's "
                    "memory comes in eight equal pieces and its calculating "
                    "units in seven, and the administrator cannot cut "
                    "wherever they like. NVIDIA supplies a short list of "
                    "allowed shapes, called profiles, and each may only "
                    "start at certain positions. The shape used here is "
                    "named 2g.20gb: two of the seven pieces of compute and "
                    "20 gigabytes, which is two of the eight pieces of "
                    "memory. Three of them now exist, in the first three "
                    "rows. The tally at the side shows six of eight memory "
                    "pieces and six of seven compute pieces handed out."
                ),
                plain=(
                    "Three GPU instances are created from the 2g.20gb "
                    "profile. NVIDIA divides the H100 into eight memory "
                    "slices and seven SM slices, and a profile is a fixed "
                    "bundle of them: 2g.20gb is two SM slices and two "
                    "memory slices, with two eighths of the L2 cache and "
                    "two copy engines, decoders and JPEG engines. Profiles "
                    "can only start at certain memory-slice positions; this "
                    "one may start at 0, 2 or 4, and all three are used. "
                    "The ledger reads six of eight memory slices and six of "
                    "seven SM slices allocated."
                ),
                standard=(
                    "Three GPU instances are created from the 2g.20gb "
                    "profile (nvidia-smi mig -cgi, with -C to create the "
                    "default compute instance inside each). A profile is a "
                    "fixed bundle from NVIDIA's table: two of seven SM "
                    "slices, two of eight memory slices, two eighths of the "
                    "L2 cache, and two each of copy engines, NVDEC decoders "
                    "and JPEG engines. Placement is not free either. The "
                    "guide's placement listing lets a 2g profile start at "
                    "memory-slice position 0, 2 or 4, and the three "
                    "instances take all three. The ledger, summed from the "
                    "map, reads six of eight memory slices and six of seven "
                    "SM slices. Each instance is now a device with its own "
                    "identifier."
                ),
                technical=(
                    "3x 2g.20gb created at placements 0, 2, 4 (valid set "
                    "{0,2,4}:2), each with a default compute instance. Per "
                    "GI: 2/7 SM, 2/8 memory, 2/8 L2, 2 CE, 2 NVDEC, 2 JPEG. "
                    "Ledger 6/8 memory, 6/7 SM. Each GI enumerates as its "
                    "own MIG device."
                ),
                expert=(
                    "3x 2g.20gb @0/2/4. Ledger 6/8, 6/7."
                ),
            ),
        ),
        dict(
            phase="partition", mig=True, configuring=True,
            instances=["created"] * 4, procs=idle, elapsed=45,
            label="A 1g.20gb instance at position 6 closes the ledger",
            description=L(
                novice=(
                    "One compute piece and two memory pieces are left over, "
                    "at the end of the chip. There is an allowed shape that "
                    "fits them exactly, named 1g.20gb: one piece of compute "
                    "with 20 gigabytes of memory. It becomes the fourth "
                    "smaller GPU, in the bottom row. Its compute block is "
                    "drawn half as wide as the others because it is half "
                    "the size. Now add up the memory: 20 and 20 and 20 and "
                    "20 make 80 gigabytes, the whole chip, with nothing "
                    "left over and nothing counted twice. The same is true "
                    "of the compute: 2 and 2 and 2 and 1 make 7."
                ),
                plain=(
                    "The remaining slices are one SM slice and two memory "
                    "slices, at positions 6 and 7. The 1g.20gb profile is "
                    "exactly that, and it may start at position 6. It "
                    "becomes instance 4. Its SM block is drawn half the "
                    "width of the others, and its L2 block too: NVIDIA's "
                    "table gives this profile one eighth of the cache "
                    "although it holds two memory slices. The ledger now "
                    "closes: 2 + 2 + 2 + 2 is 8 memory slices, 80 GB by "
                    "the profile names, and 2 + 2 + 2 + 1 is 7 SM slices."
                ),
                standard=(
                    "A fourth instance is created from the 1g.20gb profile "
                    "at position 6: one SM slice with two memory slices. "
                    "The ledger closes exactly. Memory: 2 + 2 + 2 + 2 = 8 "
                    "slices, nominally 20 GB each and 80 GB together. "
                    "Compute: 2 + 2 + 2 + 1 = 7 SM slices. The cache does "
                    "not close: the table gives 1g.20gb one eighth of the "
                    "L2, so seven eighths are assigned. This layout was "
                    "chosen because it accounts for the whole GPU. The "
                    "better-known cut, seven 1g.10gb instances, uses seven "
                    "memory slices and leaves the eighth unusable, because "
                    "that profile cannot start at position 7. The geometry "
                    "is now fixed: changing it means stopping the instances "
                    "involved."
                ),
                technical=(
                    "1g.20gb created at placement 6 (valid set "
                    "{0,2,4,6}:2): 1/7 SM, 2/8 memory, 1/8 L2, 1 CE, 1 "
                    "NVDEC, 1 JPEG. Ledger 8/8 memory (4 x 20 GB nominal), "
                    "7/7 SM; L2 assigned 7/8. 7x 1g.10gb would leave memory "
                    "slice 7 stranded. Layout is static until instances "
                    "are destroyed."
                ),
                expert=(
                    "1g.20gb @6. Ledger closed: 8/8 memory, 7/7 SM, L2 7/8."
                ),
            ),
        ),
        dict(
            phase="running", mig=True, configuring=False,
            instances=["running"] * 4,
            procs=[[122], [150], [140], [28]], elapsed=120,
            label="Four tenants, four workloads",
            description=L(
                novice=(
                    "Four users each start a job, one in each row. To each "
                    "of them, their row looks like an ordinary GPU that "
                    "happens to be small. The work is measured in units, "
                    "with 100 units being the most one piece of compute can "
                    "do. The first three rows can do 200 each and the last "
                    "one 100. The four jobs ask for 122, 150, 140 and 28, "
                    "so everyone has room to spare and everyone gets what "
                    "they ask for. Taking turns on the whole chip would "
                    "also satisfy all four at this point. So far the two "
                    "ways of sharing look the same."
                ),
                plain=(
                    "Four tenants start one process each, one per instance. "
                    "Each sees a small GPU of its own. Work is counted in "
                    "units of one hundredth of an SM slice, so the three 2g "
                    "instances can deliver 200 each and the 1g instance "
                    "100. The tenants ask for 122, 150, 140 and 28 units, "
                    "all within their own instance, and each receives what "
                    "it asks for. The time-slicing counterfactual, fed the "
                    "same four processes, also satisfies all of them: 440 "
                    "units of demand fit in a 700-unit GPU. Nothing is "
                    "stranded and no one is disturbed in either model."
                ),
                standard=(
                    "Four tenants each start one process in their own "
                    "instance. Work is counted in units of one hundredth of "
                    "an SM slice: 200 per 2g instance, 100 for the 1g, 700 "
                    "for the GPU. Demand is 122, 150, 140 and 28 units, and "
                    "each instance delivers its own demand in full. The "
                    "counterfactual gives the same four processes the same "
                    "GPU under time-slicing, with one equal share of time "
                    "per process and unused share yielded to the others. It "
                    "also delivers 440 of 440. With demand inside every "
                    "wall the two models cannot be told apart, and MIG has "
                    "cost nothing yet. Each instance's kernels run on its "
                    "own SMs through its own cache banks to its own "
                    "memory. The GPU draws one wattage for all four."
                ),
                technical=(
                    "One process per GI. Demand 122/150/140/28 units "
                    "against sizes 200/200/200/100; delivered equals demand "
                    "in every instance. Time-slicing counterfactual (equal "
                    "time per process, work-conserving) also delivers "
                    "440/440. Disturbed 0 in both, stranded 0 in both."
                ),
                expert=(
                    "Demand 122/150/140/28 of 200/200/200/100: all met. "
                    "Counterfactual identical. Disturbed 0, stranded 0."
                ),
            ),
        ),
        dict(
            phase="saturate", mig=True, configuring=False,
            instances=["running"] * 4,
            procs=[[122], [100] * 5, [140], [28]], elapsed=1920, cost=6,
            label="Instance 2 asks for 2.5 times its slice; the idle slices next door stay idle",
            description=L(
                novice=(
                    "The user in the second row starts five jobs at once. "
                    "Together they ask for 500 units, and that row can do "
                    "200. The row runs flat out and the other 300 units of "
                    "work wait in a queue. Meanwhile the other three rows "
                    "have spare room: 78, 60 and 72 units doing nothing, "
                    "210 in all. None of it can be lent. That is the price "
                    "of the walls, and the counter called idle capacity "
                    "stranded shows it: 30 percent of the chip sits idle "
                    "while someone waits. Now look at what the walls buy. "
                    "The other three users get exactly what they got "
                    "before. Under taking turns the greedy user's five "
                    "jobs would each get a turn, eight jobs sharing the "
                    "chip, and two of the other users would be cut from "
                    "122 and 140 down to 96. This is the longest part of "
                    "the story, because the queue takes a long time to "
                    "clear."
                ),
                plain=(
                    "The tenant in instance 2 launches five processes "
                    "wanting 100 units each: 500 units against an instance "
                    "of 200. The instance saturates and 300 units queue. "
                    "The other instances hold 78, 60 and 72 idle units, "
                    "210 together, and MIG cannot lend any of it: 30 "
                    "percent of the GPU is stranded. That is the honest "
                    "cost. The benefit is on the other counter. Instances "
                    "1, 3 and 4 deliver 122, 140 and 28, the same as "
                    "before. Under time-slicing each of the eight processes "
                    "gets an equal share of time, so the tenant with five "
                    "processes takes most of the GPU: it gets 480 units, "
                    "and tenants 1 and 3 fall to 96 each. Time-slicing "
                    "delivers more work in total, 700 against 490, and "
                    "disturbs two neighbours to do it."
                ),
                standard=(
                    "Instance 2's tenant starts a sweep: five processes "
                    "wanting 100 units each, 500 units against two SM "
                    "slices. The instance delivers 200 and queues 300. "
                    "Instances 1, 3 and 4 hold 78, 60 and 72 idle units, "
                    "and none of the 210 can be lent across a wall, so "
                    "idle capacity stranded reads 30 percent of the GPU. "
                    "This is the long stage and the honest cost: the sweep "
                    "takes two and a half times as long as it would with "
                    "the whole GPU. The neighbours deliver 122, 140 and 28, "
                    "exactly as before, so neighbours disturbed is zero. "
                    "The counterfactual shows why the wall exists. "
                    "NVIDIA's documentation says time-slicing gives an "
                    "equal share of time to all GPU processes, across all "
                    "pods. Eight processes now share the GPU, five of them "
                    "one tenant's. After the smallest takes its 28, the "
                    "other seven get 96 each: tenant 2 receives 480, and "
                    "tenants 1 and 3 drop from 122 and 140 to 96. "
                    "Time-slicing delivers all 700 units against MIG's 490 "
                    "and strands nothing. It also lets one tenant take "
                    "capacity from two others by starting more processes."
                ),
                technical=(
                    "GI 2: five processes x 100 units = 500 against 200. "
                    "Delivered 200, unmet 300. Idle elsewhere 78 + 60 + 72 "
                    "= 210, not lendable: stranded 210/700 = 30%. "
                    "Neighbours deliver 122/140/28, unchanged; disturbed "
                    "0. Counterfactual: eight processes, equal time each, "
                    "smallest satisfied at 28, remaining 672/7 = 96 each; "
                    "tenant 2 gets 480, tenants 1 and 3 get 96 (wanted 122 "
                    "and 140). Total 700 vs 490; cfNeighboursDisturbed 2, "
                    "stranded 0. Longest stage: the backlog drains at 200 "
                    "units, not 410."
                ),
                expert=(
                    "GI 2 demand 500 of 200: delivers 200, 30% of GPU "
                    "stranded, neighbours unchanged. Time-slicing: 700 "
                    "delivered, tenant 2 takes 480, two neighbours cut to "
                    "96."
                ),
            ),
        ),
        dict(
            phase="fault", mig=True, configuring=False,
            instances=["running", "faulted", "running", "running"],
            procs=[[122], [], [140], [28]], elapsed=1930,
            label="Instance 2 faults; three neighbours are unchanged",
            description=L(
                novice=(
                    "The overloaded job in the second row crashes. Its "
                    "programs stop and its row goes dark, outlined in red. "
                    "Look at the other three rows. They are lit exactly as "
                    "before and they deliver exactly what they did: 122, "
                    "140 and 28. Neighbours disturbed still reads zero. "
                    "This is what cutting the chip in hardware means. Each "
                    "row has its own calculating units, its own cache and "
                    "its own memory, so there is nothing in one row for a "
                    "failure in another to damage. Under taking turns there "
                    "are no walls. NVIDIA says so directly: no memory or "
                    "fault isolation. The comparison column shows what "
                    "this story assumes follows, that the fault stops "
                    "everyone, so all three neighbours are disturbed. The "
                    "walls have a limit. A rare kind of memory fault that "
                    "the chip cannot contain still means emptying every "
                    "row and resetting the whole GPU."
                ),
                plain=(
                    "Instance 2's application faults and its processes are "
                    "torn down. Its lane goes dark. Instances 1, 3 and 4 "
                    "keep running and deliver 122, 140 and 28 units, the "
                    "same as on the last two steps: neighbours disturbed "
                    "is zero. NVIDIA describes MIG as giving a defined "
                    "quality of service with fault isolation between "
                    "clients, and describes time-slicing as having no "
                    "memory or fault isolation. The counterfactual models "
                    "the kind of fault that needs a GPU reset: with one "
                    "shared GPU, every process stops, and all three "
                    "neighbours are disturbed. Fault isolation is not "
                    "immunity. For an uncontained memory error with MIG "
                    "enabled, NVIDIA's triage guidance is still to drain "
                    "the other instances and reset the GPU."
                ),
                standard=(
                    "Instance 2's application faults. Its contexts are "
                    "destroyed, its SMs, cache banks, memory and engines "
                    "fall idle, and its lane is outlined as failed. The "
                    "GPU instance itself still exists; nothing has to be "
                    "reconfigured. Instances 1, 3 and 4 deliver 122, 140 "
                    "and 28 units, as they did before the sweep and during "
                    "it, and light the same regions. Neighbours disturbed "
                    "is zero. That is the claim NVIDIA makes for MIG: a "
                    "defined quality of service with fault isolation "
                    "between clients, built on separate paths through the "
                    "memory system. The counterfactual takes NVIDIA's "
                    "sentence about time-slicing, no memory or fault "
                    "isolation between replicas, and models a fault that "
                    "needs a GPU reset: all processes on the shared GPU "
                    "stop, and three neighbours are disturbed. Two limits "
                    "belong here. Treating a time-sliced fault as "
                    "GPU-wide is this twin's reading, since many "
                    "application crashes stay in one process. And MIG's "
                    "isolation has an edge: for an uncontained memory "
                    "error (Xid 95) with MIG enabled, NVIDIA's guidance is "
                    "to drain the other instances and reset the GPU. "
                    "NVIDIA's table labels that entry \"A100 only\"; "
                    "carrying it to an H100 is this twin's reading."
                ),
                technical=(
                    "GI 2's application faults; its contexts are torn "
                    "down, the GI persists. GIs 1, 3, 4 deliver "
                    "122/140/28, unchanged across running, saturate and "
                    "fault; neighboursDisturbed 0. Counterfactual models a "
                    "reset-class fault under time-slicing (no fault "
                    "isolation, per NVIDIA): all contexts lost, "
                    "cfNeighboursDisturbed 3. The GPU-wide scope is this "
                    "twin's reading. MIG limit: an uncontained ECC error "
                    "(Xid 95) still requires draining the other GIs and "
                    "resetting the GPU."
                ),
                expert=(
                    "GI 2 faults; GIs 1, 3, 4 unchanged, disturbed 0. "
                    "Time-slicing counterfactual: reset-class fault, 3 "
                    "disturbed. Xid 95 still drains every GI."
                ),
            ),
        ),
        dict(
            phase="recover", mig=True, configuring=False,
            instances=["running"] * 4,
            procs=[[122], [60], [140], [28]], elapsed=1990,
            label="Instance 2 restarts inside its own instance",
            description=L(
                novice=(
                    "The user in the second row starts their job again. "
                    "Nothing about the chip had to be changed: the row was "
                    "still there, empty, waiting. The job begins by loading "
                    "its data, so it asks for only 60 units for now. The "
                    "other three users were never told anything happened, "
                    "because for them nothing did. The block at the top, "
                    "the note of how the chip is divided, stays dark. It "
                    "was not consulted. Under taking turns, this is the "
                    "moment when all four users would be starting again "
                    "from wherever they last saved their work."
                ),
                plain=(
                    "The tenant restarts its application in instance 2. "
                    "The instance survived the fault, so nothing is "
                    "re-created and the MIG configuration block stays "
                    "dark. The restarted process loads its data and asks "
                    "for 60 units. Instances 1, 3 and 4 still deliver 122, "
                    "140 and 28. In the counterfactual all four tenants "
                    "are restarting after the reset; the model satisfies "
                    "them again from this step, and the work they lost in "
                    "between is not counted here."
                ),
                standard=(
                    "The tenant restarts its application inside instance "
                    "2. The GPU instance was never destroyed, so there is "
                    "no reconfiguration, no drain of the neighbours and no "
                    "driver action: the configuration block is dark, as it "
                    "has been since the partition was written. The process "
                    "asks for 60 units while it loads. Instances 1, 3 and "
                    "4 deliver 122, 140 and 28 for the fourth step "
                    "running. In the counterfactual the GPU is back after "
                    "its reset and four tenants are restarting; from here "
                    "the model satisfies all of them again, so its "
                    "disturbed count returns to zero. The work the "
                    "neighbours lost during the reset is real and is not "
                    "added up by this trace."
                ),
                technical=(
                    "Application restart in GI 2; the GI persisted, so no "
                    "reconfiguration and no control-plane activity. Demand "
                    "60 while loading. GIs 1, 3, 4 deliver 122/140/28, "
                    "fourth consecutive step. Counterfactual: all four "
                    "tenants restart after the reset; demand met again, "
                    "cfNeighboursDisturbed back to 0, lost work not "
                    "accumulated."
                ),
                expert=(
                    "GI 2 restarts in place; no reconfiguration. Neighbours "
                    "122/140/28. Counterfactual: four restarts."
                ),
            ),
        ),
        dict(
            phase="steady", mig=True, configuring=False,
            instances=["running"] * 4,
            procs=[[122], [150], [140], [28]], elapsed=2110,
            label="Four instances serving again",
            description=L(
                novice=(
                    "All four rows are working as they were before the "
                    "trouble, asking for 122, 150, 140 and 28 units and "
                    "getting them. From start to finish, neighbours "
                    "disturbed never left zero. That is what MIG sells. "
                    "It is worth being clear about what it costs. The cut "
                    "is fixed: spare room in one row cannot help a busy "
                    "row, and changing the cut means stopping the rows "
                    "involved. And the rows still share a cable, a power "
                    "supply and a cooler. If you would sooner have every "
                    "last bit of the chip used, and can trust the users "
                    "not to hurt each other, taking turns is the better "
                    "choice."
                ),
                plain=(
                    "The four instances are back at 122, 150, 140 and 28 "
                    "units, all delivered. Neighbours disturbed read zero "
                    "on every step under MIG, and two then three under "
                    "time-slicing. The costs were shown too. Thirty "
                    "percent of the GPU sat stranded while instance 2 "
                    "queued, the layout cannot change without stopping the "
                    "instances involved, and the host link, power and "
                    "heat sink are still shared. MIG suits tenants who do "
                    "not trust each other or who need a steady share. "
                    "Time-slicing suits tenants who would sooner have the "
                    "idle capacity."
                ),
                standard=(
                    "Four instances, four tenants, the demand of the "
                    "running step and the same deliveries. Across the "
                    "whole trace neighbours disturbed was zero under MIG; "
                    "under time-slicing it was two during the sweep and "
                    "three at the fault. The ledger never moved after it "
                    "closed: eight of eight memory slices, seven of seven "
                    "SM slices. The price was stated in the same units: "
                    "at the worst moment 30 percent of the GPU was idle "
                    "behind walls while one tenant queued, and "
                    "time-slicing delivered 700 units where MIG delivered "
                    "490. The partition is also static and the plant is "
                    "still shared. Schedulers that resize or hand out GPU "
                    "fractions, such as the one in the sibling NvidiaRunAI "
                    "twin, are the software answer to the stranded "
                    "capacity; the GPU twin shows what a kernel does "
                    "inside one instance; the DellPowerEdgeXE9680 twin is "
                    "the server that holds eight of these GPUs; and the "
                    "DellPowerEdgeC6600 twin makes the same argument with "
                    "four servers in one enclosure."
                ),
                technical=(
                    "Demand and delivery as at the running step. Over the "
                    "trace: neighboursDisturbed 0 under MIG; 2 (sweep) and "
                    "3 (fault) under time-slicing. Ledger fixed at 8/8 and "
                    "7/7 since the partition. Cost: peak 30% stranded, 490 "
                    "vs 700 units delivered during the sweep, static "
                    "geometry, shared PCIe, power and thermals. Fractional "
                    "schedulers (NvidiaRunAI) address the stranding in "
                    "software."
                ),
                expert=(
                    "Back to 122/150/140/28. MIG disturbed 0 throughout; "
                    "time-slicing 2 then 3. Peak 30% stranded."
                ),
            ),
        ),
    ]


def simulate() -> list[SliceState]:
    """The GPU's story as pure data; every number is derived."""
    return run_script(_script())


def run_script(script: list[dict]) -> list[SliceState]:
    """Derive every number for a list of authored rows. ``simulate()`` passes
    the trace's own script; the failure scenario passes its own."""
    trace: list[SliceState] = []
    for step, row in enumerate(script):
        procs = row["procs"]
        demand = [sum(p) for p in procs]
        base = row["instances"]
        phases = derive_phases(base, demand, SIZES)
        ledger = slice_ledger(ANATOMY.regions, phases)

        delivered = allocate_mig(demand, SIZES, phases)
        capacities = [
            0 if p in DOWN else s for p, s in zip(phases, SIZES)
        ]
        stranded = stranded_units(demand, delivered, capacities)

        gpu_faulted = any(p in GPU_STOPPED for p in phases)
        cf = allocate_timeslice(procs, GPU_UNITS, gpu_faulted)
        cf_capacity = [0 if gpu_faulted else GPU_UNITS]
        cf_stranded = stranded_units([sum(demand)], [sum(cf)], cf_capacity)
        cf_units = [_exact(v) for v in cf]

        gbs = [
            0 if p == "none" else PROFILES[LAYOUT[i]["profile"]]["gb"]
            for i, p in zip(INSTANCES, phases)
        ]
        trace.append(
            SliceState(
                step=step,
                phase=row["phase"],
                label=row["label"],
                description=row["description"],
                active_regions=regions_for(row["mig"], phases, row["configuring"]),
                mig_enabled=row["mig"],
                instance_phases=phases,
                processes=[len(p) for p in procs],
                demand_units=demand,
                delivered_units=delivered,
                delivered_total=sum(delivered),
                cf_delivered_units=cf_units,
                cf_delivered_total=sum(cf_units),
                neighbours_disturbed=count_disturbed(demand, delivered, SIZES),
                cf_neighbours_disturbed=count_disturbed(demand, cf, SIZES),
                idle_capacity_stranded_percent=round(
                    float(stranded * 100 / GPU_UNITS), 1
                ),
                cf_idle_capacity_stranded_percent=round(
                    float(cf_stranded * 100 / GPU_UNITS), 1
                ),
                memory_slices_allocated=ledger["memory_allocated"],
                memory_slices_free=ledger["memory_free"],
                sm_slices_allocated=ledger["sm_allocated"],
                sm_slices_free=ledger["sm_free"],
                instance_memory_gb=gbs,
                memory_gb_allocated=sum(gbs),
                gpu_watts=gpu_watts_for(sum(delivered)),
                elapsed_seconds=row["elapsed"],
                cycle_cost=row.get("cost", 1),
            )
        )
    return trace
