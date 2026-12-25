"""The R660's tour: five shared beats round 700 watts in one rack unit."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "seven-hundred-watts-in-one-u"
_FANS = [f"fan-{i}" for i in range(4)]

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "boss", "ocp", "lom", "rear-io"),
    intro=L(novice="A short walk through a thin server as it works harder and harder, watching where the electricity goes.",
            standard="A walk through the R660 as it is loaded, following every watt.", expert="R660 walk-through under load; per-part power."),
    sources=ANATOMY.sources,
    setup=dict(
        id="the-fans-speed-up", title="Half load, and the fans have noticed", at="Half load", regions=["cpu1", "cpu2", *_FANS],
        script=dict(
            novice="The server has real work now. The processors are warmer and the fans have gone from about a third of their top speed to just over half. In a "
                   "moment we will ask for everything the server has.",
            standard="At half load the fans have risen from 30% to 55% of full speed. Next, both processors go to their limit.",
            expert="Half load, fans 55%. Next: full TDP on both sockets."),
        question=question(L, dict(novice="From idle to flat out, which line of the ledger grows the most times over?",
                                  standard="From idle to full load, which row grows by the largest factor?", expert="Largest growth factor, idle to full?"),
            [(dict(novice="The two processors, because they do the work", standard="The processors", expert="CPUs"), False),
             (dict(novice="The memory, because there are thirty-two sticks", standard="The memory", expert="DIMMs"), False),
             (dict(novice="The fans, because moving air faster gets expensive quickly", standard="The fans", expert="Fans"), True)],
            dict(novice="The processors use the most power, but they only grow about six times. The fans started at almost nothing. Three times the speed takes "
                        "about twenty-seven times the power.",
                 standard="The processors are the largest row but grow about sixfold. Fan power follows the cube of speed, so tripling the speed costs about "
                          "27 times the power.",
                 expert="CPUs about 6×; fans about 27× (cube law)."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Seven hundred watts in one shelf", at="Both processors flat out", regions=["cpu1", "cpu2", "shroud", *_FANS],
        script=dict(
            novice="Both processors are flat out. Together they make seven hundred watts of heat, about what a small electric heater gives on its low setting, in "
                   "a box four and a half centimetres tall. The metal fins cannot blow. All they can do is hold the heat out for the air to take, so the eight "
                   "small fans have to push very hard. They are now using more electricity than all ten drives. The R760 takes the same two processors and has "
                   "twice the height to do this in, which is the main thing its extra shelf buys.",
            standard="Two sockets at 350 W put 700 W of heat into a single rack unit. The heat sinks are passive, so the eight small fans behind the drives have to "
                     "supply all the air through an opening 1U high. At 90% speed they draw more than the ten drives do. The R760 cools the same processors "
                     "through twice the opening with larger, slower fans.",
            expert="2 × 350 W in 1U, passive sinks. Fans at 90% exceed the drives' row. The R760 has twice the frontal area for the same TDP.")),
    closing=dict(
        novice="One power supply has been pulled and the other is carrying everything. The ledger still adds up, to the last watt.",
        standard="One supply is out and the other carries the whole load. The ledger still closes, and it is the number a supply has to be chosen for.",
        expert="N+0 on one PSU; the ledger closes under its rating."))
