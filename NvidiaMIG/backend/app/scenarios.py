"""Failure scenario: a memory error MIG cannot contain.

A second pure trace over the same map as ``engine.simulate()``. It does not
partition the GPU again: step 0 is the four tenants already running. Then
instance 2 logs an uncontained memory error. NVIDIA's triage guidance for
that case with MIG enabled is to drain the work on the other GPU instances,
wait for it to finish, and reset the GPU. So the three neighbours, which
did nothing wrong and whose slices are intact, stop as well. Four of four
tenants deliver nothing during the reset, the same count time-slicing
shows.

The second scenario here, ``shared-power-cap``, needs no fault at all. The
walls divide SMs, cache, memory and engines; the power cap is one for the
GPU. One tenant switches to a kernel that draws more per unit of work, the
GPU lowers its clock to stay under the cap, and three neighbours that asked
for nothing new deliver less.

Every number is derived by the same code as the happy path
(``engine.run_script``); this module authors only each step's instance
phases, processes, clock and prose.

What is sourced and what is not:

* Xid 95, uncontained memory error: "If MIG is enabled, drain any work on
  the other GPU instances, wait for all work to complete, and reset GPU(s)
  reporting the XID ... If MIG is disabled, the node should be rebooted
  immediately since there is an uncorrectable uncontained ECC error"
  (NVIDIA GPU debug guidelines, node triage);
* NVIDIA's table labels that entry "A100 only". Applying it to the H100
  drawn here is this twin's reading;
* GPU instances do not persist across a reboot (MIG User Guide). The pages
  read do not say whether they survive a GPU reset, so the trace keeps the
  layout drawn and makes no claim either way;
* that the neighbours' demand waits through the reset and returns after it,
  and every second on the clock, are illustrative.

For the power scenario:

* one power limit is set per GPU, and software power capping lowers the
  GPU's clocks when it is drawing too much (NVIDIA's nvidia-smi
  documentation); an H100 80GB HBM3 with MIG enabled reports one 700 W cap
  for the GPU and none per MIG device (MIG User Guide, getting started);
* that the lower clock slows every instance by the same factor is this
  twin's reading. The MIG User Guide pages read say nothing about power or
  clocks;
* the watts per unit of work, the linear relation between clock and power
  and the 90 W idle figure are estimates.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import run_script
from .leveling import L
from .models import PowerState, ScenarioInfo, SliceState, SourceLink

DEFAULT_SCENARIO_ID = "slice-and-fault"
SCENARIO_ID = "uncontained-memory-error"

PHASE_ORDER = ["serving", "uncontained", "reset", "restored"]

POWER_SCENARIO_ID = "shared-power-cap"
POWER_PHASE_ORDER = ["full", "capped", "moved", "derated"]
#: The heavier kernel's watts per unit of work (an estimate).
HOT_INTENSITY = (1.0, 1.5, 1.0, 1.0)


def _source(fragment: str) -> SourceLink:
    """One of the map's own sources, by a piece of its URL, so the scenario
    cites nothing the twin has not already read."""
    return next(s for s in ANATOMY.sources if fragment in s.url)


HAPPY = ScenarioInfo(
    id=DEFAULT_SCENARIO_ID,
    name="Sliced in hardware",
    summary=(
        "One H100 is cut into four GPU instances. One tenant saturates its "
        "slice and then faults, and the other three never change."
    ),
    hero_metric="neighbours disturbed",
    holds="No instance's delivery depends on another instance.",
    basis=(
        "Profiles, slices and isolation claims are NVIDIA's. Workloads, "
        "watts and the time-slicing model are illustrative."
    ),
    sources=[_source("mig-user-guide/introduction")],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="An error MIG cannot contain",
    summary=(
        "Instance 2 logs an uncontained memory error. The guidance is to "
        "drain the other three instances and reset the GPU, so all four "
        "tenants stop, including the three that did nothing wrong."
    ),
    hero_metric="neighbours disturbed",
    holds=(
        "During the reset all four tenants deliver nothing and each is "
        "counted. The slice ledger does not change: the partition is not "
        "what failed."
    ),
    basis=(
        "Documented by NVIDIA: for an uncontained memory error (Xid 95) "
        "with MIG enabled, drain the other GPU instances, wait for their "
        "work to finish and reset the GPU. With MIG disabled, reboot the "
        "node at once. This twin's reading: NVIDIA's table labels the "
        "entry \"A100 only\" and this is an H100, and whether the "
        "instances survive the reset is not stated on the pages read. "
        "The clock and the workloads are illustrative."
    ),
    sources=[
        _source("gpu-debug-guidelines/gpu-node-triage"),
        _source("mig-user-guide/getting-started-with-mig"),
    ],
)

POWER_SCENARIO = ScenarioInfo(
    id=POWER_SCENARIO_ID,
    name="A heavy kernel next door",
    summary=(
        "All four instances are busy at their sizes. Instance 2 switches to "
        "a kernel that draws half as much again per unit of work, the GPU "
        "lowers its clock to stay under one power cap, and three neighbours "
        "lose an eighth of their work."
    ),
    hero_metric="neighbours disturbed",
    holds=(
        "Every instance keeps its own SMs, cache, memory and engines, and "
        "the slice ledger does not move. Every delivery is scaled by the "
        "same factor. No instance has a power limit of its own to set."
    ),
    basis=(
        "Documented by NVIDIA: a power limit is set for a whole GPU, software "
        "power capping lowers its clocks, and an H100 with MIG enabled "
        "reports one 700 W cap. This twin's reading: the lower clock slows "
        "every instance alike; the MIG User Guide pages read say nothing "
        "about power or clocks. Estimates: the watts per unit of work, power "
        "falling in a straight line with clock (which overstates the loss) "
        "and the 90 W idle figure. The size of the effect rests on those "
        "estimates; the one shared cap does not."
    ),
    sources=[
        _source("deploy/nvidia-smi"),
        _source("mig-user-guide/getting-started-with-mig"),
    ],
)

SCENARIOS = [HAPPY, SCENARIO, POWER_SCENARIO]

_WORK = [[122], [150], [140], [28]]


def _script() -> list[dict]:
    return [
        dict(
            phase="serving", mig=True, configuring=False,
            instances=["running"] * 4, procs=_WORK, elapsed=0,
            label="Four tenants running in four GPU instances",
            description=L(
                novice=(
                    "This story starts with the graphics card already cut "
                    "into four parts, and four different customers each "
                    "running their own work in one part. Each part has "
                    "its own share of the card's processors and its own "
                    "memory, fixed in hardware. In the main story one "
                    "customer's program crashed and the other three "
                    "carried on as if nothing had happened. That is the "
                    "promise of cutting the card this way. This story is "
                    "about the kind of fault where the promise runs out."
                ),
                standard=(
                    "The partition from the main trace, in service: three "
                    "2g.20gb instances and one 1g.20gb, holding all 8 "
                    "memory slices and all 7 SM slices. Four tenants ask "
                    "for 122, 150, 140 and 28 units and get exactly that, "
                    "440 in total, because each is inside its own "
                    "instance's size. neighboursDisturbed is 0. The main "
                    "trace faults one tenant's application and the other "
                    "three do not move. This scenario takes a fault of a "
                    "different kind."
                ),
                expert="4 instances running, 440 units delivered, 0 disturbed.",
            ),
        ),
        dict(
            phase="uncontained", mig=True, configuring=False,
            instances=["running", "faulted", "running", "running"],
            procs=[[122], [], [140], [28]], elapsed=60,
            label="Instance 2 logs an uncontained memory error",
            description=L(
                novice=(
                    "The memory in the second part goes wrong in a way "
                    "the card cannot repair. Worse, the card cannot say "
                    "for certain which data was damaged. Engineers call "
                    "this an uncontained error. The second customer's "
                    "program stops at once. The other three are still "
                    "running, and their own memory is fine. But NVIDIA's "
                    "instructions for this error are clear. Let the "
                    "other three finish what they are doing, start "
                    "nothing new, and then restart the whole card. On a "
                    "card that is not cut into parts the instructions "
                    "are harsher: restart the whole computer "
                    "immediately. So the cutting has bought the "
                    "neighbours time to finish. It has not bought them "
                    "a way to stay up. NVIDIA wrote these instructions "
                    "for an older card, the A100. Using them for this "
                    "one is this page's own reading."
                ),
                standard=(
                    "Instance 2 reports an uncorrectable memory error "
                    "that the GPU cannot attribute to one application: "
                    "Xid 95, uncontained. Its process is gone, so "
                    "instance 2 delivers 0. At this instant the three "
                    "neighbours still deliver 122, 140 and 28, and "
                    "neighboursDisturbed is still 0. NVIDIA's triage "
                    "guidance says what comes next: \"If MIG is enabled, "
                    "drain any work on the other GPU instances, wait for "
                    "all work to complete, and reset GPU(s) reporting "
                    "the XID.\" With MIG disabled the same page says the "
                    "node should be rebooted immediately, which is what "
                    "the time-slicing column shows: every tenant at 0 "
                    "and 3 neighbours disturbed already. MIG's gain here "
                    "is that the neighbours finish their work first. "
                    "NVIDIA's table labels this entry \"A100 only\"; "
                    "applying it to an H100 is this twin's reading."
                ),
                expert="Xid 95 in instance 2. Neighbours still running; guidance is drain, then reset the GPU.",
            ),
        ),
        dict(
            phase="reset", mig=True, configuring=False,
            instances=["reset"] * 4, procs=_WORK, elapsed=600, cost=6,
            label="The GPU is reset: all four tenants stop",
            description=L(
                novice=(
                    "The three neighbours have finished what they were "
                    "doing, and the administrator restarts the card. For "
                    "as long as that takes, nothing runs on it. All four "
                    "customers have work waiting and all four get "
                    "nothing: four out of four, counted. Three of them "
                    "did nothing wrong and nothing of theirs was broken. "
                    "Look at the comparison column, where the card is "
                    "shared by taking turns and not cut up at all. It "
                    "shows the same thing: everyone stopped. For this "
                    "one kind of fault, cutting the card into parts ends "
                    "in the same place. What stays true is the "
                    "bookkeeping. Every slice of memory and every slice "
                    "of processor is still assigned to the customer it "
                    "was assigned to. The parts were not what failed. "
                    "The card under them was."
                ),
                standard=(
                    "The neighbours have drained and the GPU is reset. "
                    "Every instance is down for the length of the "
                    "reset: delivered is 0 of 122, 0 of 150, 0 of 140 "
                    "and 0 of 28, 0 of 440 in all, so four of four "
                    "tenants are stopped. neighboursDisturbed is 3, and "
                    "the time-slicing counterfactual also reads 3. This "
                    "is the edge of MIG's fault isolation: the slices "
                    "isolate tenants from each other, and they all sit "
                    "on one GPU that has to be reset as a whole. The "
                    "slice ledger has not moved, 8 of 8 memory slices "
                    "and 7 of 7 SM slices allocated, because the "
                    "partition is not what failed. NVIDIA says GPU "
                    "instances do not persist across a reboot; the "
                    "pages read do not say whether they survive a "
                    "reset, so the trace keeps the layout drawn and "
                    "makes no claim. The 9 minutes are illustrative."
                ),
                expert="GPU reset: 0 of 440 delivered, 4 of 4 tenants stopped, 3 neighbours disturbed (time-slicing: 3).",
            ),
        ),
        dict(
            phase="restored", mig=True, configuring=False,
            instances=["running"] * 4, procs=_WORK, elapsed=780,
            label="Four tenants serving again after the reset",
            description=L(
                novice=(
                    "The card is back and all four customers are running "
                    "again, each in the same part as before. Two "
                    "stories have now been told about a fault on this "
                    "card. In the main one a program crashed, and only "
                    "its owner noticed. In this one the memory failed "
                    "in a way the card could not pin down, and "
                    "everybody stopped for a while. Cutting a card into "
                    "parts protects neighbours from each other's "
                    "programs. It cannot protect them from the card "
                    "itself."
                ),
                standard=(
                    "After the reset the four tenants return to 122, "
                    "150, 140 and 28 units, 440 in total, and "
                    "neighboursDisturbed is 0 again. Set the two fault "
                    "stories side by side. An application fault stays "
                    "inside its instance, and the neighbours' count "
                    "never leaves 0. An uncontained memory error is a "
                    "fault of the shared GPU, and the count reaches 3 "
                    "with all four tenants stopped. MIG changes how the "
                    "second case unfolds, a drain and a reset where an "
                    "unpartitioned GPU gets an immediate reboot, and "
                    "does not remove it."
                ),
                expert="Restored: 440 units, 0 disturbed. MIG softened the uncontained error; it did not contain it.",
            ),
        ),
    ]


def simulate_uncontained_error() -> list[SliceState]:
    """The uncontained-memory-error scenario as pure data."""
    return run_script(_script())


def _power_script() -> list[dict]:
    return [
        dict(
            phase="full", mig=True, configuring=False,
            instances=["running"] * 4, procs=[[200], [200], [200], [100]],
            elapsed=0,
            label="All four instances busy, and the GPU is at its power cap",
            description=L(
                novice=(
                    "The graphics card is cut into four parts, and every "
                    "customer is now using all of their part: 200, 200, 200 "
                    "and 100 units of work. Together that is everything the "
                    "card can do, and it draws 700 watts, which is the most "
                    "it is allowed to draw. That limit is one number for "
                    "the whole card. The walls between the parts divide the "
                    "processors and the memory. They do not divide the "
                    "electricity."
                ),
                plain=(
                    "Every instance is busy at its full size: 200, 200, 200 "
                    "and 100 units, 700 in all. The GPU draws 700 W, which "
                    "is also its power limit. The limit belongs to the GPU "
                    "as a whole. No instance has a share of it reserved. "
                    "The wattages are illustrative."
                ),
                standard=(
                    "The partition from the main trace with every instance "
                    "asking for exactly its own size: 200, 200, 200 and 100 "
                    "units, all delivered. The GPU draws 700 W against a "
                    "700 W cap: 90 W idle and 610 W for the work, both the "
                    "twin's estimates. An H100 reports one power cap for the "
                    "GPU with MIG enabled, and none per MIG device. There "
                    "is no headroom left, and nobody has noticed yet."
                ),
                technical=(
                    "All four GIs at size: 700/700 units, 700 W of a 700 W "
                    "GPU power limit (90 W idle + 610 W dynamic, estimated). "
                    "One cap per physical GPU, none per GI. Clock factor 1."
                ),
                expert="700/700 units at the 700 W GPU cap. No per-GI limit. Factor 1.",
            ),
        ),
        dict(
            phase="capped", mig=True, configuring=False,
            instances=["running"] * 4, procs=[[200], [200], [200], [100]],
            intensity=HOT_INTENSITY, elapsed=60, cost=6,
            label="Instance 2 turns up a heavier kernel and every clock drops",
            description=L(
                novice=(
                    "The second customer starts a different kind of job. It "
                    "asks for the same 200 units as before, but each unit "
                    "now costs half as much electricity again. The card "
                    "would need more than it is allowed, so it slows itself "
                    "down until it fits. It has one speed control, and in "
                    "this model it slows all four parts alike, to seven "
                    "eighths of full speed. So the four get 175, 175, 175 "
                    "and 87.5 units. Three customers who changed nothing "
                    "now get an eighth less. The counter of disturbed "
                    "neighbours reads 3, with MIG on. The striped red ends "
                    "of each row are the work that was lost. How much is "
                    "lost rests on estimates. That the four share one limit "
                    "on electricity does not."
                ),
                plain=(
                    "Instance 2 switches to a heavier kernel that draws 1.5 "
                    "times the power per unit of work. It asks for the same "
                    "200 units. At full speed the four would now draw 697.1 "
                    "W on top of idle, and the limit leaves 610 W. The GPU "
                    "lowers its clock to 0.875 of full. In this twin that "
                    "slows every instance alike: 175, 175, 175 and 87.5 "
                    "units. Instances 1, 3 and 4 asked for nothing new and "
                    "lose an eighth, so neighbours disturbed is 3. The "
                    "power figure per unit of work is an estimate, and so "
                    "the size of the loss is too."
                ),
                standard=(
                    "Instance 2 switches to a kernel at 1.5 times the watts "
                    "per unit of work. Demand is unchanged. At full clock "
                    "the work would draw 697.1 W above idle against the 610 "
                    "W the cap leaves, so software power capping lowers the "
                    "clock to 0.875. Every delivery is scaled by it: 175, "
                    "175, 175 and 87.5 units, 612.5 in all, and the GPU "
                    "holds 700 W. neighboursDisturbed is 3 under MIG: the "
                    "walls divide SMs, cache, memory and engines, and not "
                    "watts. Time-slicing reads the same, because the same "
                    "work meets the same cap. The one cap is NVIDIA's; the "
                    "equal factor for every instance is this twin's "
                    "reading; the intensity and the linear relation between "
                    "clock and power are estimates."
                ),
                technical=(
                    "GI 2 at intensity 1.5. Dynamic demand (200 + 300 + 200 "
                    "+ 100) x 610/700 = 697.1 W against 610 W: clock factor "
                    "0.875 (power taken as linear in clock, which overstates "
                    "the cut). Delivered 175/175/175/87.5, GPU 700 W. "
                    "Disturbed 3 with MIG, 3 time-sliced (power averaged "
                    "over the turns). Stranded 0: the lost capacity is not "
                    "idle, it is clocked away. Uniform factor is the twin's "
                    "reading."
                ),
                expert="GI 2 at 1.5x W/unit: factor 0.875, 175/175/175/87.5 at 700 W. 3 neighbours disturbed through power.",
            ),
        ),
        dict(
            phase="moved", mig=True, configuring=False,
            instances=["running", "created", "running", "running"],
            procs=[[200], [], [200], [100]], elapsed=600,
            label="Remedy one: the operator moves the hot job to its own GPU",
            description=L(
                novice=(
                    "No customer can fix this from inside their own part, "
                    "and there is no setting that gives one part its own "
                    "electricity limit. The person who runs the card can "
                    "move the heavy job to another card. Here the second "
                    "row is left empty. The other three go back to 200, 200 "
                    "and 100 units, exactly what they had before, and the "
                    "card draws 526 watts. The price is a second card for "
                    "the heavy job, and an idle part on this one."
                ),
                plain=(
                    "Neither neighbour nor the hot tenant can fix this from "
                    "inside an instance, and there is no per-instance power "
                    "limit to set. The operator moves the hot job to another "
                    "GPU. Instances 1, 3 and 4 return to 200, 200 and 100 "
                    "units, and this GPU draws 526 W. The cost is a second "
                    "GPU and an instance left empty here."
                ),
                standard=(
                    "A remedy only the operator can apply: the hot job "
                    "moves to a GPU of its own (not drawn). With instance 2 "
                    "idle the clock returns to 1, instances 1, 3 and 4 "
                    "deliver 200, 200 and 100 as on the first step, "
                    "neighboursDisturbed is 0 and the GPU draws 526 W. No "
                    "NVIDIA page read for this twin documents a power limit "
                    "for one instance, so there is nothing to set on this "
                    "GPU instead. The price is another GPU, and two SM "
                    "slices idle here."
                ),
                technical=(
                    "Hot workload rescheduled to another GPU. GI 2 idle; "
                    "factor 1; 200/-/200/100 restored exactly; 526 W; "
                    "disturbed 0. No per-GI power limit is documented in "
                    "the pages read. Cost: a second GPU."
                ),
                expert="Hot job moved off: factor 1, neighbours restored exactly, 526 W.",
            ),
        ),
        dict(
            phase="derated", mig=True, configuring=False,
            instances=["running"] * 4,
            procs=[[175], [175], [175], [87.5]],
            intensity=HOT_INTENSITY, elapsed=900,
            label="Remedy two: a lower guaranteed rate that fits under the cap",
            description=L(
                novice=(
                    "The other choice is to keep all four jobs on the card "
                    "and promise each customer less: seven eighths of their "
                    "part, so 175, 175, 175 and 87.5 units. Planned that "
                    "way, the card draws exactly 700 watts with the heavy "
                    "job running, and nobody gets less than they were "
                    "promised. The counter reads 0 because nobody asks for "
                    "more than they get, not because a wall was added. If a "
                    "job became heavier still, the card would slow again."
                ),
                plain=(
                    "The other remedy keeps the four together. The operator "
                    "guarantees each instance seven eighths of its size: "
                    "175, 175, 175 and 87.5 units. With the hot kernel "
                    "included, that draws exactly 700 W, so the clock stays "
                    "at full and everyone gets what was promised. Neighbours "
                    "disturbed is 0 because nobody asks for more. The "
                    "guarantee holds only for the kernels it was sized for."
                ),
                standard=(
                    "The second remedy: the operator accepts a lower "
                    "guaranteed rate. Each tenant plans for seven eighths "
                    "of its instance, 175, 175, 175 and 87.5 units. With "
                    "instance 2 still at intensity 1.5 the dynamic power is "
                    "exactly 610 W, the clock factor is 1, the GPU draws "
                    "700 W and every demand is met. neighboursDisturbed is "
                    "0 because the demands shrank; nothing new isolates the "
                    "tenants. A heavier kernel than the rate was sized for "
                    "would pull the clock down again."
                ),
                technical=(
                    "Planned demand 175/175/175/87.5 at intensities "
                    "1/1.5/1/1: dynamic 610 W exactly, factor 1, 700 W. All "
                    "met, disturbed 0 by construction of the rate, not by "
                    "isolation. Holds only for the assumed intensity."
                ),
                expert="Rate cut to 7/8: 175/175/175/87.5 fits 700 W exactly. A hotter kernel breaks it.",
            ),
        ),
    ]


def simulate_shared_power_cap() -> list[PowerState]:
    """The shared-power-cap scenario as pure data."""
    return run_script(_power_script(), power=True)
