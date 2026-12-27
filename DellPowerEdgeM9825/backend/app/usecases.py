"""Use-case build sheets for the M9825 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three use cases are representative, not sourced
deployments: no customer deployment of the M9825 had been published when
this twin was written. Quantities and outcomes are illustrative, and the
node count per rack is the M7725's, carried over."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hpc-cpu-partition",
        title="The CPU partition of a research supercomputer",
        summary=L(
            standard=(
                "Representative: a research centre adds a CPU-only partition "
                "beside its GPU racks, on the same liquid loop."
            ),
            novice=(
                "An example, not a named customer. A research centre "
                "already has racks of graphics-chip servers cooled by "
                "liquid. It adds a section of servers that have only "
                "ordinary processors, and connects them to the same "
                "cooling pipes."
            ),
            expert=(
                "Representative: a CPU-only partition added beside GPU "
                "racks on the same loop."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Most research supercomputers are two machines sharing a "
                    "building: a GPU partition for the codes that have been "
                    "ported to accelerators, and a CPU partition for the many "
                    "that have not. Weather models, computational chemistry "
                    "packages and engineering solvers with decades of history "
                    "run on processors, divided across nodes with MPI (the "
                    "Message Passing Interface). For that partition the "
                    "purchase is measured in cores, and the constraint is floor "
                    "space and the liquid loop the GPU racks already required."
                ),
                novice=(
                    "Most research supercomputers are really two machines "
                    "in one building. One part is full of graphics chips, "
                    "for the scientific programs that have been rewritten "
                    "to use them. The other part has only ordinary "
                    "processors, for the many programs that have not been "
                    "rewritten. Weather models, chemistry packages and "
                    "engineering programs with decades of history behind "
                    "them run on processors. They split a job across many "
                    "servers using a standard called MPI, the Message "
                    "Passing Interface, which lets the pieces send each "
                    "other data. When a centre buys this second part it "
                    "counts cores. What holds it back is floor space, and "
                    "the liquid cooling pipes, which the graphics-chip "
                    "racks already needed."
                ),
                expert=(
                    "A research machine is usually a GPU partition plus a "
                    "CPU partition for unported codes: weather, chemistry "
                    "and legacy solvers on MPI. That partition is bought "
                    "in cores and constrained by floor space and the "
                    "liquid loop the GPU racks already required."
                ),
            ),
            L(
                standard=(
                    "A rack of M9825 sleds fits that slot. It shares the "
                    "facility water and the rack standard with the GPU racks "
                    "next to it, and in this twin's model it puts 36,864 cores "
                    "in one rack for about 108 kW, roughly a third of what a "
                    "GPU rack beside it draws. The planning question is the "
                    "twin's idea: before counting sleds, count shelves and "
                    "litres per minute. The rack and node counts below are "
                    "illustrative, and the nodes per rack is the predecessor's "
                    "published figure, not the M9825's."
                ),
                novice=(
                    "A rack of M9825 sleds fits that need. It uses the "
                    "same building water and the same kind of rack as the "
                    "graphics-chip racks next to it. In this twin's model "
                    "one rack holds 36,864 cores and uses about 108 kW of "
                    "electricity, roughly a third of what a neighbouring "
                    "graphics-chip rack uses. The lesson for whoever plans "
                    "the purchase is the twin's main idea. Before you "
                    "count how many sleds will fit, count the power "
                    "shelves and the litres of cooling liquid a minute. "
                    "The numbers of racks and servers below are "
                    "illustrative. The number of servers in a rack is the "
                    "published figure for the earlier M7725, not for the "
                    "M9825."
                ),
                expert=(
                    "An M9825 rack shares facility water and rack standard "
                    "with the GPU racks: 36,864 cores for about 108 kW in "
                    "this model, roughly a third of a GPU rack. Plan "
                    "shelves and L/min before sleds. Counts below are "
                    "illustrative, and nodes per rack is the M7725's "
                    "published figure."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="m9825-ir7000", qty=4,
                rationale="Four racks, about 147,000 cores by this twin's arithmetic (illustrative).",
            ),
            UseCaseItem(
                category_id="processors", option_id="epyc-6th-gen-dense", qty=576,
                rationale="Two per node, 72 nodes per rack (assumed), four racks; MPI codes scale with cores.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="dlc-cpu-cold-plates", qty=576,
                rationale="One cold plate per processor.",
            ),
            UseCaseItem(
                category_id="power", option_id="shelf-33kw", qty=20,
                rationale="Five per rack: four to carry about 108 kW, one in reserve.",
            ),
            UseCaseItem(
                category_id="network", option_id="cluster-nic", qty=288,
                rationale="One per node; the network is what makes 288 servers one partition.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative; no published M9825 deployment"),
            Stat(label="Cores per rack", value="36,864 in this twin (twin's arithmetic on M7725 geometry)"),
            Stat(label="Rack load", value="About 108 kW (illustrative)"),
        ],
    ),
    UseCase(
        id="consolidate-air-cooled-rows",
        title="Replacing rows of air-cooled servers with a few racks",
        summary=L(
            standard=(
                "Representative: a company with a full data hall and a new "
                "liquid loop moves its batch computing into far fewer racks."
            ),
            novice=(
                "An example, not a named customer. A company's data hall "
                "is full, and it has just had liquid cooling installed. It "
                "moves its overnight computing jobs out of many old racks "
                "and into far fewer new ones."
            ),
            expert=(
                "Representative: batch compute consolidated from a full "
                "air-cooled hall onto a new liquid loop."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A chip-design or financial-risk group runs thousands of "
                    "independent jobs every night. Its data hall is full: rows "
                    "of air-cooled two-socket servers a few generations old, "
                    "each rack limited to perhaps 15 kW by what the room's air "
                    "handlers can remove. More cores would mean more floor, and "
                    "there is none. Dell's release claims up to 13-to-1 "
                    "consolidation for the new PowerEdge generation over the "
                    "previous one, a figure from Dell's own internal analysis."
                ),
                novice=(
                    "Think of a team that designs computer chips, or one "
                    "that works out financial risk. Every night it runs "
                    "thousands of separate computing jobs. Its data hall "
                    "has no room left. It is full of rows of servers a few "
                    "generations old, each with two processors and cooled "
                    "by air. A rack of them can use perhaps 15 kW at most, "
                    "because that is all the heat the room's air "
                    "conditioning can take away. More cores would need "
                    "more floor, and there is no more floor. Dell's "
                    "release claims that the new generation of PowerEdge "
                    "servers can replace the previous one at up to 13 old "
                    "servers for each new one. That figure comes from "
                    "Dell's own internal analysis."
                ),
                expert=(
                    "A chip-design or risk group runs thousands of "
                    "independent nightly jobs in a full hall of older "
                    "air-cooled 2S servers, capped near 15 kW per rack by "
                    "the air handlers. Dell's release claims up to 13-to-1 "
                    "consolidation over the previous generation, from its "
                    "own internal analysis."
                ),
            ),
            L(
                standard=(
                    "The site has installed liquid cooling for an AI project, "
                    "and that changes the arithmetic. A liquid-cooled rack can "
                    "be given seven times the power of an air-cooled one, and "
                    "dense sleds turn that power into cores. The honest cost is "
                    "that nothing here is a drop-in: a 21-inch IR7000 is not "
                    "the 19-inch rack the old servers lived in, it needs "
                    "coolant and three-phase power at a density the old rows "
                    "never had, and it arrives as an integrated rack. The "
                    "numbers below are illustrative."
                ),
                novice=(
                    "The company has put in liquid cooling for an "
                    "artificial intelligence project, and that changes the "
                    "sums. A rack cooled by liquid can be given seven "
                    "times the electricity of a rack cooled by air, and "
                    "tightly packed sleds turn that electricity into "
                    "cores. The honest downside is that none of this slots "
                    "into the old rows. The IR7000 is 21 inches wide, not "
                    "the 19 inches of the racks the old servers sat in. It "
                    "needs cooling liquid, and three-phase power, the "
                    "heavy-duty kind of electrical supply, in amounts the "
                    "old rows never had. And it arrives as a whole rack "
                    "already put together. The numbers below are "
                    "illustrative."
                ),
                expert=(
                    "Liquid installed for an AI project changes the "
                    "arithmetic: seven times the power per rack, turned "
                    "into cores by dense sleds. Nothing is drop-in: "
                    "21-inch IR7000 against 19-inch racks, coolant and "
                    "three-phase power at a new density, delivered as an "
                    "integrated rack. Numbers below are illustrative."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="m9825-ir7000", qty=2,
                rationale="Two racks stand in for several rows; the ratio depends on the servers retired (illustrative).",
            ),
            UseCaseItem(
                category_id="processors", option_id="epyc-6th-gen-dense", qty=288,
                rationale="Batch jobs are independent, so throughput follows core count.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="cdu", qty=1,
                rationale="The loop installed for the AI project has spare capacity for two more racks (illustrative).",
            ),
            UseCaseItem(
                category_id="air-side", option_id="rear-door-hx", qty=2,
                rationale="The old room's air handlers are already full; air-side heat goes to water at the rack.",
            ),
            UseCaseItem(
                category_id="power", option_id="shelf-33kw", qty=10,
                rationale="Five per rack, N+1.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative"),
            Stat(label="Consolidation", value="Up to 13-to-1 for the generation (Dell's claim, internal analysis, May 2026)"),
            Stat(label="Rack power", value="About 108 kW against about 15 kW air-cooled (illustrative)"),
        ],
    ),
    UseCase(
        id="power-capped-hall",
        title="A hall where the feed is the limit, not the floor",
        summary=L(
            standard=(
                "Representative: the rack has room for 72 nodes but the "
                "building can only feed four power shelves."
            ),
            novice=(
                "An example, not a named customer. The rack has places for "
                "72 servers, but the building can supply only enough "
                "electricity for four power shelves."
            ),
            expert=(
                "Representative: 72 slots, four shelves of building power."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A colocation customer has floor space and a liquid loop, "
                    "and a contract for 100 kW per rack position. That is "
                    "enough for four 33 kW shelves with one of them in reserve, "
                    "99 kW usable. The rack still has slots for 72 nodes. The "
                    "question is how many of them can be populated and run "
                    "flat out."
                ),
                novice=(
                    "A company rents space in someone else's data centre. "
                    "It has the floor space and the liquid cooling, and a "
                    "contract that allows 100 kW of electricity for each "
                    "rack. That is enough for four power shelves of 33 kW, "
                    "with one of the four held back as a spare in case "
                    "another fails. Three shelves' worth, 99 kW, can be "
                    "counted on. The rack still has places for 72 servers. "
                    "So the question is how many of those places can be "
                    "filled and run at full power."
                ),
                expert=(
                    "A colocation tenant has floor, a loop and 100 kW per "
                    "rack position: four 33 kW shelves at N+1, 99 kW "
                    "usable, against 72 slots. How many can be populated "
                    "and run flat out?"
                ),
            ),
            L(
                standard=(
                    "This is the case the twin's cores-supported function was "
                    "written for. At an illustrative 1,500 W per node, 99 kW "
                    "covers 66 nodes, so 33,792 cores, and six slots stay "
                    "empty or the processors are capped. The alternative is the "
                    "high-frequency processor models: fewer cores per node, "
                    "and for work licensed per core, more done per licence. "
                    "Either way, the count on the purchase order comes from the "
                    "shelves, not from the slot count on the data sheet."
                ),
                novice=(
                    "The twin's cores_supported function was written for "
                    "exactly this case. Suppose each server uses 1,500 "
                    "watts, an illustrative figure. Then 99 kW is enough "
                    "for 66 servers, which is 33,792 cores. Six places "
                    "stay empty, or else every processor has to be held "
                    "below its full power. There is another way out: the "
                    "versions of the processor with fewer, faster cores. "
                    "Each server then has fewer cores, and for software "
                    "that is paid for by the core, each licence gets more "
                    "work done. Either way, the number of servers on the "
                    "order comes from the power shelves. It does not come "
                    "from the number of places listed on the data sheet."
                ),
                expert=(
                    "The cores-supported case. At an illustrative 1,500 W "
                    "per node, 99 kW covers 66 nodes, 33,792 cores; six "
                    "slots stay empty or the CPUs are capped. Or buy the "
                    "high-frequency parts: fewer cores per node, more work "
                    "per per-core licence. The order quantity comes from "
                    "the shelves, not the slot count."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="m9825-ir7000", qty=1,
                rationale="One rack position with a 100 kW contract (illustrative).",
            ),
            UseCaseItem(
                category_id="power", option_id="shelf-33kw", qty=4,
                rationale="Three to carry 99 kW, one in reserve; the feed allows no more.",
            ),
            UseCaseItem(
                category_id="processors", option_id="epyc-6th-gen-dense", qty=132,
                rationale="66 nodes, the most 99 kW covers at 1,500 W each (illustrative).",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="dlc-cpu-cold-plates", qty=132,
                rationale="One per processor; the coolant budget is not the binding limit here.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac-rack-controller", qty=1,
                rationale="Rack management enforces the shelf budget when sleds are released.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative"),
            Stat(label="Cores supported", value="33,792 of 36,864 (66 of 72 nodes; illustrative wattage)"),
            Stat(label="Binding limit", value="Power shelves, not slots or coolant"),
        ],
    ),
]
