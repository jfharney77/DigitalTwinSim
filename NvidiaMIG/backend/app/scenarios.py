"""Failure scenario: a memory error MIG cannot contain.

A second pure trace over the same map as ``engine.simulate()``. It does not
partition the GPU again: step 0 is the four tenants already running. Then
instance 2 logs an uncontained memory error. NVIDIA's triage guidance for
that case with MIG enabled is to drain the work on the other GPU instances,
wait for it to finish, and reset the GPU. So the three neighbours, which
did nothing wrong and whose slices are intact, stop as well. Four of four
tenants deliver nothing during the reset, the same count time-slicing
shows.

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

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import run_script
from .leveling import L
from .models import ScenarioInfo, SliceState, SourceLink

DEFAULT_SCENARIO_ID = "slice-and-fault"
SCENARIO_ID = "uncontained-memory-error"

PHASE_ORDER = ["serving", "uncontained", "reset", "restored"]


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

SCENARIOS = [HAPPY, SCENARIO]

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
