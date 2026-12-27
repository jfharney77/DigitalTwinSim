"""Graded labs for the Multi-Instance GPU twin (``docs/LAB_PATTERN.md``,
``future_enhancements/27``).

The trace page plays one fixed partition. A lab states a goal and leaves the
partition to the reader: choose a profile for each lane and say what each
tenant asks for, the engine's own allocation rules run it, and
``grade_scenario`` scores the result.

Pure module, same rule as ``engine.py``: no FastAPI, no IO, no clock, no
randomness (AST-checked in ``tests/test_labs.py``).

* ``measure()`` turns one run into named numbers. The work is the units the
  instances deliver together on the serving step, a rate by definition, so
  a GPU nobody asks anything of delivers zero. It is an illustrative proxy.
* ``LABS``: three labs of rising difficulty. Every criterion cites an entry
  of ``presets.EXPLAINS`` and carries its equation verbatim.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import scenario_summary, simulate_scenario
from .leveling import L
from .models import RunState, RunSummary, Scenario
from .presets import EXPLAINS

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- measurement -------------------------------------------------------------

def measure(
    scenario: Scenario, trace: list[RunState], summary: RunSummary
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to.

    Deliveries are read from the last (serving) step of the trace; the
    tenants' own asks are read from the same step, so a constraint on the
    demand is measured from what the engine was actually given.
    """
    last = trace[-1]
    asking = [i for i in range(4) if last.demand_units[i] > 0]
    needs = [last.memory_need_gb[i] for i in asking]
    return {
        "deliveredUnits": float(last.delivered_total),
        "demandUnits": float(sum(last.demand_units)),
        "unmetUnits": float(last.unmet_units),
        "largestDemandUnits": float(max(last.demand_units)),
        "tenantsAsking": float(len(asking)),
        "tenantsServed": float(sum(1 for d in last.delivered_units if d > 0)),
        "tenantsOutOfMemory": float(sum(1 for o in last.out_of_memory if o)),
        "smallestMemoryNeedGb": float(min(needs, default=0)),
        "largestMemoryNeedGb": float(max(needs, default=0)),
        "placementErrors": float(last.placement_errors),
        "instancesCreated": float(summary.instances_created),
        "smSlicesAllocated": float(last.sm_slices_allocated),
        "memorySlicesAllocated": float(last.memory_slices_allocated),
        "idleUnits": float(sum(last.instance_units) - last.delivered_total),
        "strandedPercent": float(last.idle_capacity_stranded_percent),
        "neighboursDisturbed": float(summary.neighbours_disturbed),
        "cfNeighboursDisturbed": float(summary.cf_neighbours_disturbed),
    }


# --- criteria shared between labs ---------------------------------------------

def _work(floor: float) -> Criterion:
    return Criterion(
        id="work", label="Delivered work",
        metric="deliveredUnits", op=">=", threshold=floor, unit="units",
        weight=2.0, guards_work=True,
        explain_id="work-rate", equation=_EQ["work-rate"],
        why=L(
            standard=(
                "The work is what the instances deliver together once "
                "the tenants are running. A tenant with no instance, an "
                "instance too small for its tenant's memory and a GPU "
                "nobody asks anything of all deliver nothing, so an "
                "empty or idle partition cannot pass this line."
            ),
            novice=(
                "This line checks that the chip actually did the jobs. "
                "It adds up the work every piece delivers while the jobs "
                "are running. A job with no piece to run in delivers "
                "nothing. So does a job whose piece has too little "
                "memory, and so does a chip that nobody has given any "
                "work. Doing nothing meets every other target, and this "
                "line is what stops that counting as a pass."
            ),
            expert="Σ delivered on the serving step ≥ floor. Idle, unplaced or out-of-memory tenants earn nothing.",
        ),
    )


def _demand(total: float) -> Criterion:
    return Criterion(
        id="demand", label="The tenants ask for the full load",
        metric="demandUnits", op=">=", threshold=total, unit="units",
        explain_id="delivered", equation=_EQ["delivered"],
        why=L(
            standard=(
                "The lab is about this much demand. Asking for less "
                "would make any partition look adequate, so the total "
                "the tenants ask for is measured from the run."
            ),
            novice=(
                "The exercise is about a set amount of work that the "
                "users want done. If you lower what they ask for, almost "
                "any way of cutting the chip looks fine and nothing has "
                "been solved. So the grader adds up what the users asked "
                "for in your run."
            ),
            expert="Σ demand measured. Lowering the ask removes the problem.",
        ),
    )


def _four_tenants() -> Criterion:
    return Criterion(
        id="four-tenants", label="Four tenants ask for work",
        metric="tenantsAsking", op=">=", threshold=4, unit="tenants",
        explain_id="slice-ledger", equation=_EQ["slice-ledger"],
        why=L(
            standard=(
                "Four tenants share this GPU. Folding their demand into "
                "fewer, larger tenants would sidestep the slice ledger, "
                "so the number of tenants asking is measured."
            ),
            novice=(
                "Four separate users share this chip. If you pretend "
                "there are fewer users, each with more work, the hard "
                "part of fitting four pieces onto one chip goes away. "
                "So the grader counts how many users asked for work."
            ),
            expert="Tenant count measured; merging tenants dodges the ledger.",
        ),
    )


def _all_served() -> Criterion:
    return Criterion(
        id="all-served", label="Every tenant gets work done",
        metric="tenantsServed", op=">=", threshold=4, unit="tenants",
        weight=2.0, explain_id="placement", equation=_EQ["placement"],
        why=L(
            standard=(
                "A tenant is served only if its instance was created and "
                "its workload fits. A profile with no legal start "
                "position left, or with no SM slices left, is not "
                "created, and its tenant delivers nothing."
            ),
            novice=(
                "A user gets work done only if their piece of the chip "
                "was actually created and their job fits in it. A piece "
                "that has no allowed place left to start, or that would "
                "need more calculating power than the chip has left, is "
                "not created, and that user gets nothing."
            ),
            expert="Served requires a placed instance and a fitting workload. Unplaceable lanes serve nobody.",
        ),
    )


def _no_placement_errors() -> Criterion:
    return Criterion(
        id="placement-valid", label="Every requested instance can be created",
        metric="placementErrors", op="<=", threshold=0, unit="instances",
        explain_id="placement", equation=_EQ["placement"],
        why=L(
            standard=(
                "Each profile may start only at its listed memory-slice "
                "positions, and the instances together may take at most "
                "seven SM slices and eight memory slices. An instance "
                "that breaks either rule is refused."
            ),
            novice=(
                "Each kind of smaller GPU may only begin at certain "
                "slots in the chip's memory, and all of them together "
                "cannot use more than the chip has. If you ask for a "
                "piece that breaks either rule, it is refused, and this "
                "line counts the refusals."
            ),
            expert="Placement list and the 7/8 ledger both hold, or the instance is refused.",
        ),
    )


def _none_out_of_memory() -> Criterion:
    return Criterion(
        id="memory-fits", label="No tenant is out of memory",
        metric="tenantsOutOfMemory", op="<=", threshold=0, unit="tenants",
        weight=2.0, explain_id="memory-fit", equation=_EQ["memory-fit"],
        why=L(
            standard=(
                "A workload that needs more memory than its instance "
                "holds cannot start. The profile sets the memory, so the "
                "tenant's memory need can rule a profile out even when "
                "its compute would be plenty."
            ),
            novice=(
                "A job cannot start if it needs more memory than its "
                "piece of the chip has. The kind of piece you pick sets "
                "its memory. So a piece can have more than enough "
                "calculating power for a job and still be the wrong "
                "choice, because the job does not fit in its memory."
            ),
            expert="Need > instance memory: the tenant never starts. Memory can veto a profile.",
        ),
    )


# --- lab 1: memory decides the profile ----------------------------------------

_MEMORY_START = Scenario(
    profiles=["1g.10gb", "1g.10gb", "1g.10gb", "1g.10gb"],
    demand_units=[60, 60, 60, 90],
    memory_gb=[18, 18, 18, 18],
)

MEMORY_DECIDES = Lab(
    id="memory-decides-the-profile",
    title="Memory decides the profile",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "Four tenants each ask for less than one SM slice of "
                "work, so the lab starts with four of the smallest "
                "profile. None of them can start. Choose profiles the "
                "workloads fit in, then leave as little compute idle as "
                "you can."
            ),
            novice=(
                "Four users each want only a little work done, so the "
                "chip has been cut into four of the smallest pieces. "
                "Not one of the jobs will start. Pick pieces the jobs "
                "can actually run in. Once they run, try to leave as "
                "little of the chip's calculating power unused as "
                "possible."
            ),
            expert="Four small tenants on the smallest profile: none starts. Fit them, then minimise idle compute.",
        ),
        constraints=[
            L(
                standard="Four tenants ask for work, 270 units or more between them.",
                novice=(
                    "Keep four users asking for work, with at least 270 "
                    "units asked for in total."
                ),
                expert="4 tenants; Σ demand ≥ 270 units.",
            ),
            L(
                standard="Every tenant's workload needs 18 GB of memory or more.",
                novice=(
                    "Each job must still need at least 18 gigabytes of "
                    "memory. Shrinking the jobs does not count."
                ),
                expert="Each tenant's memory need ≥ 18 GB.",
            ),
            L(
                standard="Every requested instance can be created and no tenant is out of memory.",
                novice=(
                    "Every piece you ask for must be one the chip can "
                    "really create, and every job must fit in the memory "
                    "of its piece."
                ),
                expert="0 placement errors; 0 tenants out of memory.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 270 units: everything the "
                "four tenants ask for."
            ),
            novice=(
                "The chip has to do all the work asked of it: at least "
                "270 units delivered when the jobs are running."
            ),
            expert="Work ≥ 270 units: the full ask.",
        ),
    ),
    criteria=[
        _work(270),
        _demand(270),
        _four_tenants(),
        Criterion(
            id="memory-need", label="Each workload keeps its memory need",
            metric="smallestMemoryNeedGb", op=">=", threshold=18, unit="GB",
            explain_id="memory-fit", equation=_EQ["memory-fit"],
            why=L(
                standard=(
                    "The lab is about workloads that need this much "
                    "memory. Lowering the need would let the smallest "
                    "profile work, so the smallest need among the "
                    "tenants is measured."
                ),
                novice=(
                    "This exercise is about jobs that need a fair amount "
                    "of memory. If you make the jobs smaller, the "
                    "smallest pieces would do and there would be nothing "
                    "to learn. The grader checks the smallest memory "
                    "need among the users."
                ),
                expert="min memory need measured; shrinking it removes the constraint under test.",
            ),
        ),
        _no_placement_errors(),
        _none_out_of_memory(),
    ],
    objective=Objective(
        label="Compute left idle", metric="idleUnits", direction="minimize",
        par=130, worst=430, unit="units",
        explain_id="memory-fit", equation=_EQ["memory-fit"],
    ),
    hints=[
        L(
            standard=(
                "Read the telemetry at the serving step. Every instance "
                "exists and none is running: compare each instance's "
                "memory with what its tenant needs."
            ),
            novice=(
                "Play the run to the step where the jobs start. All four "
                "pieces were created, but no job is running. Look at how "
                "much memory each piece has and how much each job needs."
            ),
            expert="Instances exist, nothing runs: check instance memory against the need.",
        ),
        L(
            standard=(
                "A profile's name gives its compute and its memory. The "
                "smallest one has too little memory for these workloads. "
                "Look for profiles whose memory is enough."
            ),
            novice=(
                "The name of each kind of piece tells you two things: "
                "how much calculating power it has, and how much memory. "
                "The smallest kind does not have enough memory for these "
                "jobs. Find the kinds that do."
            ),
            expert="The g-count is compute, the gb-count is memory. Pick by memory first.",
        ),
        L(
            standard=(
                "More than one profile has enough memory. They differ in "
                "SM slices, and these tenants need less than one slice "
                "each. Pick the one that adds the least compute."
            ),
            novice=(
                "Several kinds of piece have enough memory. What differs "
                "between them is calculating power, and these jobs need "
                "very little of that. Choose the kind with enough memory "
                "and the least calculating power, so less is wasted."
            ),
            expert="Among profiles with enough memory, take the fewest SM slices.",
        ),
    ],
    start=_MEMORY_START.model_dump(by_alias=True),
)


# --- lab 2: a bigger slice for the busy tenant -------------------------------

_BUSY_START = Scenario(
    profiles=["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"],
    demand_units=[90, 250, 140, 28],
    memory_gb=[8, 16, 16, 8],
)

BIGGER_SLICE = Lab(
    id="a-bigger-slice-for-the-busy-tenant",
    title="A bigger slice for the busy tenant",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the trace's own partition and one "
                "tenant asking for more than its slice, while its "
                "neighbours sit partly idle. MIG cannot lend that idle "
                "capacity. Re-cut the GPU so every tenant gets all the "
                "work it asks for."
            ),
            novice=(
                "The chip starts cut the way the main page shows. One "
                "user wants more work than their piece can do, while the "
                "pieces next door have room to spare. That spare room "
                "cannot be lent. Cut the chip differently, so that every "
                "user gets all the work they asked for."
            ),
            expert="One tenant over its slice beside idle neighbours. Re-partition until nothing is unmet.",
        ),
        constraints=[
            L(
                standard=(
                    "Four tenants ask for work, 508 units or more "
                    "between them, and the busiest asks for 250 or more."
                ),
                novice=(
                    "Keep four users asking for at least 508 units of "
                    "work in total, and keep the busiest one asking for "
                    "at least 250."
                ),
                expert="4 tenants; Σ demand ≥ 508; max demand ≥ 250.",
            ),
            L(
                standard=(
                    "Every requested instance can be created, every "
                    "tenant is served, and no tenant is out of memory."
                ),
                novice=(
                    "Every piece you ask for must be one the chip can "
                    "create. Every user must get some work done, and "
                    "every job must fit in its piece's memory."
                ),
                expert="0 placement errors; 4 served; 0 out of memory.",
            ),
            L(
                standard="No demand is left unmet.",
                novice="No user may be left short of the work they asked for.",
                expert="Unmet demand = 0.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 508 units: everything the "
                "four tenants ask for."
            ),
            novice=(
                "The chip has to deliver at least 508 units when the "
                "jobs are running, which is everything asked for."
            ),
            expert="Work ≥ 508 units: the full ask.",
        ),
    ),
    criteria=[
        _work(508),
        _demand(508),
        _four_tenants(),
        Criterion(
            id="busy-tenant", label="The busiest tenant keeps its demand",
            metric="largestDemandUnits", op=">=", threshold=250, unit="units",
            explain_id="delivered", equation=_EQ["delivered"],
            why=L(
                standard=(
                    "The lab is about one tenant that needs more than a "
                    "two-slice instance. Spreading its demand over the "
                    "others would hide that, so the largest single ask "
                    "is measured."
                ),
                novice=(
                    "This exercise is about one user who needs more than "
                    "a medium piece can do. If you share that user's "
                    "work out among the others, the problem disappears "
                    "without being solved. The grader checks the biggest "
                    "single ask."
                ),
                expert="max demand measured; flattening the load hides the oversized tenant.",
            ),
        ),
        _no_placement_errors(),
        _all_served(),
        _none_out_of_memory(),
        Criterion(
            id="nothing-unmet", label="Demand left unmet",
            metric="unmetUnits", op="<=", threshold=0, unit="units", weight=2.0,
            explain_id="stranded", equation=_EQ["stranded"],
            why=L(
                standard=(
                    "A tenant asking for more than its instance's size "
                    "is left short, and the idle capacity next door is "
                    "stranded behind the wall. The walls only move when "
                    "the GPU is re-partitioned, so the busy tenant needs "
                    "a profile with more SM slices and the others need "
                    "smaller ones."
                ),
                novice=(
                    "A user who asks for more than their piece can do is "
                    "left short, while spare room in the other pieces "
                    "goes unused. The walls only move when the chip is "
                    "cut again. So the busy user needs a bigger piece, "
                    "and to make room the others need smaller ones."
                ),
                expert="Unmet beside idle is stranded capacity. Only a re-cut moves the walls.",
            ),
        ),
    ],
    objective=None,
    hints=[
        L(
            standard=(
                "At the serving step, read each instance's delivered "
                "against asked, and the idle capacity stranded figure. "
                "The capacity exists; it is on the wrong side of a wall."
            ),
            novice=(
                "Play to the step where the jobs are running. For each "
                "piece, compare the work done with the work asked for, "
                "and look at the stranded figure. The chip has enough "
                "power in total. It is just in the wrong pieces."
            ),
            expert="Per-instance delivered vs asked, plus stranded: capacity is there, misallocated.",
        ),
        L(
            standard=(
                "Size each instance to its tenant: the SM slices a "
                "tenant needs are its demand divided by 100, rounded up. "
                "Check that the four add up to seven or fewer."
            ),
            novice=(
                "Work out how big a piece each user needs. One "
                "calculating slice does 100 units, so divide what the "
                "user asks for by 100 and round up. Then check that the "
                "four pieces together need no more than the seven "
                "slices the chip has."
            ),
            expert="SM slices per tenant = ceil(demand ÷ 100); Σ ≤ 7.",
        ),
        L(
            standard=(
                "A three-slice profile may start only at memory "
                "position 0 or 4. If it will not create, change the "
                "order of the lanes: move the tenants and their "
                "profiles together so the large instance lands on a "
                "position it is allowed."
            ),
            novice=(
                "The large kind of piece may only begin at the first "
                "memory slot or the fifth. If the chip refuses to "
                "create it, change the order of the rows. Move each "
                "user together with their piece, so that the large "
                "piece ends up at a slot it is allowed to start at."
            ),
            expert="3g.40gb starts at 0 or 4 only. Reorder lanes so it lands there.",
        ),
    ],
    start=_BUSY_START.model_dump(by_alias=True),
)


# --- lab 3: what the memory-heavy tenant strands -------------------------------

_HEAVY_START = Scenario(
    profiles=["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"],
    demand_units=[40, 260, 150, 120],
    memory_gb=[35, 18, 8, 8],
)

STRANDED_BY_MEMORY = Lab(
    id="stranded-by-memory",
    title="Stranded by memory",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "One tenant asks for little work and needs 35 GB of "
                "memory. The other three ask for more compute than is "
                "left once it is housed. Not everything can be served. "
                "Keep all four tenants running and deliver as much work "
                "as the slice ledger allows."
            ),
            novice=(
                "One user wants very little work done but needs a lot "
                "of memory: 35 gigabytes. The other three want more "
                "calculating power than is left over once that user has "
                "a piece big enough. Not everything can be done. Keep "
                "all four users running, and get as much work out of "
                "the chip as you can."
            ),
            expert="A memory-heavy, compute-light tenant plus an oversubscribed remainder. Serve all four; maximise work.",
        ),
        constraints=[
            L(
                standard=(
                    "Four tenants ask for work, 570 units or more "
                    "between them, and one workload needs 35 GB or more."
                ),
                novice=(
                    "Keep four users asking for at least 570 units of "
                    "work in total, and keep one job that needs at "
                    "least 35 gigabytes of memory."
                ),
                expert="4 tenants; Σ demand ≥ 570; max memory need ≥ 35 GB.",
            ),
            L(
                standard=(
                    "Every requested instance can be created, every "
                    "tenant is served, and no tenant is out of memory."
                ),
                novice=(
                    "Every piece you ask for must be one the chip can "
                    "create. Every user must get some work done, and "
                    "every job must fit in its piece's memory."
                ),
                expert="0 placement errors; 4 served; 0 out of memory.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 390 units. More is better: "
                "the grade above a pass rises with the work delivered."
            ),
            novice=(
                "The chip has to deliver at least 390 units when the "
                "jobs are running. The more it delivers beyond that, "
                "the higher the score."
            ),
            expert="Work ≥ 390 units; the objective is the same quantity, maximised.",
        ),
    ),
    criteria=[
        _work(390),
        _demand(570),
        _four_tenants(),
        Criterion(
            id="heavy-tenant", label="The memory-heavy workload is kept",
            metric="largestMemoryNeedGb", op=">=", threshold=35, unit="GB",
            explain_id="memory-fit", equation=_EQ["memory-fit"],
            why=L(
                standard=(
                    "The lab is about a tenant whose memory need forces "
                    "a large profile. Lowering the need would free its "
                    "SM slices for the others, so the largest need among "
                    "the tenants is measured."
                ),
                novice=(
                    "This exercise is about one job that needs so much "
                    "memory that it has to be given a large piece. If "
                    "you make that job smaller, the problem goes away "
                    "without being solved. The grader checks the largest "
                    "memory need among the users."
                ),
                expert="max memory need measured; shrinking it frees the slices under contention.",
            ),
        ),
        _no_placement_errors(),
        _all_served(),
        _none_out_of_memory(),
    ],
    objective=Objective(
        label="Work delivered", metric="deliveredUnits", direction="maximize",
        par=440, worst=390, unit="units",
        explain_id="stranded", equation=_EQ["stranded"],
    ),
    hints=[
        L(
            standard=(
                "Start with the tenant that has no choice. Only the "
                "40 GB profiles hold its workload, and the smaller of "
                "them still takes three of the seven SM slices."
            ),
            novice=(
                "Begin with the user who has the fewest options. Only "
                "the kinds of piece with 40 gigabytes can hold that "
                "job, and even the smaller of those uses three of the "
                "chip's seven calculating slices."
            ),
            expert="The 35 GB tenant needs a 40 GB profile: at least three SM slices gone.",
        ),
        L(
            standard=(
                "Four SM slices and four memory slices are left for "
                "three tenants. Each must get at least one, so one "
                "tenant gets two. Which tenant can use the second slice "
                "in full?"
            ),
            novice=(
                "That leaves four calculating slices and four memory "
                "slots for three users. Each needs at least one "
                "calculating slice, so exactly one user can have two. "
                "Ask which user would actually use all of a second "
                "slice."
            ),
            expert="Remainder 4 SM / 4 memory over three tenants: 2 + 1 + 1. Give the 2 to the tenant that fills it.",
        ),
        L(
            standard=(
                "The 40 GB profile may start at memory position 0 or 4. "
                "Put the three small instances first and the large one "
                "last, and check the memory need of each tenant against "
                "its profile. The idle compute in the large instance is "
                "stranded, and no partition avoids it."
            ),
            novice=(
                "The large piece may only begin at the first memory "
                "slot or the fifth. Put the three small pieces in the "
                "top rows and the large one in the bottom row, and "
                "check that each job fits in the memory of its piece. "
                "The large piece will have calculating power it never "
                "uses, and no way of cutting the chip avoids that."
            ),
            expert="Small instances at 0 to 3, 3g.40gb at 4. Its idle slices are stranded by construction.",
        ),
    ],
    start=_HEAVY_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [MEMORY_DECIDES, BIGGER_SLICE, STRANDED_BY_MEMORY]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) ---------------------------------

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    MEMORY_DECIDES.id: _MEMORY_START.model_copy(update={
        "profiles": ["1g.20gb", "1g.20gb", "1g.20gb", "1g.20gb"],
    }),
    BIGGER_SLICE.id: Scenario(
        profiles=["2g.20gb", "1g.10gb", "1g.10gb", "3g.40gb"],
        demand_units=[140, 90, 28, 250],
        memory_gb=[16, 8, 8, 16],
    ),
    STRANDED_BY_MEMORY.id: Scenario(
        profiles=["2g.20gb", "1g.10gb", "1g.10gb", "3g.40gb"],
        demand_units=[260, 150, 120, 40],
        memory_gb=[18, 8, 8, 35],
    ),
}

_ZERO = [0, 0, 0, 0]

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    MEMORY_DECIDES.id: {
        "zero load": _MEMORY_START.model_copy(update={"demand_units": _ZERO}),
        "shrink the workloads": _MEMORY_START.model_copy(update={
            "memory_gb": [8, 8, 8, 8],
        }),
        "one big tenant": Scenario(
            profiles=["7g.80gb", "", "", ""],
            demand_units=[270, 0, 0, 0], memory_gb=[18, 18, 18, 18],
        ),
        "four large profiles": _MEMORY_START.model_copy(update={
            "profiles": ["3g.40gb", "3g.40gb", "3g.40gb", "3g.40gb"],
        }),
        "ask for less": Scenario(
            profiles=["1g.20gb", "1g.20gb", "1g.20gb", "1g.20gb"],
            demand_units=[10, 10, 10, 10], memory_gb=[18, 18, 18, 18],
        ),
    },
    BIGGER_SLICE.id: {
        "zero load": _BUSY_START.model_copy(update={"demand_units": _ZERO}),
        "flatten the demand": _BUSY_START.model_copy(update={
            "demand_units": [150, 190, 140, 28],
        }),
        "ask for less": _BUSY_START.model_copy(update={
            "demand_units": [90, 200, 140, 28],
        }),
        "the right profiles in the wrong order": Scenario(
            profiles=["1g.10gb", "3g.40gb", "2g.20gb", "1g.10gb"],
            demand_units=[90, 250, 140, 28], memory_gb=[8, 16, 16, 8],
        ),
        "four slices for the busy tenant": Scenario(
            profiles=["4g.40gb", "2g.20gb", "1g.20gb", ""],
            demand_units=[250, 140, 90, 28], memory_gb=[16, 16, 8, 8],
        ),
        "fold two tenants into one": Scenario(
            profiles=["3g.40gb", "2g.20gb", "2g.20gb", ""],
            demand_units=[250, 140, 118, 0], memory_gb=[16, 16, 8, 8],
        ),
    },
    STRANDED_BY_MEMORY.id: {
        "zero load": _HEAVY_START.model_copy(update={"demand_units": _ZERO}),
        "shrink the heavy workload": Scenario(
            profiles=["1g.10gb", "3g.40gb", "2g.20gb", "1g.20gb"],
            demand_units=[40, 260, 150, 120], memory_gb=[8, 18, 8, 8],
        ),
        "starve the heavy tenant": Scenario(
            profiles=["3g.40gb", "2g.20gb", "1g.20gb", "1g.10gb"],
            demand_units=[260, 150, 120, 40], memory_gb=[18, 8, 8, 35],
        ),
        "drop a tenant": Scenario(
            profiles=["3g.40gb", "3g.40gb", "", ""],
            demand_units=[260, 40, 150, 120], memory_gb=[18, 35, 8, 8],
        ),
        "four slices for the busiest": Scenario(
            profiles=["4g.40gb", "3g.40gb", "", ""],
            demand_units=[260, 40, 150, 120], memory_gb=[18, 35, 8, 8],
        ),
        "ask for less": Scenario(
            profiles=["2g.20gb", "1g.10gb", "1g.10gb", "3g.40gb"],
            demand_units=[200, 100, 100, 40], memory_gb=[18, 8, 8, 35],
        ),
    },
}


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the engine on the reader's partition and grade the result.

    Pure and deterministic. Raises ``KeyError`` for an unknown lab id
    (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace = simulate_scenario(scenario)
    metrics = measure(scenario, trace, scenario_summary(scenario))
    return grade(lab, metrics)
