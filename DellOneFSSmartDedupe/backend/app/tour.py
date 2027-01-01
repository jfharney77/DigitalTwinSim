"""The SmartDedupe tour: up to the night on which the space is back, and the two things that take it away again."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "back-after-twenty-five-nights"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through a large store of files at night, behind a very patient job that looks for things that are there twice.",
            standard="Seven stops with a job that frees space long after the data was written.", expert="SmartDedupe: first pass, snapshot pinning, erosion."),
    beats=[
        beat("no-check-at-the-door", "Nobody checks at the door", "Everything is written as it comes", ["people", "shelves"], dict(
            novice="The large block in the middle is a storage system, one square for each terabyte. People on the left put their files in. Nobody asks whether the same file is already there, because that would make them wait.",
            standard="People write to the cluster in the middle, one square for each terabyte. This one takes everything as it comes, so that writing stays quick.",
            expert="Writes land without inline dedupe."), ms=20_000),
        beat("two-side-by-side", "Two pieces side by side", "How two pieces are found to be alike", ["job", "store", "small-files"], dict(
            novice="At night a job goes round. It takes small pieces, lays two that look alike side by side and compares them completely. If they are the same, one goes into the store of single copies, and the files get a slip that points to it. "
                   "Very small files it leaves alone.",
            standard="The job compares blocks of 8 KB, first by fingerprint and then byte by byte. One copy is kept, and the files point to it. Files under 32 KB are skipped.",
            expert="Fingerprint, byte compare, share."), whole=True),
        beat("thirty-too-many", "Thirty too many", "All 100 TB are there", ["shelves"], dict(
            novice="Here is what the people can't see. The yellow squares are needed once. The thirty orange ones are second copies of something that is there already.",
            standard="70 TB are needed once, in yellow. 30 TB are doubles, in orange.",
            expert="30% redundant."), whole=True, ms=18_000),
        beat("the-estimate", "An estimate, free of charge", "A trial run says what could be had", ["trial", "shelves", "small-files"], dict(
            novice="A trial run says that 25 terabytes could come back. That sounds good. One more thing to know: each of the four machines in this system can look through about 1 terabyte a day, and there are 100.",
            standard="The trial run estimates 25 TB. The cluster has four nodes, each looks through about 1 TB a day, and there are 100 TB.",
            expert="25 TB estimated. Four nodes, 1 TB per node-day, 100 TB to scan."), whole=True, ms=26_000,
             question=question(L, dict(novice="Suppose a system like this is 95% full, and 10 terabytes of new data arrive tomorrow. Does it help to start the job today?",
                                       standard="The cluster is 95% full and 10 TB arrive tomorrow. Does starting the job today help?", expert="95% full, +10 TB tomorrow. Start dedupe today?"),
                               [(dict(novice="Yes, the space comes back as soon as the job starts", standard="Yes, at once", expert="Yes, immediate"), False),
                                (dict(novice="No, the job is far too slow for that", standard="No, it is too slow for that", expert="No, weeks too late"), True),
                                (dict(novice="Only if most of the files are very small", standard="Only with many small files", expert="Only for small files"), False)],
                               dict(novice="Four machines look through about 4 terabytes a day. For 100 they need weeks, and small files are the ones that the job leaves alone.",
                                    standard="100 TB at 4 TB a day is 25 days. Small files are skipped altogether.", expert="25 days at 4 TB a day."))),
        beat(SIGNATURE_STEP_ID, "Back after twenty-five nights", "The first round is finished", ["shelves", "job", "calendar"], dict(
            novice="It is day 26. The job has been everywhere once, and a quarter of the store is free again, in green. That is one terabyte for each night of work. Nobody had to wait while saving, and nobody had any use of it for 25 days. The "
                   "five orange squares are doubles in very small files. They stay.",
            standard="Day 26: 25 TB are back, one for each night. Writing was never slowed, and until now there was nothing to show. 5 TB of doubles stay, in files under 32 KB.",
            expert="Day 26: 25 TB reclaimed, 5 TB out of reach."), whole=True, ms=34_000),
        beat("behind-glass", "Behind glass", "The same, but an old snapshot is kept", ["snapshot", "shelves"], dict(
            novice="The same work in another building, and nothing is free. Somebody had taken a snapshot on day 0, a picture of everything as it was. It holds on to every old piece, in blue. The space comes back on the day that snapshot is "
                   "deleted. So run the job first and take snapshots afterwards.",
            standard="A snapshot from day 0 holds the old blocks. The same 25 days have freed nothing, until the snapshot goes.",
            expert="Old snapshot pins all 25 TB."), whole=True),
        beat("comes-apart-again", "It comes apart again", "Two weeks of ordinary work", ["shelves", "other-site", "calendar"], dict(
            novice="Two weeks later, in this example, 7 of the 25 terabytes are gone again. People have edited files and made new copies. So the job goes round every two weeks. And at the other site, where a copy of everything lies, nothing was "
                   "saved at all. Newer systems can check at the door as well, and then the double isn't written in the first place.",
            standard="Two weeks of work have cost 7 of the 25 TB in this example. Dell advises a round every two weeks. The copy at the other site is as large as ever. On many current nodes an inline check finds doubles as they come in.",
            expert="18 TB net after 14 days. Rerun, and consider inline dedupe."), ms=28_000),
    ],
)
