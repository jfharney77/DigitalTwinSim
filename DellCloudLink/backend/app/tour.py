"""CloudLink's tour: a thief gets nothing, and then it is your own machines that stand at the fence."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "asked-from-the-right-place"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past a lodge where computers have to ask for their key each morning.", standard="Seven stops at CloudLink, which hands out keys by asking where the call comes from.",
            expert="CloudLink: key release by source network."),
    beats=[
        beat("only-a-file", "A computer you can copy", "A machine that is only a file", ["machines", "storage"], dict(
            novice="Each square is a computer that exists only as a file. If somebody steals a real computer, there is a gap on the shelf. If somebody copies a file, nothing is missing. So these files "
                   "are scrambled.",
            standard="A hundred virtual machines, each a file on the storage below. A stolen server leaves a gap, a copied file does not. That is why their disks are encrypted.",
            expert="VMs are files; theft is a copy. Hence encryption."), ms=20_000),
        beat("the-lodge", "The lodge", "The key is kept in a lodge", ["fence", "check", "keys", "spare"], dict(
            novice="The key is kept apart from the file, by CloudLink. It has a list of places from which a call is welcome. On the map that is the fence around the machines. A second lodge stands in "
                   "another building.",
            standard="CloudLink keeps the keys and a list of approved networks. A second one in another place has the same keys. Remember that one, it will matter at the end.",
            expert="Keys and approved networks in CloudLink Center, plus an external peer."), whole=True),
        beat("no-one-gets-up", "A hundred calls at night", "Everyone starts again, from the right place", ["machines", "check", "keys"], dict(
            novice="All hundred computers start again at three in the morning. A hundred calls, a hundred keys, and everyone sleeps on.",
            standard="A hundred restarts, a hundred calls from the approved network, a hundred keys. Nobody is needed.", expert="100 auto-released keys."), whole=True, ms=18_000),
        beat("the-thief", "The thief gets noise", "A stolen copy in a cellar", ["cellar", "machines", "check"], dict(
            novice="Someone has carried off a copy and starts it at home. It calls, and nobody hears it. All the thief has is noise. So far the lodge has stopped a stranger. Now think of a move: the "
                   "company gives five of its own computers new addresses, and nobody mentions it.",
            standard="A stolen copy, started in a cellar, can't reach CloudLink and stays noise. So the rule works against strangers. Next, the company moves five of its own machines to a new network, "
                     "and nobody tells CloudLink.",
            expert="Off-net copy: no key. Next: five legitimate VMs re-addressed, list not updated."), whole=True, ms=28_000,
             question=question(L, dict(novice="Five of the company's own computers start with new addresses. What happens to them?", standard="Your own machine starts from a network that is not on the list. "
                                       "What happens?", expert="Legitimate VM, unapproved subnet: outcome?"),
                               [(dict(novice="They start, because CloudLink has known them for years", standard="It starts, since it is registered", expert="Boots: registered"), False),
                                (dict(novice="They wait until a person says yes", standard="It waits for a person", expert="Pending"), True),
                                (dict(novice="They are treated as stolen, and their keys are destroyed", standard="Its key is destroyed", expert="Key revoked"), False)],
                               dict(novice="The lodge asks where a call comes from, and does not make exceptions for old friends. Nothing is lost. They just wait.",
                                    standard="The key is released by where the call comes from. From any other place the machine is held until an administrator accepts it.",
                                    expert="Unapproved network means pending, registered or not."))),
        beat(SIGNATURE_STEP_ID, "Asked from the right place", "Five of your own have new addresses", ["moved", "check", "waiting", "machines"], dict(
            novice="Here they are, five orange squares outside the fence. Nothing is wrong with them. They have only called from the wrong place, and the place is all the lodge goes by. That is the same "
                   "rule that kept the thief out. A rule that knew exceptions for good machines would have to know which ones are good, and a perfect copy looks good too.",
            standard="The five belong to the company, and they wait at the fence like anyone else. CloudLink goes by where the call comes from. That is what keeps a stolen copy out, and it can't be had "
                     "without this side of it.",
            expert="Five pending. The control is source network, applied to friend and foe alike."), whole=True, ms=36_000),
        beat("a-yes", "Seventy minutes later", "A person says yes", ["person", "waiting", "moved"], dict(
            novice="An administrator comes in, recognises the five and puts the new network on the list. Seventy minutes are lost. It would have cost one line in a message the day before.",
            standard="An administrator approves the network and accepts the five. The outage took 70 minutes, and a word beforehand would have saved it.", expert="Approve subnet, accept five. Pre-approve next "
            "time."), whole=True, ms=20_000),
        beat("inside-the-house", "The key inside the house", "A power cut, and the key is inside the house", ["check", "keys", "storage", "machines", "spare"], dict(
            novice="And this is the mistake nobody can afford. CloudLink lay on the storage that it unlocks, and the second lodge had been given up. After a power cut each waits for the other. All the "
                   "squares are orange. Keep one lodge outside, on plain disks.",
            standard="CloudLink had been moved onto the storage it unlocks, and the second one given up. After a power cut neither can start, and none of the hundred machines does. Keep one key server "
                     "outside, on disks that are not encrypted.",
            expert="KMS inside its own trust domain, no external peer: 0 of 100. Keep one external and unencrypted."), whole=True),
    ],
)
