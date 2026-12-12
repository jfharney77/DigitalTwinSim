"""The equations the graded labs test, and the default scenario.

Pure data, like the engine: no FastAPI, no IO. The slice counts and the
placements quoted here are the anatomy's own tables (NVIDIA's profile table
and placement listing); ``tests/test_labs.py`` checks each against them.
"""

from __future__ import annotations

from .leveling import L
from .models import Explain, Scenario

#: The happy path's own partition and its running-phase demand.
DEFAULT_SCENARIO = Scenario()

EXPLAINS: list[Explain] = [
    Explain(
        id="work-rate",
        title="Delivered work",
        equation="work = units delivered per unit time, summed over the instances",
        explanation=L(
            standard=(
                "One unit is one hundredth of an SM slice of work per unit "
                "time, so the whole GPU in MIG mode can deliver 700. The "
                "work a partition does is what its instances deliver "
                "together once every tenant that can run is running. A "
                "GPU with no demand delivers nothing. The demands are "
                "illustrative."
            ),
            novice=(
                "Work is counted in small units. One piece of the chip's "
                "calculating power, used flat out, does 100 units, and "
                "the chip has seven such pieces, so it can do 700 at "
                "most. The work a setup does is the total its pieces "
                "deliver when every job that can run is running. If "
                "nobody asks for anything, the total is zero. The "
                "amounts the jobs ask for are made-up examples."
            ),
            expert="Units = 1/100 SM slice per unit time; 700 for the GPU. Sum over instances. Illustrative demand.",
        ),
    ),
    Explain(
        id="delivered",
        title="What one instance delivers",
        equation="delivered = min(demand, instance size);  size = SM slices × 100 units",
        explanation=L(
            standard=(
                "An instance delivers the smaller of what its tenant asks "
                "for and its own size. No term mentions another instance: "
                "a tenant asking for more than its slice is left short "
                "even when the slice next door is idle. Only a larger "
                "profile raises the limit."
            ),
            novice=(
                "Each piece of the chip can do only as much work as its "
                "size allows. If a job asks for less, it gets what it "
                "asks for. If it asks for more, it gets the piece's "
                "limit and the rest is not done, even if the piece next "
                "to it is sitting idle. The only way to give that job "
                "more is to give it a bigger piece."
            ),
            expert="min(demand, 100 × SM slices), per instance, independent of neighbours.",
        ),
    ),
    Explain(
        id="slice-ledger",
        title="The slice ledger",
        equation="SM slices allocated ≤ 7 and memory slices allocated ≤ 8",
        explanation=L(
            standard=(
                "In MIG mode an H100 has seven SM slices and eight memory "
                "slices. Each profile takes a fixed number of both, and "
                "the instances together cannot take more than the GPU "
                "has. A partition can run out of either one first."
            ),
            novice=(
                "The chip's calculating power comes in seven equal "
                "pieces and its memory in eight. Every kind of smaller "
                "GPU takes a set number of each. All the smaller GPUs "
                "together cannot take more than the chip has, and you "
                "can run out of calculating pieces while memory is left "
                "over, or the other way round."
            ),
            expert="7 SM slices, 8 memory slices; each profile debits both. Either can bind.",
        ),
    ),
    Explain(
        id="placement",
        title="Where a profile may start",
        equation="2g.20gb starts at 0, 2 or 4 · 3g.40gb at 0 or 4 · 4g.40gb at 0",
        explanation=L(
            standard=(
                "A profile cannot be created anywhere. Each has a short "
                "list of memory-slice positions it may start at, so the "
                "order instances are created in decides whether they all "
                "fit. A large profile placed after small ones can find "
                "that none of its positions is still free."
            ),
            novice=(
                "The chip's memory is a row of eight slots, and each "
                "kind of smaller GPU is only allowed to begin at certain "
                "slots. Because of that, the order you create them in "
                "matters. Put small ones first in the wrong slots and a "
                "big one may have no allowed starting slot left, even "
                "though enough slots are empty in total."
            ),
            expert="Per-profile legal start positions; creation order decides feasibility.",
        ),
    ),
    Explain(
        id="memory-fit",
        title="Memory decides whether a tenant runs",
        equation="a tenant runs only if instance memory ≥ the memory it needs",
        explanation=L(
            standard=(
                "A profile fixes an instance's memory as well as its "
                "compute. A workload that needs more memory than its "
                "instance holds cannot start, however little compute it "
                "asks for. The tenant's memory need can therefore force "
                "a profile with more SM slices than its work will use."
            ),
            novice=(
                "Each smaller GPU comes with a set amount of memory as "
                "well as a set amount of calculating power. A job that "
                "needs more memory than its piece has cannot start, even "
                "if it needs very little calculating. So a job with a "
                "large memory need may have to be given a piece with far "
                "more calculating power than it will ever use."
            ),
            expert="Profile couples memory to SM slices. Need > instance memory: no start.",
        ),
    ),
    Explain(
        id="stranded",
        title="Idle capacity the walls strand",
        equation="stranded = min(total idle capacity, total unmet demand)",
        explanation=L(
            standard=(
                "Capacity is stranded when one instance is idle while "
                "another tenant is short. MIG cannot lend across the "
                "wall, so the smaller of the idle capacity and the unmet "
                "demand is work that the hardware could have done and "
                "did not. It is the price of the isolation."
            ),
            novice=(
                "Sometimes one piece of the chip has room to spare while "
                "a job in another piece is not getting all it asked for. "
                "The walls between pieces do not move, so the spare room "
                "cannot be lent. The stranded figure is the work the "
                "chip could have done and did not. It is what the walls "
                "cost, in return for keeping users out of each other's "
                "way."
            ),
            expert="min(Σ idle, Σ unmet): work the walls forbid. The cost of isolation.",
        ),
    ),
    Explain(
        id="repartition-break-even",
        title="Repartition or wait",
        equation="break-even time = work the drained tenants stop delivering, out and back × drain time ÷ gain",
        explanation=L(
            standard=(
                "A larger instance for the busy tenant delivers more work "
                "per unit time; that difference is the gain. Getting "
                "there stops every tenant whose instance changes for one "
                "drain time, and putting the old layout back stops them "
                "again. The change pays for itself only when the gain, "
                "earned for as long as the higher demand lasts, exceeds "
                "the work lost in both stops. The drain time is an "
                "estimate and decides the answer."
            ),
            novice=(
                "Changing how the chip is cut can give the busy user a "
                "bigger piece, and a bigger piece gets more work done "
                "each minute. That extra work is the gain. But a piece "
                "cannot be changed while someone is using it. Every user "
                "whose piece changes has to stop for a while, called the "
                "drain time, and they stop a second time when the old "
                "cut is put back afterwards. So the change is worth "
                "making only if the busy spell lasts long enough for the "
                "extra work to outweigh what was lost in the two stops. "
                "How long a stop takes is a guess, and the answer "
                "depends on it more than on anything else."
            ),
            expert="H* = (Σ drained delivered, out + back) · T_d ÷ Δdelivered. T_d is an estimate.",
        ),
    ),
]

EXPLAINS_BY_ID = {e.id: e for e in EXPLAINS}
