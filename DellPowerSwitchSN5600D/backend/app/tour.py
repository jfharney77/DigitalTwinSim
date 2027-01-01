"""The SN5600D's tour: two dead supplies on each side, and then the bar."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-of-its-own"

_BARRED = ["barred-1", "barred-2", "barred-3", "barred-4"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past eight network switches, four of which came without a power supply.",
            standard="Six stops between two racks, to see what a switch gains and loses when it has no supply of its own.", expert="SN5600 against SN5600D: PSU redundancy against bus bar."),
    beats=[
        beat("two-racks", "Two racks, one kind of switch", "The same switch, twice", ["corded-1", "barred-1"], dict(
            novice="Here are eight network switches, four in each rack. They do the same work at the same speed. The ones on the right are five kilograms lighter, because something was left out.",
            standard="Four SN5600s on the left and four SN5600Ds on the right: the same 64 cages and the same speed, at 23.5 and 18.5 kilograms.",
            expert="SN5600 left, SN5600D right. Same switch, 5 kg apart."), ms=20_000),
        beat("supplies-or-a-bar", "Eight small supplies, or six big ones", "Where the power comes from", ["supply-1a", "supply-1b", "shelf", "bus-bar"], dict(
            novice="What was left out is the power supply. On the left every switch has two. On the right one shelf with six big supplies feeds a metal bar, and everything in the rack hangs "
                   "on that bar, servers too.",
            standard="On the left, two supplies in every switch. On the right, none: a shelf of six feeds a bar at 48 volts, and the switches share it with the rest of the rack.",
            expert="1+1 per box against a six-PSU shelf on a 48 V bar."), whole=True),
        beat("one-dies", "One supply dies", "A supply of its own dies", ["supply-1a", "supply-1b", "corded-1"], dict(
            novice="The orange block is a dead supply. The other one in the same switch does the work of both. That's what the second one is for.",
            standard="One supply fails in the first switch, and its partner carries the load. Nothing is dark.",
            expert="PSU 1A lost, 1B at full load."), ms=18_000),
        beat("two-die", "Two die, and one switch is dark", "The second one dies too", ["supply-1a", "supply-1b", "corded-1", "corded-2"], dict(
            novice="The second one dies before the new part comes, and that switch goes dark. The six healthy supplies in the other three switches can't help, because each belongs to its own box. "
                   "Now the same bad luck is on its way to the rack on the right.",
            standard="With both gone, one switch is dark. Six good supplies stand in the boxes below it and can't be lent. Next, two supplies fail on the right.",
            expert="Switch 1 dark; the other six PSUs are not shareable. Next: two shelf PSUs."), whole=True, ms=26_000,
             question=question(L, dict(novice="Two of the six supplies in the shelf die. Everything on the bar needs four. How many switches on the right go dark?",
                                       standard="The shelf loses two of its six supplies, and the rack needs four. How many SN5600Ds go dark?", expert="Shelf at 4 of 6, N = 4: how many switches drop?"),
                               [(dict(novice="Two, one for each supply that died", standard="Two of them", expert="2"), False),
                                (dict(novice="All four, because they all hang on the same shelf", standard="All four", expert="All 4"), False),
                                (dict(novice="None, because the other four supplies take over for everybody", standard="None of them", expert="0"), True)],
                               dict(novice="In the shelf every supply can stand in for every other one, so the two spare ones cover for the two that died.",
                                    standard="The shelf's spares serve everything on the bar. Four supplies give 22 kW, and the bar needs 21.76.", expert="22 kW available, 21.76 kW needed."))),
        beat(SIGNATURE_STEP_ID, "Nothing of its own to lose", "Two supplies die in the shelf", ["shelf", "bus-bar", *_BARRED], dict(
            novice="Two orange squares in the shelf, and four switches that run as if nothing had happened. On the left, two dead supplies in the wrong place put out a switch. Here it doesn't matter "
                   "which two die, because the switches own none of them. A switch with no supply of its own has no supply that can break.",
            standard="Two supplies are dead and nothing is dark. On the left the spares are locked up in pairs; in the shelf they serve everybody. The switch has two parts fewer to fail, and doesn't "
                     "even learn that others did.",
            expert="Pooled spares: any two of six may go. The switch has no PSU to lose and sees a steady 48 V."), whole=True, ms=36_000),
        beat("the-bar-goes", "And the price", "The bar itself goes off", ["bus-bar", *_BARRED], dict(
            novice="Then the bar is switched off, to repair something else in the rack. All four go dark in one moment, and there is no cord to plug in anywhere else. On the left everything runs. "
                   "So buy this switch only for a rack that has the bar, and never put two switches that should cover for each other on the same one.",
            standard="One act, four dark switches, and no second feed to move to. The corded four don't notice. Put a pair that covers for each other on two bars. In a rack without a bar this switch "
                     "can't be used at all. Break more supplies under the map on the first page.",
            expert="Bar down: four dark, no alternate feed. Split redundant pairs across bars."), whole=True, ms=28_000),
    ],
)
