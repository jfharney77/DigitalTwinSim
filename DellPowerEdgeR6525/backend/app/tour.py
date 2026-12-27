"""The R6525's tour: five shared beats round borders that nobody built."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "one-socket-four-neighbourhoods"
_LIT = ["cpu1", "cpu2", "dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"]

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "boss", "ocp"),
    intro=L(novice="A short walk through a thin server with two very large processors, ending with borders being drawn inside them.",
            standard="A walk through the R6525, ending with each processor presented as four NUMA nodes.", expert="R6525 walk-through; ends at NPS4."),
    sources=ANATOMY.sources,
    setup=dict(
        id="one-neighbourhood-each", title="One processor, eight channels, one neighbourhood", at="One neighbourhood each", regions=_LIT,
        script=dict(
            novice="Each processor has eight memory channels, which are like eight doors to its memory. As it comes from the factory, all eight are shared by every core. In a moment "
                   "we will change a setting so that each processor is split into four quarters, and each quarter gets two doors of its own.",
            standard="By default each processor is one node with eight channels, shared by all its cores. A firmware setting can present it as four nodes of two channels each.",
            expert="NPS1: 8 channels per node. Next: NPS4."),
        question=question(L, dict(novice="Split each processor into four quarters. What happens to the total amount of memory traffic the server can carry?",
                                  standard="With four nodes per socket, what happens to the server's total memory bandwidth?", expert="NPS4: total bandwidth?"),
            [(dict(novice="It drops to a quarter of what it was", standard="It falls to a quarter", expert="÷ 4"), False), (dict(novice="It stays the same", standard="It does not change", expert="Unchanged"), True),
             (dict(novice="It becomes four times as much", standard="It rises fourfold", expert="× 4"), False)],
            dict(novice="There are still sixteen doors. The setting only decides which cores are told which doors are nearest.",
                 standard="The sixteen channels are all still there. Only their grouping, and what the operating system is told, has changed.", expert="Regrouping only; 16 channels."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Borders inside a processor", at="Four quarters", regions=_LIT,
        script=dict(
            novice="The server has restarted and now says it has eight neighbourhoods instead of two. No part was changed. Look at the ledger: eight lines of two channels, where there "
                   "were two lines of eight, and the total is still sixteen. What changed is honesty. These processors always had a near side and a far side, and now the operating "
                   "system can see it. A program cut into eight pieces can give each piece a home with its memory next door. One big program would just find more borders to "
                   "cross.",
            standard="Eight nodes of two channels where there were two of eight, and the total has not moved from sixteen. No hardware changed. The processor always had near and far memory; "
                     "the setting tells the operating system about it. Work that can be pinned in eight pieces gets the shortest trips the chip can offer. One wide program "
                     "loses easy access to seven eighths of the bandwidth.",
            expert="8 × 2 channels, 16 total. NPS4 exposes die topology: pinned ranks win, single wide processes lose.")),
    closing=dict(
        novice="Eight copies, eight homes, and nobody in anyone's way. For one big program we would put the setting back.",
        standard="Eight pinned copies fill all sixteen channels without crossing a border. For one wide program, the default is the better setting.",
        expert="8 pinned ranks, all local. Default to NPS1 unless measured."))
