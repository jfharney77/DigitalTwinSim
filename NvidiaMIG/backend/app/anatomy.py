"""GPU-anatomy data: one NVIDIA H100 80 GB in MIG mode, cut four ways.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The view is a
logical map, not a die photo. NVIDIA does not publish where on the die a
slice sits, and the map does not pretend to know.

Each GPU instance is drawn as its own horizontal lane: its share of the
streaming multiprocessors (SMs), its L2 cache banks, its memory slices, and
its own copy, decode and JPEG engines. To the left of the lanes run the
parts every instance shares, drawn as tall strips that cross all four: the
PCIe link to the host, the power delivery and the heat sink. The driver's
MIG configuration is a small block above the lanes.

The geometry is the lesson, and tests pin it: everything that crosses a lane
boundary is the host link, power, cooling or control; everything else sits
inside exactly one lane; block widths are proportional to the slice counts
in NVIDIA's profile table; and the memory blocks add up to the whole GPU.

The drawn layout is three ``2g.20gb`` instances at memory-slice positions 0,
2 and 4 and one ``1g.20gb`` at position 6. It uses all eight memory slices
and all seven SM slices. The more familiar seven-way cut (seven ``1g.10gb``)
leaves one memory slice unused, which is why the map does not draw it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import GpuAnatomy, GpuRegion, Photo, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_H100_CARD = Photo(
    url="/photos/h100-card-1600.webp",
    caption=(
        "An NVIDIA H100 PCIe card, the GPU this twin slices. MIG divides what"
        " is on the die under the shroud. The heatsink that fills the card "
        "and the PCIe edge connector at the bottom are one each, and every "
        "instance shares them."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project, not an NVIDIA image, with an honest credit line.
GPU_ILLO = Photo(
    url="/mig-lanes.svg",
    caption=(
        "Four GPU instances as four lanes, schematically: the only shapes "
        "that cross from one lane into another are the host link, the power "
        "delivery and the heat sink."
    ),
    credit="Schematic illustration by this project, not an NVIDIA image",
)

#: The GPU's size in the units NVIDIA's MIG guide uses.
MEMORY_SLICES = 8
SM_SLICES = 7
GPU_MEMORY_GB = 80

#: NVIDIA's H100 80 GB profile table: SM sevenths, memory eighths, L2 cache
#: eighths, copy engines, decoders, JPEG engines, nominal GB.
PROFILES = {
    "1g.10gb": dict(sm=1, mem=1, l2=1, ce=1, dec=1, jpg=1, gb=10),
    "1g.20gb": dict(sm=1, mem=2, l2=1, ce=1, dec=1, jpg=1, gb=20),
    "2g.20gb": dict(sm=2, mem=2, l2=2, ce=2, dec=2, jpg=2, gb=20),
    "3g.40gb": dict(sm=3, mem=4, l2=4, ce=3, dec=3, jpg=3, gb=40),
    "4g.40gb": dict(sm=4, mem=4, l2=4, ce=4, dec=4, jpg=4, gb=40),
    "7g.80gb": dict(sm=7, mem=8, l2=8, ce=8, dec=7, jpg=7, gb=80),
}

#: Where each profile may start, in memory-slice positions. These are the
#: placements the MIG guide prints for an A100 (``nvidia-smi mig -lgipp``).
#: NVIDIA prints no such listing for an H100: its H100 table gives the same
#: instance counts per profile, and its H100 diagram (h100-profiles-v1.png,
#: config 12) lists 2 + 2 + 2 + 1 SM slices as supported. Scaleway's
#: documentation shows the identical listing taken on an H100 PCIe.
PLACEMENTS = {
    "1g.10gb": (0, 1, 2, 3, 4, 5, 6),
    "1g.20gb": (0, 2, 4, 6),
    "2g.20gb": (0, 2, 4),
    "3g.40gb": (0, 4),
    "4g.40gb": (0,),
    "7g.80gb": (0,),
}

#: The configurations NVIDIA shows as supported on an H100, transcribed row
#: by row from the diagram on the guide's "supported MIG profiles" page
#: (Figure "Profiles on H100",
#: https://docs.nvidia.com/datacenter/tesla/mig-user-guide/_images/h100-profiles-v1.png,
#: downloaded and read as an image on December 5, 2026). The page gives the
#: combinations only as this diagram; there is no enumerated list in text.
#:
#: Each row is the diagram's instances from left to right, as SM-slice
#: counts. That is all the diagram states: its columns are the seven compute
#: slices ("GPC Slice #0" to "#6"), not the eight memory slices, and it does
#: not say whether a "1" is ``1g.10gb`` or ``1g.20gb``. Rows 5, 6 and 7 leave
#: the last compute slice grey (unusable); they are the rows that hold a
#: ``3g`` at the low end.
#:
#: What the twin does with it (``planner.py``): a mix is "shown as supported"
#: when its SM-slice counts are contained in one row, and it does not hold
#: both 1g profiles, because no row can show that it may. Reading a partly
#: built row as supported is the twin's reading; the diagram draws only
#: complete configurations.
SUPPORTED = (
    (7,),                    # config 1
    (4, 3),                  # 2
    (4, 2, 1),               # 3
    (4, 1, 1, 1),            # 4
    (3, 3),                  # 5  (compute slice 6 grey)
    (3, 2, 1),               # 6  (compute slice 6 grey)
    (3, 1, 1, 1),            # 7  (compute slice 6 grey)
    (2, 2, 3),               # 8
    (2, 1, 1, 3),            # 9
    (1, 1, 2, 3),            # 10
    (1, 1, 1, 1, 3),         # 11
    (2, 2, 2, 1),            # 12 (the drawn layout's compute shape)
    (2, 1, 1, 2, 1),         # 13
    (1, 1, 2, 2, 1),         # 14
    (2, 1, 1, 1, 1, 1),      # 15
    (1, 1, 2, 1, 1, 1),      # 16
    (1, 1, 1, 1, 2, 1),      # 17
    (1, 1, 1, 1, 1, 2),      # 18 (the 2 sits in compute slices 5 and 6)
    (1, 1, 1, 1, 1, 1, 1),   # 19
)

#: The most GPU instances any row holds, and so the most a request list may
#: name.
MAX_INSTANCES = max(len(row) for row in SUPPORTED)

INSTANCES = [1, 2, 3, 4]

#: The drawn layout: which profile each instance was created from, and the
#: memory-slice position it starts at.
LAYOUT = {
    1: dict(profile="2g.20gb", start=0),
    2: dict(profile="2g.20gb", start=2),
    3: dict(profile="2g.20gb", start=4),
    4: dict(profile="1g.20gb", start=6),
}

#: Top edge of each instance's lane and the lane height, in map units.
LANE_Y = {1: 12.0, 2: 23.0, 3: 34.0, 4: 45.0}
LANE_H = 9.0
#: The shared strips run from the top of lane 1 to the bottom of lane 4.
PLANT_Y = LANE_Y[1]
PLANT_H = LANE_Y[4] + LANE_H - LANE_Y[1]

#: Map units per slice. Widths are these times the slice count, so a block's
#: size on the map is its size in the profile table.
SM_UNIT = 8.0
L2_UNIT = 4.0
MEM_UNIT = 9.0

_SM_DESC = L(
    standard=(
        "This instance's SM slices. An SM (streaming multiprocessor) is the "
        "GPU's unit of compute: "
        + term("SM", "a block of cores with its own scheduler, which runs the threads of a CUDA kernel")
        + ". In MIG mode the SMs are divided into "
        "seven SM slices, each about one seventh of the SMs available, and an "
        "instance is given whole slices: two for a 2g profile, one for a 1g "
        "profile. Work submitted to this instance runs on these SMs and no "
        "others. It cannot spill onto a neighbour's idle SMs, and a neighbour's "
        "work cannot land here. The width of the block is its slice count."
    ),
    novice=(
        "The computing part of this instance. A GPU's computing is "
        "done by units called SMs, streaming multiprocessors. Each SM "
        "is a block of cores with a scheduler of its own, and it runs "
        "the many threads of a CUDA kernel (a program written for the "
        "GPU). In MIG mode the SMs are divided into seven groups "
        "called SM slices, each about one seventh of the SMs "
        "available. An instance is given whole slices: two for a 2g "
        "profile and one for a 1g profile. Work sent to this instance "
        "runs on these SMs and on no others. It cannot spill over onto "
        "a neighbour's SMs, even if they are idle. And a neighbour's "
        "work cannot land here. The width of the block on the map "
        "shows how many slices it has."
    ),
    expert=(
        "This instance's SM slices. SMs are divided into seven slices, "
        "each about 1/7 of the SMs; instances take whole slices (two "
        "for 2g, one for 1g). Work here runs on these SMs only: no "
        "spill onto a neighbour's idle SMs, no neighbour's work here. "
        "Block width is slice count."
    ),
)

_L2_DESC = L(
    standard=(
        "This instance's L2 cache banks. The L2 cache sits between the SMs and "
        "the memory, and on a GPU without MIG every process shares it, so one "
        "process's memory traffic can evict another's data. NVIDIA's MIG guide "
        "says each instance's processors have separate and isolated paths "
        "through the entire memory system, including the L2 cache banks, so an "
        "instance keeps the same cache allocation whatever its neighbours do. "
        "The profile table gives the 2g.20gb profile two eighths of the cache "
        "and the 1g.20gb profile one eighth, although both hold two memory "
        "slices."
    ),
    novice=(
        "The cache that belongs to this instance. A cache is a small, "
        "fast store that keeps recently used data close at hand. The "
        "L2 cache sits between the SMs, the computing units, and the "
        "memory. On a GPU without MIG every program shares it, so one "
        "program's traffic to and from memory can push another "
        "program's data out. NVIDIA's MIG guide says that each "
        "instance's processors have separate and isolated paths "
        "through the entire memory system, including the L2 cache "
        "banks. An instance therefore keeps the same amount of cache "
        "whatever its neighbours are doing. One detail from the "
        "profile table: the 2g.20gb profile gets two eighths of the "
        "cache and the 1g.20gb profile gets one eighth, although both "
        "hold two memory slices."
    ),
    expert=(
        "This instance's L2 cache banks, between SMs and memory. "
        "Shared without MIG, so one process can evict another's data; "
        "with MIG, NVIDIA's guide says each instance has separate, "
        "isolated paths through the memory system including the L2 "
        "banks, so its allocation is neighbour-independent. 2g.20gb "
        "gets 2/8 of the cache, 1g.20gb 1/8, though both hold two "
        "memory slices."
    ),
)

_MEM_DESC = L(
    standard=(
        "This instance's memory slices. NVIDIA defines a memory slice as the "
        "smallest fraction of the GPU's memory, including the memory controllers "
        "and cache that go with it: roughly one eighth of the capacity and one "
        "eighth of the bandwidth. This instance holds two of the eight, 20 GB by "
        "its profile name. The limit is hard in both directions. A process here "
        "that asks for more than its instance holds gets an out-of-memory error, "
        "even when a neighbour's memory is empty, and no neighbour can take "
        "memory from here. The usable figure the driver reports is a little "
        "below the nominal one."
    ),
    novice=(
        "The memory that belongs to this instance. NVIDIA defines a "
        "memory slice as the smallest fraction of the GPU's memory, "
        "including the memory controllers and cache that go with it. "
        "One slice is roughly an eighth of the capacity and an eighth "
        "of the bandwidth, the speed at which memory can be read and "
        "written. This instance holds two of the eight slices, which "
        "is 20 GB by the name of its profile. The limit is firm in "
        "both directions. A program here that asks for more than the "
        "instance holds gets an out-of-memory error, even if a "
        "neighbour's memory is sitting empty. And no neighbour can "
        "take memory from here. The amount the driver reports as "
        "usable is a little below the nominal figure."
    ),
    expert=(
        "This instance's memory slices. A slice is the smallest "
        "fraction of GPU memory with its controllers and cache, "
        "roughly 1/8 of capacity and bandwidth; this instance holds "
        "two, a nominal 20 GB. Hard in both directions: OOM here even "
        "when a neighbour is empty, and no neighbour can take from "
        "here. Reported usable memory is slightly below nominal."
    ),
)

_ENGINE_DESC = L(
    standard=(
        "This instance's own engines. A GPU engine is "
        + term("GPU engine", "a unit that executes one kind of work and is scheduled independently")
        + ": the copy engines move "
        "data in and out, NVDEC decodes video, and the JPEG engine decodes "
        "images. NVIDIA's H100 table gives a 2g.20gb instance two copy engines, "
        "two decoders and two JPEG engines, and a 1g.20gb instance one of each. "
        "Engines are part of what an instance is, so one tenant's transfers do "
        "not queue behind another's. The optical-flow accelerator is the "
        "exception: only the whole-GPU profile and one special 1g profile "
        "carry it, and no instance in this layout has it."
    ),
    novice=(
        "The engines that belong to this instance. An engine is a part "
        "of the GPU that does one kind of work and has its own queue. "
        "The copy engines move data in and out. NVDEC decodes video. "
        "The JPEG engine decodes images. NVIDIA's table for the H100 "
        "gives a 2g.20gb instance two copy engines, two video decoders "
        "and two JPEG engines, and a 1g.20gb instance one of each. "
        "Engines are part of what an instance is. So one user's data "
        "transfers do not wait in a queue behind another user's. There "
        "is one exception, the optical-flow accelerator. Only the "
        "profile that takes the whole GPU and one special 1g profile "
        "have it, and no instance in this layout does."
    ),
    expert=(
        "This instance's engines: copy engines, NVDEC, JPEG, each "
        "independently scheduled. H100 table: two of each for 2g.20gb, "
        "one of each for 1g.20gb. Per-instance, so tenants' transfers "
        "do not queue behind each other. The optical-flow accelerator "
        "is only on the whole-GPU profile and one special 1g profile; "
        "none here."
    ),
)

_HOST_DESC = L(
    standard=(
        "The PCIe link to the server. All four instances reach the host through "
        "the one physical connector the GPU has, and the host sees each "
        "instance as a separate device with its own identifier. MIG does not "
        "divide this link, and NVIDIA's guide does not describe a per-instance "
        "share of it. The twin draws it as shared and does not model contention "
        "on it."
    ),
    novice=(
        "The connection between the GPU and the server it sits in, "
        "called a PCIe link. The GPU has one physical connector, and "
        "all four instances reach the server through it. The server "
        "sees each instance as a separate device with its own "
        "identifier. MIG does not divide this link. NVIDIA's guide "
        "does not describe any share of it belonging to one instance. "
        "The twin draws the link as shared, and it does not model "
        "instances competing for it."
    ),
    expert=(
        "The one PCIe link. All four instances use it and enumerate as "
        "separate devices. MIG does not divide it and NVIDIA's guide "
        "describes no per-instance share. Drawn shared; contention not "
        "modelled."
    ),
)

_POWER_DESC = L(
    standard=(
        "The GPU's power delivery. There is one power budget for the whole GPU. "
        "MIG's profile table divides SMs, memory, cache and engines; it has no "
        "column for watts, and the NVIDIA pages read document no per-instance "
        "power limit. The trace shows one wattage for the GPU, which rises when "
        "any instance works harder. That figure is illustrative. NVIDIA's "
        "nvidia-smi documentation says software power capping lowers the GPU's "
        "clocks when it draws too much. The scenario \"A heavy kernel next "
        "door\" takes that to slow every instance alike, which is this twin's "
        "reading, not a sentence of the MIG guide."
    ),
    novice=(
        "The parts that feed the GPU its electricity. The whole GPU "
        "has one budget of power. MIG's table of profiles divides up "
        "SMs, memory, cache and engines. It has no column for watts, "
        "and the NVIDIA pages read give no power limit for a single "
        "instance. The trace shows one wattage for the GPU, and it "
        "goes up when any instance works harder. That figure is "
        "illustrative. Could a busy neighbour slow another instance "
        "down? NVIDIA says a GPU that draws too much lowers its own "
        "clock speed. The scenario called A heavy kernel next door "
        "shows what follows if that slows all four alike. That last "
        "step is this page's own reading."
    ),
    expert=(
        "One power budget for the GPU. No watts column in the profile "
        "table and no documented per-instance power limit. SW power "
        "capping lowers GPU clocks; the shared-power-cap scenario "
        "applies one clock factor to every instance (the twin's "
        "reading; intensities estimated)."
    ),
)

_COOLING_DESC = L(
    standard=(
        "The one heat sink or cold plate. Heat from every instance leaves "
        "through the same metal, so temperature is a property of the GPU, not "
        "of an instance. This is the counterpart of the shared fans in the "
        "DellPowerEdgeC6600 twin: the partition divides the silicon that "
        "computes and stores, and leaves the plant that feeds and cools it "
        "whole."
    ),
    novice=(
        "The GPU's single heat sink or cold plate, the metal that "
        "carries its heat away. Heat from every instance leaves "
        "through the same metal. Temperature therefore belongs to the "
        "GPU as a whole and not to any one instance. The "
        "DellPowerEdgeC6600 twin has the same idea in its shared fans. "
        "The cut divides the parts of the chip that compute and store. "
        "It leaves whole the equipment that feeds the chip and cools "
        "it."
    ),
    expert=(
        "One heat sink or cold plate: temperature is a property of the "
        "GPU, not of an instance. The counterpart of the shared fans "
        "in the DellPowerEdgeC6600 twin: the silicon is partitioned, "
        "the plant is not."
    ),
)

_CONTROL_DESC = L(
    standard=(
        "The driver's MIG configuration: the record of which GPU instances "
        "exist, from which profiles, at which positions. An administrator "
        "writes it with nvidia-smi, or the GPU Operator's MIG Manager writes it "
        "on a Kubernetes node. It is consulted when instances are created or "
        "destroyed and is not in the path of any kernel or any byte. Changing "
        "it needs the affected instances idle; turning MIG mode on needs the "
        "whole GPU idle. On an H100 the mode and the instances are both lost "
        "at reboot and must be reapplied."
    ),
    novice=(
        "The MIG configuration, held by the driver, the software that "
        "runs the GPU. It is the record of which instances exist, "
        "which profile each was made from, and where each is placed. "
        "An administrator writes it with the nvidia-smi tool. On a "
        "server run by Kubernetes, the MIG Manager in NVIDIA's GPU "
        "Operator writes it. The record is read when instances are "
        "created or destroyed. It is not in the path of any running "
        "program or of any data. To change it, the instances affected "
        "have to be idle. To switch MIG mode on, the whole GPU has to "
        "be idle. On an H100, both the mode and the instances are lost "
        "when the server restarts, and have to be applied again."
    ),
    expert=(
        "The driver's MIG configuration: which instances exist, from "
        "which profiles, at which positions. Written by nvidia-smi or "
        "the GPU Operator's MIG Manager. Read at create and destroy; "
        "not in any kernel's or byte's path. Changes need the affected "
        "instances idle; enabling MIG needs the whole GPU idle. On an "
        "H100, mode and instances are lost at reboot."
    ),
)


def _lane(idx: int) -> list[GpuRegion]:
    y = LANE_Y[idx]
    profile = LAYOUT[idx]["profile"]
    p = PROFILES[profile]
    return [
        GpuRegion(
            id=f"sm-i{idx}", kind="compute",
            label=f"SMs · {p['sm']}/7",
            x=26, y=y, w=SM_UNIT * p["sm"], h=LANE_H,
            description=_SM_DESC, sm_slices=p["sm"],
        ),
        GpuRegion(
            id=f"l2-i{idx}", kind="cache",
            label=f"L2 {p['l2']}/8",
            x=46, y=y, w=L2_UNIT * p["l2"], h=LANE_H,
            description=_L2_DESC, l2_eighths=p["l2"],
        ),
        GpuRegion(
            id=f"mem-i{idx}", kind="memory",
            label=f"Memory · {p['gb']} GB",
            x=58, y=y, w=MEM_UNIT * p["mem"], h=LANE_H,
            description=_MEM_DESC, memory_slices=p["mem"],
        ),
        GpuRegion(
            id=f"engine-i{idx}", kind="engine",
            label=f"Engines · {profile}",
            x=80, y=y, w=18, h=LANE_H,
            description=_ENGINE_DESC,
        ),
    ]


ANATOMY = GpuAnatomy(
    id="mig-h100",
    name="NVIDIA Multi-Instance GPU · one H100 cut four ways",
    vendor="NVIDIA",
    form_factor="One H100 80 GB in MIG mode: three 2g.20gb instances and one 1g.20gb",
    generation="MIG, on NVIDIA GPUs from the Ampere architecture (A100, 2020) onward",
    year=2020,
    width=100,
    height=58,
    overview=L(
        novice=(
            "A GPU is a chip that does a great many small calculations at "
            "once, and a large one is often more than a single job needs. "
            "The usual way to share it is to take turns: each job gets the "
            "whole chip for a moment, then the next. Multi-Instance GPU, or "
            "MIG, is a different way. The chip is cut into separate smaller "
            "GPUs, called instances, and each job is given one to keep. "
            "This map shows one NVIDIA H100, a data centre GPU with 80 "
            "gigabytes of memory, cut into four instances. Each instance is "
            "a row. In its row are its own calculating units, its own "
            "short-term store called a cache, its own memory and its own "
            "helpers for moving data. The three tall strips on the left "
            "cross every row: the cable to the computer, the electricity and "
            "the cooling. Those are the only things the instances share. "
            "Because of the walls, a job that goes wrong or asks for too "
            "much cannot slow its neighbours. The price is that a job "
            "cannot borrow a neighbour's part of the chip, even when the "
            "neighbour is doing nothing."
        ),
        plain=(
            "Multi-Instance GPU (MIG) divides one NVIDIA GPU into several "
            "smaller ones, called GPU instances, in hardware. The usual "
            "alternative, time-slicing, lets every process use the whole GPU "
            "in turn. The map shows an H100 with 80 GB of memory cut into "
            "four instances, one per row. Each row holds that instance's "
            "share of the streaming multiprocessors (SMs, the GPU's compute "
            "units), its L2 cache, its memory and its own data-moving "
            "engines. The strips on the left cross every row and are what "
            "the instances share: the link to the host, the power and the "
            "heat sink. NVIDIA divides the GPU into eight memory slices and "
            "seven SM slices; this layout gives three instances two of each "
            "and the fourth two memory slices and one SM slice, which uses "
            "everything. An instance's load or fault does not change what "
            "the others deliver. In return, an instance cannot use capacity "
            "its neighbour leaves idle."
        ),
        standard=(
            "Multi-Instance GPU (MIG) partitions a supported NVIDIA GPU into "
            "GPU instances in hardware. NVIDIA's guide divides the GPU into "
            "eight memory slices and seven SM slices (an SM, or streaming "
            "multiprocessor, is the GPU's unit of compute), and an instance "
            "is built from whole slices according to a fixed profile at a "
            "fixed position. Each instance also gets its own L2 cache banks "
            "and its own copy, decode and JPEG engines; NVIDIA describes "
            "the paths through the memory system as separate and isolated "
            "per instance. The map draws one H100 80 GB cut into three "
            "2g.20gb instances and one 1g.20gb, a layout that accounts for "
            "all eight memory slices and all seven SM slices. Each instance "
            "is a lane, and block widths follow the slice counts. The strips "
            "crossing the lanes are what stays shared: the PCIe link to the "
            "host, the power delivery and the heat sink. The trace runs four "
            "tenants, saturates one and then faults it, and shows the other "
            "three unchanged, beside the same demand under time-slicing, "
            "where NVIDIA's own documentation says there is no memory or "
            "fault isolation. The cost is shown as well: capacity an "
            "instance leaves idle cannot be lent to its neighbour."
        ),
        technical=(
            "MIG on one H100 80 GB: 8 memory slices and 7 SM slices, "
            "allocated by profile at fixed placements. Drawn layout is "
            "2g.20gb at positions 0, 2 and 4 plus 1g.20gb at 6, which sums "
            "to 8/8 memory and 7/7 SM; 7x 1g.10gb would strand one memory "
            "slice. Per instance: SM slices, L2 banks (2/8, 2/8, 2/8, 1/8), "
            "memory slices with their controllers, and copy/NVDEC/JPEG "
            "engines. Shared: PCIe, power, thermals, and the driver's "
            "configuration, which is out of the data path. The trace "
            "compares MIG with per-process time-slicing on identical "
            "demand. neighboursDisturbed is computed for both and is 0 "
            "only under MIG; idleCapacityStrandedPercent is the price."
        ),
        expert=(
            "H100 80 GB, MIG: 3x 2g.20gb @0/2/4 + 1g.20gb @6 = 8/8 memory, "
            "7/7 SM. Per-GI SMs, L2, memory, CE/NVDEC/JPEG; shared PCIe, "
            "power, thermals. Trace vs time-slicing on the same demand."
        ),
    ),
    photo=GPU_ILLO,
    regions=[
        *[r for idx in INSTANCES for r in _lane(idx)],
        GpuRegion(
            id="host-link", kind="host", label="PCIe to host",
            x=2, y=PLANT_Y, w=5, h=PLANT_H, description=_HOST_DESC,
        ),
        GpuRegion(
            id="power", kind="power", label="Power delivery",
            x=9, y=PLANT_Y, w=5, h=PLANT_H, description=_POWER_DESC,
        ),
        GpuRegion(
            id="heatsink", kind="cooling", label="Heat sink",
            photo=PHOTO_H100_CARD,
            x=16, y=PLANT_Y, w=5, h=PLANT_H, description=_COOLING_DESC,
        ),
        GpuRegion(
            id="mig-config", kind="control", label="MIG configuration (driver)",
            x=26, y=2, w=34, h=7, description=_CONTROL_DESC,
        ),
    ],
    stats=[
        Stat(label="GPU drawn", value="H100 80 GB (MIG: up to 7 instances)"),
        Stat(label="Slices", value="8 memory slices, 7 SM slices"),
        Stat(label="Layout drawn", value="3x 2g.20gb + 1x 1g.20gb = 8/8 memory, 7/7 SM"),
        Stat(label="Per instance", value="SMs, L2 cache banks, memory, copy/decode/JPEG engines"),
        Stat(label="Shared", value="PCIe link, power, heat sink, driver configuration"),
        Stat(label="Supported GPUs", value="A30, A100, H100, H200, B200, B300, RTX PRO Blackwell and others"),
        Stat(label="Most instances", value="7 on A100/H100/H200/B200/B300; 4 on A30 and RTX PRO 6000 Blackwell"),
        Stat(label="Reconfiguring", value="Affected instances must be idle; not kept across reboot"),
        Stat(label="Under time-slicing", value="No memory or fault isolation (NVIDIA's wording)"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA nvidia-smi documentation (power limit set per GPU; software power capping lowers the clocks)",
            url="https://docs.nvidia.com/deploy/nvidia-smi/index.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: introduction (isolated paths through the memory system, QoS and fault isolation)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/introduction.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: concepts (memory slice, SM slice, GPU engine, GPU instance, compute instance)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/concepts.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: supported MIG profiles (H100 80 GB table: fractions, engines, instances available)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-mig-profiles.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: supported GPUs (last updated November 4, 2026)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-gpus.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: getting started (enabling MIG, placements listing, persistence, utilization reporting)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html",
        ),
        SourceLink(
            label="NVIDIA MIG User Guide: deployment considerations (no graphics, P2P and IPC limits, MPS on top of MIG)",
            url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/deployment-considerations.html",
        ),
        SourceLink(
            label="NVIDIA GPU Operator: time-slicing GPUs in Kubernetes (no memory or fault isolation between replicas; equal share of time per process)",
            url="https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html",
        ),
        SourceLink(
            label="NVIDIA GPU Operator: MIG support (MIG Manager, single and mixed strategies, workloads stopped to reconfigure)",
            url="https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html",
        ),
        SourceLink(
            label="NVIDIA GPU debug guidelines: node triage (Xid 94 contained and Xid 95 uncontained memory errors, with and without MIG)",
            url="https://docs.nvidia.com/deploy/gpu-debug-guidelines/gpu-node-triage.html",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
SLICE_INTRO_TITLE = L(
    novice="One graphics chip cut into four, and what happens when one part misbehaves",
    plain="One GPU cut into four instances: loading one, then losing it",
    standard="What four GPU instances share, shown by saturating one and faulting it",
    technical="MIG trace: partition, four tenants, a saturated instance, a fault, against time-slicing",
    expert="MIG isolation trace vs time-slicing",
)

SLICE_INTRO = L(
    novice=(
        "Step through the story of one GPU shared by four users. First the "
        "chip is cut into four separate parts. Then four jobs start, one in "
        "each part. One job grows greedy and asks for far more than its part "
        "can give, and then it crashes. Watch the other three rows: they do "
        "not change. Beside the real numbers the page shows what would have "
        "happened if the four jobs had simply taken turns on the whole chip, "
        "which is the common alternative. Taking turns gets more total work "
        "done, and it lets one user hurt the others."
    ),
    plain=(
        "This trace cuts one H100 into four GPU instances, starts a workload "
        "in each, then has instance 2 demand two and a half times its share "
        "and afterwards fault. The other three instances deliver the same "
        "work on every step. Each step also shows the counterfactual: the "
        "same demand on the same GPU under time-slicing, where processes "
        "take turns on the whole chip. Time-slicing wastes nothing and "
        "isolates nothing."
    ),
    standard=(
        "The trace partitions one H100 80 GB into three 2g.20gb instances "
        "and one 1g.20gb, starts four tenants, saturates instance 2 and then "
        "faults it. Two numbers carry the argument, and both are computed "
        "from the same demand. Neighbours disturbed is zero on every step "
        "under MIG and is not zero under time-slicing. Idle capacity "
        "stranded is the cost: while instance 2 queues work, the idle "
        "slices next to it cannot be lent."
    ),
    technical=(
        "Partition to 8/8 memory and 7/7 SM slices, run four tenants, drive "
        "instance 2 to 2.5x its two SM slices with five processes, then "
        "fault it. Each step carries a time-slicing counterfactual computed "
        "from the same per-process demand (equal time per process, unused "
        "share yielded). neighboursDisturbed is 0 under MIG and 2 then 3 "
        "under time-slicing; idleCapacityStrandedPercent peaks at 30."
    ),
    expert=(
        "3x 2g.20gb + 1g.20gb on H100. Saturate GI 2, fault it; neighbours "
        "unchanged. Counterfactual: per-process time-slicing, same demand."
    ),
)
