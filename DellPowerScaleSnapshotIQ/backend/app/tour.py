"""SnapshotIQ's tour: up to the clear-out that frees nothing, and what brings the space back."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "deleted-is-not-gone"
_ALL = [f"snapshot-{i + 1}" for i in range(7)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a shared disk that is nearly full, and about somebody who does the right thing and sees no result.",
            standard="Seven stops with SnapshotIQ, up to the clear-out that frees nothing.", expert="SnapshotIQ: logical delete against physical release."),
    beats=[
        beat("the-shelf", "Two hundred terabytes, nearly full", "A big disk that many people share", ["shelf", "people"], dict(
            novice="This is a large disk for a whole organization. One square is one terabyte. Blue squares are people's files, and the few green ones are free.",
            standard="A PowerScale cluster of 200 TB. 180 are in people's folders, in blue, and 20 are free, in green.",
            expert="200 TB, 180 used."), ms=18_000, whole=True),
        beat("a-promise", "A promise every night", "A promise every night", ["schedule", *_ALL], dict(
            novice="Every midnight the disk makes a snapshot. That is a promise: all of this can be fetched back for a week. Nothing is copied. There are always seven of them, in the row at the top.",
            standard="One snapshot a night, each kept for a week. It copies nothing. It only holds on to what is there.",
            expert="Seven dailies, reference only."), whole=True),
        beat("make-room", "Somebody has to make room", "Nearly full", ["free", "shelf", "people"], dict(
            novice="On Monday morning only 20 terabytes are free. Somebody finds old projects of 40 terabytes that nobody needs, and is about to delete them.",
            standard="20 TB are free on Monday morning. Old projects of 40 TB are about to be deleted.",
            expert="20 TB free; a 40 TB delete is queued."), whole=True, ms=24_000,
             question=question(L, dict(novice="The 40 terabytes are deleted. How much is free right afterwards?",
                                       standard="40 TB are deleted from the folders. What does the cluster show as free right afterwards?", expert="40 TB deleted from HEAD. Free capacity now?"),
                               [(dict(novice="60 terabytes, the 20 from before and the 40", standard="60 TB, the 20 and the 40", expert="60 TB"), False),
                                (dict(novice="20 terabytes, as before", standard="20 TB, as before", expert="20 TB, unchanged"), True),
                                (dict(novice="About 26 terabytes, because one snapshot in seven lets go", standard="About 26 TB, as one snapshot in seven lets go", expert="About 26 TB, one seventh released"), False)],
                               dict(novice="All seven snapshots were made while the files were there, and each promised to keep them.",
                                    standard="All seven snapshots were made while the files were there, and any one of them is enough to keep them.", expert="Every snapshot references the blocks."))),
        beat(SIGNATURE_STEP_ID, "Deleted is not gone", "40 TB are deleted", ["shelf", "people", "free", *_ALL], dict(
            novice="The files are gone from the folders. On the disks they are still there, in yellow. A thread leads down from each of the seven snapshots, because each one still holds on. The free space reads 20, as it did before. The person who "
                   "cleared out has done everything right, and the number hasn't moved.",
            standard="The folders are 40 TB smaller, and the free space is the same. The deleted files are the yellow squares. All seven snapshots hold them, and one would be enough. Deleting changes what people see. The disks give nothing back until the last "
                     "snapshot lets go.",
            expert="HEAD minus 40, free unchanged. Seven references; release needs zero."), whole=True, ms=36_000),
        beat("why-one-wants-it", "Why anybody wants this", "Somebody misses a project", ["people", "shelf", "free"], dict(
            novice="On Tuesday a colleague needs one of those projects after all, and simply fetches it back. That is what the promise is for. The copy takes up room, though, so the disk is even fuller now.",
            standard="A colleague fetches 10 TB back without asking anybody. The plain copy takes the space again, so only 10 TB are free. A clone would have taken none.",
            expert="Self-service restore; the copy allocates 10 TB. Clone instead."), whole=True, ms=24_000),
        beat("the-wrong-end", "Deleting from the wrong end", "The three newest are thrown away", [*_ALL, "free"], dict(
            novice="Now somebody deletes snapshots, and starts with the newest three. Nothing gets free. The four older ones hold the same files. All of them have to go before a single square turns green.",
            standard="The three newest snapshots are deleted, and nothing gets free, because four older ones hold the same files. For the space to come back, every one that holds them has to go, from the oldest on.",
            expert="Newest three deleted, zero freed. Delete oldest first, through the last reference."), whole=True, ms=26_000),
        beat("a-week-later", "A week later", "The last promise has run out", ["shelf", "job", "disks", "free"], dict(
            novice="The last old snapshot has run out, a cleaner has been round, and 50 terabytes are free. From now on nobody can fetch those files back. If you use snapshots, clear out a week before you need the room.",
            standard="The last snapshot with the old files is gone and the job has run: 50 TB are free, and the old projects are gone for good. Clear out a week before the space is needed. With a broken disk it takes longer, because the job waits.",
            expert="References gone, job complete, 50 TB free. Lead time equals retention, plus any degraded time."), whole=True, ms=26_000),
    ],
)
