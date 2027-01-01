"""1,000 PCs and one update: how many are well, broken or still without it.

A PC in the first group sees an update on its first day. A PC in the other group
sees it only when the update is older than the waiting days, and never if IT has
blocked it by then.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BLOCK_DAY, FAULT_PERCENT, FIRST, MAX_WAIT_DAYS, PCS, REST, WAIT_DAYS
from .leveling import L

ACT_PHASE = "rings"
ACT_TITLE = "Let fifty PCs go first"
#: How many PCs one square of the large group stands for.
PER_SQUARE = 5
INTRO = L(
    novice="PCs need updates, and once in a while an update breaks something. This page follows one bad update through a company with a thousand PCs, first when "
           "everybody takes it on the same day and then when fifty PCs take it two weeks before the others. At the end comes an update that nobody should wait for.",
    standard="Dell Client Device Manager can hide updates from a PC until they are a set number of days old. Give fifty PCs no waiting time and the other 950 two "
             "weeks, and a bad update breaks six PCs and not 120. A repair that is urgent waits the same two weeks.",
    expert="Pilot ring at 0 days, broad ring at 14. A 12% fault hits 6 of 1,000, not 120. Security fixes sit out the same delay.")


def reaches_rest(age: int, wait: int, blocked_on: int | None) -> bool:
    """Whether the large group has an update that came out ``age`` days ago."""
    if wait > 0 and age < wait:
        return False
    return blocked_on is None or blocked_on >= wait


def broken(pcs: int) -> int:
    return pcs * FAULT_PERCENT // 100


def count(first: int, rest_has_it: bool, faulty: bool) -> tuple[int, int, int]:
    """PCs that have the update and are well, are broken by it, or are without it."""
    have = PCS if rest_has_it else first
    bad = broken(have) if faulty else 0
    return have - bad, bad, PCS - have


def book(well: int, bad: int, without: int):
    return ledger("Where the 1,000 PCs stand", "PCs",
                  [("With the update, and well", well), ("Broken by the update", bad), ("Without the update", without)], "All PCs of the company", "arithmetic")


def squares(pcs: int) -> int:
    """Squares of the large group that hold at least one of ``pcs``."""
    return -(-pcs // PER_SQUARE)


def _step(label: str, when: str, rows: tuple[int, int, int], prose: dict[str, str], *, lit: list[str], first: tuple[int, int, int], rest: tuple[int, int],
          looks: list, lines: list, age: int, hold: int = 3) -> dict:
    """``first`` is well, broken and without in the first group; ``rest`` is broken and without in the other."""
    f_well, f_bad, f_none = first
    r_bad, r_none = rest
    r_well = REST - r_bad - r_none
    f_text = f"{f_bad} broken" if f_bad else ("all well" if not f_none else f"{f_well} well")
    r_text = f"{r_bad} broken" if r_bad else ("all well" if not r_none else "without it")
    all_squares = REST // PER_SQUARE
    bad = squares(r_bad)
    grids = [
        look("first-group", f_text, tone="warn" if f_bad else "good", cells=[("good", f_well), ("warn", f_bad), ("off", f_none)]),
        look("large-group", r_text, tone="warn" if r_bad else "good" if not r_none else "off",
             cells=[("good", all_squares - bad if r_well else 0), ("warn", bad), ("off", all_squares if r_none else 0)]),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=[*looks, *grids], lines=lines, hold=hold, book=book(*rows),
                readouts=[readout("days since it came out", str(age)), readout("PCs broken", str(rows[1]))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A program on every PC looks for updates", dict(
            novice="Every PC in the company has a small program from Dell. It looks for new versions of the software that runs the PC's own parts, such as the screen, "
                   "the network and the battery, and installs them. Dell tests each one, but no maker can test every PC with every program a company uses.",
            standard="Dell Client Device Manager runs on every PC, looks for new drivers and firmware and installs them. Dell tests them, and still can't have every "
                     "PC with every program on its table.",
            expert="DCDM's update module (ex Dell Command Update) on each client: drivers, BIOS, firmware."),
             when="an ordinary week", lit=["update", "first-group", "large-group"],
             looks=[look("update", "tested", tone="on"), look("first-group", cells=[("second", FIRST)]), look("large-group", cells=[("second", REST // PER_SQUARE)])]),
        step(L, SETUP, "Two groups, two numbers", dict(
            novice="IT can give each PC a rule: show me only updates that are older than a certain number of days. Here fifty PCs from all departments get the number "
                   "zero and see everything at once. The other 950 get fourteen. In the large picture one square stands for five PCs.",
            standard="One rule hides updates younger than a set number of days, from 0 to 45. Fifty PCs from all departments get 0 days, the other 950 get 14. One "
                     "square in the large group is five PCs.",
            expert="Delay Days: 0 for the pilot of 50, 14 for the broad ring of 950. Range 0 to 45."),
             when="IT sets it up", lit=["first-rule", "large-rule"],
             looks=[look("first-rule", "0 days"), look("large-rule", f"{WAIT_DAYS} days", tone="second"),
                    look("first-group", "50 PCs", tone="on", cells=[("on", FIRST)]), look("large-group", "950 PCs", tone="second", cells=[("second", REST // PER_SQUARE)])],
             lines=[line("first-rule", "first-group", moving=False), line("large-rule", "large-group", tone="second", moving=False)]),
        _step("Everybody at once, and it is faulty", "day 0, without groups", count(PCS, True, True), dict(
            novice="First the old way, with no waiting for anyone. An update comes out, and all thousand PCs take it the same day. It has a fault that shows on twelve "
                   "PCs in a hundred. By evening 120 people can't work.",
            standard="Without groups all 1,000 PCs take the update on its first day. It has a fault that hits 12% of them, so 120 PCs break at the same time.",
            expert="No rings: 12% of 1,000 = 120 down on day 0."),
              lit=["update", "first-group", "large-group", "help-desk"], first=(44, 6, 0), rest=(114, 0), age=0,
              looks=[look("update", "faulty", tone="warn"), look("first-rule", "0 days", tone="off"), look("large-rule", "0 days", tone="off"),
                     look("help-desk", "120 calls", tone="warn")],
              lines=[line("update", "first-rule", weight=0.2), line("update", "large-rule", weight=0.9), line("first-rule", "first-group", weight=0.2),
                     line("large-rule", "large-group", weight=0.9), line("first-group", "help-desk", tone="warn", weight=0.3)]),
        _step("Fifty go first", "day 0, with groups", count(FIRST, False, True), dict(
            novice="The same bad update, now with the two groups. Only the fifty PCs of the first group can see it. Twelve in a hundred break again, and of fifty that is "
                   "six. The other 950 don't know that there is an update, because for them it is too young.",
            standard="Same update, same fault. Only the first group sees it, and 12% of 50 are 6. For the other 950 the update is still too young to be shown.",
            expert="Pilot only: 6 down. 950 filtered by Delay Days."),
              lit=["update", "first-rule", "first-group", "large-rule", "help-desk"], first=(44, 6, 0), rest=(0, REST), age=0, hold=5,
              looks=[look("update", "faulty", tone="warn"), look("first-rule", "0 days"), look("large-rule", "day 0 of 14", tone="second", fill=0),
                     look("help-desk", "6 calls", tone="warn")],
              lines=[line("update", "first-rule", weight=0.2), line("update", "large-rule", tone="second", moving=False), line("first-rule", "first-group", weight=0.2),
                     line("first-group", "help-desk", tone="warn", weight=0.2)]),
        _step("IT blocks it for everybody", "day 2", (44, 0, 956), dict(
            novice="Six people have called, and IT sees what they have in common. It puts the update on a list of blocked ones. From now on no PC is offered it, not even "
                   "when the fourteen days are over. The six PCs are repaired by hand. The other 44 have it and run well, so they keep it.",
            standard="Six calls point to one update, and IT blocks it. A blocked update is skipped from then on, also after day 14. The six are put right by hand; the 44 "
                     "that run well with it keep it.",
            expert="Blocked on day 2: skipped at scan and install, logged. Six fixed by hand, 44 keep it, 956 without."),
              lit=["block-list", "first-group", "help-desk"], first=(44, 0, 6), rest=(0, REST), age=BLOCK_DAY,
              looks=[look("update", "blocked", tone="off"), look("first-rule", "0 days", tone="off"),
                     look("large-rule", "day 2 of 14", tone="second", fill=BLOCK_DAY / WAIT_DAYS),
                     look("block-list", "1 update", tone="warn"), look("help-desk", "6 repaired", tone="good")],
              lines=[line("help-desk", "first-group", tone="good", weight=0.2)]),
        _step("A corrected one gets through", "14 days after the new one", count(FIRST, True, False), dict(
            novice="Dell brings out a corrected version. The first fifty take it on the first day, nobody calls, and after fourteen days it appears on the other 950 PCs "
                   "as well. By then it has been in use on real desks for two weeks. The price is that 950 PCs went without a good update for fourteen days each.",
            standard="The corrected update runs on the first 50 for 14 days without a call, and then the 950 get it. Waiting cost 950 PCs 14 days each, 13,300 days in "
                     "all, for an update that was fine from the start.",
            expert="Fixed release soaks 14 days on the pilot, then goes broad. Cost: 13,300 PC-days of delay."),
              lit=["update", "large-rule", "large-group"], first=(FIRST, 0, 0), rest=(0, 0), age=WAIT_DAYS,
              looks=[look("update", "corrected", tone="good"), look("first-rule", "0 days"), look("large-rule", "14 of 14", tone="good", fill=1),
                     look("block-list", "the old one", tone="off"), look("help-desk", "no calls", tone="off")],
              lines=[line("update", "large-rule", tone="good", weight=0.9), line("large-rule", "large-group", tone="good", weight=0.9)]),
        _step("An urgent repair waits as well", "day 13 of a security repair", count(FIRST, False, False), dict(
            novice="Now an update comes that closes a hole through which burglars are already getting into PCs elsewhere. The rule knows only how old an update is. On the "
                   "thirteenth day 950 PCs still don't have it. IT has to notice and set the number to zero for this once, or the rule keeps the door open.",
            standard="A repair for a hole that is already being used comes out, and the same 14 days apply. On day 13 there are 950 PCs without it. Dell's list of rules has "
                     "one number of days and mentions no exception, so IT has to lower it by hand.",
            expert="In-the-wild CVE fix, day 13: 950 still exposed. One Delay Days value; no documented per-severity exemption."),
              lit=["urgent-repair", "large-rule", "large-group"], first=(FIRST, 0, 0), rest=(0, REST), age=WAIT_DAYS - 1, hold=4,
              looks=[look("urgent-repair", "day 13", tone="warn"), look("first-rule", "0 days"),
                     look("large-rule", "day 13 of 14", tone="warn", fill=(WAIT_DAYS - 1) / WAIT_DAYS), look("help-desk", "no calls", tone="off")],
              lines=[line("urgent-repair", "first-rule", weight=0.2), line("urgent-repair", "large-rule", tone="warn", moving=False), line("first-rule", "first-group", weight=0.2)]),
    ])


#: What comes out, on which day the company is looked at: (faulty, day).
_CASES = [("A faulty one, blocked on day 2", (True, 2)), ("A faulty one, blocked on day 10", (True, 10)), ("An urgent good one, seen on day 10", (False, 10))]


def _answer(first: int, wait: int, what: tuple[bool, int]):
    faulty, day = what
    out = reaches_rest(day, wait, day if faulty else None)
    well, bad, without = count(first, out, faulty)
    left = wait - day
    if faulty and out:
        said, tone = f"{bad} PCs break: with {wait} days of waiting the update reached everybody before IT blocked it on day {day}.", "warn"
    elif faulty:
        said, tone = f"{bad} PCs break, all in the first group. The other {PCS - first} never see the update.", "good"
    elif out:
        said, tone = f"All {PCS:,} PCs have the repair on day {day}.", "good"
    else:
        said, tone = f"On day {day} there are {without} PCs without the repair, and they wait another {left} days.", "warn"
    return book(well, bad, without), said, tone


WHAT_IF = what_if(
    "Set the two numbers yourself",
    L(novice="Choose how many PCs go first and how many days the others wait. Then see what a bad update does, and what an urgent one does. No single number of days is "
             "good for both.",
      standard="Choose the size of the first group and the waiting days, then the update that comes out. The wait only helps if it is longer than IT needs to notice, "
               "and every day of it delays the urgent repair too.",
      expert="Pilot size, delay and time to block. The delay must exceed detection time; the same delay is exposure for a CVE fix."),
    [("first", "PCs that go first", [(str(n), n) for n in (25, 50, 100, 200, 400)], 1),
     ("wait", "Days the others wait", [(str(n), n) for n in (0, 7, WAIT_DAYS, 30, MAX_WAIT_DAYS)], 2),
     ("what", "What comes out", _CASES, 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="An update on its way, and the first group",
    second="PCs still waiting, and the rule for them",
    good="With the update, and well",
    warn="Faulty, broken or urgent",
    off="Without the update, or nothing to do",
    ledger={"With the update, and well": "good", "Broken by the update": "warn", "Without the update": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
