"""Use cases for the Grace CPU Superchip twin: build sheets whose category
and option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``. The first is a reported deployment and says which of its
figures are sourced; the other two are representative, and their outcomes
are the trace's arithmetic, not measurements."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="isambard-3",
        title="Isambard 3: a supercomputer with no GPUs and no DIMMs",
        summary=(
            L(
                standard=(
                    "Sourced: 384 Grace CPU Superchips in under 270 kW, by "
                    "NVIDIA's announcement. The per-node reading is this twin's."
                ),
                novice=(
                    "This one comes from a published source. According to NVIDIA's "
                    "announcement, the machine has 384 Grace modules and uses under "
                    "270 kilowatts. Working out what that means for each server is "
                    "this twin's own reading."
                ),
                expert=(
                    "Sourced: 384 Superchips under 270 kW (NVIDIA). Per-node "
                    "reading is the twin's."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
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
                    novice=(
                        "Isambard 3 is a supercomputer with ordinary processors only "
                        "and no GPUs. It serves the University of Bristol and a group "
                        "of universities called GW4, and was built by Hewlett Packard "
                        "Enterprise. NVIDIA announced it in May 2023. The announcement "
                        "gave 384 Grace modules, a top speed of about 2.7 petaflops (a "
                        "measure of how many calculations a machine does each second), "
                        "and a power draw of under 270 kilowatts. NVIDIA said it "
                        "expected the machine to have six times the performance and the "
                        "energy efficiency of the earlier Isambard 2. It also expected "
                        "it to rank among the three most energy-efficient "
                        "supercomputers without GPUs. Those were NVIDIA's expectations "
                        "at the time of the announcement."
                    ),
                    expert=(
                        "Isambard 3: CPU-only, University of Bristol and GW4, built by "
                        "HPE. Announced May 2023: 384 Grace CPU Superchips, about 2.7 "
                        "petaflops peak FP64, under 270 kW. NVIDIA expected 6x Isambard "
                        "2's performance and energy efficiency and a top-three place "
                        "among non-accelerated systems for efficiency; expectations at "
                        "announcement."
                    ),
                )
            ),
            (
                L(
                    standard=(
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
                    novice=(
                        "Divide the power figure by the number of modules, and each "
                        "module has about 700 watts for itself and everything around "
                        "it. The website ServeTheHome made the same estimate at the "
                        "time. The twin's illustrative server uses 500 watts for the "
                        "module and 100 watts for the rest, which is in the same range. "
                        "With 144 cores in each module, the whole system has 55,296 "
                        "cores. In 2025 the team at Bristol published a paper "
                        "evaluating the machine. It describes six racks, each with 64 "
                        "HPE Cray XD224 servers. Each server has 256 GB of LPDDR5X "
                        "memory, of which 240 GB can be used. That is NVIDIA's 240 GB "
                        "option, half of the 480 GB that the twin's playback fits."
                    ),
                    expert=(
                        "The two sourced figures give about 700 W per Superchip all-in "
                        "(ServeTheHome's estimate at the time); the twin's 500 W plus "
                        "100 W is in range. 55,296 cores. A 2025 Bristol paper: six "
                        "racks of 64 HPE Cray XD224 servers, 256 GB LPDDR5X each, 240 "
                        "GB usable: NVIDIA's 240 GB option, half the trace's 480 GB."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "What the twin adds is the question of where the watts "
                        "would have gone otherwise. By its model, the same "
                        "bandwidth from DIMMs at NVIDIA's claimed ratio costs "
                        "128 W more per node. Across 384 nodes that is about 49 "
                        "kW, arithmetic on a vendor ratio and not a measurement "
                        "of Isambard 3. The price was paid as well: every node's "
                        "memory was fixed on the day it was ordered."
                    ),
                    novice=(
                        "What the twin adds is a question: where would the electricity "
                        "have gone if the memory had been built the usual way? In the "
                        "twin's model, getting the same memory speed from ordinary "
                        "plug-in memory, at the ratio NVIDIA claims, costs 128 watts "
                        "more for each server. Across 384 servers that comes to about "
                        "49 kilowatts. That number is arithmetic done on a ratio "
                        "claimed by the vendor. It is not a measurement of Isambard 3. "
                        "The price of the saving was paid too. Every server's memory "
                        "was fixed on the day it was ordered."
                    ),
                    expert=(
                        "The twin's addition: by its model, equal bandwidth from DIMMs "
                        "at NVIDIA's claimed ratio costs 128 W more per node, about 49 "
                        "kW over 384 nodes. Arithmetic on a vendor ratio, not a "
                        "measurement. The price was also paid: memory fixed at order."
                    ),
                )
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
            L(
                standard=(
                    "The rack the trace models: a fixed 20 kW feed and a "
                    "CPU-bound workload. Representative, not a reported "
                    "deployment."
                ),
                novice=(
                    "This is the rack that the playback models. Its electricity "
                    "supply is fixed at 20 kilowatts, and the work it does is "
                    "limited by how much processing power it has. It is a typical "
                    "example, and not a real installation that anyone has reported."
                ),
                expert=(
                    "The trace's rack: fixed 20 kW feed, CPU-bound workload. "
                    "Representative, not reported."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "An operator rents racks in a shared data centre. Each "
                        "comes with a 20 kW feed, and the landlord will not "
                        "raise it. The workload is CPU-bound and scales with "
                        "core count: build farms, web services, simulation. The "
                        "question is how many cores one feed can run."
                    ),
                    novice=(
                        "A company rents racks in a data centre that it shares with "
                        "others. Each rack comes with an electricity supply of 20 "
                        "kilowatts, and the owner of the building will not raise it. "
                        "The work is the kind that is limited by processing power and "
                        "gets faster with more cores: building software, running web "
                        "services, running simulations. The question is how many cores "
                        "one electricity supply can run."
                    ),
                    expert=(
                        "Rented racks in a colocation facility, each with a 20 kW feed "
                        "that will not be raised. CPU-bound work that scales with "
                        "cores: build farms, web services, simulation. How many cores "
                        "per feed?"
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The trace answers with a ledger. A Grace node at full "
                        "load is 468 W of cores, 32 W of memory and 100 W of "
                        "everything else, 600 W in all, so 33 fit in 19,800 W. "
                        "The same node with its memory in DIMM slots, charged "
                        "at the fivefold memory power NVIDIA claims for "
                        "conventional DDR5, is 728 W, and 27 fit. That is 4,752 "
                        "cores against 3,888 from the same feed."
                    ),
                    novice=(
                        "The playback answers by adding up where the watts go. A Grace "
                        "server working flat out uses 468 watts for its cores, 32 watts "
                        "for its memory and 100 watts for everything else. That makes "
                        "600 watts, so 33 servers fit within 19,800 watts. Now take the "
                        "same server with its memory moved into ordinary plug-in slots. "
                        "NVIDIA claims that ordinary DDR5 memory uses five times the "
                        "power, and at that rate the server uses 728 watts and only 27 "
                        "fit. From the same electricity supply, that is 4,752 cores "
                        "against 3,888."
                    ),
                    expert=(
                        "The ledger: a Grace node at full load is 468 W cores, 32 W "
                        "memory, 100 W rest, 600 W; 33 fit in 19,800 W. With DIMMs at "
                        "NVIDIA's claimed fivefold memory power it is 728 W and 27 fit. "
                        "4,752 cores against 3,888 per feed."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The comparison holds the cores equal on purpose, so it "
                        "says nothing about Arm against x86; NVIDIA's claims "
                        "there are separate and unmodelled, and software has to "
                        "be built for Arm to run at all. What the operator "
                        "accepts is in the trace's last three steps: a memory "
                        "fault takes a module, not a DIMM, and no node can be "
                        "given more memory later."
                    ),
                    novice=(
                        "The comparison keeps the cores the same on both sides on "
                        "purpose. So it says nothing about whether Arm processors are "
                        "better or worse than the x86 processors in most servers. "
                        "NVIDIA makes claims about that, but they are a separate matter "
                        "and the twin does not model them. Software also has to be "
                        "built specially for Arm before it will run at all. What the "
                        "company accepts in return is shown in the last three steps of "
                        "the playback. A memory fault costs a whole module and not one "
                        "small memory stick, and no server can ever be given more "
                        "memory later."
                    ),
                    expert=(
                        "Cores are held equal on purpose, so this says nothing on Arm "
                        "versus x86; NVIDIA's claims there are separate and unmodelled, "
                        "and software must be built for Arm. The accepted cost is the "
                        "trace's last three steps: a memory fault takes a module, and "
                        "no node can be upgraded."
                    ),
                )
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
            L(
                standard=(
                    "A planning exercise for a workload whose memory needs may "
                    "grow. Representative, not a reported deployment."
                ),
                novice=(
                    "This is a planning exercise for a kind of work that may need "
                    "more memory as time goes on. It is a typical example, and not "
                    "a real installation that anyone has reported."
                ),
                expert=(
                    "Planning for a workload whose memory need may grow. "
                    "Representative, not reported."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A team runs an in-memory analytics service that needs "
                        "400 GB per node today and is growing. On DIMM servers "
                        "the usual plan is to buy with slots free and add "
                        "modules in year two. On Grace there are no slots, so "
                        "the plan has to be made now, and it has three "
                        "outcomes."
                    ),
                    novice=(
                        "A team runs a service that analyses data held entirely in "
                        "memory. Today it needs 400 GB in each server, and the need is "
                        "growing. With servers that take plug-in memory, the usual plan "
                        "is to buy them with some slots empty and add more memory in "
                        "the second year. Grace has no slots. So the plan has to be "
                        "made now, and it can turn out in one of three ways."
                    ),
                    expert=(
                        "An in-memory analytics service needs 400 GB per node and is "
                        "growing. DIMM servers would be bought with free slots and "
                        "filled in year two. Grace has no slots, so the decision is "
                        "made now, with three outcomes."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Order 480 GB and the nodes have full listed bandwidth, "
                        "up to 1,024 GB/s, and 80 GB of room. If the workload "
                        "outgrows that, the only remedy is more nodes or new "
                        "modules. Order 960 GB and the room is there, at a "
                        "listed bandwidth of up to 768 GB/s, a quarter less, "
                        "paid for from the first day. Or accept that growth "
                        "will be met by adding nodes, which the rack's power "
                        "budget may not allow."
                    ),
                    novice=(
                        "The first choice is to order 480 GB. The servers then get the "
                        "full listed memory speed, up to 1,024 gigabytes per second, "
                        "and 80 GB to spare. If the work grows beyond that, the only "
                        "cures are more servers or new modules. The second choice is to "
                        "order 960 GB. That gives plenty of room, but the listed memory "
                        "speed is up to 768 gigabytes per second, a quarter less, and "
                        "that cost is paid from the first day. The third choice is to "
                        "accept that growth will be handled by adding servers. The "
                        "rack's limit on electricity may not allow that."
                    ),
                    expert=(
                        "480 GB: full listed bandwidth (up to 1,024 GB/s), 80 GB of "
                        "room; beyond it, more nodes or new modules. 960 GB: the room, "
                        "at up to 768 GB/s, a quarter less, from day one. Or grow by "
                        "adding nodes, if the rack's power budget allows."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The trace's counterfactual shows what was given up: "
                        "its twenty slots hold 4,640 GB of headroom on "
                        "illustrative module sizes. Grace's successor, Vera, "
                        "carries its LPDDR5X on SOCAMM modules that NVIDIA "
                        "describes as field-replaceable with upgradable "
                        "capacity, which reopens the question for the next "
                        "purchase."
                    ),
                    novice=(
                        "The comparison server in the playback shows what was given up. "
                        "Its twenty memory slots could have held 4,640 GB more, going "
                        "by illustrative sizes of memory stick. The processor that "
                        "comes after Grace is called Vera. Its memory is on modules "
                        "called SOCAMM, and NVIDIA describes them as replaceable in the "
                        "field and upgradable in capacity. So the question is open "
                        "again for the next purchase."
                    ),
                    expert=(
                        "The counterfactual's twenty slots hold 4,640 GB of headroom on "
                        "illustrative module sizes. Vera, Grace's successor, puts "
                        "LPDDR5X on SOCAMM modules NVIDIA calls field-replaceable with "
                        "upgradable capacity, reopening the question."
                    ),
                )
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
