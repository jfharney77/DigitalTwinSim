"""Catalog for the Multi-Instance GPU twin: backend data, not frontend code,
exactly like the other twins. Categories map onto the anatomy's regions via
``region_ids`` so the UI can light up where an option lives. Copy is written
for a technically skilled reader new to GPU sharing: the vocabulary (SM, GPU
instance, compute instance, profile, placement, MPS, time-slicing, Xid) is
spelled out on first use. Fractions, engine counts and instance counts are
NVIDIA's, from the MIG User Guide pages listed in anatomy.py; anything else
is illustrative and says so.

The categories are ordered to make the twin's argument: what gets cut and
how, what each instance then owns, what stays shared, and what the
alternatives are."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_SM = [f"sm-i{i}" for i in range(1, 5)]
_L2 = [f"l2-i{i}" for i in range(1, 5)]
_MEM = [f"mem-i{i}" for i in range(1, 5)]
_ENG = [f"engine-i{i}" for i in range(1, 5)]
_STRIPS = ["host-link", "power", "heatsink"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="gpu",
        name="Supported GPUs",
        blurb=(
            "MIG is a feature of particular GPUs, not of the driver alone. "
            "It began with the Ampere architecture in 2020 and NVIDIA's "
            "supported list has grown with each generation since."
        ),
        limits="Up to 7 instances on the large data centre GPUs; 4 or 2 on smaller ones",
        region_ids=[*_SM, *_MEM],
        options=[
            CatalogOption(
                id="h100",
                name="H100 80 GB (Hopper)",
                summary="The GPU the map draws: eight 10 GB memory slices and seven SM slices.",
                details=(
                    "NVIDIA's guide lists the H100 in SXM and PCIe forms at "
                    "80 GB and 94 GB, and at 96 GB on GH200, each with up to "
                    "seven instances. The "
                    "twin draws the 80 GB part because its profile names "
                    "divide evenly: a memory slice is nominally 10 GB. On "
                    "Hopper and newer GPUs the guide notes two changes from "
                    "the A100: turning MIG mode on needs no GPU reset, and "
                    "the mode is no longer kept across a reboot. The H200 "
                    "(141 GB) follows the same table with larger slices."
                ),
            ),
            CatalogOption(
                id="ampere",
                name="A100 and A30 (Ampere)",
                summary="Where MIG started: A100 at 40 or 80 GB with seven instances, A30 with four.",
                details=(
                    "The A100 was the first GPU with MIG. The guide's worked "
                    "examples still use the 40 GB A100, which it describes "
                    "as eight 5 GB memory slices and seven SM slices. The "
                    "A30, a 24 GB card, supports at most four instances. On "
                    "these GPUs enabling MIG mode resets the GPU and the "
                    "mode persists across reboots, though the instances "
                    "themselves do not."
                ),
            ),
            CatalogOption(
                id="blackwell",
                name="Blackwell data centre and RTX PRO GPUs",
                summary="B200, B300, GB200 and GB300 with seven instances; RTX PRO Blackwell cards with four or two.",
                details=(
                    "NVIDIA's supported list, last updated on November 4, "
                    "2026, includes the B200 (180 GB), B300 (288 GB), GB200 "
                    "and GB300, each with up to seven instances, and the "
                    "RTX PRO 6000 Blackwell (96 GB, four instances), RTX PRO "
                    "5000 Blackwell and RTX PRO 4500 Blackwell (two each). "
                    "The Thor integrated GPU is listed with at most two "
                    "instances, one for compute and one for graphics. "
                    "The slice arithmetic is the same and the slices are "
                    "larger: the smallest B300 profile is 1g.34gb. Some "
                    "Blackwell profiles carry a +gfx suffix; the guide says "
                    "graphics APIs are supported only on those."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="profile",
        name="GPU instance profiles",
        blurb=(
            "An instance is not an arbitrary cut. It is created from one of "
            "a short list of profiles, each a fixed bundle of SM slices, "
            "memory slices, cache and engines. The names read as compute "
            "slices, then memory."
        ),
        limits="H100 80 GB: six profiles, plus a media variant of the smallest",
        region_ids=[*_SM, *_L2, *_MEM],
        options=[
            CatalogOption(
                id="p-1g10",
                name="1g.10gb",
                summary="One SM slice and one memory slice; up to seven on a GPU.",
                details=(
                    "The smallest profile: one seventh of the SMs, one "
                    "eighth of the memory and of the L2 cache, and one copy "
                    "engine, decoder and JPEG engine. Seven fit. Because the "
                    "GPU has eight memory slices and this profile may start "
                    "only at positions 0 to 6, seven of them leave the "
                    "eighth memory slice unused."
                ),
            ),
            CatalogOption(
                id="p-1g20",
                name="1g.20gb",
                summary="One SM slice with two memory slices: more memory per unit of compute.",
                details=(
                    "The profile the map's fourth instance uses. NVIDIA's "
                    "table gives it one seventh of the SMs, a quarter of "
                    "the memory and one eighth of the L2 cache; up to four "
                    "fit. It suits a workload whose model is large for its "
                    "request rate. It is also the profile that can occupy "
                    "memory-slice positions 6 and 7 together, which is how "
                    "the drawn layout uses all eight."
                ),
            ),
            CatalogOption(
                id="p-2g20",
                name="2g.20gb",
                summary="Two SM slices and two memory slices; up to three on a GPU.",
                details=(
                    "The map's first three instances. Two sevenths of the "
                    "SMs, two eighths of the memory and cache, and two each "
                    "of copy engines, decoders and JPEG engines. It may "
                    "start at memory-slice position 0, 2 or 4."
                ),
            ),
            CatalogOption(
                id="p-3g40",
                name="3g.40gb and 4g.40gb",
                summary="Half the memory with three or four SM slices.",
                details=(
                    "Both hold four memory slices. The 3g profile may start "
                    "at position 0 or 4, so two fit, using six of seven SM "
                    "slices. The 4g profile starts only at position 0. A 4g "
                    "at position 0 with a 3g at position 4 is the two-way "
                    "cut that uses all eight memory slices and all seven "
                    "SM slices."
                ),
            ),
            CatalogOption(
                id="p-7g80",
                name="7g.80gb",
                summary="The whole GPU as a single instance, still in MIG mode.",
                details=(
                    "All seven SM slices, all memory and cache, eight copy "
                    "engines and the optical-flow accelerator. It is useful "
                    "on a node whose other GPUs are cut, so every device is "
                    "addressed the same way. The guide's A100 example lists "
                    "98 SMs for the whole-GPU profile, fourteen per slice. "
                    "For an H100 80 GB, NVIDIA's GPU Operator page prints "
                    "node labels with 16 SMs for 1g.10gb, 32 for 2g.20gb "
                    "and 60 for 3g.40gb, so a profile's SM count is not "
                    "always a whole multiple of the smallest one. NVIDIA's "
                    "pages show no SM count for 1g.20gb or for the whole "
                    "H100 in MIG mode, and the trace counts work in "
                    "hundredths of a slice instead."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="layout",
        name="Layouts and placement",
        blurb=(
            "Profiles may only start at certain memory-slice positions, so "
            "not every combination that adds up will fit, and the order "
            "instances are created in can matter."
        ),
        limits="Spans may not overlap; a profile starts only at its listed positions",
        region_ids=["mig-config"],
        options=[
            CatalogOption(
                id="l-mixed",
                name="Three 2g.20gb and one 1g.20gb",
                summary="The drawn layout: 8 of 8 memory slices and 7 of 7 SM slices.",
                details=(
                    "2g.20gb at positions 0, 2 and 4 and 1g.20gb at position "
                    "6. Memory is 2 + 2 + 2 + 2 = 8 slices and compute is 2 "
                    "+ 2 + 2 + 1 = 7. The L2 cache is 2 + 2 + 2 + 1 = 7 "
                    "eighths. NVIDIA's H100 placement diagram lists 2 + 2 + "
                    "2 + 1 SM slices as a supported combination, without "
                    "saying which 1g profile the last instance is. The "
                    "start positions are those the guide prints with "
                    "nvidia-smi mig -lgipp for an A100. NVIDIA prints no "
                    "such listing for an H100; a cloud provider's "
                    "documentation (Scaleway) shows the same listing from "
                    "an H100 PCIe, with 1g.20gb at positions 0, 2, 4 and 6."
                ),
            ),
            CatalogOption(
                id="l-seven",
                name="Seven 1g.10gb",
                summary="The most tenants: 7 of 7 SM slices and 7 of 8 memory slices.",
                details=(
                    "The layout most introductions show. Every tenant gets "
                    "the same small GPU, which makes scheduling simple. One "
                    "memory slice, nominally 10 GB, belongs to no instance."
                ),
            ),
            CatalogOption(
                id="l-two",
                name="One 4g.40gb and one 3g.40gb",
                summary="Two large instances that between them use the whole GPU.",
                details=(
                    "Half the memory each, with four and three SM slices. "
                    "Fewer walls mean less stranded capacity when demand is "
                    "uneven, and fewer tenants protected from each other."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory and cache isolation",
        blurb=(
            "The part of MIG that software sharing cannot imitate. Each "
            "instance has its own memory capacity, its own share of memory "
            "bandwidth and its own cache banks."
        ),
        limits="Capacity is a hard limit in both directions",
        region_ids=[*_MEM, *_L2],
        options=[
            CatalogOption(
                id="m-slices",
                name="Dedicated memory slices",
                summary="An instance's memory cannot be taken by a neighbour or lent to one.",
                details=(
                    "NVIDIA defines a memory slice as the smallest fraction "
                    "of the GPU's memory together with its memory "
                    "controllers and cache, about one eighth of both "
                    "capacity and bandwidth. A process that exceeds its "
                    "instance's memory gets an out-of-memory error from its "
                    "own instance. Under time-slicing all processes "
                    "allocate from one pool, and NVIDIA's documentation "
                    "says plainly that there is no memory isolation "
                    "between them."
                ),
            ),
            CatalogOption(
                id="m-paths",
                name="Isolated paths through the memory system",
                summary="Separate cache banks and memory controllers, so bandwidth is not contended.",
                details=(
                    "NVIDIA's guide says each instance's processors have "
                    "separate and isolated paths through the entire memory "
                    "system, and that an instance keeps the same L2 cache "
                    "allocation and memory bandwidth even when other "
                    "instances are busy. This is NVIDIA's claim; the twin "
                    "models it as deliveries that depend only on an "
                    "instance's own demand. The GPU twin shows why memory "
                    "bandwidth matters: many kernels are memory-bound, so a "
                    "neighbour that could take bandwidth could take "
                    "throughput."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="engines",
        name="Engines",
        blurb=(
            "A GPU engine executes one kind of work and is scheduled on its "
            "own: copy engines, video decoders, JPEG decoders, the "
            "optical-flow accelerator. Instances get their own."
        ),
        limits="Counts per profile are in NVIDIA's table; the optical-flow engine is not divided",
        region_ids=_ENG,
        options=[
            CatalogOption(
                id="e-standard",
                name="Copy, decode and JPEG engines per instance",
                summary="On an H100, as many of each as the profile has SM slices.",
                details=(
                    "The H100 table gives a 1g profile one copy engine, one "
                    "NVDEC decoder and one JPEG engine, a 2g profile two of "
                    "each, and so on up to the whole-GPU profile. A tenant "
                    "decoding video does so on its own decoder. Other GPUs' "
                    "tables differ in the engine columns, so read the one "
                    "for the GPU in hand."
                ),
            ),
            CatalogOption(
                id="e-media",
                name="Media extension profile (+me)",
                summary="One 1g instance per GPU may carry the optical-flow accelerator.",
                details=(
                    "Profiles with a +me suffix include media engines the "
                    "ordinary profile of that size lacks. On the H100 80 GB "
                    "the table lists 1g.10gb+me with the optical-flow "
                    "accelerator, and allows one such instance. No instance "
                    "in the drawn layout has it."
                ),
            ),
            CatalogOption(
                id="e-gfx",
                name="Graphics profiles (+gfx)",
                summary="The only MIG instances that support graphics APIs.",
                details=(
                    "NVIDIA's deployment notes say no graphics APIs are "
                    "supported in MIG mode except on +gfx profiles, which "
                    "exist on some Blackwell GPUs, and that MIG instances "
                    "have no display output. On an H100, MIG is for "
                    "compute."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="inside",
        name="Inside one instance",
        blurb=(
            "A GPU instance can be subdivided again, with weaker walls. "
            "These options share the instance's memory and engines."
        ),
        limits="Isolation inside an instance is compute only",
        region_ids=_SM,
        options=[
            CatalogOption(
                id="ci-default",
                name="One compute instance",
                summary="The default: one compute instance spanning the whole GPU instance.",
                details=(
                    "A compute instance is what a CUDA program actually "
                    "opens. Creating a GPU instance with nvidia-smi's -C "
                    "flag creates one compute instance holding all of its "
                    "SM slices, which is what the trace assumes."
                ),
            ),
            CatalogOption(
                id="ci-multiple",
                name="Several compute instances",
                summary="Split an instance's SM slices; memory and engines stay shared.",
                details=(
                    "NVIDIA's guide: a compute instance contains a subset "
                    "of its parent's SM slices, and compute instances in "
                    "one GPU instance share its memory and engines. This "
                    "gives dedicated compute without memory isolation, for "
                    "processes that belong to one owner."
                ),
            ),
            CatalogOption(
                id="ci-mps",
                name="MPS on top of MIG",
                summary="Run several processes concurrently inside one instance.",
                details=(
                    "MPS (Multi-Process Service) lets several processes "
                    "share a GPU's compute at the same moment instead of in "
                    "turn. NVIDIA's notes say MPS is supported on top of "
                    "MIG, with the usual limit of 48 clients lowered in "
                    "proportion to the compute instance's size. The trace's "
                    "five-process sweep would be a candidate."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="shared",
        name="What stays shared",
        blurb=(
            "The partition divides the silicon that computes and stores. "
            "It does not divide what feeds, cools and connects it."
        ),
        limits="No per-instance share of these is documented",
        region_ids=_STRIPS,
        options=[
            CatalogOption(
                id="s-power",
                name="Power and thermals",
                summary="One power budget and one heat sink for the whole GPU.",
                details=(
                    "The profile table has no column for watts, and the "
                    "guide documents no per-instance power or temperature "
                    "limit. The trace shows a single illustrative wattage "
                    "that follows the total work delivered. Whether heavy "
                    "load in one instance can cost another clock speed "
                    "through a shared limit is not stated in the pages this "
                    "twin read, and is not modelled."
                ),
            ),
            CatalogOption(
                id="s-host",
                name="The host link",
                summary="All instances reach the server through one PCIe connection.",
                details=(
                    "Each instance enumerates as its own device with its "
                    "own identifier, over the GPU's single physical link. "
                    "The guide adds that peer-to-peer transfers are "
                    "supported only between instances on the same GPU (with "
                    "driver R570), not between instances on different GPUs, "
                    "and that CUDA inter-process communication across "
                    "instances is not supported. An instance is a small "
                    "GPU on its own, not a member of a multi-GPU group."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="alternative",
        name="Other ways to share a GPU",
        blurb=(
            "MIG is one of several answers, and the others are better when "
            "the tenants trust each other. The trace computes the first of "
            "these beside MIG on every step."
        ),
        limits="These need no particular GPU; they also promise no isolation",
        region_ids=[],
        options=[
            CatalogOption(
                id="a-timeslice",
                name="Time-slicing",
                summary="Processes take turns on the whole GPU; the trace's counterfactual.",
                details=(
                    "The GPU Operator can advertise one GPU as several "
                    "replicas. NVIDIA's documentation: the GPU provides an "
                    "equal share of time to all GPU processes, across all "
                    "pods; a request for more than one replica does not "
                    "guarantee proportionally more compute; and unlike MIG "
                    "there is no memory or fault isolation between "
                    "replicas. The twin models exactly that, generously: "
                    "no switching cost, and unused share is yielded. It "
                    "wastes nothing and protects no one. It can also be "
                    "applied to MIG instances."
                ),
            ),
            CatalogOption(
                id="a-mps",
                name="MPS alone",
                summary="Concurrent sharing of one GPU's compute, without hardware walls.",
                details=(
                    "Multi-Process Service runs several processes' kernels "
                    "at once on a whole GPU. It uses capacity well for "
                    "many small jobs from one owner. This twin did not "
                    "research its isolation properties and does not model "
                    "it."
                ),
            ),
            CatalogOption(
                id="a-whole",
                name="A whole GPU per tenant",
                summary="The strongest isolation and the most stranded capacity.",
                details=(
                    "Give each tenant its own GPU. Nothing is shared, "
                    "including power and cooling at the card level, and a "
                    "tenant using a seventh of its GPU strands the rest. "
                    "The DellPowerEdgeXE9680 twin is a server holding "
                    "eight such GPUs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="orchestration",
        name="Configuration and orchestration",
        blurb=(
            "Who writes the partition. It is consulted when instances are "
            "created and destroyed, never while they run."
        ),
        limits="Workloads on the affected GPU are stopped to reconfigure",
        region_ids=["mig-config"],
        options=[
            CatalogOption(
                id="o-smi",
                name="nvidia-smi",
                summary="Enable the mode, list profiles and placements, create and destroy instances.",
                details=(
                    "The command-line tool that ships with the driver. "
                    "nvidia-smi -mig 1 enables the mode; nvidia-smi mig "
                    "-lgip and -lgipp list profiles and placements; -cgi "
                    "creates GPU instances and -C their compute instances. "
                    "The guide notes that created devices are not "
                    "persistent across reboots, so a boot-time step must "
                    "recreate them."
                ),
            ),
            CatalogOption(
                id="o-operator",
                name="GPU Operator MIG Manager (Kubernetes)",
                summary="Applies a named layout to a node when a label changes.",
                details=(
                    "On Kubernetes the GPU Operator's MIG Manager applies a "
                    "named configuration when the node label "
                    "nvidia.com/mig.config is set, stopping GPU pods first "
                    "and restarting them after. Two strategies decide how "
                    "instances are advertised: single, where every GPU on "
                    "the node has the same layout and pods ask for "
                    "nvidia.com/gpu, and mixed, where pods ask for a "
                    "profile by name, such as nvidia.com/mig-2g.20gb."
                ),
            ),
            CatalogOption(
                id="o-scheduler",
                name="A fractional-GPU scheduler",
                summary="Software that decides, job by job, who gets which fraction.",
                details=(
                    "Schedulers that hand out fractions of a GPU are the "
                    "software answer to the stranded capacity this trace "
                    "shows. The sibling NvidiaRunAI twin covers one. This "
                    "twin names it and does not depend on it or describe "
                    "its behaviour."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operations",
        name="Operating limits",
        blurb=(
            "What an operator has to know before promising tenants "
            "isolation. Each of these is a place where the walls stop."
        ),
        limits="Sourced to NVIDIA's guides; the twin states where it models less",
        region_ids=["mig-config", *_STRIPS],
        options=[
            CatalogOption(
                id="x-static",
                name="Static geometry",
                summary="An instance cannot grow, shrink or borrow while it runs.",
                details=(
                    "The trace's cost. Capacity idle in one instance is "
                    "unavailable to another, and re-cutting means stopping "
                    "the workloads in the instances involved. The trace "
                    "strands 30 percent of the GPU at its worst step, an "
                    "illustrative figure that follows from the demand "
                    "chosen."
                ),
            ),
            CatalogOption(
                id="x-faults",
                name="The scope of fault isolation",
                summary="An application fault stays in its instance; an uncontained memory error does not.",
                details=(
                    "NVIDIA describes MIG as providing fault isolation "
                    "between clients. Its triage guidance marks the edge. "
                    "A contained memory error (Xid 94) affects only the "
                    "application that hit it. For an uncontained one (Xid "
                    "95) with MIG enabled, the guidance is to drain the "
                    "other GPU instances, wait for their work to finish and "
                    "reset the GPU; with MIG disabled it is to reboot the "
                    "node immediately. So MIG softens that case and does "
                    "not remove it. NVIDIA's table labels both entries "
                    "\"A100 only\"; applying them to an H100 is this twin's "
                    "reading. The trace's fault is an application fault "
                    "that stays in its instance."
                ),
            ),
            CatalogOption(
                id="x-monitoring",
                name="Monitoring",
                summary="NVIDIA recommends DCGM for per-instance metrics.",
                details=(
                    "The guide recommends DCGM (Data Center GPU Manager), "
                    "version 3 or later, for monitoring MIG devices, "
                    "including utilization per instance. Its note that NVML "
                    "and nvidia-smi do not attribute utilization to MIG "
                    "devices, and show N/A, is scoped to Ampere GPUs (A100 "
                    "or A30); the guide does not say what nvidia-smi "
                    "reports per instance on an H100. It also says "
                    "profiling of shared GPU resources is not supported."
                ),
            ),
        ],
    ),
]
