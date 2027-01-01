"""Sixty months of one PC, beside an ordinary line that changes every year.

The ledger splits the 60 months into those that have passed, those still to come with
the same PC, and those in which the old and the new can both be had. The total never moves.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LIFE, NOTICE_AT, ORDINARY, TEST_COST, TRANSITION, UNCHANGED
from .leveling import L

ACT_PHASE = "stay"
ACT_TITLE = "Let five years pass, and count the tests"
INTRO = L(
    novice="A machine that examines blood has an ordinary PC inside. The machine was tested and approved together with exactly that PC. If the PC changes, the tests start "
           "again, and they are dear. This PC is sold to people for whom the best news is that nothing has changed.",
    standard="The Pro Slim Plus XE5 stays on sale for up to five years, for makers who build it into a device of their own. An ordinary PC line changes about once a "
             "year, and each change can mean a new round of tests.",
    expert="Long-life OEM desktop: up to 60 months on sale, managed transition included. The value is avoided recertification.")

MODELS = ceil(LIFE / ORDINARY)


def spans(month: int) -> tuple[int, int, int]:
    """Months that have passed, months to come with the same PC, and transition months to come."""
    return month, max(0, UNCHANGED - month), min(TRANSITION, LIFE - month)


def ordinary_tests(month: int, every: int = ORDINARY) -> int:
    """Rounds of tests by this month with an ordinary line: the first, and one for each new model."""
    return 1 + min(month, LIFE - 1) // every


def xe_tests(month: int) -> int:
    """With this PC: the first, and one for the successor, finished by the end of the transition."""
    return 2 if month >= LIFE else 1


def noticed(month: int) -> bool:
    return month >= NOTICE_AT


def in_transition(month: int) -> bool:
    return month >= UNCHANGED


def book(month: int):
    past, same, both = spans(month)
    return ledger("The 60 months in which this PC can be bought", "months",
                  [("Passed", past), ("To come, unchanged", same), ("To come, old and new together", both)],
                  "Longest time on sale", "arithmetic")


def _step(label: str, when: str, month: int, prose: dict[str, str], hold: int = 3) -> dict:
    past, same, both = spans(month)
    tests, mine = ordinary_tests(month), xe_tests(month)
    newer = min(month, LIFE - 1) // ORDINARY
    models = [look(f"model-{i + 1}", f"test {i + 1}" if i + 1 == tests else "gone", tone=("on" if i == 0 else "warn") if i + 1 == tests else "off") for i in range(tests)]
    late = in_transition(month)
    return step(
        L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(month),
        lit=["months", f"model-{tests}", "device", "pc-inside", "approval", "tests-ordinary", "tests-this", *(["notice"] if noticed(month) else []), *(["successor"] if late else [])],
        looks=[*models,
               look("months", f"month {month}", tone="on", cells=[("on", past), ("good", same), ("second", both)]),
               look("tests-ordinary", f"{tests} tests" if tests > 1 else "1 test", tone="warn" if tests > 1 else "on", fill=tests / MODELS),
               look("tests-this", f"{mine} tests" if mine > 1 else "1 test", tone="second" if mine > 1 else "on", fill=mine / MODELS),
               look("pc-inside", "the new one" if month >= LIFE else "the same", tone="second" if month >= LIFE else "good"),
               look("approval", "new" if month >= LIFE else "valid", tone="second" if month >= LIFE else "good"),
               look("newer-chips", f"{newer} newer" if newer else "none", tone="warn" if newer else "off", fill=newer / MODELS),
               look("notice", "given" if noticed(month) else "none yet", tone="second" if noticed(month) else "off"),
               look("successor", "on sale" if late else "not yet", tone="second" if late else "off")],
        lines=[line("months", "device", tone="second" if month >= LIFE else "good", weight=0.35), *([line("months", "successor", tone="second", weight=0.35)] if late else [])],
        readouts=[readout("tests with ordinary PCs", str(tests)), readout("tests with this one", str(mine)),
                  readout("spent less so far", f"${(tests - mine) * TEST_COST:,}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A PC inside a machine", dict(
            novice="This is a machine in a hospital laboratory. It examines blood. Open its door and there is a small desktop PC, not much bigger than a thick dictionary. "
                   "Patients never see it, and most of the staff don't know that it is there.",
            standard="A blood analyser with an ordinary desktop inside. The analyser's maker buys the PC, loads its own program and builds it in.",
            expert="Embedded desktop in a regulated device."),
             when="before the start", lit=["device", "pc-inside"], looks=[look("pc-inside", "a desktop", tone="on")]),
        step(L, SETUP, "The approval names the PC", dict(
            novice="Before a hospital may use the machine, it is tested for months, and somebody signs a paper. The paper covers the machine exactly as it was tested, PC and all. "
                   "Put a different PC in, even a better one, and the maker has to show again that everything still works.",
            standard="The approval covers the analyser as it was tested, with this PC in it. A different PC, even a better one, means testing again, "
                     "for $60,000 in this story.",
            expert="Approval is tied to the tested configuration. Hardware change triggers re-verification, $60k here."),
             when="before the start", lit=["device", "pc-inside", "approval"],
             looks=[look("pc-inside", "tested", tone="on"), look("approval", "signed", tone="good")]),
        _step("Tested and approved", "month 0", 0, dict(
            novice="The machine goes on sale. The long row in the middle is five years, one square for a month. Green squares are months in which the same PC can still be bought. "
                   "The blue ones at the end are months in which the old and the new are sold side by side.",
            standard="The analyser is approved with this PC. The row shows the 60 months ahead: 51 unchanged in green, and nine in blue when a successor is sold beside it. "
                     "Above are the models of an ordinary line.",
            expert="Month 0. 51 months static, 9 of overlap. Ordinary line above, one model a year.")),
        _step("The ordinary line moves on", "month 12", 12, dict(
            novice="A year has gone, in yellow. In the row at the top, the ordinary PC has been replaced by a newer one. A maker who had built that one in would now pay for a "
                   "second round of tests. In the row below nothing has changed.",
            standard="After a year the ordinary line has its next model, and with it a second test. This PC is the same as in month 0.",
            expert="Month 12: ordinary line at its second model, second test. XE5 unchanged.")),
        _step("Three years, and nothing has happened", "month 36", 36, dict(
            novice="Three years are over. The top row is at its fourth PC, and that means a fourth round of tests. Below, a hospital orders a spare and gets exactly the PC "
                   "that was approved at the start. There is nothing to report. That is what the maker has paid for.",
            standard="The ordinary line is at its fourth model and fourth test. This PC still has the same parts and takes the same copy of the program. Nothing has "
                     "happened, and that is the product: three tests, or $180,000, not spent.",
            expert="Month 36: four tests against one, $180k avoided. Same bill of materials, same image."), hold=5),
        _step("Word that the end is coming", "month 45", 45, dict(
            novice="Now a letter comes. In half a year there will be a new model. The maker can plan the next tests in peace. Look at the bar on the right as well: three newer kinds of "
                   "chip have come out, and this PC is still sold with the old one.",
            standard="Six months before the change the maker is told. The price shows at the right: three generations of chips have appeared since, and this one is "
                     "still sold as new with the first.",
            expert="Month 45: notice, six months ahead (XE4 figure). Silicon is three generations old.")),
        _step("The old and the new side by side", "month 51", 51, dict(
            novice="The new model is on sale, and so is the old one. For nine months the maker can build machines with the old PC while testing one with the new. "
                   "Nobody has to stop the factory.",
            standard="For nine months both can be bought. Analysers go on being built with the old PC while the new one is tested. The ordinary line is at its "
                     "fifth test.",
            expert="Month 51: nine-month overlap. Ship old, qualify new."), hold=4),
        _step("The last one is sold", "month 60", 60, dict(
            novice="After five years the last one is sold. The machine has a new approval with the new PC, and the next five years can begin. It took two rounds of tests in all. "
                   "The ordinary PCs took five.",
            standard="The last one is sold, and the analyser is approved with the successor: two tests against five. Dell says \"up to\" five years, so the date belongs in "
                     "the contract.",
            expert="Month 60: two tests against five. The term is a maximum; get dates in writing."), hold=4),
    ])


_SOLD = {0: "no time yet", 12: "1 year", 24: "2 years", 36: "3 years", NOTICE_AT: "3 years and 9 months", UNCHANGED: "4 years and 3 months", LIFE: "5 years"}


def _answer(month: int, every: int, cost: int):
    other, mine = ordinary_tests(month, every), xe_tests(month)
    spared = other - mine
    span = f"After {_SOLD[month]}" if month else "On the first day"
    rounds = f"{mine} round{'s' if mine > 1 else ''} of tests"
    if not spared:
        return book(month), f"{span} both have needed {rounds}. If the device isn't sold for longer, the ordinary PC is the better buy.", "off"
    said = f"{span} an ordinary PC has needed {other} rounds of tests and this one {mine}."
    if not cost:
        return book(month), f"{said} They cost nothing, so the ordinary PC is the better buy.", "off"
    return book(month), f"{said} That spares ${spared * cost:,}.", "good"


WHAT_IF = what_if(
    "Your own device",
    L(novice="Your device went on sale together with this PC. Choose how long ago that was, how often an ordinary PC would change, and what a round of tests costs you. Look for the case in which this PC saves nothing.",
      standard="Your device went on sale together with this PC. Choose how long it has been sold, how often an ordinary line changes and what a round of tests costs. With a short life, or tests that cost nothing, the "
               "ordinary PC wins.",
      expert="Recertifications avoided, by product life, refresh interval and cost."),
    [("sold", "Your device has been sold for", [(text, month) for month, text in _SOLD.items()], 6),
     ("every", "An ordinary PC changes every", [("12 months", 12), ("18 months", 18), ("24 months", 24)], 0),
     ("cost", "A round of tests costs", [("nothing", 0), ("$5,000", 5_000), ("$60,000", TEST_COST), ("$500,000", 500_000)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Months that have passed, and a first test",
    second="The successor, word of it, and the overlap",
    good="The same PC, still approved",
    warn="Ordinary PCs that changed, and their tests",
    off="Gone, or not yet",
    ledger={"Passed": "on", "To come, unchanged": "good", "To come, old and new together": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert MODELS == 5
