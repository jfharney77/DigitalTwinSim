"""sFlow's tour: up to the point where a thousand packets speak for thirty-three million."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-in-32768-is-enough"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a very busy line, to see how few packets one has to look at.",
            standard="Seven stops along a full line, up to the point where one packet in 32,768 is enough, and past it to where it isn't.", expert="sFlow: sample size, error, and rare flows."),
    beats=[
        beat("the-stream", "A stream too fast to count", "A line full of other people's packets", ["senders", "stream", "receivers"], dict(
            novice="At the bottom, packets run through a switch from left to right. Each square is one packet. More than a million go by in a second, and what you see is a tiny cut-out.",
            standard="A full 10 Gb/s line: 1.25 million packets a second. The squares are a cut-out of 320.", expert="10G, 1.25 Mpps."), ms=20_000),
        beat("take-a-strip", "One packet, one strip", "Two ways to find out", ["taker", "strip", "collector", "full-copy"], dict(
            novice="Copying everything would take a second line as thick as this one. So the switch picks one packet in 32,768, cuts off its front and sends only this strip to a computer that counts.",
            standard="A full copy costs another 10,000 Mb/s. The strips of one packet in 32,768 come to about 0.04 Mb/s.", expert="Mirror 10 Gb/s against 0.04 Mb/s of sampled headers."), whole=True),
        beat("nobody-looks", "Nothing is known", "Nobody looks", ["answer", "stream"], dict(
            novice="As long as nobody has turned it on, all hundred squares of the answer are dark. The line is full, and that is all one can say.",
            standard="sFlow starts turned off. The answer is empty.", expert="Default off."), whole=True, ms=18_000),
        beat("a-first-guess", "A first guess", "100 samples", ["collector", "answer", "counter"], dict(
            novice="Three seconds later 100 packets have been looked at. Yellow is surely backup, blue is surely something else, and the dark band between them could be either. It is still wide.",
            standard="100 samples: backup 70%, give or take 9 points. The dark band is the error.", expert="n = 100: ±9.0."), whole=True, ms=25_000,
             question=question(L, dict(novice="Now wait until 26 seconds are over. 33 million packets have gone by, and 1,000 of them were looked at. How close is the answer?",
                                       standard="After 26 seconds 1,000 of 33 million packets have been sampled. How good is the backup's share?", expert="n = 1,000 out of 33 M: error at 95%?"),
                               [(dict(novice="Useless, because almost all of them were missed", standard="Worthless: 99.997% were never seen", expert="Meaningless at that fraction"), False),
                                (dict(novice="Right to within 3 points", standard="Within 3 points", expert="±2.8 points"), True),
                                (dict(novice="Right to the point, because a computer counted", standard="Exact, since nothing was miscounted", expert="Zero error"), False)],
                               dict(novice="What counts is how many were looked at, and not how many went by. A thousand answers make a good poll, in a small town and in a large country.",
                                    standard="The error depends on the 1,000 samples alone. The 33 million don't come into it.", expert="Error is set by n, independent of the population."))),
        beat(SIGNATURE_STEP_ID, "One in 32,768 is enough", "1,000 samples, and it is good enough", ["counter", "taker", "collector", "answer"], dict(
            novice="The dark band has shrunk to a few squares. The backup fills about 70 percent of the line, give or take 3. It took 26 seconds. Of every 32,768 packets the switch looked at one, and you know enough to act: move the backup to "
                   "another hour.",
            standard="1,000 samples bring the error down to 2.8 points in 26 seconds. The other 32.8 million packets passed unread, and reading them would have changed the answer by less than anybody cares about.",
            expert="n = 1,000: ±2.8 points in 26 s at 0.003% sampling. Enough to name the top talker."), whole=True, ms=36_000),
        beat("waiting-longer", "Longer helps less and less", "10,000 samples", ["collector", "answer"], dict(
            novice="Four minutes later there are ten times as many samples. The dark band is only a third as wide. Each further step costs more time and brings less.",
            standard="Ten times the samples leave a third of the error. Four times as many are needed to halve it.", expert="1/√n."), whole=True, ms=20_000),
        beat("who-knocked", "What it will never tell you", "A stranger sends 20 packets", ["stranger", "stream", "answer"], dict(
            novice="At 04:13 a stranger knocks with 20 packets. Look at the answer: nothing has changed. The chance that one of the 20 was picked is 1 in about 1,640. So sFlow tells you who fills the line. For who knocked, ask the firewall's log.",
            standard="20 packets have a chance of 0.06% of being sampled, and the answer gives no sign of the gap. Use sFlow for the large flows and logs for the single visitor.", expert="Mice are invisible. Absence in sFlow is no evidence."), whole=True, ms=28_000),
    ],
)
