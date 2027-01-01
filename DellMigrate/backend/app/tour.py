"""The tour: everything the tool moves has been moved, nothing runs, and then the old PC is wiped."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "everything-moved-nothing-runs"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through moving house from one PC to another, with a look at what the movers don't take.",
            standard="Seven stops from the old PC to the new one, and the moment when the old one is wiped.", expert="Dell Migrate: scope and sequencing."),
    beats=[
        beat("two-pcs", "An old PC and a new one", "Files lie loose, programs are built in", ["old-pc", "new-pc"], dict(
            novice="On the left is the old PC, on the right the new one. The old one is full: photos and letters in the upper part, twenty programs in the lower. The new one is "
                   "empty. Between them is a tool from Dell that does the carrying.",
            standard="The old PC is on the left, the new one on the right. The old one holds 220 GB of files and twenty installed programs. Dell Migrate sits between the two.",
            expert="Source left, target right: 220 GB of data, 20 apps."), ms=20_000),
        beat("two-orange-squares", "Two keys that are only here", "Two keys that are nowhere else", ["old-programs"], dict(
            novice="Look at the two orange squares. Each program wants proof that you paid, and for these two the proof is on this PC and nowhere else. The owner doesn't know. "
                   "Most of us wouldn't.",
            standard="Two of the twenty programs are orange. Their licence keys exist on this PC and nowhere else, and the owner has no idea.",
            expert="2 of 20 licences unrecoverable elsewhere. Unknown to the user."), ms=20_000),
        beat("pairing", "Side by side on the network", "The two PCs find each other", ["home-network", "mover"], dict(
            novice="Both PCs are plugged in and on the same home network. A small program runs on each, and the two have found each other.",
            standard="Both PCs are on the same network and on mains power, with a Dell program on each. They have paired.", expert="Same LAN, both agents paired."), ms=20_000),
        beat("across", "The files go over", "The files go across", ["old-files", "mover", "new-files", "failed-list"], dict(
            novice="The files travel by themselves. In the end a list names what didn't work, 10 GB this time. Those will be tried again, and then the tool will report that it has "
                   "finished.",
            standard="210 GB arrive on the first run, and a list names the 10 GB that failed. They get a second try, and the tool then reports that everything is done.",
            expert="210 GB, 10 GB to retry, then complete."), whole=True, ms=26_000,
             question=question(L, dict(novice="The tool says that everything has been moved. How many of your twenty programs start on the new PC?",
                                       standard="The run is complete with no failures. How many of the twenty programs start on the new PC?", expert="Clean run. How many of 20 apps launch?"),
                               [(dict(novice="All twenty, because the tool says everything is there", standard="20", expert="20, run is complete"), False),
                                (dict(novice="The ones I used most lately", standard="Those used most recently", expert="Recently used ones"), False),
                                (dict(novice="None, until I install them again", standard="None", expert="0, not in scope"), True)],
                               dict(novice="The tool moves files and settings. It never moves programs, and Dell's page says so.",
                                    standard="Dell: installed applications, programs, and software licenses are not transferred.", expert="Apps and licences are out of scope."))),
        beat(SIGNATURE_STEP_ID, "All there, and nothing runs", "Everything is across, and nothing runs", ["new-files", "new-programs", "failed-list"], dict(
            novice="The upper part of the new PC is full. Every photo is there, and the list of failures is empty. The lower part is dark: twenty places, and not one program. Both are "
                   "true at the same time. The tool did all of its job, and the programs were never part of it. It doesn't warn you with a list, either.",
            standard="All 220 GB are across and the list is empty. None of the twenty programs runs. The report is correct, because programs were never in the move, and so they are "
                     "not on the list of failures.",
            expert="220 of 220 GB, zero failures, 0 of 20 apps. The summary is right and silent about apps."), whole=True, ms=36_000),
        beat("afternoon", "An afternoon of installing", "An afternoon of installing", ["makers", "new-programs"], dict(
            novice="Eighteen programs have been fetched again. The two that ask for a key are the orange ones. The old PC is still on the table, so nothing is lost.",
            standard="Eighteen are back. Two ask for their key, and it can still be looked up on the old PC.", expert="18 of 20; two keys still recoverable."), ms=20_000),
        beat("wiped", "The price of tidying up early", "The old PC is wiped", ["erase", "old-programs", "new-programs"], dict(
            novice="The files are safe, so the old PC is wiped and given away. On the new one two squares are orange for good. Had the wiping waited until all twenty were green, "
                   "nothing would have been lost. Waiting costs a place in a cupboard.",
            standard="The erase followed the files and not the programs. Two licences are gone with the old PC. The safe order is to get all twenty running first. Try the other orders "
                     "under the map on the first page.",
            expert="Erase gated on files, not apps: 2 licences lost. Gate it on the app inventory."), whole=True, ms=28_000),
    ],
)
