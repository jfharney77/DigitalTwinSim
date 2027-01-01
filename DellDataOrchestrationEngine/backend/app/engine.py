"""Ten thousand pictures, and who gets to see which of them.

The ledger splits them into settled by the program and right, looked at by people, and
settled by the program and wrong. The pile never gets larger or smaller.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FIRST, LOT, NEW_CAMERA, NOBODY, PICTURES, SECOND, SECONDS
from .leveling import L

ACT_PHASE = "teach"
ACT_TITLE = "Teach a program to see bad welds, and watch what people get to see"
INTRO = L(
    novice="A factory has ten thousand pictures of welds and wants a computer program that spots the bad ones. The program has to be taught by people who look at pictures. So that they don't have to look at all of them, the program sorts beforehand and asks only when it is unsure. "
           "That saves a great deal of work. It also leaves one kind of mistake that nobody will ever see.",
    standard="Dell's Data Orchestration Engine can put a half-trained program in front of the people who label data. What the program is sure of passes, and what it is unsure of goes to a person. The work shrinks to a fifth. Mistakes made with full confidence reach nobody.",
    expert="Active learning with a confidence gate: labelling falls from 27.8 to 5.0 hours, and confident errors bypass review. Drift hides there until you sample at random.")

CELL = 50
Split = tuple[int, int, int]


def hours(seen: int, seconds: int = SECONDS) -> float:
    """What the people's part takes. It depends on nothing but how many pictures they see."""
    return seen * seconds / 3600


def wrong_share(split: Split) -> float:
    """How many of the pictures the program settled alone are wrong."""
    right, _, wrong = split
    return wrong / (right + wrong) if right + wrong else 0.0


def draw(split: Split, lot: int) -> tuple[Split, int]:
    """Show ``lot`` pictures from the sure ones to people as well: the new split, and how many of them were wrong."""
    right, seen, wrong = split
    found = round(lot * wrong_share(split))
    return (right - (lot - found), seen + lot, wrong - found), found


def after_scales(old: Split, new: Split, new_wins: bool) -> Split:
    """A program that loses the comparison never gets to work."""
    return new if new_wins else old


def book(split: Split):
    right, seen, wrong = split
    return ledger("The 10,000 pictures", "pictures", [("Settled alone, right", right), ("Seen by people", seen), ("Settled alone, wrong", wrong)], "All of them", "illustrative")


def _n(v: int) -> str:
    return f"{v:,}"


def _step(label: str, when: str, split: Split, prose: dict[str, str], *, program: str, scales: str = "", scales_tone: str = "off", raw: str = "10,000", raw_tone: str = "on", lot: int = 0, found: int = 0, learning: bool = True, hold: int = 3) -> dict:
    right, seen, wrong = split
    alone = right + wrong
    unsure = seen - lot
    has_program = alone > 0
    looks = [
        look("raw", raw, tone=raw_tone),
        look("program", program, tone="on" if has_program else "off"),
        look("sure", _n(alone + lot) if has_program else "none", tone="on" if has_program else "off"),
        look("unsure", _n(unsure), tone="second"),
        look("people", f"{hours(seen):.1f} hours", tone="second", fill=hours(seen) / hours(PICTURES)),
        look("lesson", "learns from them" if learning else "no lesson", tone="second" if learning else "off"),
        look("scales", scales or "nothing to weigh", tone=scales_tone),
        look("lot", f"{found} of {lot} wrong" if lot else "none drawn", tone="warn" if lot else "off"),
        look("store", f"{_n(wrong)} wrong, seen by nobody" if wrong else "all seen by people", tone="warn" if wrong > 1000 else "good", cells=[("good", (PICTURES - seen) // CELL - round(wrong / CELL)), ("second", seen // CELL), ("warn", round(wrong / CELL))]),
    ]
    lines = [line("raw", "program", tone="on" if has_program else "second", weight=0.6), line("program", "unsure", tone="second", weight=0.15 + unsure / PICTURES * 0.7), line("unsure", "people", tone="second", weight=0.15 + unsure / PICTURES * 0.7)]
    lit = ["raw", "program", "unsure", "people", "store"]
    if has_program:
        lines += [line("program", "sure", weight=0.15 + alone / PICTURES * 0.7), line("sure", "store", weight=0.15 + alone / PICTURES * 0.7)]
        lit.append("sure")
    lines.append(line("people", "store", tone="second", weight=0.3))
    if learning:
        lines.append(line("people", "lesson", tone="second", weight=0.3))
        lit.append("lesson")
    if scales:
        lines += [line("lesson", "scales", tone="second", weight=0.3), line("scales", "program", tone=scales_tone, weight=0.3, moving=scales_tone == "good")]
        lit.append("scales")
    if lot:
        lines += [line("store", "lot", tone="warn", weight=0.2), line("lot", "people", tone="warn", weight=0.2)]
        lit.append("lot")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(split),
                readouts=[readout("people work", f"{hours(seen):.1f} hours"), readout("settled without a person", _n(alone)), readout("of those, wrong", f"{wrong_share(split) * 100:.1f}%" if alone else "none")])


def simulate() -> list[IdeaState]:
    drawn, found = draw(NEW_CAMERA, LOT)
    return number([
        step(L, SETUP, "Ten thousand pictures and no teacher", dict(
            novice="The camera in the factory has taken ten thousand pictures of welds. A weld is a seam where two pieces of metal were melted together. A computer program could find the bad ones, if somebody first showed it which ones are bad. The big field on the right is all ten thousand, fifty to each "
                   "small square.",
            standard="10,000 pictures of welds, good and bad, and nobody has marked them yet. The field on the right shows all of them, 50 to a square. A program can learn to tell them apart only from pictures that a person has marked.", expert="10,000 unlabelled images, 50 per cell."),
             when="Monday", lit=["raw", "store"], looks=[look("raw", "10,000"), look("store", "none marked yet", tone="off")]),
        step(L, SETUP, "A loop with people in it", dict(
            novice="Dell's software connects the stations you see here. A program looks at each picture first. If it is sure, the picture takes the upper way. If it is unsure, the picture goes down to a table where people sit. What they decide becomes the next lesson for the program.",
            standard="The engine links these stations into a loop. A program looks first. Pictures it is sure of go straight to the store, and the others go to people, whose answers train the next version. Where \"sure\" begins is a threshold that somebody has to set.",
            expert="Pipeline: pre-annotate, confidence gate, human labelling and QA, retrain, compare. The gate is yours to configure."),
             when="Monday", lit=["program", "sure", "unsure", "people", "lesson", "scales", "engine"],
             looks=[look("program", "looks first"), look("sure", "no person"), look("unsure", "a queue", tone="second"), look("people", "decide", tone="second"), look("lesson", "teaches", tone="second"), look("scales", "tests it", tone="second"), look("engine", "links them all", tone="good")],
             lines=[line("raw", "program"), line("program", "sure"), line("program", "unsure", tone="second"), line("sure", "store"), line("unsure", "people", tone="second"), line("people", "lesson", tone="second"),
                    line("lesson", "scales", tone="second"), line("scales", "program", tone="second")]),
        _step("People look at everything", "week 1", NOBODY, dict(
            novice="At first there is no program worth asking. People look at every picture and say good or bad, ten seconds for each. That is almost twenty-eight hours, more than three working days of one person. The whole field turns blue, which means that a person has seen it.",
            standard="Without a program, people mark all 10,000 at ten seconds each: 27.8 hours. Blue means that a person has seen the picture.", expert="No model: 10,000 labels, 27.8 h."),
              program="none yet"),
        _step("A first program settles the easy ones", "week 2", FIRST, dict(
            novice="The program has learned from the first pictures. In the next ten thousand it is sure about six thousand, and those pass without a person. The green ones are right. The few orange ones are wrong. People see the other four thousand, and their work shrinks to eleven hours.",
            standard="In the next 10,000 the first program is sure of 6,000. Of those 5,700 are right, in green, and 300 are wrong, in orange. People see the 4,000 it is unsure of, in 11.1 hours. Each answer they give is a lesson.",
            expert="v1: 6,000 auto-accepted, 5% of them wrong. 4,000 to humans, 11.1 h."),
              program="first version"),
        _step("The second program needs less help", "week 3", SECOND, dict(
            novice="A new version has learned from those four thousand hard cases. Before it may work, it is weighed against the old one on pictures that were kept aside. It wins. Now people see only 1,800 pictures, which takes five hours, and there are half as many mistakes as a week ago.",
            standard="A copy of the program was trained on the corrections and compared with the old one on the same test pictures. It won. People now see 1,800 pictures in 5.0 hours, a fifth of the first week, and the mistakes have halved to 150.",
            expert="v2 wins on the held-out set: 1,800 to humans, 5.0 h, 150 confident errors."),
              program="second version", scales="the new one wins", scales_tone="good"),
        _step("A third one loses, and nothing changes", "week 4", after_scales(SECOND, FIRST, new_wins=False), dict(
            novice="A third version is weighed, and this time it is worse than the one at work. So it doesn't get the job, and everything stays as it was. The table is quiet, and the week looks like the one before.",
            standard="The next version loses the comparison, so the old one stays and all numbers are as in the week before. People have 5.0 hours of work.", expert="v3 loses, v2 stays. Unchanged: 1,800, 5.0 h."),
              program="second version", scales="the old one stays", scales_tone="second"),
        _step("The factory hangs up a new camera", "week 5", NEW_CAMERA, dict(
            novice="The factory buys a new camera, and the pictures look a little different. The program is as sure of itself as before, and now it is often wrong. Look at the orange squares: sixteen hundred mistakes. None of them went to the table, because only unsure pictures go there. The people have twenty "
                   "minutes more to do than last week. Nothing tells them.",
            standard="With the new camera the program settles 8,100 pictures alone, and 1,600 of them are wrong. That is one in five, where it was one in fifty-five. The people see 1,900 pictures, a hundred more than last week. The orange is visible to you and to nobody in the factory, because a mistake made with "
                     "confidence never reaches the table.",
            expert="Input drift: 8,100 auto-accepted at 20% error, against 1.8%. Human queue 1,900, up 6%. No alarm."),
              program="second version", raw="new camera", raw_tone="warn", hold=5),
        _step("Two hundred and fifty by lot", "week 5, Friday", drawn, dict(
            novice="There is a cure. Somebody draws 250 pictures blindly from the ones the program was sure of and puts them on the table. About fifty of them are wrong. In a normal week it would have been about five. Now everybody knows that something has changed. It cost 42 minutes, and it has to be done every week, also "
                   "in the weeks when it finds nothing.",
            standard=f"{LOT} pictures drawn at random from the sure ones go to people as well. {found} of them are wrong, where a normal week gives about five. That is the alarm that the queue never gave. The price is 42 minutes of work each week, and most weeks it finds nothing new.",
            expert="Random audit of 250 auto-accepted items: about 50 wrong against 5 expected. 42 min a week for drift detection."),
              program="second version", raw="new camera", raw_tone="warn", lot=LOT, found=found, hold=4),
    ])


_WEEKS = {"first": FIRST, "second": SECOND, "camera": NEW_CAMERA}


def _answer(week: str, lot: int, seconds: int):
    base = _WEEKS[week]
    split, found = draw(base, lot)
    work = f"People work {hours(split[1], seconds):.1f} hours."
    if not lot:
        return book(split), f"{work} The program made {_n(base[2])} mistakes on its own, and nobody has any way of knowing.", "warn"
    share = found / lot * 100
    what = f"{found} are wrong" if found != 1 else "1 is wrong"
    verdict = "Something is badly out of order" if share > 10 else "Nothing alarming"
    return book(split), f"{work} Of the {_n(lot)} drawn by lot about {what}, or {share:.0f}%. {verdict}.", "good" if share > 10 else "on"


WHAT_IF = what_if(
    "Draw some by lot",
    L(novice="Choose a week, how many of the sure pictures are drawn blindly for people to check, and how long one look takes. See how few are enough to notice the new camera.",
      standard="Choose the week, the size of the random check and the time for one picture. Even 50 pictures are enough to tell the camera's week from a normal one.", expert="Regime, audit size, seconds per item. n = 50 separates 20% from 2%."),
    [("week", "Which week", [("first program", "first"), ("second program", "second"), ("new camera", "camera")], 2),
     ("lot", "Drawn by lot", [("none", 0), ("50", 50), ("100", 100), ("250", 250), ("500", 500), ("1,000", 1000)], 0),
     ("seconds", "One look takes", [("5 seconds", 5), ("10 seconds", 10), ("30 seconds", 30)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The program at work",
    second="Seen by people, and what they teach",
    good="Settled alone and right, or a better version",
    warn="Settled alone and wrong, or a cause for alarm",
    ledger={"Settled alone, right": "good", "Seen by people": "second", "Settled alone, wrong": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert all(sum(s) == PICTURES for s in (NOBODY, FIRST, SECOND, NEW_CAMERA))
