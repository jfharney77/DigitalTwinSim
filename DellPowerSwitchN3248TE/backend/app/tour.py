"""The N3248TE-ON's tour: what the last cable is for, and what being one costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-cable-that-seems-to-do-nothing"
_ALL = [f"switch-{i}" for i in range(1, 9)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past eight switches in a cabinet, to find out why somebody would plug in a cable that seems to do nothing.",
            standard="Seven stops at a pile of N3248TE-ON switches, up to the fault that nobody notices.", expert="N3248TE-ON stacking: chain against ring."),
    beats=[
        beat("eight-boxes", "Eight switches in a cabinet", "Eight boxes, eight names", [*_ALL, "sockets"], dict(
            novice="These eight boxes are network switches, seen from behind. Every computer in the office is plugged into one of them. The grid on the right shows the sockets at the "
                   "desks, one row for each switch.",
            standard="Eight N3248TE-ON switches with 48 ports each, and the 384 sockets they serve, one row to a switch.", expert="8 × N3248TE-ON, 384 access ports."), ms=20_000),
        beat("made-one", "Seven cables, one boss", "Seven cables make them one", [*_ALL, "plate-1"], dict(
            novice="Seven short cables join them, each to the next. Now they act as one switch. Switch 1 is the boss, and one address reaches all of them.",
            standard="Seven cables make a chain. Switch 1 is in charge, switch 8 stands ready, and there is one address.", expert="Daisy chain, master 1, standby 8, one IP."), whole=True),
        beat("cut-in-two", "One cable breaks, and there are two bosses", "A cable in the middle fails", ["switch-5", "switch-6", "plate-1", "plate-2"], dict(
            novice="The cable between switch 5 and 6 breaks. The lower three can't reach the boss and choose their own, in blue. Look at the plates on the right: both show the "
                   "same address. That is a quarrel nobody can settle from a desk.",
            standard="A cut between 5 and 6 leaves pieces of five and three. The three make their own boss, and both use one address.", expert="5 + 3 split, dual master, duplicate IP."),
             whole=True, ms=26_000),
        beat("one-more-cable", "One more cable", "A new cable, and the eighth one too", ["eighth-cable", "switch-1", "switch-8"], dict(
            novice="The cable is replaced, and somebody adds an eighth, the long green one on the left. It runs from the last switch back to the first. Watch the desks: nothing "
                   "changes there.",
            standard="The pile is whole again, and an eighth cable joins switch 8 back to switch 1. At the desks nothing is different.", expert="Ring closed. No visible effect."), whole=True,
             question=question(L, dict(novice="Eight switches are joined by seven cables and work well. What does the eighth cable bring?",
                                       standard="Seven cables join eight switches and all is well. What does an eighth add?", expert="What does the ring-closing link add?"),
                               [(dict(novice="More speed at the desks, because there is one more road", standard="More speed at the desks", expert="Access bandwidth"), False),
                                (dict(novice="More sockets, because one more cable can carry them", standard="More sockets", expert="Port count"), False),
                                (dict(novice="Nothing at all, until one of the others breaks", standard="Nothing, until another one fails", expert="Nothing until a link fails"), True)],
                               dict(novice="A desk is no faster and no socket is added. The cable is a second way round, for the day another one breaks.",
                                    standard="Desk ports stay at 1 Gb/s and there are still 384. The eighth is a second way round.", expert="Redundancy only at the access edge."))),
        beat(SIGNATURE_STEP_ID, "The same fault, and nobody notices", "The same cable fails again", [*_ALL, "eighth-cable"], dict(
            novice="The same cable breaks again, between 5 and 6. This time all eight stay yellow. Switch 6 can't go up through switch 5, so it goes down, through 7 and 8, and up the "
                   "green cable to the boss. There is one boss, one address, and every socket works. The cable that seemed to do nothing has just saved the morning.",
            standard="The same cut as before, and all eight are still under one boss. The lower three reach it through the eighth cable. A ring with one cut is a chain, and a chain "
                     "is in one piece. Without the eighth cable this fault made two bosses.",
            expert="Ring minus one link is a chain of 8: one master, zero split. Same fault, no event."), whole=True, ms=38_000),
        beat("the-boss-dies", "When the boss dies", "The boss itself fails", ["switch-1", "switch-8", "plate-2"], dict(
            novice="Now the boss itself fails. Switch 8 stood ready and takes over, address and all. The old boss is gone, so nobody argues. Only the desks on the dead box are cut "
                   "off.",
            standard="Switch 1 fails and switch 8 takes over the other seven with the same address. Only the 48 sockets on switch 1 are out.", expert="Standby takes over, 7 of 8 up."), whole=True),
        beat("the-price-of-being-one", "The price of being one", "New software, and all restart together", [*_ALL, "software", "sockets"], dict(
            novice="This is what it costs. New software goes in once, and then all eight restart at the same moment. For some minutes the whole office has no network. No cable helps "
                   "against that. If you never have a quiet hour, don't put everything into one pile.",
            standard="One upload, then one restart for all eight, and 384 sockets are out for minutes. That was read for an older series, so ask Dell about this one. Try "
                     "other faults under the map on the first page.",
            expert="Stack-wide reload: 384 ports down. If there is no window, use several stacks or an MLAG pair."), whole=True, ms=28_000),
    ],
)
