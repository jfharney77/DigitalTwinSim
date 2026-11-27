"""Use cases for the Grace CPU Superchip twin: build sheets whose category
and option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``. The first is a reported deployment and says which of its
figures are sourced; the other two are representative, and their outcomes
are the trace's arithmetic, not measurements."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="isambard-3",
        title="Isambard 3: a supercomputer with no GPUs and no DIMMs",
        summary=(
            "Sourced: 384 Grace CPU Superchips in under 270 kW, by "
            "NVIDIA's announcement. The per-node reading is this twin's."
        ),
        narrative=[
            (
                "Isambard 3 is a CPU-only supercomputer for the "
                "University of Bristol and the GW4 group of universities, "
                "built by Hewlett Packard Enterprise. NVIDIA announced it "
                "in May 2023 with 384 Grace CPU Superchips, about 2.7 "
                "petaflops of peak double-precision performance, and a "
                "power draw of under 270 kW. NVIDIA said it expected six "
                "times the performance and energy efficiency of "
                "Isambard 2 and a place among the three most "
                "energy-efficient non-accelerated supercomputers; those "
                "are NVIDIA's expectations at announcement."
            ),
            (
                "Divide the two sourced figures and each Superchip has "
                "about 700 W for itself and everything around it, which "
                "is the estimate ServeTheHome made at the time. The "
                "twin's illustrative node, 500 W of module plus 100 W "
                "for the rest, sits in the same range. At 144 cores per "
                "Superchip the system has 55,296 cores. A 2025 paper "
                "by the Bristol team evaluating the machine describes "
                "six racks of 64 HPE Cray XD224 servers, each with 256 "
                "GB of LPDDR5X of which 240 GB is usable. That is "
                "NVIDIA's 240 GB option, half the 480 GB the twin's "
                "trace fits."
            ),
            (
                "What the twin adds is the question of where the watts "
                "would have gone otherwise. By its model, the same "
                "bandwidth from DIMMs at NVIDIA's claimed ratio costs "
                "128 W more per node. Across 384 nodes that is about 49 "
                "kW, arithmetic on a vendor ratio and not a measurement "
                "of Isambard 3. The price was paid as well: every node's "
                "memory was fixed on the day it was ordered."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="module", option_id="grace-cpu-superchip", qty=384,
                rationale="NVIDIA's announced count, one per node.",
            ),
            UseCaseItem(
                category_id="memory-placement", option_id="lpddr5x-on-module", qty=384,
                rationale="The only arrangement the module comes in.",
            ),
            UseCaseItem(
                category_id="processor-link", option_id="nvlink-c2c", qty=384,
                rationale="One per module, joining its two processors.",
            ),
            UseCaseItem(
                category_id="rack-power", option_id="denser-rack", qty=6,
                rationale="Six racks of 64 servers per the Bristol team's 2025 evaluation paper; denser than the trace's rack.",
            ),
            UseCaseItem(
                category_id="service", option_id="module-spare", qty=1,
                rationale="A memory fault costs a module; a spares pool is the twin's assumption.",
            ),
        ],
        outcomes=[
            Stat(label="Grace CPU Superchips", value="384 (NVIDIA)"),
            Stat(label="System power", value="Under 270 kW (NVIDIA, at announcement)"),
            Stat(label="Cores", value="55,296 (384 x 144)"),
            Stat(label="Per Superchip, all-in", value="About 700 W (270 kW / 384)"),
            Stat(label="Memory per node", value="256 GB of LPDDR5X, 240 GB usable (evaluation paper); the trace's node has 480 GB"),
            Stat(label="DIMM slots", value="0"),
            Stat(label="Extra memory watts if in DIMMs", value="About 49 kW by the twin's model at NVIDIA's ratio (illustrative)"),
        ],
    ),
    UseCase(
        id="power-capped-rack",
        title="More cores from a rack whose feed cannot grow",
        summary=(
            "The rack the trace models: a fixed 20 kW feed and a "
            "CPU-bound workload. Representative, not a reported "
            "deployment."
        ),
        narrative=[
            (
                "An operator rents racks in a shared data centre. Each "
                "comes with a 20 kW feed, and the landlord will not "
                "raise it. The workload is CPU-bound and scales with "
                "core count: build farms, web services, simulation. The "
                "question is how many cores one feed can run."
            ),
            (
                "The trace answers with a ledger. A Grace node at full "
                "load is 468 W of cores, 32 W of memory and 100 W of "
                "everything else, 600 W in all, so 33 fit in 19,800 W. "
                "The same node with its memory in DIMM slots, charged "
                "at the fivefold memory power NVIDIA claims for "
                "conventional DDR5, is 728 W, and 27 fit. That is 4,752 "
                "cores against 3,888 from the same feed."
            ),
            (
                "The comparison holds the cores equal on purpose, so it "
                "says nothing about Arm against x86; NVIDIA's claims "
                "there are separate and unmodelled, and software has to "
                "be built for Arm to run at all. What the operator "
                "accepts is in the trace's last three steps: a memory "
                "fault takes a module, not a DIMM, and no node can be "
                "given more memory later."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack-power", option_id="budget-20kw", qty=1,
                rationale="The fixed quantity everything else is divided into.",
            ),
            UseCaseItem(
                category_id="module", option_id="grace-cpu-superchip", qty=33,
                rationale="20,000 // 600: the most that fit.",
            ),
            UseCaseItem(
                category_id="memory-capacity", option_id="gb-480", qty=33,
                rationale="3.3 GB per core at full listed bandwidth.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air-cooled", qty=33,
                rationale="A 20 kW rack is within air cooling's range.",
            ),
            UseCaseItem(
                category_id="service", option_id="module-spare", qty=1,
                rationale="One spare module on site, so a memory fault costs hours and not a shipment.",
            ),
            UseCaseItem(
                category_id="management", option_id="bmc", qty=33,
                rationale="Where a failing node's memory errors are logged.",
            ),
        ],
        outcomes=[
            Stat(label="Nodes within 20 kW", value="33 (DIMM counterfactual: 27)"),
            Stat(label="Cores within 20 kW", value="4,752 (counterfactual: 3,888)"),
            Stat(label="Rack memory watts", value="1,056 W (counterfactual: 4,320 W)"),
            Stat(label="Headroom", value="200 W; a 34th node would need 20,400 W"),
            Stat(label="Memory that can be added later", value="0 GB"),
            Stat(label="Basis", value="NVIDIA's memory-power ratio; budget and rest-of-node watts illustrative"),
        ],
    ),
    UseCase(
        id="sizing-memory-once",
        title="Choosing a memory size that cannot be changed",
        summary=(
            "A planning exercise for a workload whose memory needs may "
            "grow. Representative, not a reported deployment."
        ),
        narrative=[
            (
                "A team runs an in-memory analytics service that needs "
                "400 GB per node today and is growing. On DIMM servers "
                "the usual plan is to buy with slots free and add "
                "modules in year two. On Grace there are no slots, so "
                "the plan has to be made now, and it has three "
                "outcomes."
            ),
            (
                "Order 480 GB and the nodes have full listed bandwidth, "
                "up to 1,024 GB/s, and 80 GB of room. If the workload "
                "outgrows that, the only remedy is more nodes or new "
                "modules. Order 960 GB and the room is there, at a "
                "listed bandwidth of up to 768 GB/s, a quarter less, "
                "paid for from the first day. Or accept that growth "
                "will be met by adding nodes, which the rack's power "
                "budget may not allow."
            ),
            (
                "The trace's counterfactual shows what was given up: "
                "its twenty slots hold 4,640 GB of headroom on "
                "illustrative module sizes. Grace's successor, Vera, "
                "carries its LPDDR5X on SOCAMM modules that NVIDIA "
                "describes as field-replaceable with upgradable "
                "capacity, which reopens the question for the next "
                "purchase."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="memory-capacity", option_id="gb-960", qty=8,
                rationale="Room for growth, bought up front, at lower listed bandwidth.",
            ),
            UseCaseItem(
                category_id="service", option_id="buy-capacity-up-front", qty=1,
                rationale="The planning rule the missing slots impose.",
            ),
            UseCaseItem(
                category_id="module", option_id="grace-cpu-superchip", qty=8,
                rationale="One per node.",
            ),
            UseCaseItem(
                category_id="memory-placement", option_id="lpddr5x-on-module", qty=8,
                rationale="The saving that the fixed capacity pays for.",
            ),
            UseCaseItem(
                category_id="successor", option_id="vera-cpu", qty=1,
                rationale="What to evaluate at the next refresh.",
            ),
        ],
        outcomes=[
            Stat(label="Capacity options", value="240, 480 or 960 GB (NVIDIA)"),
            Stat(label="Bandwidth at 480 GB / 960 GB", value="Up to 1,024 / 768 GB/s (NVIDIA)"),
            Stat(label="Memory upgradable after purchase", value="0 GB"),
            Stat(label="DIMM counterfactual's headroom", value="4,640 GB (illustrative module sizes)"),
        ],
    ),
]
