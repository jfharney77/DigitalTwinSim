"""Failure scenario: a memory fault on a module that has no slots.

The happy path (``engine.simulate()``) already ends with a memory fault and
a module swap, told in two steps. This scenario is that fault on its own,
in a rack that is already full, and it plays the part the happy path only
mentions in prose: what NVIDIA's datasheet says happens first.

Step 0 is the full rack, 33 nodes at load. A memory device fails and the
module's own provisioning takes it out of use, which is NVIDIA's documented
claim: nothing is serviced and nothing leaves the node. Then a second fault
arrives that the module cannot absorb. The node is drained, the whole
module is exchanged, and the rack returns to 33.

Every number comes from the same model as the happy path
(``engine._state``); this module authors only each step's power state and
the prose.

What is sourced and what is not:

* the memory is LPDDR5X with ECC, co-packaged with the processors, and the
  module has no memory slot (NVIDIA product page and architecture post);
* "The co-packaged memory employs a novel provisioning and error-detection
  technique, which eliminates the need to service or replace failed memory
  in the field" (NVIDIA datasheet, October 2023, read from an Internet
  Archive capture of a reseller's mirror). The ``absorbed`` step plays that
  sentence as written;
* NVIDIA does not describe a fault its provisioning cannot absorb, and
  publishes no field-replacement procedure in the sources read. The
  ``drained`` and ``swap`` steps are this twin's reading of the hardware:
  with no slot, the smallest exchangeable unit holding the memory is the
  module;
* the fault timing, the 120 minutes and the DIMM node's 20 minutes are
  illustrative. No failure rate is quoted, because none was read.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    DIMM_SWAP_MINUTES,
    FANS,
    MODULE,
    MODULE_SWAP_MINUTES,
    PSUS,
    RACK,
    RISERS,
    _state,
)
from .leveling import L
from .models import ScenarioInfo, SourceLink, WattsState

DEFAULT_SCENARIO_ID = "fill-the-rack"
SCENARIO_ID = "memory-fault-on-module"

PHASE_ORDER = ["serving", "absorbed", "drained", "swap", "restored"]


def _source(fragment: str) -> SourceLink:
    """One of the map's own sources, by a piece of its URL, so the scenario
    cites nothing the twin has not already read."""
    return next(s for s in ANATOMY.sources if fragment in s.url)


HAPPY = ScenarioInfo(
    id=DEFAULT_SCENARIO_ID,
    name="Memory on the module",
    summary=(
        "A rack is filled with Grace nodes to its 20,000 W budget. Then, as "
        "a what-if, one node's memory fails and the whole module is "
        "replaced; NVIDIA's datasheet says that repair should not be needed."
    ),
    hero_metric="DIMM slots",
    holds="Cores plus memory plus the rest equal the node's watts on every step.",
    basis=(
        "The 16 W per processor and the one-fifth ratio are NVIDIA's. The "
        "rack budget, the other watts and the service times are "
        "illustrative. The memory fault and the module swap are this twin's "
        "what-if, not a reported event: NVIDIA's datasheet says the memory's "
        "provisioning and error detection remove the need to service or "
        "replace failed memory in the field."
    ),
    sources=[
        _source("nvidia.com/en-us/data-center/grace-cpu-superchip"),
        _source("NVIDIA_Grace_CPU_Superchip_Datasheet"),
    ],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A memory fault on the module",
    summary=(
        "In a full rack, one memory device fails and the module works "
        "around it, as NVIDIA's datasheet says. A second fault is one it "
        "cannot work around, and the whole module is exchanged: 480 GB and "
        "144 cores for one bad device."
    ),
    hero_metric="cores replaced with the memory",
    holds=(
        "The replaced unit is the whole module, never a part of it. The "
        "rack still fits 33 nodes in 20,000 W on every step, and it never "
        "draws more than the budget."
    ),
    basis=(
        "Documented by NVIDIA: the memory is co-packaged LPDDR5X with ECC, "
        "there is no memory slot, and the datasheet says its provisioning "
        "and error detection remove the need to service failed memory in "
        "the field. This twin's reading: a fault the module cannot absorb, "
        "and the module swap that follows. NVIDIA describes neither. The "
        "timings are illustrative."
    ),
    sources=[
        _source("NVIDIA_Grace_CPU_Superchip_Datasheet"),
        _source("grace-cpu-superchip-architecture-in-depth"),
    ],
)

SCENARIOS = [HAPPY, SCENARIO]


def simulate_memory_fault() -> list[WattsState]:
    """One memory fault absorbed, one not, in a full rack, as pure data."""
    node = ["drive-bay", *FANS, *MODULE, *PSUS, *RISERS, "nic", "bmc"]
    everything = [*node, *RACK]
    return [
        _state(
            step=0,
            phase="serving",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            label="A full rack: 33 nodes at load inside 20,000 W",
            description=L(
                novice=(
                    "This story starts with the rack already full and "
                    "working. There are 33 servers in it. Each one draws "
                    "600 watts when busy, so together they draw 19,800 "
                    "watts, just under the 20,000 the rack is allowed. "
                    "Every server has two processors and 480 gigabytes of "
                    "memory, and the memory is not on sticks you can pull "
                    "out. It is fixed to the same small board as the "
                    "processors. That saves power, and it is why 33 "
                    "servers fit here where 27 would otherwise. This "
                    "story is about what that choice costs on the day a "
                    "memory chip breaks."
                ),
                standard=(
                    "The rack as the main trace fills it: 33 nodes at "
                    "full load, 33 x 600 = 19,800 W against a 20,000 W "
                    "budget, 200 W of headroom. Each node's ledger is "
                    "468 W of cores + 32 W of memory + 100 W for the "
                    "rest. The memory is 480 GB of LPDDR5X co-packaged "
                    "with the two processors, so dimmSlots is 0. The "
                    "same budget would hold 27 nodes built with DIMMs. "
                    "Nothing has failed yet, and nothing has been "
                    "replaced."
                ),
                expert="33 nodes at load, 19,800 of 20,000 W. 0 DIMM slots. Nothing replaced.",
            ),
            active_regions=everything,
            elapsed_seconds=0,
        ),
        _state(
            step=1,
            phase="absorbed",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            label="A memory device fails and the module works around it",
            description=L(
                novice=(
                    "A memory chip in the first server starts to go bad. "
                    "Server memory checks its own work as it goes and "
                    "repairs small mistakes. NVIDIA says this memory "
                    "does more than that. Its datasheet says the module "
                    "is built with spare room and its own error "
                    "checking, so that failed memory does not need to be "
                    "serviced or replaced. This step shows that claim "
                    "working as written. The server keeps running. "
                    "Nobody opens it. All 33 servers are still busy and "
                    "the rack still draws 19,800 watts. The counters for "
                    "memory replaced and processors replaced both stay "
                    "at zero. A server with memory sticks would have a "
                    "technician booked by now."
                ),
                standard=(
                    "A memory device in the node in focus begins to "
                    "fail. Here the trace plays NVIDIA's own account. "
                    "Its datasheet says: \"The co-packaged memory "
                    "employs a novel provisioning and error-detection "
                    "technique, which eliminates the need to service or "
                    "replace failed memory in the field.\" So the module "
                    "detects the failing device and stops depending on "
                    "it, and the node stays at load. nodesOnline is "
                    "still 33, rackWatts still 19,800, and "
                    "memoryReplacedGb and coresReplacedWithMemory are "
                    "both 0. The same fault in the DIMM node would be a "
                    "service call for one DIMM. NVIDIA does not publish "
                    "how much spare capacity is provisioned or what the "
                    "node reports when it is used, so the twin shows no "
                    "number for either."
                ),
                expert="First fault absorbed by on-module provisioning (NVIDIA datasheet). 33 online. Nothing replaced.",
            ),
            active_regions=everything,
            elapsed_seconds=86_400,
        ),
        _state(
            step=2,
            phase="drained",
            power="standby",
            filled=True,
            measured=True,
            label="A fault the module cannot absorb: the node is drained",
            description=L(
                novice=(
                    "Later, the same server gets a memory fault that is "
                    "too big to work around. This part is not from "
                    "NVIDIA. NVIDIA does not say what happens when the "
                    "spare room runs out, so this page works it out "
                    "from how the hardware is built. The data in that "
                    "server can no longer be trusted. The administrator "
                    "moves its work to the other servers and shuts it "
                    "down to standby, where it draws 10 watts. Now 32 "
                    "servers are working and the rack draws 19,210 "
                    "watts. There is room in the power limit for the "
                    "missing server, and nothing to put there. The "
                    "limit still fits 33 servers. That sum has not "
                    "changed. What changed is that one of them is "
                    "broken."
                ),
                standard=(
                    "A later fault in the same node is uncorrectable and "
                    "beyond what the module can provision around. This "
                    "is the case NVIDIA's sentence does not cover, and "
                    "NVIDIA does not describe it. What follows is this "
                    "twin's reading. The operator drains the node and "
                    "powers it down to standby: nodesOnline falls to 32 "
                    "and rackWatts to 32 x 600 + 10 = 19,210, leaving "
                    "790 W of headroom that no other node can use. The "
                    "budget arithmetic has not moved. 20,000 W still "
                    "holds 33 nodes of 600 W, and still 27 of the DIMM "
                    "kind. The rack is short of a working node, not of "
                    "watts. The fault's timing is illustrative, and no "
                    "failure rate is quoted because none was read."
                ),
                expert="Second fault exceeds provisioning (twin's reading). Node to standby: 32 online, 19,210 W.",
            ),
            active_regions=[*PSUS, "bmc", *RACK],
            elapsed_seconds=172_800,
        ),
        _state(
            step=3,
            phase="swap",
            power="off",
            filled=True,
            measured=True,
            swapped=True,
            service_minutes=MODULE_SWAP_MINUTES,
            cf_service_minutes=DIMM_SWAP_MINUTES,
            label="The replaced unit is the whole module: 480 GB and 144 cores",
            description=L(
                novice=(
                    "A technician opens the server. On a server with "
                    "memory sticks the job is small: unclip the bad "
                    "stick, push in a new one. That replaces 24 "
                    "gigabytes and takes perhaps twenty minutes. Here "
                    "there is no stick. The memory chips are fixed to "
                    "the board that also holds both processors, so the "
                    "smallest part that can be changed is that whole "
                    "board. All 480 gigabytes of memory leave, and all "
                    "144 processor cores leave with them, though the "
                    "processors were working. This page allows two "
                    "hours for it. Both times are estimates made for "
                    "this page, and NVIDIA publishes no repair "
                    "procedure. While the server is open it draws "
                    "nothing, and the rack draws 19,200 watts with 32 "
                    "servers working."
                ),
                standard=(
                    "The node is powered off and opened. The memory "
                    "model is asked what must leave a node to cure one "
                    "failed memory device. With 0 slots it answers "
                    "everything on the module: memoryReplacedGb is 480 "
                    "and coresReplacedWithMemory is 144. Two working "
                    "processors go back with one bad device. With the "
                    "DIMM node's 20 slots the answer is 24 GB and no "
                    "cores. The trace allows 120 minutes for the module "
                    "and 20 for a DIMM, both illustrative, so the fault "
                    "costs 144 cores for 120 minutes where the DIMM "
                    "node loses them for 20. rackWatts is 32 x 600 = "
                    "19,200 and never exceeds the budget. The procedure "
                    "is this twin's reading of a module with no memory "
                    "slot. NVIDIA publishes none in the sources read, "
                    "and its datasheet says this step should not be "
                    "needed."
                ),
                expert="Module swap: 480 GB + 144 cores out, 120 min (illustrative). DIMM node: 24 GB, 0 cores, 20 min.",
            ),
            active_regions=RACK,
            elapsed_seconds=180_000,
            cycle_cost=6,
        ),
        _state(
            step=4,
            phase="restored",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            swapped=True,
            service_minutes=MODULE_SWAP_MINUTES,
            cf_service_minutes=DIMM_SWAP_MINUTES,
            label="Back to 33 nodes; the budget sum never changed",
            description=L(
                novice=(
                    "The server has a new board and is back at work. "
                    "The rack is at 33 servers and 19,800 watts again, "
                    "exactly where it began. Two faults happened in "
                    "this story. The first cost nothing, which is what "
                    "NVIDIA says its design is for. The second cost a "
                    "whole board: 480 gigabytes of memory and 144 "
                    "processor cores replaced because one memory chip "
                    "failed. Through all of it the power sum stayed the "
                    "same. The limit fits 33 of these servers and would "
                    "fit 27 of the other kind. A fault does not change "
                    "how many fit. It changes how many are working."
                ),
                standard=(
                    "The node is back at load: 33 nodes, 19,800 W, 200 W "
                    "of headroom, as at step 0. The counters that record "
                    "the repair keep their values: 480 GB and 144 cores "
                    "replaced for one failed device, against 24 GB and 0 "
                    "cores in the DIMM node. On every step of this "
                    "scenario nodesWithinBudget was 33 and the DIMM "
                    "node's was 27, because the budget arithmetic "
                    "depends on a node's full-load watts and a fault "
                    "does not change those. The saving and its price "
                    "are the same fact: with no slot there are 128 "
                    "fewer watts of memory per node, and no unit "
                    "smaller than the module to exchange."
                ),
                expert="33 online, 19,800 W. Replaced: 480 GB + 144 cores. Budget still fits 33 (DIMM: 27).",
            ),
            active_regions=everything,
            elapsed_seconds=180_300,
        ),
    ]
