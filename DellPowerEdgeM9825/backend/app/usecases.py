"""Use-case build sheets for the M9825 twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three use cases are representative, not sourced
deployments: no customer deployment of the M9825 had been published when
this twin was written. Quantities and outcomes are illustrative, and the
node count per rack is the M7725's, carried over."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hpc-cpu-partition",
        title="The CPU partition of a research supercomputer",
        summary=(
            "Representative: a research centre adds a CPU-only partition "
            "beside its GPU racks, on the same liquid loop."
        ),
        narrative=[
            (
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
            (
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
        summary=(
            "Representative: a company with a full data hall and a new "
            "liquid loop moves its batch computing into far fewer racks."
        ),
        narrative=[
            (
                "A chip-design or financial-risk group runs thousands of "
                "independent jobs every night. Its data hall is full: rows "
                "of air-cooled two-socket servers a few generations old, "
                "each rack limited to perhaps 15 kW by what the room's air "
                "handlers can remove. More cores would mean more floor, and "
                "there is none. Dell's release claims up to 13-to-1 "
                "consolidation for the new PowerEdge generation over the "
                "previous one, a figure from Dell's own internal analysis."
            ),
            (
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
        summary=(
            "Representative: the rack has room for 72 nodes but the "
            "building can only feed four power shelves."
        ),
        narrative=[
            (
                "A colocation customer has floor space and a liquid loop, "
                "and a contract for 100 kW per rack position. That is "
                "enough for four 33 kW shelves with one of them in reserve, "
                "99 kW usable. The rack still has slots for 72 nodes. The "
                "question is how many of them can be populated and run "
                "flat out."
            ),
            (
                "This is the case the twin's cores-supported function was "
                "written for. At an illustrative 1,500 W per node, 99 kW "
                "covers 66 nodes, so 33,792 cores, and six slots stay "
                "empty or the processors are capped. The alternative is the "
                "high-frequency processor models: fewer cores per node, "
                "and for work licensed per core, more done per licence. "
                "Either way, the count on the purchase order comes from the "
                "shelves, not from the slot count on the data sheet."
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
