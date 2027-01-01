"""The tour of a program that warns: up to the step where a stricter line lets more disks die."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-sign-is-not-a-certainty"
_ALL = [f"points-{p}" for p in range(6)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a thousand laptops, to find out why a program that sees trouble coming is sometimes wrong. The laptops are invented.",
            standard="Seven stops with SupportAssist for Business PCs, along a line that can be moved and not removed. All counts are invented.", expert="Predictive alerts as a threshold. Illustrative counts."),
    beats=[
        beat("sorted-by-signs", "A thousand laptops in a row", "A thousand laptops, sorted by their signs", _ALL, dict(
            novice="Here are the thousand laptops of one company, invented for this tour. They are sorted by how much their disks stumble. On the left nothing stumbles. On the far right it happens all the time.",
            standard="A thousand invented laptops, sorted by the signs their disks give, from none on the left to many on the right.", expert="1,000 illustrative laptops by risk score."), ms=20_000),
        beat("forty-will-die", "Forty of them will die", "What nobody can see yet", _ALL, dict(
            novice="For a moment you may see the future. The orange ones will die this year, forty of them. Most sit on the right, where the signs are. But some are on the far left. Their disks will die without ever "
                   "having stumbled. Nobody in the company can see these colours.",
            standard="Only here can you see which 40 will die. Many signs make it likely, and few signs do not rule it out: eight will die without any. The program sees the columns and not the colours.",
            expert="Ground truth: 40 failures, 8 without precursors. The agent sees scores only."), ms=24_000),
        beat("last-year", "When nobody looks", "A year without the program", ["points-4", "points-5", "program"], dict(
            novice="Without the program all forty die in use. A dead disk on a quiet Tuesday is a nuisance. The same disk on the morning of a presentation is a disaster, and it doesn't ask which day suits you.",
            standard="Without it, 40 disks die at a time of their own choosing. The point of a warning is that you choose the day.", expert="40 unplanned failures."), whole=True, ms=18_000),
        beat("the-line", "Now there is a line", "On all of them", ["program", "dell", "rule", "points-3", "points-4", "points-5"], dict(
            novice="Now the program is on every laptop, and from three points on a new disk is sent. Green ones were saved, 28 of them. The yellow ones were healthy and were taken out for nothing, six. The help desk "
                   "finds six too many and would like to have none.",
            standard="From three points on a part is sent: 28 disks are exchanged in time, 12 still die, and six healthy ones, in yellow, are exchanged for nothing. The help desk wants to be rid of the six.",
            expert="Threshold 3: 28 TP, 12 FN, 6 FP. The desk wants fewer FPs."), whole=True, ms=30_000,
             question=question(L, dict(novice="You want no healthy disk to be taken out any more, so you act only on stronger signs. What do you pay for that?",
                                       standard="Fewer healthy disks should be exchanged. What is the price of a stricter line?", expert="Raise the threshold: what is the cost?"),
                               [(dict(novice="Nothing. A stricter rule is simply a better rule", standard="Nothing", expert="None"), False),
                                (dict(novice="More disks die without a warning", standard="More disks die in use", expert="More misses"), True),
                                (dict(novice="The program has to look at each laptop for longer", standard="The scans take longer", expert="Longer scans"), False)],
                               dict(novice="Sick and healthy disks stand side by side in the same columns. Whoever leaves the healthy ones alone leaves the sick ones beside them alone too.",
                                    standard="The columns are mixed. A line that spares the healthy disks in one of them gives up the dying ones in it as well.", expert="The distributions overlap."))),
        beat(SIGNATURE_STEP_ID, "A sign is not a certainty", "Only the strongest signs", ["points-3", "points-4", "points-5", "rule"], dict(
            novice="The line has moved one column to the right. Look at the column with three points. Three blue squares there are healthy disks that now stay where they are. Beside them eight have turned from green to "
                   "orange. They will die in use, and there was a sign. It just wasn't a certain one. There is no place for the line where both colours vanish.",
            standard="The line has moved to four points. In the column with three, three healthy disks are spared, and eight dying ones are given up with them. They had shown a sign, and a sign is not a certainty. No "
                     "place for the line brings both mistakes to zero.",
            expert="Threshold 4: FP 6 to 3, FN 12 to 20. Overlapping classes, so no threshold zeroes both."), whole=True, ms=38_000),
        beat("somebody-must-answer", "Somebody has to answer", "The mailbox is opened once a month", ["mail", "van", "points-3", "points-4", "points-5"], dict(
            novice="The line is back where it was. But now the warnings land in a mailbox that is opened once a month, and half of the sick disks are dead by then. The program did its part. A warning is a letter, and "
                   "somebody has to read it.",
            standard="Back at three points, but with a mailbox opened once a month, half of the 28 are too late. The best rule is worth no more than the person who answers it.",
            expert="Triage delay halves the true positives."), whole=True),
        beat("what-to-do", "What to do with this", "The mailbox is opened once a month", ["program", "rule", "points-0"], dict(
            novice="So put it on every laptop, give the mailbox to a person with a name, and decide which mistake hurts you more. For the ones on the far left, that die without a sign, only a copy of the files helps. "
                   "You can move the line yourself under the map on the first page.",
            standard="Cover every laptop, name the person who answers, and choose the line by which mistake costs you more. Against the disks without a sign only a backup helps. The line can be moved under the map on "
                     "the first page.",
            expert="Full coverage, owned triage, threshold by cost ratio, backups for the precursor-free."), ms=22_000),
    ],
)
