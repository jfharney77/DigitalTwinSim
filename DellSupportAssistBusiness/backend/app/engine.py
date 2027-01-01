"""A thousand laptops for one year, and a line across the signs their disks give.

A part is sent for every laptop on the far side of the line. The ledger splits the
thousand into well, exchanged in time, died and exchanged for nothing.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COVERED_PERCENT, DEATHS, DYING, HEALTHY, LAPTOPS, STRICT_LINE, USUAL_LINE
from .leveling import L

ACT_PHASE = "before-it-breaks"
ACT_TITLE = "Draw a line across the signs, and count both kinds of mistake"
INTRO = L(
    novice="Disks seldom die without a sign. This program looks for such signs on every laptop of a company and orders a new disk before the old one breaks. But a sign is not a promise. Some sick "
           "disks show nothing, and some healthy ones look sick. Watch what happens to both kinds as the rule is made stricter. All the numbers of laptops here are invented.",
    standard="SupportAssist looks for signs that a disk is about to fail and has a part sent before it does. Dell calls a warning a risk and no guarantee. Move the line between few signs and many, and "
             "one kind of mistake turns into the other. The counts of laptops are invented; Dell gives none.",
    expert="Predictive disk replacement as a threshold problem: misses against false positives. Counts are illustrative.")

BANDS = len(DYING)
NEVER = BANDS
#: In the block for laptops without any sign, one square stands for this many healthy ones.
TEN = 10


def _share(n: int, percent: int) -> int:
    """``percent`` of ``n``, rounded to whole laptops."""
    return (n * percent + 50) // 100


def flagged(table: tuple[int, ...], line_at: int, covered: int) -> int:
    """Laptops of ``table`` with at least ``line_at`` points, on machines that run the program."""
    return _share(sum(table[line_at:]), covered)


def saved(line_at: int, covered: int, monthly: bool) -> int:
    """Dying disks exchanged in time. If the mail is opened once a month, half of them are dead by then."""
    seen = flagged(DYING, line_at, covered)
    return seen // 2 if monthly else seen


def year(line_at: int, covered: int = 100, monthly: bool = False) -> tuple[int, int, int, int]:
    """Well, exchanged in time, died, exchanged for nothing. ``line_at`` = NEVER is a year without the program."""
    in_time, wrong = saved(line_at, covered, monthly), flagged(HEALTHY, line_at, covered)
    return LAPTOPS - DEATHS - wrong, in_time, DEATHS - in_time, wrong


def book(well: int, in_time: int, died: int, wrong: int):
    return ledger("A thousand laptops in one year", "laptops",
                  [("Left alone, and well", well), ("Exchanged in time", in_time), ("Died first", died), ("Exchanged for nothing", wrong)], "Laptops of the company", "illustrative")


def _band(points: int, line_at: int, covered: int, monthly: bool) -> list[tuple[str, int]]:
    """The laptops with so many points: saved, exchanged for nothing, dead, well."""
    if points >= line_at:
        good = saved(points, covered, monthly) - saved(points + 1, covered, monthly)
        wrong = flagged(HEALTHY, points, covered) - flagged(HEALTHY, points + 1, covered)
    else:
        good = wrong = 0
    well = HEALTHY[points] - wrong
    return [("good", good), ("on", wrong), ("warn", DYING[points] - good), ("second", well // TEN if points == 0 else well)]


def _rule_fill(line_at: int) -> float:
    """How far the rule's bar reaches: to the gap before the first column that gets a part."""
    return 1.0 if line_at >= NEVER else (34 + 13 * (line_at - 1) - 2) / 96


def _step(label: str, when: str, prose: dict[str, str], *, line_at: int, covered: int = 100, monthly: bool = False, hold: int = 3) -> dict:
    well, in_time, died, wrong = year(line_at, covered, monthly)
    runs = line_at < NEVER
    parts = flagged(DYING, line_at, covered) + wrong
    looks = [
        look("program", f"on {LAPTOPS * covered // 100:,} of {LAPTOPS:,}" if runs else "on none", tone="off" if not runs else ("good" if covered == 100 else "warn")),
        look("dell", "weighs the signs" if runs else "hears nothing", tone="on" if runs else "off"),
        look("mail", ("once a month" if monthly else "read the same day") if runs else "empty", tone="off" if not runs else ("warn" if monthly else "good")),
        look("van", f"{in_time + wrong} exchanged" if runs else "none", tone="off" if not runs else "good"),
        look("rule", f"a warning from {line_at} points on" if runs else "no warnings", tone="second" if runs else "off", fill=_rule_fill(line_at) if runs else None),
    ]
    looks += [look(f"points-{p}", tone="good" if runs and p >= line_at else "second", cells=_band(p, line_at, covered, monthly)) for p in range(BANDS)]
    lines = []
    if runs:
        lines = [line("program", "dell", "signs", tone="second", weight=0.3 * covered / 100), line("dell", "mail", f"{parts}", tone="on", weight=0.25),
                 line("mail", "van", tone="warn" if monthly else "good", weight=0.25)]
    lit = [*(f"points-{p}" for p in range(BANDS)), *(["program", "dell", "mail", "van", "rule"] if runs else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(well, in_time, died, wrong),
                readouts=[readout("died without help", str(died)), readout("healthy, and exchanged", str(wrong)), readout("invented", "every count")])


def simulate() -> list[IdeaState]:
    seen, wrong = flagged(DYING, USUAL_LINE, 100), flagged(HEALTHY, USUAL_LINE, 100)
    return number([
        step(L, SETUP, "A thousand laptops, sorted by their signs", dict(
            novice="A company has a thousand laptops. Now and then a disk stumbles: it reads something twice, or marks a bad spot. Here the laptops are sorted by how often that happens. On the left are "
                   "those with nothing to report, on the right those that stumble most. In the big block each blue square is ten laptops. In the others it is one.",
            standard="A thousand invented laptops, sorted by the signs their disks give, from 0 points to 5. The points are drawn here to stand for things like blocks that had to be read twice. In the "
                     "large block a blue square is ten laptops, elsewhere it is one.",
            expert="1,000 illustrative laptops binned by a 0 to 5 risk score. Bin 0: ten healthy per cell."),
             when="January", lit=[f"points-{p}" for p in range(BANDS)],
             looks=[look(f"points-{p}", tone="second", cells=[("second", (HEALTHY[0] // TEN + DYING[0]) if p == 0 else HEALTHY[p] + DYING[p])]) for p in range(BANDS)]),
        step(L, SETUP, "What nobody can see yet", dict(
            novice="Forty of these disks will die this year. Here they are, in orange, each of them one laptop. Nobody can see that yet, not even the program. Most of them are on the right, as you would "
                   "expect. But eight sit in the big block and have shown no sign at all.",
            standard="Forty of these disks will die within the year, orange here, and nobody can see which. Most show many signs. Eight show none, and a study of real drives found the same: many die "
                     "without a warning.",
            expert="40 latent failures, skewed to high scores, 8 with no precursor at all."),
             when="only we can see this", lit=[f"points-{p}" for p in range(BANDS)],
             looks=[look(f"points-{p}", tone="second", cells=[("warn", DYING[p]), ("second", HEALTHY[p] // TEN if p == 0 else HEALTHY[p])]) for p in range(BANDS)]),
        _step("A year without the program", "last year", dict(
            novice="Nobody looks at the signs. Forty disks die when they like: before a presentation, on a journey, on the last day of the quarter. Forty people call for help with a laptop that no "
                   "longer starts.",
            standard="Without the program nobody looks. All 40 disks die in use, and each death is a laptop that will not start and a person who can't work.",
            expert="No monitoring: 40 unplanned failures."), line_at=NEVER),
        _step("On 800 of the thousand", "March", dict(
            novice="The program is now on 800 laptops. It looks at the disks, sends the signs to Dell, and from three points on a new disk is sent. Twenty-two people get one before anything happens. The 200 "
                   "laptops that were forgotten belong to people who travel, and there it is as it was before.",
            standard="The program runs on 800 laptops, and a part is sent from three points on. It catches 22 disks in time. On the 200 forgotten laptops nothing has changed, and they belong to the people "
                     "who travel.",
            expert="80% coverage, threshold 3: 22 caught, 18 missed, 5 false."), line_at=USUAL_LINE, covered=COVERED_PERCENT),
        _step("On all of them", "June", dict(
            novice=f"Now every laptop has it. {seen} dying disks are exchanged in time, in green. Twelve die all the same, because they showed too little. And {wrong} healthy disks were taken out, in "
                   "yellow. They had stumbled a few times and would have gone on for years.",
            standard=f"With the program everywhere {seen} of 40 are exchanged in time and 12 still die. {wrong} healthy disks are exchanged for nothing. Of 34 warnings, 28 were right.",
            expert="Threshold 3, full coverage: recall 70%, precision 82%."), line_at=USUAL_LINE),
        _step("Only the strongest signs", "September", dict(
            novice="The six needless exchanges annoy the help desk. So it acts only on the strongest warnings, from four points on. Three healthy disks are spared. But look at the column with three points. "
                   "It was green, and now it is orange: eight more disks die in use. You can move the line, and you can't get rid of it.",
            standard="Annoyed by the six, the help desk now acts from four points on. Three needless exchanges are saved, and eight more disks die in use. Each step of the line trades one kind of "
                     "mistake for the other.",
            expert="Threshold 4: 3 fewer false positives, 8 more misses. Recall 50%, precision 87%."), line_at=STRICT_LINE, hold=5),
        _step("The mailbox is opened once a month", "December", dict(
            novice="The old line is back, and all looks well. But the warnings go to a mailbox that somebody opens once a month. Half of the dying disks don't wait that long. The healthy ones do, of course, "
                   "and so all six of them are exchanged. A warning repairs nothing by itself.",
            standard="The old line is back, but the warnings go to a mailbox that is opened once a month. Half of the 28 are dead by then. The six healthy ones can wait and are exchanged as before. A "
                     "warning repairs nothing until somebody answers.",
            expert="Threshold 3, monthly triage: half the true positives expire, all the false ones survive."), line_at=USUAL_LINE, monthly=True, hold=4),
    ])


def _answer(line_at: int, covered: int, monthly: bool):
    well, in_time, died, wrong = year(line_at, covered, monthly)
    if line_at >= NEVER:
        said, tone = f"No healthy disk is touched, and all {died} dying ones die in use.", "off"
    else:
        said = (f"{in_time} {'is' if in_time == 1 else 'are'} exchanged in time and {died} die in use. "
                f"{wrong} healthy {'disk is' if wrong == 1 else 'disks are'} exchanged for nothing.")
        tone = "good" if in_time > died else "warn"
    return book(well, in_time, died, wrong), said, tone


WHAT_IF = what_if(
    "Move the line yourself",
    L(novice="Choose from how many points on a disk is exchanged. Try to get both mistakes to zero, the disks that die and the healthy ones that are taken out. Then see what the other two choices cost. "
             "The laptops are invented, so look at the direction and not at the digits.",
      standard="Choose the line, how many laptops have the program, and how often the warnings are read. No line brings both mistakes to zero. The counts are invented; the direction is the point.",
      expert="Threshold, coverage, triage delay. Illustrative data; no threshold zeroes both errors."),
    [("line", "Send a part from", [("1 point", 1), ("2 points", 2), ("3 points", 3), ("4 points", 4), ("5 points", 5), ("never", NEVER)], 2),
     ("covered", "Laptops with the program", [("1,000", 100), ("800", 80), ("500", 50)], 0),
     ("mail", "Warnings are read", [("the same day", False), ("once a month", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Healthy and exchanged, or Dell weighing signs",
    second="Laptops that are well, and the line drawn",
    good="Exchanged in time, or working as it should",
    warn="Dies first, or something is left undone",
    ledger={"Left alone, and well": "second", "Exchanged in time": "good", "Died first": "warn", "Exchanged for nothing": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
