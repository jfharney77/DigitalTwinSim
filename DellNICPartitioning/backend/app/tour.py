"""The tour: four lanes on the way out, and a guest that comes in."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-gate-on-the-way-in"
_GATES = [f"gate-{i}" for i in range(1, 5)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along one network cable, to see what a rule at one end can do, and what it can't.", standard="Seven stops on one 10 Gb/s port: four partitions, a guest that leaves, and a guest that comes in.",
            expert="NPAR shaping, outbound and inbound."),
    beats=[
        beat("one-cable", "One cable for everything", "One cable, and four that want to use it", ["move", "disks", "guests", "care"], dict(
            novice="On the left are four things that one server does over its network cable. Three are small. The first one, moving a whole guest computer to another server, takes everything it can get.",
            standard="Four kinds of traffic on the left, one cable in the middle. Three of them want 1 Gb/s each. The move of a guest takes whatever it gets.", expert="Four traffic classes on one 10 GbE port."), ms=18_000),
        beat("four-cards-in-one", "One card that pretends to be four", "The card can pretend to be four", _GATES, dict(
            novice="The network card can tell the server that it is four cards. Each of them has a share that it can always count on, and a limit that it can't pass.",
            standard="The card shows itself as four partitions, each with a guaranteed share and an upper limit.", expert="Four PCI functions, min and max per function."), whole=True, ms=18_000),
        beat("without-a-rule", "Without a rule", "Undivided, and a guest moves away", ["move", "disks", "road-out"], dict(
            novice="This is the server before anybody has divided anything. The guest that leaves fills nine tenths of the road in yellow. The disks, in orange, get a third of what they need.",
            standard="Undivided, the move takes 9 of the 10 Gb/s, and the disks get a third of what they need.", expert="Undivided: 9 / 1 / 0."), whole=True, ms=20_000),
        beat("too-strict", "Too strict, and then right", "A quarter for sure, and no upper limit", [*_GATES, "road-out"], dict(
            novice="If nobody may pass a quarter, the move crawls while half the road is empty. So each gets a quarter for sure and no upper limit. Now the three small ones have all they want, and the move takes the rest.",
            standard="Held to 25%, the move would leave 4.5 Gb/s unused. With the guarantee and no upper limit, the others have what they want and the move takes the remaining 7.", expert="Max 100, min 25: 7 / 3 / 0."),
             whole=True, ms=22_000),
        beat("all-at-once", "Even on a bad day", "All four want everything", ["move", "disks", "road-out"], dict(
            novice="Even when all four want everything, each has its quarter. Every server in the room gets these settings, and everybody is pleased. Then somebody moves a guest to a server, and its disks get slow.",
            standard="With all four at full demand each keeps its 2.5 Gb/s. The same settings go on every server. Then a guest is moved from server A to server B, and B's disks get slow.", expert="2.5 each under contention. Next: migration A to B."),
             whole=True, ms=28_000,
             question=question(L, dict(novice="The same rules are set on both servers. A guest moves from server A to server B, and B's disks get slow. Where can that be put right?",
                                       standard="The shares are set on both servers. A guest moves from A to B, and B's disks get slow. Where can that be put right?", expert="vMotion A to B starves B's storage. Where is the fix?"),
                               [(dict(novice="On B's card, with a larger share for the disks", standard="On B's card, by a larger share for B's disks", expert="Raise min TX on B"), False),
                                (dict(novice="At the switch in between, or with a limit on A's card", standard="At the switch, or by a limit on A's card", expert="Switch egress, or max TX on A"), True),
                                (dict(novice="On B's card, with a second partition for the disks", standard="On B's card, by one more partition for the disks", expert="Another partition on B"), False)],
                               dict(novice="Something that arrives has already been sent. Only whoever sends it, or the switch in between, can hold it back.", standard="B's card can hold back only what B sends. What arrives was let go by A or by the "
                                    "switch.", expert="RX can only be shaped upstream."))),
        beat(SIGNATURE_STEP_ID, "No gate on the way in", "The same rules, and a guest comes in", ["road-in", "switch-out", *_GATES, "disks"], dict(
            novice="Look at the lower half of the cable. The guest comes from the right and fills the road before it ever reaches our four gates. They are all still set, and they have nothing to say, because they are gates for leaving. "
                   "The disks are orange again, with a third of what they need. Compare it with the first day, when there were no rules at all. The numbers are the same.",
            standard="The guest arrives on the lower side of the cable. That side begins at the switch, and nobody has set a rule there. Our four partitions are still set and have no say. The result is the one without any partition: 9 Gb/s "
                     "for the move, 1 for the others, and a third of what they need for the disks.",
            expert="Inbound: NPAR inert, 9 / 1 / 0, identical to the undivided port."), whole=True, ms=40_000),
        beat("at-the-switch", "The gate that helps, and its price", "A gate at the other end", ["switch-out", "road-in", "disks"], dict(
            novice="A rule at the switch helps: a move may have half the cable, and the disks get what they need. But it is another device, and often another person's. And two squares stay dark while the move waits. So use partitions for what "
                   "your server sends, and talk to the network people about what it receives.",
            standard="A limit of 50% at the switch gives the disks their 1 Gb/s. It costs 2 Gb/s of unused cable and a talk with the people who run the switch. A limit on every sending server works too. Partitions alone are enough only where "
                     "nothing large ever comes in.",
            expert="Egress cap at the ToR: 5 / 3 / 2. Or cap max TX on every host."), whole=True, ms=28_000),
    ],
)
