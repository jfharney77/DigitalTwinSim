"""Four hundred machines in a cloud, and a plan that knows them by name or by a word.

A machine is a number, whether it is running, and the word on its label. A plan
is a list of numbers or a word. Nobody is told about a machine that the plan
doesn't mean.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AT_FIRST, IN_ALL, MISTYPED, NEW_WORD, RENAMED, RUNS_AT, WORD, WRONG
from .leveling import L

ACT_PHASE = "label"
ACT_TITLE = "Save four hundred machines every night, and see who is left out"
INTRO = L(
    novice="A company rents its computers from a cloud, and new ones are switched on every day. Somebody has to make sure that all of them are backed up. A list of names is out of date the day it's finished. So this service "
           "goes by a label: whatever carries the word is saved. Watch how well that works, and what one capital letter can do.",
    standard="Cloud Snapshot Manager can protect machines by the tag they carry. A machine made on Tuesday with the right word is saved that night, and nobody had to add it. One with a wrong word is left out, "
             "and the nightly report shows no error.",
    expert="Tag-based protection plans: auto-enrollment by exact key and value. Mis-tagged resources are silently out of scope.")


class Machine(NamedTuple):
    n: int
    running: bool
    label: str


class Plan(NamedTuple):
    """By a list of numbers, or by a word."""
    names: frozenset[int] = frozenset()
    word: str = ""


def means(plan: Plan, m: Machine, exact: bool = True) -> bool:
    """Whether a plan covers a machine. Amazon compares the word letter by letter, Microsoft ignores capitals."""
    if plan.word:
        return m.label == plan.word if exact else m.label.lower() == plan.word.lower()
    return m.n in plan.names


def next_run(born_hour: float) -> float:
    """The first nightly run after a machine is born, in hours since the first midnight."""
    days = int(born_hour // 24)
    tonight = days * 24 + RUNS_AT
    return tonight if born_hour <= tonight else tonight + 24


def night(plan: Plan, field: list[Machine], exact: bool = True) -> tuple[list[int], int]:
    """The machines that are saved, and how many of the jobs that were started have failed."""
    jobs = [m.n for m in field if m.running and means(plan, m, exact)]
    return jobs, 0


def mistyped(count: int) -> set[int]:
    """The machines with a wrong word, spread over the whole field."""
    return {(i * IN_ALL // count) + (i * 7) % (IN_ALL // count) for i in range(count)} if count else set()


def field_of(running: int, wrong: set[int] = frozenset(), wrong_word: str = WRONG) -> list[Machine]:
    return [Machine(n, n < running, wrong_word if n in wrong else WORD) for n in range(IN_ALL)]


LIST = Plan(names=frozenset(range(AT_FIRST)))
BY_WORD = Plan(word=WORD)
_TEAM = set(range(200, 200 + RENAMED))
_FIELDS = {
    "first": field_of(AT_FIRST), "later": field_of(IN_ALL), "typed": field_of(IN_ALL, mistyped(MISTYPED)), "renamed": field_of(IN_ALL, _TEAM, NEW_WORD),
}


def tally(plan: Plan, field: list[Machine], exact: bool = True) -> tuple[int, int, int]:
    saved = len(night(plan, field, exact)[0])
    running = sum(m.running for m in field)
    return saved, running - saved, IN_ALL - running


def book(saved: int, missed: int, to_come: int):
    return ledger("Last night", "machines", [("Saved", saved), ("Running and not saved", missed), ("Not there yet", to_come)], "Machines after three months", "arithmetic")


def _cells(plan: Plan, field: list[Machine]):
    done = set(night(plan, field)[0])
    return [("good" if m.n in done else "warn" if m.running else "off", 1) for m in field]


def _step(label: str, when: str, plan: Plan, field: list[Machine], prose: dict[str, str], *, lit: list[str], asked: str = "", hold: int = 3) -> dict:
    saved, missed, to_come = tally(plan, field)
    errors = night(plan, field)[1]
    by_word = bool(plan.word)
    looks = [look("field", f"{saved} saved, {missed} not" if missed else f"{saved} saved", tone="warn" if missed else "good", cells=_cells(plan, field)),
             look("list", f"{len(plan.names)} names" if not by_word else "put away", tone="off" if by_word else "on"),
             look("word", f"\"{plan.word}\"" if by_word else "not used", tone="on" if by_word else "off"),
             look("timetable", f"0{RUNS_AT}:00", tone="second"), look("snapshots", f"{saved} made", tone="good", fill=saved / IN_ALL),
             look("nightly-report", "no errors" if not errors else f"{errors} errors", tone="good"),
             look("left-out", asked or "nobody asks", tone="second" if asked else "off")]
    lines = [line("word" if by_word else "list", "field", weight=0.5), line("field", "snapshots", tone="good", weight=0.2 + 0.7 * saved / IN_ALL)]
    if asked:
        lines.append(line("field", "left-out", tone="second", weight=0.3))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(saved, missed, to_come),
                readouts=[readout("saved last night", f"{saved} of {saved + missed} running"), readout("errors in the report", str(errors))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Machines that come and go", dict(
            novice="Each small square is a computer that a company rents in Amazon's cloud. Nobody has ever touched one. A programmer clicks, and a new one is running a minute later. Another click, and it's gone. Today there are 300, "
                   "in blue. The dark squares are machines that don't exist yet.",
            standard="Each square is a virtual machine, here in Amazon's cloud. There are 300 today, shown in blue. In three months there will be 400. Programmers start and stop them, and nobody tells the person in charge of backup.",
            expert="300 instances now, 400 in three months, provisioned by dev teams."),
             when="in spring", lit=["field"], looks=[look("field", "300 running", tone="second", cells=[("second", AT_FIRST), ("off", IN_ALL - AT_FIRST)])]),
        step(L, SETUP, "A plan has to know whom it means", dict(
            novice=f"Every night at two the service goes over the field and takes a snapshot of each machine it is meant to save, which is a picture of its disk at that moment. But which machines are meant? "
                   "There are two ways to tell it. You can hand it a list of names. Or you can give it a word, and it takes every machine that has this word on its label.",
            standard="A plan has a timetable, here every night at 02:00, and a rule for whom it means. Either you pick the machines one by one, or you name a tag, a label that every machine in a cloud can carry.",
            expert="Protection plan: schedule plus scope, by resource list or by tag key and value."),
             when="in spring", lit=["list", "word", "timetable", "snapshots"],
             looks=[look("list", "way one", tone="on"), look("word", "way two", tone="on"), look("timetable", f"0{RUNS_AT}:00", tone="second"), look("snapshots", "go here", tone="good")]),
        _step("A list of 300 names", "the first night", LIST, _FIELDS["first"], dict(
            novice="Somebody has sat down for a day and ticked all 300 machines. That night every one of them is saved. They are the green squares.",
            standard="All 300 machines were picked by hand, and all 300 are saved. Green stands for a machine that was saved last night.",
            expert="Resource-based plan, 300 of 300."), lit=["list", "field", "snapshots"]),
        _step("Three months later", "a night in summer", LIST, _FIELDS["later"], dict(
            novice="Now 400 machines are running. The list still has 300 names, because nobody has looked at it since spring. The 100 new machines are orange: they're running, and nobody saves them. Ask yourself who should have known.",
            standard="100 machines have been added and the list hasn't changed. They run and aren't saved. Orange stands for that.",
            expert="List drift: 100 of 400 uncovered."), lit=["list", "field"]),
        _step("The plan goes by a word", "the next night", BY_WORD, _FIELDS["typed"], dict(
            novice="The list goes into the bin. The plan now says: save whatever carries the word \"backup\". At one stroke the new machines are in, and any machine that somebody starts tomorrow with this word is saved tomorrow night. "
                   "Nobody has to tell anybody. But look at the twenty orange squares. Somebody typed \"Backup\" there, with a capital B. To this cloud that is another word.",
            standard="The plan names a tag and no machines. All machines with the word \"backup\" are saved, the new ones included, and one that is started tomorrow joins by itself at the next run. On 20 machines the "
                     "word is \"Backup\", with a capital, and Amazon's cloud tells the two apart. They're left out, and nothing says so.",
            expert="Tag-based plan: auto-enrollment. 380 of 400; 20 keyed \"Backup\" on AWS don't match."), lit=["word", "field", "snapshots"], hold=5),
        _step("Ask for those left out", "the morning after, and the next night", BY_WORD, _FIELDS["later"], dict(
            novice="The service can write a report of a different kind. It doesn't list what went wrong but which machines nobody saves. It finds the twenty. Somebody corrects the label on each, and the next night all 400 are green.",
            standard="One of the service's reports is called Unprotected Resources and lists the machines that no plan covers. It finds the 20. Their labels are corrected, and the next night all 400 are saved.",
            expert="Scheduled Unprotected Resources report surfaces the 20. Re-tag: 400 of 400."), lit=["left-out", "field"], asked="found 20", hold=4),
        _step("A team tidies up its labels", "a night in autumn", BY_WORD, _FIELDS["renamed"], dict(
            novice="This is the price. A team likes order and changes its labels from \"backup\" to \"bkp\", on 150 machines. They have never heard of this plan. That night 250 machines are saved. The nightly report "
                   "shows no errors, because every job that was started went well. The safety of 150 machines hung on one word, and other people could change it.",
            standard="A team renames its labels on 150 machines from \"backup\" to \"bkp\". The plan no longer means them. All 250 jobs of that night end well, so the nightly report shows no errors. Only the "
                     "report of unprotected machines would show it, and nobody had ordered it for every week.",
            expert="Retag by another team: 150 drop out of scope. 250 jobs, 0 failures. Schedule the unprotected report and restrict tag edits."),
              lit=["field", "nightly-report", "word", "left-out"], hold=4),
    ])


_LABELS = [("\"Backup\", with a capital", WRONG), ("\"bakup\", a letter missing", "bakup"), ("no label at all", "")]


def _answer(plan: Plan, exact: bool, wrong: int, word: str):
    field = field_of(IN_ALL, mistyped(wrong), word)
    saved, missed, to_come = tally(plan, field, exact)
    if missed == 0:
        said, tone = "All 400 are saved." + (" On Microsoft's cloud a capital letter makes no difference." if wrong else ""), "good"
    elif plan.word:
        said, tone = f"{missed} of {IN_ALL} machines aren't saved, and the nightly report shows no errors.", "warn"
    else:
        said, tone = f"{missed} of {IN_ALL} machines aren't saved: they are the ones that came after the list was made. The labels play no part.", "warn"
    return book(saved, missed, to_come), said, tone


WHAT_IF = what_if(
    "Write the plan, then make a mistake",
    L(novice="All 400 machines are running. Choose how the plan knows them and in which cloud they are, how many have a wrong label, and what is wrong with it. Look for the mistake that one cloud forgives and the other doesn't.",
      standard="All 400 machines are running. Choose list or label, the cloud, and the mistake. A capital letter costs you machines on Amazon's cloud and none on Microsoft's.",
      expert="Scope type, provider case rules, mis-tag count and kind."),
    [("plan", "The plan goes by", [("a list of 300 names", ("list", True)), ("a label, on Amazon", ("word", True)), ("a label, on Microsoft", ("word", False))], 1),
     ("wrong", "Machines with a wrong label", [(str(n), n) for n in (0, 5, 20, 50, 100)], 2),
     ("word", "What is wrong with it", _LABELS, 0)],
    lambda plan, wrong, word: _answer(BY_WORD if plan[0] == "word" else LIST, plan[1], wrong, word))


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The rule that picks the machines",
    second="Running, or the service's clock and search",
    good="Saved, or a report without errors",
    warn="Running and not saved",
    off="Not there yet, or not in use",
    ledger={"Saved": "good", "Running and not saved": "warn", "Not there yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
