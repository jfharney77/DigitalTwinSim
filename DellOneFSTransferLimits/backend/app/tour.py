"""The tour of the transfer limits: a job that stops at a mark, and what it leaves lying."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "stops-with-the-trolley-half-full"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about clearing up: where the old files go, when the clearing up stops, and what is left lying about.",
            standard="Seven stops: a nightly job, an archive that is filling up, and a mark at nine tenths.", expert="SmartPools transfer limits on a tier near capacity."),
    beats=[
        beat("two-shelves", "Fast disks and an archive", "Fast disks, an archive and a rule", ["fast", "job", "archive", "rule"], dict(
            novice="On the left are fast disks, where people work. On the right is the archive, large and slow. The yellow squares on the left are old files. A rule says they belong on the right, and a job carries them over every night.",
            standard="Fast disks on the left, the archive on the right, 10 TB to a square. Yellow files are old by the rule, and a nightly job carries them across.", expert="Two tiers, one policy, one job."), ms=22_000),
        beat("astray", "What used to happen", "What a full archive used to mean", ["job", "archive", "other"], dict(
            novice="In older versions the job didn't look how full the archive was. When nothing more went in, files ended up in the box at the bottom, some other set of disks. They weren't lost, but they weren't where the rule said either.",
            standard="Before OneFS 9.5 the job filled the archive to the top, and the rest spilled into another group. The rule and the disks no longer agreed.", expert="Pre-9.5 spillover."), whole=True, ms=22_000),
        beat("the-mark", "A mark near the top", "A mark near the top", ["mark", "archive", "fast", "left"], dict(
            novice="Now there is a mark at ninety percent. The archive holds 400 of 500 terabytes. The green squares, 50 terabytes, are open to the job. The dark ones at the top are not. On the left 80 terabytes are waiting.",
            standard="The mark is at 450 of 500 TB. 400 are filled, 50 are open to the job, and the top 50 are kept back. 80 TB wait on the left.", expert="400 used, limit 450, 80 eligible."), whole=True, ms=26_000,
             question=question(L, dict(novice="80 terabytes are waiting and 50 may still go in. The job runs tonight. Where are the other 30 in the morning?",
                                       standard="80 TB wait and 50 are open to the job. Where are the other 30 TB in the morning?", expert="30 TB over the limit: where?"),
                               [(dict(novice="In the archive, because there is still empty space above the mark", standard="In the archive, above the mark", expert="In the archive"), False),
                                (dict(novice="On the fast disks, exactly where they were", standard="On the fast disks, where they were", expert="On the source tier"), True),
                                (dict(novice="In some other group of disks that has room", standard="In another group with room", expert="Spilled"), False)],
                               dict(novice="At the mark the job stops moving files. What it hasn't moved hasn't gone anywhere.",
                                    standard="The job sends nothing more to a group above its mark. A file that isn't moved stays where it is.", expert="Policy moves cease; data stays in place."))),
        beat(SIGNATURE_STEP_ID, "It stops with half its load", "The job stops in the middle of its work", ["job", "mark", "archive", "left"], dict(
            novice="The job has carried 50 terabytes, in yellow on the right. Now the archive is at the mark, and the job stops, although there is more to carry and there would even be space. Three yellow squares are left on the fast disks. This is tidy "
                   "in a particular way: every file is either where the rule wants it or where it was yesterday. Nobody will ever find one in a third place.",
            standard="50 TB went over, and at the mark the job stops with 30 still to go. There would be space, and it doesn't use it. Every file is where the rule wants it or where it was, and in no third place.",
            expert="50 moved, 30 in place, 0 spilled. Placement stays explainable."), whole=True, ms=36_000),
        beat("nothing-moves", "And the next night", "The next night nothing moves", ["job", "left", "fast"], dict(
            novice="The next night the job runs again and carries nothing. It has done what it was told. The 30 terabytes lie on the dear disks tonight, tomorrow and next month. Somebody has to look at this number, because we found nothing in Dell's text that "
                   "would call out.",
            standard="The job runs and moves nothing. 30 TB go on taking up fast disks for as long as the archive stays at the mark. Dell's article names no alarm.", expert="No-op nightly. 30 TB stranded, no event documented."), whole=True, ms=24_000),
        beat("the-hatch", "The mark is not a wall", "Somebody copies straight into the archive", ["hatch", "archive"], dict(
            novice="Somebody copies 40 terabytes straight into the archive, and the mark lets them. It only tells the job when to stop. The orange squares have used up most of the space that was kept back.",
            standard="Direct writing isn't held up by the mark. 40 TB go past it, and the archive is at 98%.", expert="Ingress ignores the limit: 98%."), whole=True, ms=20_000),
        beat("room-again", "Room has to be made", "Room is made, and the rest follows", ["archive", "job", "left"], dict(
            novice="Then 70 terabytes are deleted from the archive. Forty of them only bring it back to the mark. The next 30 make room, and that night the last old files go over. Move the mark yourself under the map on the first page, and turn it off once.",
            standard="70 TB are deleted. 40 only undo what went past the mark, and 30 open room for the job. The backlog is gone the next night.", expert="70 freed, 30 usable, backlog cleared."), whole=True, ms=24_000),
    ],
)
