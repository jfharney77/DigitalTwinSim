"""PowerPath's tour: up to the step where a path is set aside though nobody unplugged it, and what that costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nearly-fine-is-worse"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the cables between a server and its storage, to see why a cable that is nearly fine does more harm than a broken one.",
            standard="Seven stops along four paths, up to the moment when one is set aside though it still works 99 times in 100.", expert="PowerPath: flaky paths, asb:iopf."),
    beats=[
        beat("server-and-storage", "A server on the left, its files on the right", "The files are in another machine", ["server", "array"], dict(
            novice="On the left is a server that runs a booking program. On the right is a machine full of drives with all its data. Between them run cables. Each question the "
                   "program sends over is called a request.",
            standard="A server on the left, a storage array on the right. The booking program sends 36,000 requests a second across the middle and waits for each answer.",
            expert="Host left, array right, 36,000 IOPS."), ms=20_000),
        beat("four-paths", "Four ways across", "Four ways to get there", ["card-1", "card-2", "switch-1", "switch-2", "cable-1", "cable-2", "cable-3", "cable-4"], dict(
            novice="There are four ways across, so that one can break. Follow a row from left to right: a card, a switch, a cable, a socket. Each row ends at the same files.",
            standard="Two cards, two switches and four cables make four paths to the same data. If one is cut, the other three carry on, and everybody hears about it.",
            expert="Four paths, two fabrics. A clean failure is a solved problem."), whole=True, ms=20_000),
        beat("dealt-out-evenly", "Dealt out like cards", "Four clean paths", ["powerpath", "count-1", "count-2", "count-3", "count-4"], dict(
            novice="PowerPath deals the requests out, 9,000 a second to each path. It also keeps a tally for each path of how often it fails. So far all four say never.",
            standard="PowerPath gives each path 9,000 requests a second and keeps a tally of failures for each one.", expert="4 × 9,000 IOPS, error tallies at zero."), ms=20_000, whole=True),
        beat("a-worn-cable", "One request in a hundred", "One cable goes bad, a little", ["count-3", "cable-3", "sent-again"], dict(
            novice="The third cable is worn and loses one request in a hundred. It still gets its full share, so 90 requests fail every second and have to be asked again. A screen needs a hundred "
                   "answers, and about one screen in five now waits for a second try. Nothing is broken enough to raise an alarm.",
            standard="Cable 3 now fails one request in 100. It still carries a quarter of the load, so 90 requests a second fail and go again, and about 22 screens in 100 wait. No path is down, and "
                     "nothing is reported.",
            expert="Path 3 at 1% errors, still active: 90 retries/s, no path-down event."), whole=True, ms=28_000,
             question=question(L, dict(novice="One of the four paths fails one request in a hundred. Nobody has unplugged anything. What should the server do with it?",
                                       standard="One of four paths fails one request in 100 and is otherwise fine. What should the server do with it?", expert="Path at 1% errors: keep, drop or derate?"),
                               [(dict(novice="Keep using it, because it works ninety-nine times in a hundred", standard="Keep it, it works 99 times in 100", expert="Keep"), False),
                                (dict(novice="Stop using it, and let the other three do the work", standard="Stop using it", expert="Drop to standby"), True),
                                (dict(novice="Use it less, for example for half as many requests", standard="Send it less", expert="Derate"), False)],
                               dict(novice="The other three have room for its share, and they never fail. Sending it less would still mean failures, only fewer.",
                                    standard="Three clean paths can take the load without a single second try. Any traffic on the bad one still fails one time in 100.",
                                    expert="Spare capacity on clean paths is free; any share on the bad one is retries."))),
        beat(SIGNATURE_STEP_ID, "Nearly fine is worse than broken", "PowerPath benches the path", ["count-3", "cable-3", "limit", "bench"], dict(
            novice="Look at the third row. It is grey now. The cable is still plugged in and still works ninety-nine times in a hundred, and PowerPath sends nothing down it. The limit is one failure "
                   "in a thousand and this path has one in a hundred. The other three rows carry 12,000 each and the number at the bottom is zero. Had the cable been cut on Monday morning, this "
                   "would have happened at once. Because it was nearly fine, somebody had to count.",
            standard="Path 3 gets 100 requests through per failure. The limit is 1,000, so it goes to the bench, still connected and carrying nothing. The other three take 12,000 each and no "
                     "request has to go twice. A cut cable would have been dropped at once. This one had to be caught by counting.",
            expert="100 < 1000: asb:iopf. 3 × 12,000, retries zero. Clean failures trip themselves; this one needs the count."), whole=True, ms=36_000),
        beat("a-line-somewhere", "A limit lets something through", "A fault that is allowed", ["count-2", "cable-2", "limit"], dict(
            novice="The second path now fails one time in three thousand. That is within the limit, so it stays, in yellow, and a few requests are still asked twice.",
            standard="Path 2 fails one request in 3,000, which is within the limit. It stays in use, and 4 requests a second go again.", expert="1 in 3,000 clears the limit: 4 retries/s tolerated."),
             whole=True, ms=20_000),
        beat("not-a-repair", "The bench does not mend a cable", "The bench is not a repair", ["cable-3", "sent-again", "bench"], dict(
            novice="A day later PowerPath gives the third path another chance. Nobody has changed the cable, so the failures are back at once. PowerPath has bought time, and a person still has to "
                   "swap the cable. Under the map on the first page you can move the limit yourself.",
            standard="After a day the mark is wiped and path 3 is used again. The cable was never replaced, so 90 failures a second return until the count catches it. Try other limits under the "
                     "map on the first page.",
            expert="Aging period up, fault still there: 90 retries/s until it trips again. Replace the cable."), whole=True, ms=26_000),
    ],
)
