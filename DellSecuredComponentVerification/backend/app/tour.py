"""The tour of Secured Component Verification: up to the honest repair that looks like a theft."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-list-was-closed-at-the-factory"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk beside a new server, from the factory to its first birthday, to see what a signed list of parts can prove.",
            standard="Seven stops with a server and its signed list of parts, from the factory to a year of repairs.", expert="SCV: as-built inventory against service life."),
    beats=[
        beat("thirty-three-parts", "A server is a set of parts", "33 parts that could be swapped", ["server", "drives", "memory"], dict(
            novice="In the middle is a server, taken apart into 33 squares. Each square is a part with its own number: drives, memory, processors and so on. Any of them could be replaced by "
                   "another that looks the same.",
            standard="The server in the middle has 33 listed parts, a square for each. All of them carry an identity that a program can read.", expert="33 FRUs, each with a readable ID."),
             ms=20_000),
        beat("out-of-sight", "Three weeks out of sight", "Three weeks out of sight", ["factory", "road", "rack"], dict(
            novice="On the left is its journey. It is built, it travels, and it ends up in your rack. In between it stands around in places you will never see. That is where a part could be "
                   "changed.",
            standard="On the left is the way from the factory to your rack, through trucks and warehouses that nobody on your side can watch.", expert="Factory, transit, receipt."),
             whole=True, ms=20_000),
        beat("closed-and-signed", "The list is written, and closed", "Listed and signed at the factory", ["signed-list", "server", "factory"], dict(
            novice="Before it leaves, Dell writes down the number of every part. That's the yellow list at the top right. Dell signs it and the server carries it along. Nobody will "
                   "add a line to it later. Remember that.",
            standard="Dell writes the yellow list, signs it and stores it in the server. From then on it is closed.", expert="Certificate issued and signed. Immutable."), whole=True),
        beat("it-is-the-same-one", "It is the same server", "The check is run", ["check", "today-list", "signed-list"], dict(
            novice="The crate has arrived and the program has been run. At the bottom is what it found in the server, all in green. Line for line it is the yellow list. Now you know that nobody "
                   "touched it on the road. A minute ago you could only hope so.",
            standard="The program reads the parts that are there, in green, and finds all 33 on the yellow list. The journey is settled.", expert="33 of 33. Transit integrity established."),
             whole=True),
        beat("one-was-swapped", "One line in orange", "Another story: one module was swapped", ["today-list", "check", "memory"], dict(
            novice="In another crate, one memory module had been swapped. The server would have started as if nothing were wrong. The program shows one orange line, and the crate goes "
                   "back. This is what you pay for.",
            standard="In another crate one module was exchanged. It shows up as a single orange line, before the server ever joins the network.", expert="One DIMM mismatch, caught at receipt."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Back to the good server. A year after delivery a drive fails, and Dell's own technician puts in a new one. What does the check say now?",
                                       standard="A year after delivery a failed drive is replaced by Dell. What does the check report?", expert="Check after an RMA drive swap?"),
                               [(dict(novice="A match, because Dell did the repair itself", standard="A match, because Dell did it", expert="Match, authorized part"), False),
                                (dict(novice="A mismatch, because the new drive isn't on the list", standard="A mismatch", expert="Mismatch"), True),
                                (dict(novice="Nothing, because it skips parts that are new", standard="Nothing, the drive is new", expert="Ignored, not inventoried"), False)],
                               dict(novice="The list was written before the server left the factory. The new drive can't be on it, whoever brought it.",
                                    standard="The list was closed at the factory, so no later part can match it.", expert="As-built certificate, no reissue."))),
        beat(SIGNATURE_STEP_ID, "The list was closed at the factory", "A year on, after three repairs", ["today-list", "check", "signed-list"], dict(
            novice="Three orange lines. Two drives and a memory module failed during the year, and Dell replaced them, as it should. The list doesn't know that. It says how the server was on "
                   "the day it was built, and it will say so forever. Look at this report and at the one before it. One was a crime and the other was good service, and the program can't tell "
                   "you which.",
            standard="Two drives and a module were replaced under warranty, and the check shows three mismatches. It is not wrong: the list describes the day of building. But the report of an "
                     "attack and the report of good maintenance look the same.",
            expert="3 RMA parts, 3 mismatches. Correct, permanent, and indistinguishable from tampering."), whole=True, ms=38_000),
        beat("your-own-notes", "What it takes to read it", "Read it beside a repair log", ["log", "check"], dict(
            novice="The small block next to the comparison is a notebook of your own. Three repairs, three orange lines, and all is well. Keeping it is work, and it is yours. If you only "
                   "want to know what happened on the road, run the check once on the first day and keep that report.",
            standard="A log of repairs turns three mismatches into three known parts. Nobody sells you that log. If the journey is all you worry about, one run on arrival is "
                     "enough. Change some parts yourself under the map.",
            expert="Reconcile against your own records, or treat SCV as a one-time acceptance test."), whole=True, ms=28_000),
    ],
)
