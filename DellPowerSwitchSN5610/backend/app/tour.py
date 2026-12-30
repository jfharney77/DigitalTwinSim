"""The SN5610's tour: what one jammed port is lent, and how the loan is called in."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-tank-for-every-port"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a very fast switch, to see where data waits when too much of it arrives at once.",
            standard="Seven stops through the SN5610, up to the moment one jammed port borrows from all the others.", expert="SN5610: shared buffer under incast."),
    beats=[
        beat("the-whole-switch", "A switch, and three servers", "Power and air first", ["supplies", "fans"], dict(
            novice="This is a network switch, drawn as blocks. On the left are three servers that talk through it. The sockets are at the top, and at the top right are the fans "
                   "and power supplies that have just come on.",
            standard="The PowerSwitch SN5610, 2U tall. Three servers on the left, 64 cages at the top, fans and supplies at the top right.",
            expert="SN5610, 2U. PSUs and fans up."), ms=20_000),
        beat("one-store", "One store for all", "One chip, and one store inside it", ["cages", "chip", "buffer"], dict(
            novice="All sockets lead to one chip. In the chip there is a store of 160 megabytes, drawn as 160 small squares. Data waits there when its way out is busy. "
                   "No square belongs to any particular socket.",
            standard="64 cages, one chip, one buffer of 160 MB. Each square is 1 MB, and none is reserved for a port.", expert="Spectrum-4 with a 160 MB monolithic buffer."), whole=True),
        beat("no-jam", "In and out at the same speed", "Nothing is waiting", ["sender-1", "cages", "receiver", "buffer"], dict(
            novice="Server A sends to server C. The data leaves as fast as it comes in, and the store stays empty. In a moment server B will start sending to C as well. Then "
                   "twice as much arrives as can leave. The rule for such a port is simple: it may hold as much as is still free.",
            standard="One sender, one receiver, nothing waiting. Next, server B aims at the same port. A jammed port may hold as much as is left free at that moment.",
            expert="1:1, queue empty. Next: 2:1 incast, α = 1."), whole=True, ms=26_000,
             question=question(L, dict(novice="One port jams. It may hold as much as is still free, out of 160 megabytes. How much will it hold in the end?",
                                       standard="One port jams and may hold as much as is left free, out of 160 MB. How much does it hold?", expert="One hot port, α = 1, 160 MB: Q?"),
                               [(dict(novice="2.5 megabytes, its fair part when 64 ports share", standard="2.5 MB, its 64th", expert="B/64: 2.5 MB"), False),
                                (dict(novice="80 megabytes, because then as much is free as it holds", standard="80 MB, half of it", expert="B/2: 80 MB"), True),
                                (dict(novice="All 160 megabytes, because nobody else needs any", standard="160 MB, all of it", expert="B: 160 MB"), False)],
                               dict(novice="As it fills, less is free. At 80 megabytes held, 80 are free, and there it has to stop.",
                                    standard="What it holds and what is free meet at 80 MB. The other half stays ready for the next port that jams.", expert="Q = B − Q, so Q = B/2."))),
        beat(SIGNATURE_STEP_ID, "One port, half the store", "One port jams on its own", ["cages", "buffer", "walled-first"], dict(
            novice="One yellow socket, and eighty yellow squares. This single port has been lent half of the store, although 63 others are there too. They don't need it "
                   "now. On the right is the same store with a wall down the middle. There the same port gets only forty. The loan covers eight tenths of a thousandth "
                   "of a second, and nothing is lost in that time.",
            standard="One jammed port holds 80 MB. A fair 64th would be 2.5, and a buffer with a wall would give it 40. It can ride out a pile-up of 0.8 ms at full speed without "
                     "losing anything, because the other 63 ports aren't using the space.",
            expert="n = 1: 80 MB against 2.5 static and 40 split. 0.8 ms of 800G excess absorbed."), whole=True, ms=38_000),
        beat("loan-halved", "Two more, and the loan is halved", "Two more ports jam", ["cages", "buffer", "walled"], dict(
            novice="Two more ports jam, in blue. All three now get forty megabytes. The first port gave up half of its loan without doing anything wrong. The store with the wall "
                   "gives it forty as well, so now they are level.",
            standard="With three jammed, each holds 40 MB. The first port has lost half of its share, and the walled buffer has caught up.", expert="n = 3: 40 each, break-even."), whole=True),
        beat("the-price-of-one-store", "When the wall would be better", "Seven ports are jammed", ["buffer", "walled", "time-left"], dict(
            novice="This is the price. Seven ports are jammed, and the first is down to twenty megabytes, full in two tenths of a thousandth of a second. Behind a wall it would "
                   "still have forty, because the crowd would be on the other side.",
            standard="At seven jammed ports the first holds 20 MB and lasts 0.2 ms. A wall would have kept 40 for it. If your ports jam in chorus, don't count on the buffer. "
                     "Slow the senders.",
            expert="n = 7: 20 MB, 0.2 ms, half the split-buffer share. Wide incast needs ECN and PFC."), whole=True, ms=28_000),
        beat("loan-returned", "And back again", "Six clear, and the loan is back", ["cages", "buffer"], dict(
            novice="Six ports clear, and the first one has its eighty megabytes back. Nobody typed anything. Under the map on the first page you can choose how many ports jam and "
                   "how generous the switch is.",
            standard="Six ports clear and the share is back at 80 MB, with no setting changed. Try your own number of jammed ports under the map on the first page.",
            expert="n = 1 again, 80 MB. The planner covers n, α and the split."), whole=True),
    ],
)
