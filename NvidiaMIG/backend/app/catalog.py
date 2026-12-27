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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogLink, CatalogOption

_SM = [f"sm-i{i}" for i in range(1, 5)]
_L2 = [f"l2-i{i}" for i in range(1, 5)]
_MEM = [f"mem-i{i}" for i in range(1, 5)]
_ENG = [f"engine-i{i}" for i in range(1, 5)]
_STRIPS = ["host-link", "power", "heatsink"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="gpu",
        name="Supported GPUs",
        blurb=L(
            standard=(
                "MIG is a feature of particular GPUs, not of the driver alone. "
                "It began with the Ampere architecture in 2020 and NVIDIA's "
                "supported list has grown with each generation since."
            ),
            novice=(
                "MIG, Multi-Instance GPU, is built into particular GPUs. "
                "Installing the right driver software is not enough if the "
                "chip does not have it. It first appeared in 2020 on NVIDIA's "
                "Ampere generation of chips, and NVIDIA's list of supported "
                "GPUs has grown with each generation since."
            ),
            expert=(
                "A hardware feature, from Ampere (2020) on; the supported list "
                "grows each generation."
            ),
        ),
        limits="Up to 7 instances on the large data centre GPUs; 4 or 2 on smaller ones",
        region_ids=[*_SM, *_MEM],
        options=[
            CatalogOption(
                id="h100",
                name="H100 80 GB (Hopper)",
                summary="The GPU the map draws: eight 10 GB memory slices and seven SM slices.",
                details=L(
                    standard=(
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
                    novice=(
                        "This is the GPU the map draws. NVIDIA's guide lists the H100 "
                        "in two physical forms, SXM and PCIe, with 80 GB or 94 GB of "
                        "memory, and with 96 GB on the GH200. Each can be cut into as "
                        "many as seven instances, the separate smaller GPUs that MIG "
                        "creates. The twin draws the 80 GB version because the names "
                        "of its profiles divide evenly: one memory slice is nominally "
                        "10 GB. The guide notes two ways in which Hopper and newer "
                        "GPUs differ from the earlier A100. Switching MIG mode on does "
                        "not need the GPU to be reset. And the mode is no longer "
                        "remembered when the server restarts. The H200, with 141 GB, "
                        "follows the same table with larger slices."
                    ),
                    expert=(
                        "H100 SXM and PCIe at 80 GB and 94 GB, 96 GB on GH200, up to "
                        "seven instances each. The 80 GB part is drawn because a "
                        "memory slice is a nominal 10 GB. Hopper and newer: enabling "
                        "MIG needs no GPU reset, and the mode no longer persists "
                        "across reboot. H200 (141 GB) follows the same table with "
                        "larger slices."
                    ),
                ),
            ),
            CatalogOption(
                id="ampere",
                name="A100 and A30 (Ampere)",
                summary="Where MIG started: A100 at 40 or 80 GB with seven instances, A30 with four.",
                details=L(
                    standard=(
                        "The A100 was the first GPU with MIG. The guide's worked "
                        "examples still use the 40 GB A100, which it describes "
                        "as eight 5 GB memory slices and seven SM slices. The "
                        "A30, a 24 GB card, supports at most four instances. On "
                        "these GPUs enabling MIG mode resets the GPU and the "
                        "mode persists across reboots, though the instances "
                        "themselves do not."
                    ),
                    novice=(
                        "The A100 was the first GPU that had MIG. The worked examples "
                        "in NVIDIA's guide still use the 40 GB A100, which the guide "
                        "describes as eight memory slices of 5 GB each and seven SM "
                        "slices (slices of its computing units). The A30 is a smaller "
                        "card with 24 GB, and it supports at most four instances. "
                        "These older GPUs behave differently from the H100 in one "
                        "respect. Switching MIG mode on resets the GPU, and the mode "
                        "is remembered when the server restarts. The instances "
                        "themselves are not remembered."
                    ),
                    expert=(
                        "A100: the first MIG GPU; the guide's examples use the 40 GB "
                        "part, eight 5 GB memory slices and seven SM slices. A30 (24 "
                        "GB): at most four instances. Enabling MIG resets the GPU and "
                        "the mode persists across reboots; the instances do not."
                    ),
                ),
            ),
            CatalogOption(
                id="blackwell",
                name="Blackwell data centre and RTX PRO GPUs",
                summary="B200, B300, GB200 and GB300 with seven instances; RTX PRO Blackwell cards with four or two.",
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA's list of supported GPUs was last updated on November "
                        "4, 2026. It includes the newest data centre chips, the B200 "
                        "(180 GB), the B300 (288 GB), the GB200 and the GB300, each of "
                        "which can be cut into as many as seven instances. It also "
                        "includes workstation cards: the RTX PRO 6000 Blackwell (96 "
                        "GB, four instances), and the RTX PRO 5000 Blackwell and RTX "
                        "PRO 4500 Blackwell (two each). The Thor integrated GPU is "
                        "listed with at most two instances, one for computing and one "
                        "for graphics. The arithmetic of slices is the same on all of "
                        "them, and the slices are larger: the smallest profile on a "
                        "B300 is 1g.34gb. Some Blackwell profiles have +gfx at the end "
                        "of their names. The guide says graphics programming "
                        "interfaces are supported only on those."
                    ),
                    expert=(
                        "Supported list (updated November 4, 2026): B200 (180 GB), "
                        "B300 (288 GB), GB200, GB300 at up to seven instances; RTX PRO "
                        "6000 Blackwell (96 GB, four); RTX PRO 5000 and 4500 Blackwell "
                        "(two each); Thor integrated GPU, at most two (one compute, "
                        "one graphics). Same slice arithmetic, larger slices: the "
                        "smallest B300 profile is 1g.34gb. Graphics APIs only on +gfx "
                        "profiles."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="profile",
        name="GPU instance profiles",
        blurb=L(
            standard=(
                "An instance is not an arbitrary cut. It is created from one of "
                "a short list of profiles, each a fixed bundle of SM slices, "
                "memory slices, cache and engines. The names read as compute "
                "slices, then memory."
            ),
            novice=(
                "A GPU cannot be cut into pieces of any size you like. Each "
                "instance is made from one of a short list of profiles. A "
                "profile is a fixed bundle: so many slices of computing units "
                "(SM slices), so many slices of memory, a share of the cache, "
                "and a set of engines for jobs such as copying data. The name "
                "tells you the bundle. In 2g.20gb, the 2g means two compute "
                "slices and the 20gb means 20 GB of memory."
            ),
            expert=(
                "Instances come from a fixed profile list: SM slices, memory "
                "slices, cache and engines. Names read compute slices, then "
                "memory."
            ),
        ),
        limits="H100 80 GB: six profiles, plus a media variant of the smallest",
        region_ids=[*_SM, *_L2, *_MEM],
        options=[
            CatalogOption(
                id="p-1g10",
                name="1g.10gb",
                summary="One SM slice and one memory slice; up to seven on a GPU.",
                details=L(
                    standard=(
                        "The smallest profile: one seventh of the SMs, one "
                        "eighth of the memory and of the L2 cache, and one copy "
                        "engine, decoder and JPEG engine. Seven fit. Because the "
                        "GPU has eight memory slices and this profile may start "
                        "only at positions 0 to 6, seven of them leave the "
                        "eighth memory slice unused."
                    ),
                    novice=(
                        "The smallest profile. An instance made from it gets one "
                        "seventh of the GPU's SMs (its computing units), one eighth of "
                        "its memory and of its L2 cache, and one each of three "
                        "engines: a copy engine, a video decoder and a JPEG engine. "
                        "Seven of them fit on a GPU. There is a wrinkle. The GPU has "
                        "eight memory slices, and this profile may only start at "
                        "positions 0 to 6. So seven of these instances leave the "
                        "eighth memory slice unused."
                    ),
                    expert=(
                        "Smallest: 1/7 of SMs, 1/8 of memory and L2, one copy engine, "
                        "decoder and JPEG engine. Seven fit, but with eight memory "
                        "slices and starts only at positions 0 to 6, the eighth slice "
                        "goes unused."
                    ),
                ),
            ),
            CatalogOption(
                id="p-1g20",
                name="1g.20gb",
                summary="One SM slice with two memory slices: more memory per unit of compute.",
                details=L(
                    standard=(
                        "The profile the map's fourth instance uses. NVIDIA's "
                        "table gives it one seventh of the SMs, a quarter of "
                        "the memory and one eighth of the L2 cache; up to four "
                        "fit. It suits a workload whose model is large for its "
                        "request rate. It is also the profile that can occupy "
                        "memory-slice positions 6 and 7 together, which is how "
                        "the drawn layout uses all eight."
                    ),
                    novice=(
                        "This is the profile used by the fourth instance on the map. "
                        "NVIDIA's table gives it one seventh of the SMs (the computing "
                        "units), a quarter of the memory and one eighth of the L2 "
                        "cache. Up to four fit on a GPU. It has more memory for the "
                        "amount of computing it gets, so it suits a job whose model is "
                        "large but which does not receive many requests. It is also "
                        "the profile that can take memory-slice positions 6 and 7 "
                        "together. That is how the layout on the map manages to use "
                        "all eight memory slices."
                    ),
                    expert=(
                        "The fourth instance's profile: 1/7 of SMs, 1/4 of memory, 1/8 "
                        "of L2; up to four fit. For a model large relative to its "
                        "request rate. It can occupy memory-slice positions 6 and 7 "
                        "together, which is how the drawn layout uses all eight."
                    ),
                ),
            ),
            CatalogOption(
                id="p-2g20",
                name="2g.20gb",
                summary="Two SM slices and two memory slices; up to three on a GPU.",
                details=L(
                    standard=(
                        "The map's first three instances. Two sevenths of the "
                        "SMs, two eighths of the memory and cache, and two each "
                        "of copy engines, decoders and JPEG engines. It may "
                        "start at memory-slice position 0, 2 or 4."
                    ),
                    novice=(
                        "This is the profile of the first three instances on the map. "
                        "Each gets two sevenths of the SMs (the computing units), two "
                        "eighths of the memory and of the cache, and two each of the "
                        "copy engines, video decoders and JPEG engines. An instance of "
                        "this profile may only start at memory-slice position 0, 2 or "
                        "4."
                    ),
                    expert=(
                        "The first three instances: 2/7 of SMs, 2/8 of memory and "
                        "cache, two each of copy engines, decoders and JPEG engines. "
                        "Starts at memory-slice position 0, 2 or 4."
                    ),
                ),
            ),
            CatalogOption(
                id="p-3g40",
                name="3g.40gb and 4g.40gb",
                summary="Half the memory with three or four SM slices.",
                details=L(
                    standard=(
                        "Both hold four memory slices. The 3g profile may start "
                        "at position 0 or 4, so two fit, using six of seven SM "
                        "slices. The 4g profile starts only at position 0. A 4g "
                        "at position 0 with a 3g at position 4 is the two-way "
                        "cut that uses all eight memory slices and all seven "
                        "SM slices."
                    ),
                    novice=(
                        "Both of these profiles hold four memory slices, half of the "
                        "GPU's memory. The 3g profile has three compute slices and may "
                        "start at position 0 or 4, so two of them fit, and together "
                        "they use six of the seven compute slices. The 4g profile has "
                        "four compute slices and may start only at position 0. Put a "
                        "4g at position 0 and a 3g at position 4, and you have the "
                        "two-way cut that uses all eight memory slices and all seven "
                        "compute slices."
                    ),
                    expert=(
                        "Four memory slices each. 3g starts at 0 or 4: two fit, using "
                        "six of seven SM slices. 4g starts only at 0. A 4g at 0 with a "
                        "3g at 4 uses all eight memory slices and all seven SM slices."
                    ),
                ),
            ),
            CatalogOption(
                id="p-7g80",
                name="7g.80gb",
                summary="The whole GPU as a single instance, still in MIG mode.",
                details=L(
                    standard=(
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
                    novice=(
                        "This profile is the whole GPU as one instance: all seven "
                        "compute slices, all of the memory and cache, eight copy "
                        "engines and the optical-flow accelerator. Why cut a GPU into "
                        "one piece? It is useful on a server whose other GPUs are "
                        "divided, because every device is then addressed in the same "
                        "way. The rest of this entry is about counting SMs, the GPU's "
                        "computing units. The guide's example for an A100 lists 98 SMs "
                        "for the whole-GPU profile, which is fourteen per slice. For "
                        "an H100 80 GB, NVIDIA's GPU Operator page shows labels with "
                        "16 SMs for 1g.10gb, 32 for 2g.20gb and 60 for 3g.40gb. So the "
                        "SM count of a profile is not always a whole multiple of the "
                        "smallest one. NVIDIA's pages show no SM count for 1g.20gb or "
                        "for the whole H100 in MIG mode. For that reason the trace "
                        "counts work in hundredths of a slice."
                    ),
                    expert=(
                        "All seven SM slices, all memory and cache, eight copy "
                        "engines, the optical-flow accelerator. Useful for uniform "
                        "addressing on a node whose other GPUs are cut. A100 example: "
                        "98 SMs whole-GPU, fourteen per slice. H100 80 GB GPU Operator "
                        "labels: 16 SMs for 1g.10gb, 32 for 2g.20gb, 60 for 3g.40gb, "
                        "so not always whole multiples. No published SM count for "
                        "1g.20gb or the whole H100 in MIG mode; the trace counts "
                        "hundredths of a slice."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="layout",
        name="Layouts and placement",
        blurb=L(
            standard=(
                "Profiles may only start at certain memory-slice positions, so "
                "not every combination that adds up will fit, and the order "
                "instances are created in can matter."
            ),
            novice=(
                "Each profile is only allowed to start at certain positions "
                "along the GPU's eight memory slices. Because of that, a set "
                "of instances whose sizes add up to the whole GPU will not "
                "necessarily fit. The order in which the instances are created "
                "can matter too."
            ),
            expert=(
                "Profiles have fixed start positions, so sums that fit on "
                "paper may not place, and creation order can matter."
            ),
        ),
        limits="Spans may not overlap; a profile starts only at its listed positions",
        region_ids=["mig-config"],
        link=CatalogLink(label="Try a layout", href="#plan"),
        options=[
            CatalogOption(
                id="l-mixed",
                name="Three 2g.20gb and one 1g.20gb",
                summary="The drawn layout: 8 of 8 memory slices and 7 of 7 SM slices.",
                details=L(
                    standard=(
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
                    novice=(
                        "This is the layout the map draws. Three 2g.20gb instances "
                        "start at memory-slice positions 0, 2 and 4, and one 1g.20gb "
                        "instance starts at position 6. Add it up. Memory: 2 + 2 + 2 + "
                        "2 makes all 8 slices. Compute: 2 + 2 + 2 + 1 makes all 7. The "
                        "L2 cache: 2 + 2 + 2 + 1 makes 7 of its 8 parts. NVIDIA's "
                        "placement diagram for the H100 lists 2 + 2 + 2 + 1 SM slices "
                        "as a supported combination, though it does not say which 1g "
                        "profile the last instance is. The start positions are the "
                        "ones NVIDIA's guide prints for an A100, using the command "
                        "nvidia-smi mig -lgipp. NVIDIA prints no such listing for an "
                        "H100. The documentation of a cloud provider, Scaleway, shows "
                        "the same listing taken from an H100 PCIe, with 1g.20gb at "
                        "positions 0, 2, 4 and 6."
                    ),
                    expert=(
                        "2g.20gb at 0, 2, 4 and 1g.20gb at 6: memory 8/8, SM 7/7, L2 "
                        "7/8. NVIDIA's H100 placement diagram lists 2 + 2 + 2 + 1 SM "
                        "slices as supported without naming the 1g profile. Start "
                        "positions are the guide's A100 nvidia-smi mig -lgipp listing; "
                        "NVIDIA prints none for H100, but Scaleway's documentation "
                        "shows the same listing from an H100 PCIe, with 1g.20gb at 0, "
                        "2, 4 and 6."
                    ),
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
                details=L(
                    standard=(
                        "Half the memory each, with four and three SM slices. "
                        "Fewer walls mean less stranded capacity when demand is "
                        "uneven, and fewer tenants protected from each other."
                    ),
                    novice=(
                        "Each of the two instances gets half the memory. One has four "
                        "compute slices and the other three. With only one wall inside "
                        "the GPU, less capacity is left idle and out of reach when the "
                        "two users' needs are uneven. On the other hand, only two "
                        "users are protected from each other."
                    ),
                    expert=(
                        "Half the memory each, four and three SM slices. Fewer walls: "
                        "less stranded capacity under uneven demand, fewer tenants "
                        "isolated."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory and cache isolation",
        blurb=L(
            standard=(
                "The part of MIG that software sharing cannot imitate. Each "
                "instance has its own memory capacity, its own share of memory "
                "bandwidth and its own cache banks."
            ),
            novice=(
                "This is what MIG does that sharing arranged purely by "
                "software cannot copy. Each instance has an amount of memory "
                "that is its own, its own share of the speed at which memory "
                "can be read and written (bandwidth), and its own banks of "
                "cache, the small fast store between the computing units and "
                "the memory."
            ),
            expert=(
                "What software sharing cannot imitate: per-instance memory "
                "capacity, bandwidth share and cache banks."
            ),
        ),
        limits="Capacity is a hard limit in both directions",
        region_ids=[*_MEM, *_L2],
        options=[
            CatalogOption(
                id="m-slices",
                name="Dedicated memory slices",
                summary="An instance's memory cannot be taken by a neighbour or lent to one.",
                details=L(
                    standard=(
                        "NVIDIA defines a memory slice as "
                        + term("memory slice", "the smallest fraction of the GPU's memory together with its memory controllers and cache")
                        + ", about one eighth of both "
                        "capacity and bandwidth. A process that exceeds its "
                        "instance's memory gets an out-of-memory error from its "
                        "own instance. Under time-slicing all processes "
                        "allocate from one pool, and NVIDIA's documentation "
                        "says plainly that there is no memory isolation "
                        "between them."
                    ),
                    novice=(
                        "NVIDIA defines a memory slice as the smallest fraction of the "
                        "GPU's memory, together with the controllers and cache that go "
                        "with it. It is about one eighth of the capacity and one "
                        "eighth of the bandwidth, the speed at which memory can be "
                        "read and written. If a program asks for more memory than its "
                        "instance holds, it gets an out-of-memory error, and the error "
                        "comes from its own instance. Compare time-slicing, where "
                        "programs take turns on the whole GPU. There all programs take "
                        "their memory from one shared pool, and NVIDIA's documentation "
                        "says plainly that there is no memory isolation between them."
                    ),
                    expert=(
                        "A memory slice: the smallest fraction of GPU memory with its "
                        "controllers and cache, about 1/8 of capacity and bandwidth. "
                        "Exceeding an instance's memory raises OOM in that instance. "
                        "Under time-slicing all processes allocate from one pool, with "
                        "no memory isolation (NVIDIA's wording)."
                    ),
                ),
            ),
            CatalogOption(
                id="m-paths",
                name="Isolated paths through the memory system",
                summary="Separate cache banks and memory controllers, so bandwidth is not contended.",
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA's guide says the processors of each instance have "
                        "separate and isolated paths through the entire memory system. "
                        "It says an instance keeps the same L2 cache allocation and "
                        "the same memory bandwidth even when other instances are busy. "
                        "This is NVIDIA's claim. The twin models it in a simple way: "
                        "what an instance delivers depends only on what is asked of "
                        "that instance. The GPU twin in this collection shows why "
                        "memory bandwidth matters. Many GPU programs are held back by "
                        "memory and not by computing. A neighbour that could take "
                        "bandwidth away could therefore take speed away."
                    ),
                    expert=(
                        "Per NVIDIA's guide: separate, isolated paths through the "
                        "entire memory system, with L2 allocation and memory bandwidth "
                        "unchanged by busy neighbours. NVIDIA's claim; modelled as "
                        "deliveries depending only on an instance's own demand. Many "
                        "kernels are memory-bound (see the GPU twin), so stolen "
                        "bandwidth would be stolen throughput."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="engines",
        name="Engines",
        blurb=L(
            standard=(
                "A GPU engine executes one kind of work and is scheduled on its "
                "own: copy engines, video decoders, JPEG decoders, the "
                "optical-flow accelerator. Instances get their own."
            ),
            novice=(
                "Besides its main computing units, a GPU has engines. An "
                "engine does one kind of work and has its own queue. There are "
                "copy engines for moving data, decoders for video, decoders "
                "for JPEG images, and an accelerator for optical flow (working "
                "out how a picture is moving). Each instance gets engines of "
                "its own."
            ),
            expert=(
                "Independently scheduled units for one kind of work (copy, "
                "video decode, JPEG decode, optical flow). Instances get their "
                "own."
            ),
        ),
        limits="Counts per profile are in NVIDIA's table; the optical-flow engine is not divided",
        region_ids=_ENG,
        options=[
            CatalogOption(
                id="e-standard",
                name="Copy, decode and JPEG engines per instance",
                summary="On an H100, as many of each as the profile has SM slices.",
                details=L(
                    standard=(
                        "The H100 table gives a 1g profile one copy engine, one "
                        "NVDEC decoder and one JPEG engine, a 2g profile two of "
                        "each, and so on up to the whole-GPU profile. A tenant "
                        "decoding video does so on its own decoder. Other GPUs' "
                        "tables differ in the engine columns, so read the one "
                        "for the GPU in hand."
                    ),
                    novice=(
                        "NVIDIA's table for the H100 gives a 1g profile one copy "
                        "engine, one NVDEC video decoder and one JPEG engine. A 2g "
                        "profile gets two of each, and so on up to the profile that "
                        "takes the whole GPU. So a user who is decoding video does it "
                        "on a decoder of their own and does not wait behind anyone "
                        "else. The engine columns are different in the tables for "
                        "other GPUs, so read the table for the GPU you have."
                    ),
                    expert=(
                        "H100: a 1g profile has one copy engine, one NVDEC and one "
                        "JPEG engine, 2g has two of each, up to the whole-GPU profile. "
                        "A tenant decodes on its own decoder. Engine columns differ by "
                        "GPU; read the right table."
                    ),
                ),
            ),
            CatalogOption(
                id="e-media",
                name="Media extension profile (+me)",
                summary="One 1g instance per GPU may carry the optical-flow accelerator.",
                details=L(
                    standard=(
                        "Profiles with a +me suffix include media engines the "
                        "ordinary profile of that size lacks. On the H100 80 GB "
                        "the table lists 1g.10gb+me with the optical-flow "
                        "accelerator, and allows one such instance. No instance "
                        "in the drawn layout has it."
                    ),
                    novice=(
                        "A profile whose name ends in +me (media extension) includes "
                        "media engines that the ordinary profile of the same size does "
                        "not have. On the H100 80 GB, the table lists 1g.10gb+me with "
                        "the optical-flow accelerator, and allows one such instance on "
                        "the GPU. No instance in the layout drawn here has it."
                    ),
                    expert=(
                        "+me profiles add media engines. On the H100 80 GB, 1g.10gb+me "
                        "carries the optical-flow accelerator, one instance per GPU. "
                        "None in the drawn layout."
                    ),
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
        blurb=L(
            standard=(
                "A GPU instance can be subdivided again, with weaker walls. "
                "These options share the instance's memory and engines."
            ),
            novice=(
                "A GPU instance can itself be divided again. The walls inside "
                "it are weaker than the walls between instances. The options "
                "here share the instance's memory and its engines."
            ),
            expert=(
                "Subdivision within an instance, with weaker walls: memory and "
                "engines stay shared."
            ),
        ),
        limits="Isolation inside an instance is compute only",
        region_ids=_SM,
        options=[
            CatalogOption(
                id="ci-default",
                name="One compute instance",
                summary="The default: one compute instance spanning the whole GPU instance.",
                details=L(
                    standard=(
                        "A compute instance is what a CUDA program actually "
                        "opens. Creating a GPU instance with nvidia-smi's -C "
                        "flag creates one compute instance holding all of its "
                        "SM slices, which is what the trace assumes."
                    ),
                    novice=(
                        "A compute instance is the thing a CUDA program (a program "
                        "written to run on NVIDIA GPUs) actually opens and uses. When "
                        "a GPU instance is created with the -C flag of the nvidia-smi "
                        "tool, one compute instance is created inside it that holds "
                        "all of its compute slices. The trace assumes this arrangement."
                    ),
                    expert=(
                        "What a CUDA program opens. nvidia-smi's -C flag creates one "
                        "compute instance holding all the GPU instance's SM slices, as "
                        "the trace assumes."
                    ),
                ),
            ),
            CatalogOption(
                id="ci-multiple",
                name="Several compute instances",
                summary="Split an instance's SM slices; memory and engines stay shared.",
                details=L(
                    standard=(
                        "NVIDIA's guide: a compute instance contains a subset "
                        "of its parent's SM slices, and compute instances in "
                        "one GPU instance share its memory and engines. This "
                        "gives dedicated compute without memory isolation, for "
                        "processes that belong to one owner."
                    ),
                    novice=(
                        "NVIDIA's guide says a compute instance contains some of the "
                        "SM slices (compute slices) of the GPU instance it sits in, "
                        "and that the compute instances inside one GPU instance share "
                        "its memory and its engines. Each program then has computing "
                        "power set aside for it, but nothing keeps one program's "
                        "memory safe from another. That is acceptable for programs "
                        "that all belong to the same owner."
                    ),
                    expert=(
                        "Per NVIDIA's guide: a compute instance holds a subset of its "
                        "parent's SM slices; siblings share memory and engines. "
                        "Dedicated compute without memory isolation, for one owner's "
                        "processes."
                    ),
                ),
            ),
            CatalogOption(
                id="ci-mps",
                name="MPS on top of MIG",
                summary="Run several processes concurrently inside one instance.",
                details=L(
                    standard=(
                        "MPS (Multi-Process Service) lets several processes "
                        "share a GPU's compute at the same moment instead of in "
                        "turn. NVIDIA's notes say MPS is supported on top of "
                        "MIG, with the usual limit of 48 clients lowered in "
                        "proportion to the compute instance's size. The trace's "
                        "five-process sweep would be a candidate."
                    ),
                    novice=(
                        "MPS, the Multi-Process Service, lets several programs use a "
                        "GPU's computing power at the same moment, where they would "
                        "otherwise take turns. NVIDIA's notes say MPS can run on top "
                        "of MIG. MPS normally allows up to 48 client programs, and "
                        "inside MIG that limit is lowered in proportion to the size of "
                        "the compute instance. The step in the trace where five "
                        "processes run a sweep would be a candidate for it."
                    ),
                    expert=(
                        "MPS runs processes concurrently, not in turn. Supported on "
                        "top of MIG, with the usual 48-client limit scaled down to the "
                        "compute instance's size. The trace's five-process sweep is a "
                        "candidate."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="shared",
        name="What stays shared",
        blurb=L(
            standard=(
                "The partition divides the silicon that computes and stores. "
                "It does not divide what feeds, cools and connects it."
            ),
            novice=(
                "MIG divides the parts of the chip that compute and the parts "
                "that store. It does not divide the things that supply the "
                "chip with power, carry its heat away and connect it to the "
                "server. Every instance shares those."
            ),
            expert=(
                "MIG divides compute and storage silicon, not power, cooling "
                "or the host link."
            ),
        ),
        limits="No per-instance share of these is documented",
        region_ids=_STRIPS,
        options=[
            CatalogOption(
                id="s-power",
                name="Power and thermals",
                summary="One power budget and one heat sink for the whole GPU.",
                details=L(
                    standard=(
                        "The profile table has no column for watts, and the "
                        "guide documents no per-instance power or temperature "
                        "limit. The trace shows a single illustrative wattage "
                        "that follows the total work delivered. The MIG guide does "
                        "not say whether heavy load in one instance can cost "
                        "another clock speed. The scenario \"A heavy kernel next "
                        "door\" shows it as this twin's reading of the one shared "
                        "cap, on estimated figures; the main trace leaves it out."
                    ),
                    novice=(
                        "The whole GPU has one supply of power and one heat sink. "
                        "NVIDIA's table of profiles has no column for watts, and the "
                        "guide documents no limit on power or temperature for a single "
                        "instance. The trace shows one wattage for the GPU. It is "
                        "illustrative, and it rises and falls with the total amount of "
                        "work done. Could heavy work in one instance slow another "
                        "down, by pushing the whole GPU against its one power limit? "
                        "NVIDIA's MIG pages do not say. The scenario called A heavy "
                        "kernel next door shows what this twin expects, using "
                        "estimated figures. The main story leaves it out."
                    ),
                    expert=(
                        "One power budget, one heat sink. No watts column in the "
                        "profile table and no documented per-instance power or "
                        "temperature limit. The trace shows one illustrative wattage "
                        "following total delivered work. Cross-instance throttling "
                        "is not stated by the MIG guide; shared-power-cap models it "
                        "as the twin's reading, main trace excluded."
                    ),
                ),
            ),
            CatalogOption(
                id="s-host",
                name="The host link",
                summary="All instances reach the server through one PCIe connection.",
                details=L(
                    standard=(
                        "Each instance enumerates as its own device with its "
                        "own identifier, over the GPU's single physical link. "
                        "The guide adds that peer-to-peer transfers are "
                        "supported only between instances on the same GPU (with "
                        "driver R570), not between instances on different GPUs, "
                        "and that CUDA inter-process communication across "
                        "instances is not supported. An instance is a small "
                        "GPU on its own, not a member of a multi-GPU group."
                    ),
                    novice=(
                        "Each instance shows up to the server as a separate device "
                        "with its own identifier, but all of them use the GPU's one "
                        "physical link. The guide adds two limits. Instances can pass "
                        "data directly to each other only when they are on the same "
                        "GPU (with driver R570), and not when they are on different "
                        "GPUs. And CUDA programs in different instances cannot use "
                        "CUDA's inter-process communication to talk to each other. So "
                        "think of an instance as a small GPU standing by itself. It "
                        "cannot be one member of a group of GPUs working together."
                    ),
                    expert=(
                        "Each instance enumerates as its own device over the one "
                        "physical link. Peer-to-peer only between instances on the "
                        "same GPU (driver R570), not across GPUs; no CUDA IPC across "
                        "instances. An instance is a standalone small GPU, not a "
                        "member of a multi-GPU group."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="alternative",
        name="Other ways to share a GPU",
        blurb=L(
            standard=(
                "MIG is one of several answers, and the others are better when "
                "the tenants trust each other. The trace computes the first of "
                "these beside MIG on every step."
            ),
            novice=(
                "MIG is one way to share a GPU. There are others, and they are "
                "the better choice when the people sharing trust one another. "
                "The trace works out the first of them, time-slicing, next to "
                "MIG on every step, so the two can be compared."
            ),
            expert=(
                "Alternatives that suit mutually trusting tenants; the trace "
                "computes time-slicing beside MIG on every step."
            ),
        ),
        limits="These need no particular GPU; they also promise no isolation",
        region_ids=[],
        options=[
            CatalogOption(
                id="a-timeslice",
                name="Time-slicing",
                summary=term("time-slicing", "Processes take turns on the whole GPU")
                + "; the trace's counterfactual.",
                details=L(
                    standard=(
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
                    novice=(
                        "With time-slicing, programs take turns on the whole GPU. "
                        "NVIDIA's GPU Operator, its software for managing GPUs on "
                        "Kubernetes, can present one GPU as several replicas so that "
                        "several jobs can be assigned to it. NVIDIA's documentation "
                        "says three things about this. The GPU gives an equal share of "
                        "time to every GPU process, across all pods (the units "
                        "Kubernetes runs jobs in). Asking for more than one replica "
                        "does not guarantee proportionally more computing. And unlike "
                        "MIG, there is no memory or fault isolation between replicas. "
                        "The twin models exactly that, and models it generously: "
                        "switching between programs costs nothing, and a program that "
                        "does not need its whole turn gives the rest away. "
                        "Time-slicing wastes nothing and protects no one. It can also "
                        "be applied to MIG instances."
                    ),
                    expert=(
                        "The GPU Operator advertises one GPU as several replicas. Per "
                        "NVIDIA: equal time share to all GPU processes across all "
                        "pods; more replicas do not guarantee proportionally more "
                        "compute; no memory or fault isolation between replicas. "
                        "Modelled generously: no switching cost, unused share yielded. "
                        "Wastes nothing, protects no one. Also applicable to MIG "
                        "instances."
                    ),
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
                details=L(
                    standard=(
                        "Give each tenant its own GPU. Nothing is shared, "
                        "including power and cooling at the card level, and a "
                        "tenant using a seventh of its GPU strands the rest. "
                        "The DellPowerEdgeXE9680 twin is a server holding "
                        "eight such GPUs."
                    ),
                    novice=(
                        "The simplest answer is to give every user (tenant) a whole "
                        "GPU. Then nothing is shared at all, not even power and "
                        "cooling at the level of the card. The cost is waste. A tenant "
                        "that uses one seventh of its GPU leaves the other six "
                        "sevenths idle, and nobody else can use them. The "
                        "DellPowerEdgeXE9680 twin is about a server that holds eight "
                        "such GPUs."
                    ),
                    expert=(
                        "A GPU per tenant: nothing shared, card-level power and "
                        "cooling included, and the most stranded capacity. See the "
                        "DellPowerEdgeXE9680 twin, a server of eight such GPUs."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="orchestration",
        name="Configuration and orchestration",
        blurb=L(
            standard=(
                "Who writes the partition. It is consulted when instances are "
                "created and destroyed, never while they run."
            ),
            novice=(
                "Something has to record how the GPU is cut. That record is "
                "read when instances are created and when they are destroyed. "
                "It plays no part while they are running."
            ),
            expert=(
                "Who writes the partition: read at create and destroy, never "
                "at run time."
            ),
        ),
        limits="Workloads on the affected GPU are stopped to reconfigure",
        region_ids=["mig-config"],
        options=[
            CatalogOption(
                id="o-smi",
                name="nvidia-smi",
                summary="Enable the mode, list profiles and placements, create and destroy instances.",
                details=L(
                    standard=(
                        "The command-line tool that ships with the driver. "
                        "nvidia-smi -mig 1 enables the mode; nvidia-smi mig "
                        "-lgip and -lgipp list profiles and placements; -cgi "
                        "creates GPU instances and -C their compute instances. "
                        "The guide notes that created devices are not "
                        "persistent across reboots, so a boot-time step must "
                        "recreate them."
                    ),
                    novice=(
                        "nvidia-smi is a tool, run by typing commands, that comes with "
                        "NVIDIA's driver. The command nvidia-smi -mig 1 switches MIG "
                        "mode on. The commands nvidia-smi mig -lgip and -lgipp list "
                        "the profiles and the positions where each may be placed. The "
                        "option -cgi creates GPU instances, and -C creates the compute "
                        "instances inside them. The guide notes that the devices "
                        "created this way are not kept when the server restarts. A "
                        "step that runs at start-up has to create them again."
                    ),
                    expert=(
                        "Ships with the driver. nvidia-smi -mig 1 enables the mode; "
                        "mig -lgip and -lgipp list profiles and placements; -cgi "
                        "creates GPU instances and -C their compute instances. Created "
                        "devices do not persist across reboot and must be recreated at "
                        "boot."
                    ),
                ),
            ),
            CatalogOption(
                id="o-operator",
                name="GPU Operator MIG Manager (Kubernetes)",
                summary="Applies a named layout to a node when a label changes.",
                details=L(
                    standard=(
                        "On Kubernetes the GPU Operator's MIG Manager applies a "
                        "named configuration when the node label "
                        "nvidia.com/mig.config is set, stopping GPU pods first "
                        "and restarting them after. Two strategies decide how "
                        "instances are advertised: single, where every GPU on "
                        "the node has the same layout and pods ask for "
                        "nvidia.com/gpu, and mixed, where pods ask for a "
                        "profile by name, such as nvidia.com/mig-2g.20gb."
                    ),
                    novice=(
                        "Kubernetes is a widely used system for running jobs across "
                        "many servers, each of which it calls a node. On Kubernetes, "
                        "the MIG Manager, part of NVIDIA's GPU Operator, cuts the "
                        "GPUs. An administrator sets a label on a node, "
                        "nvidia.com/mig.config, to the name of a layout. The MIG "
                        "Manager stops the GPU jobs (pods) on that node, applies the "
                        "layout, and starts them again. There are two strategies for "
                        "how the instances are then offered to jobs. With single, "
                        "every GPU on the node has the same layout, and a pod asks for "
                        "nvidia.com/gpu. With mixed, a pod asks for a profile by name, "
                        "such as nvidia.com/mig-2g.20gb."
                    ),
                    expert=(
                        "The GPU Operator's MIG Manager applies a named configuration "
                        "when the node label nvidia.com/mig.config is set, stopping "
                        "GPU pods first and restarting them after. Strategies: single "
                        "(uniform layout, pods request nvidia.com/gpu) and mixed (pods "
                        "request a profile, e.g. nvidia.com/mig-2g.20gb)."
                    ),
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
        blurb=L(
            standard=(
                "What an operator has to know before promising tenants "
                "isolation. Each of these is a place where the walls stop."
            ),
            novice=(
                "The limits of MIG. Anyone running a shared GPU needs to know "
                "them before promising users that they are kept apart from one "
                "another. Each item here is a place where the walls stop."
            ),
            expert=(
                "Where the walls stop: what to know before promising isolation."
            ),
        ),
        limits="Sourced to NVIDIA's guides; the twin states where it models less",
        region_ids=["mig-config", *_STRIPS],
        options=[
            CatalogOption(
                id="x-static",
                name="Static geometry",
                summary="An instance cannot grow, shrink or borrow while it runs.",
                details=L(
                    standard=(
                        "The trace's cost. Capacity idle in one instance is "
                        "unavailable to another, and re-cutting means stopping "
                        "the workloads in the instances involved. The trace "
                        "strands 30 percent of the GPU at its worst step, an "
                        "illustrative figure that follows from the demand "
                        "chosen."
                    ),
                    novice=(
                        "This is the cost the trace shows. The cut is fixed while work "
                        "is running. Capacity that sits idle in one instance cannot be "
                        "used by another. Changing the cut means stopping the work in "
                        "every instance involved. At its worst step the trace has 30 "
                        "percent of the GPU idle and out of reach. That figure is "
                        "illustrative, and it follows from the demand chosen for the "
                        "trace."
                    ),
                    expert=(
                        "The trace's cost: idle capacity in one instance is "
                        "unavailable to others, and re-cutting stops the instances "
                        "involved. 30 percent stranded at the worst step, illustrative "
                        "and demand-dependent."
                    ),
                ),
            ),
            CatalogOption(
                id="x-faults",
                name="The scope of fault isolation",
                summary="An application fault stays in its instance; an uncontained memory error does not.",
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA describes MIG as providing fault isolation between "
                        "clients: a failure in one user's work should not harm "
                        "another's. NVIDIA's own guidance for dealing with errors "
                        "shows where that stops. The GPU reports errors with codes "
                        "called Xids. A contained memory error (Xid 94) affects only "
                        "the application that hit it. An uncontained one (Xid 95) is "
                        "more serious. With MIG enabled, the guidance is to move work "
                        "off the other GPU instances, wait for it to finish, and reset "
                        "the GPU. With MIG disabled, the guidance is to reboot the "
                        "server immediately. So MIG makes that case less disruptive "
                        "and does not make it go away. NVIDIA's table labels both "
                        "entries \"A100 only\". Applying them to an H100 is this twin's "
                        "reading. The fault in the trace is a fault in an application, "
                        "and it stays inside its instance."
                    ),
                    expert=(
                        "NVIDIA claims fault isolation between clients; its triage "
                        "guidance marks the edge. Contained memory error (Xid 94): "
                        "only the affected application. Uncontained (Xid 95) with MIG: "
                        "drain the other instances, let work finish, reset the GPU; "
                        "without MIG: reboot the node immediately. Softened, not "
                        "removed. Both entries are labelled \"A100 only\"; applying them "
                        "to an H100 is this twin's reading. The trace's fault is an "
                        "application fault that stays in its instance."
                    ),
                ),
            ),
            CatalogOption(
                id="x-monitoring",
                name="Monitoring",
                summary="NVIDIA recommends DCGM for per-instance metrics.",
                details=L(
                    standard=(
                        "The guide recommends DCGM (Data Center GPU Manager), "
                        "version 3 or later, for monitoring MIG devices, "
                        "including utilization per instance. Its note that NVML "
                        "and nvidia-smi do not attribute utilization to MIG "
                        "devices, and show N/A, is scoped to Ampere GPUs (A100 "
                        "or A30); the guide does not say what nvidia-smi "
                        "reports per instance on an H100. It also says "
                        "profiling of shared GPU resources is not supported."
                    ),
                    novice=(
                        "For watching what each instance is doing, NVIDIA's guide "
                        "recommends DCGM, the Data Center GPU Manager, in version 3 or "
                        "later. It reports figures for each MIG device, including how "
                        "busy each instance is. The guide also notes that two other "
                        "tools, NVML and nvidia-smi, do not say how busy each MIG "
                        "device is and show N/A. That note applies to Ampere GPUs, the "
                        "A100 and A30. The guide does not say what nvidia-smi reports "
                        "for each instance on an H100. It also says that profiling of "
                        "the GPU resources the instances share is not supported."
                    ),
                    expert=(
                        "DCGM 3 or later is recommended for per-instance MIG metrics, "
                        "utilization included. The note that NVML and nvidia-smi show "
                        "N/A for MIG device utilization is scoped to Ampere (A100, "
                        "A30); nothing is said for per-instance nvidia-smi on an H100. "
                        "Profiling of shared GPU resources is unsupported."
                    ),
                ),
            ),
        ],
    ),
]
