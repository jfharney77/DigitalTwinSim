"""The SN5400's tour: up to the messages that leave half the cables of its neighbour empty."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-other-number"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short comparison of two boxes that look equally fast, to find the number that tells them apart.",
            standard="Seven stops with two switches that have the same ports, up to the point where only one keeps them full.", expert="25.6 Tb/s twice, 33.3 against 10.2 Bpps."),
    beats=[
        beat("two-boxes", "Two boxes, equally fast on paper", "Two switches with the same ports", ["sn-ports", "z-ports"], dict(
            novice="These are two network switches, one above the other. Each has 64 fast cables, and each row of squares stands for eight of them. On paper they are equally fast.",
            standard="The SN5400 above, the Z9664F-ON below. Both have 64 ports of 400 Gb/s and the same 25.6 terabits a second.",
            expert="SN5400 over Z9664F-ON, 64 × 400G each."), ms=20_000),
        beat("reading-addresses", "Every packet has to be read", "The second number on the sheet", ["packet", "sn-chip", "z-chip"], dict(
            novice="Data travels in packets. On the left is a very small one, four bytes to a square. The chip in each switch has to read the address on every packet. One chip reads 33.3 billion a second, the other 10.2.",
            standard="Each chip has to look at every packet, large or small. That is the second number: 33.3 billion a second above, 10.2 below.",
            expert="Per-packet work: 33.3 against 10.2 Bpps."), whole=True),
        beat("large-packets", "With large packets, no difference", "Large packets: no difference", ["packet", "sn-ports", "z-ports", "sn-chip", "z-chip"], dict(
            novice="Large files travel in large packets, 1,500 bytes each. Few of them are needed to fill the cables, about two billion a second. Both switches do it without effort, and everything is green.",
            standard="At 1,500 bytes a packet, 2.1 billion a second fill all the cables. Both chips are nearly idle.",
            expert="1,500 bytes: 2.1 Bpps, both at line rate."), whole=True, ms=20_000),
        beat("short-messages", "Now with short messages", "Short messages on the SN5400", ["packet", "needed", "sn-ports", "sn-chip"], dict(
            novice="The packets are much smaller now, 128 bytes. So it takes many more of them to fill the same cables, 21.6 billion a second. The upper switch manages that. All its cables are still green.",
            standard="At 128 bytes it takes 21.6 billion packets a second. The SN5400 can look at 33.3 and stays full.",
            expert="128 bytes: 21.6 Bpps needed, 33.3 on hand."), whole=True, ms=28_000,
             question=question(L, dict(novice="The lower switch has the same 64 cables, and reads 10.2 billion packets a second. It gets the same short messages. How full are its cables?",
                                       standard="The Z9664F-ON gets the same messages of 128 bytes. How full does it keep its cables?", expert="Z9664F-ON at 128 bytes: share of line rate?"),
                               [(dict(novice="Full as well, because the cables are the same", standard="Full, the ports are the same", expert="100%, same ports"), False),
                                (dict(novice="A little less than half", standard="A little less than half full", expert="47%"), True),
                                (dict(novice="A little less than a third, because it reads less than a third as many packets", standard="A third, as 10.2 is a third of 33.3", expert="31%, by the Bpps ratio"), False)],
                               dict(novice="21.6 billion would fill the cables and it reads 10.2. That is 47 of every hundred.",
                                    standard="10.2 of the 21.6 billion that would fill the cables: 47%.", expert="10.2 / 21.6 = 47%."))),
        beat(SIGNATURE_STEP_ID, "The other number", "The same messages on the Z9664F-ON", ["z-ports", "z-chip", "packet"], dict(
            novice="The same messages, the same cables, and more than half of every row is dark. The orange block is full to the top: the chip is reading as fast as it can. Nothing is broken. The number on the front of the "
                   "box said how much the cables hold. The number that counts here is the other one, how many packets it can read.",
            standard="The lower chip is at its limit of 10.2 billion, and 13,523 of its 25,600 Gb/s stay empty with traffic waiting. Both switches have the same speed on the front page. What tells them apart is the other number, packets a "
                     "second, and it only shows when packets are small.",
            expert="Bpps-bound: 12.1 of 25.6 Tb/s at 128 bytes. Same Tb/s, different Bpps."), whole=True, ms=36_000),
        beat("its-own-limit", "The faster one has a limit too", "The smallest packets on the SN5400", ["sn-ports", "sn-chip", "packet"], dict(
            novice="The upper switch isn't without limits. With the smallest packets there are, 64 bytes, it reaches its own, and a piece of each row goes dark.",
            standard="With packets of 64 bytes the SN5400 stops at 87%. Its own limit lies at about 76 bytes.",
            expert="64 bytes: 87%. Crossover at 76."), whole=True, ms=20_000),
        beat("an-ordinary-day", "What most buyers will see", "An ordinary mixture: no difference again", ["packet", "sn-ports", "z-ports"], dict(
            novice="An ordinary mixture of packets, and both are green again. If you copy files or make backups, three times as many packets a second bring you nothing. So look first at what you send. Then look at the price.",
            standard="An ordinary mixture averages about 362 bytes, and both switches are full. For files, backups and models the larger number brings nothing. Find out your packet sizes before paying for it.",
            expert="IMIX: both at line rate. Buy Bpps only for small frames."), whole=True, ms=26_000),
    ],
)
