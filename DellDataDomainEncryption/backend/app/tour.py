"""The tour: a hundred open squares, a switch, ten yellow ones a month later, and a word that nobody remembers."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "on-means-from-now-on"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a store full of backups, to see what is really locked when the screen says on.", standard="Seven stops from an open store to one that even its owner can't open.",
            expert="Enable, apply-changes, rotate, lock."),
    beats=[
        beat("a-hundred-squares", "A store for copies", "A store for copies", ["store", "incoming"], dict(
            novice="This is a store for a company's backups. Each of the hundred squares is one terabyte. New backups come in from the left and stand in the top row, and the oldest are at the bottom.",
            standard="A Data Domain with 100 TB of backups, one square for each. New ones come in on the left.",
            expert="100 TB, newest on top."), ms=18_000),
        beat("ten-a-month", "A tenth each month", "The old goes, and the house is cleaned", ["incoming", "cleaning"], dict(
            novice="Each month ten squares of new backups come in, and the ten oldest go. A cleaning run carries them out. The other 90 stay where they are, and nobody touches them.",
            standard="10 TB are replaced each month. The cleaning removes what has expired and leaves the rest alone.",
            expert="10% monthly churn."), whole=True, ms=20_000),
        beat("all-open", "All of it lies open", "Nothing is locked", ["store", "thief", "display"], dict(
            novice="Nothing is locked yet, so all squares are orange. At the top right you see what a thief with these disks could read: everything. Tomorrow somebody will turn on encryption.",
            standard="Without encryption a thief with the disks could read all 100 TB. Tomorrow the function will be turned on.",
            expert="Baseline: fully exposed. Encryption gets enabled next."), whole=True, ms=24_000,
             question=question(L, dict(novice="Encryption has been turned on, and the screen says on. A month later all the disks are stolen. What can the thief read?",
                                       standard="A month after encryption was turned on, the disks are stolen. What can be read?", expert="Disks stolen one month after enabling. Exposure?"),
                               [(dict(novice="Nothing, because encryption is on", standard="Nothing", expert="None"), False),
                                (dict(novice="Almost everything, because the old backups are still open", standard="Nearly everything that was there before", expert="All existing data that hasn't expired"), True),
                                (dict(novice="Only the names of the files", standard="Only the names of files", expert="Metadata only"), False)],
                               dict(novice="The switch works for what comes in. What is inside already doesn't come in again.", standard="Only new data pass the place where the lock is put on.",
                                    expert="Encryption is inline; existing containers aren't revisited."))),
        beat(SIGNATURE_STEP_ID, "On means from now on", "The screen says on", ["display", "store", "gate", "thief"], dict(
            novice="The screen at the top left says on, and that is true. Every backup that came in during the past month has a yellow lock. There are ten of them. The other 90 squares are as orange as before. Nobody lied, and nobody told "
                   "the owner either. A thief could still read nine tenths of it.",
            standard="The screen says on. 10 TB came in since and are locked. 90 TB were there before, and they lie open. The word on the screen is about the entrance, and most people read it as being about the store.",
            expert="Status enabled, coverage 10%. 90 TB in clear until expiry or apply-changes."), whole=True, ms=36_000),
        beat("one-long-cleaning", "One long cleaning", "A second command, and one long cleaning", ["cleaning", "store"], dict(
            novice="After a second command the cleaning run takes each of the 90 open squares, unpacks it, locks it and puts it back. That is much more work than usual, and it needs free space. Now every square is yellow.",
            standard="The second command sends the cleaning through everything that lies open. It rewrites all of it, which takes much longer than usual and needs free space. After that nothing is open.",
            expert="apply-changes plus GC: 90 TB rewritten."), whole=True, ms=24_000),
        beat("two-colors", "Two keys, two colors", "A new key for what is new", ["keys", "store"], dict(
            novice="A new key has been in use for a month. The blue squares have it. The yellow ones still have the old key, so it has to stay on the bunch. A new key, too, works only from now on.",
            standard="A second key for what comes in, in blue. The 90 yellow squares still need the first one.",
            expert="Rotation follows the same rule: key 1 stays while data refer to it."), whole=True, ms=22_000),
        beat("the-lost-word", "Safe from everybody", "Locked for the move, and the word is lost", ["word", "owner", "thief"], dict(
            novice="The store was locked for a move, and nobody knows the passphrase any more. A thief gets nothing. Neither does the owner, as you see at the bottom right. Dell has no second key for such a case. So a good lock needs "
                   "one more thing: a place where the word is written down.",
            standard="Locked for transport, and the passphrase is lost. The thief reads nothing, and the owner doesn't either. There is no back door. Before locking, make sure that the passphrase is kept in two places.",
            expert="Passphrase lost while locked: permanent loss. Escrow it."), whole=True, ms=28_000),
    ],
)
