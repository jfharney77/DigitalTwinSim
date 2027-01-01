"""120 hours of an incident team, bought in advance: where each of them goes in a year.

The ledger follows the hours. A clock beside it shows how long the company waited
on the bad morning, which is what the hours were bought for.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADVICE_H, ATTACK_WORK_H, BLOCK_H, BOUGHT, HOURS_ON_SALE, RETURN_WORK_H, TERM_MONTHS, TO_HELPER_H, TO_MEETING_H
from .leveling import L

ACT_PHASE = "retain"
ACT_TITLE = "One year with 120 hours in the glass"
INTRO = L(
    novice="When criminals lock a company's files, it needs people who have dealt with this before, and it needs them the same day. This contract has them ready. The company buys hours "
           "of their time in advance. The grid on the left is a glass with one square for each hour. Watch where they go in a year, and what is left at the end.",
    standard="The Incident Recovery Retainer is a year's contract for 60, 120 or 240 hours of an incident team. On the bad day the paperwork is done and the team knows the network. "
             "Whatever isn't used in twelve months is gone.",
    expert="Prepaid IR hours, 12-month term: 2 h to react, 6 h to remote response, no rollover.")


def charged(work_hours: float) -> int:
    """Hours taken from the glass for work from afar: whole blocks of four."""
    return int(-(-work_hours // BLOCK_H)) * BLOCK_H


def split(bought: int, work: tuple[float, ...], advice: int, month: int) -> tuple[int, int, int, int, int]:
    """Hours spent on attacks, on advice, still there and lapsed, and hours beyond what was bought."""
    asked = sum(charged(w) for w in work)
    attack = min(bought, asked)
    advised = min(bought - attack, advice)
    rest = bought - attack - advised
    over = month > TERM_MONTHS
    return attack, advised, 0 if over else rest, rest if over else 0, asked - attack


def first_helper() -> int:
    """Hours from the call until somebody works on it from afar, by Dell's targets."""
    return TO_MEETING_H + TO_HELPER_H


def book(attack: int, advised: int, there: int, lapsed: int):
    return ledger("The hours that were bought", "hours", [("Spent on the attack", attack), ("Spent on advice", advised), ("Still in the glass", there), ("Lapsed", lapsed)],
                  "Hours in the contract", "arithmetic")


def _calendar(month: int):
    done = min(month - 1, TERM_MONTHS)
    return look("calendar", f"month {month}" if month <= TERM_MONTHS else "year over", tone="on" if month <= TERM_MONTHS else "warn",
                cells=[("off", done), ("on", TERM_MONTHS - done)])


def _step(label: str, month: int, work: tuple[float, ...], advice: int, prose: dict[str, str], *, when: str, extra: tuple = (), lines: tuple = (), hold: int = 3) -> dict:
    attack, advised, there, lapsed, _ = split(BOUGHT, work, advice, month)
    lit = ["glass", "calendar", *[k.region_id for k in extra]]
    looks = [
        look("glass", f"{there} left" if month <= TERM_MONTHS else "0 left", tone="on" if there else "warn",
             cells=[("second", attack), ("good", advised), ("on", there), ("warn", lapsed)]),
        _calendar(month), *extra,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(attack, advised, there, lapsed),
                readouts=[readout("hours left", str(there)), readout("months left", str(max(0, TERM_MONTHS - month + 1)))])


def simulate() -> list[IdeaState]:
    a1, a2 = charged(ATTACK_WORK_H), charged(RETURN_WORK_H)
    lapsed = split(BOUGHT, (ATTACK_WORK_H, RETURN_WORK_H), ADVICE_H, TERM_MONTHS + 1)[3]
    return number([
        step(L, SETUP, "A glass of hours and a calendar", dict(
            novice="A company buys 120 hours of a team that helps after break-ins into computers. Each yellow square is one hour. Below on the right hangs a calendar with twelve leaves, one "
                   "for each month. The hours are good for as long as there are leaves.",
            standard="The company has bought the middle size, 120 hours, drawn as 120 yellow squares. The calendar has twelve leaves. Dell also sells 60 and 240 hours.",
            expert="120 h tier, 12-month term."),
             when="the purchase", lit=["glass", "calendar"], looks=[look("glass", f"{BOUGHT} hours", cells=[("on", BOUGHT)]), _calendar(1)]),
        step(L, SETUP, "The company next door has none", dict(
            novice="On the right is a second company. It has thought about such a contract, and the paper lies unsigned on a desk. On an ordinary day the two companies are equally well off.",
            standard="A second company of the same size has no contract. The paper has been on somebody's desk since spring. On a normal day that makes no difference.",
            expert="Control case: no retainer in place."),
             when="the same day", lit=["other-company", "other-paper", "other-clock"], looks=[look("other-paper", "not signed", tone="off"), look("other-clock", "no hurry", tone="off")]),
        _step("The first week goes into a plan", 1, (), 0, dict(
            novice="Before anything has happened, Dell's people spend a week looking at the company: where the copies of the data are, who may decide what, how the network is built. They "
                   "write it down. This week has its own hours, so the glass stays full.",
            standard="Dell looks at the recovery plan, the backups and the network for a week and writes a report. These hours, at most 40, are counted apart. The 120 are untouched.",
            expert="IR planning, up to 40 h, separate bucket. 120 h intact."), when="month 1", extra=(look("plan", "written", tone="good"),)),
        _step("The files are locked, and help comes the same day", 5, (ATTACK_WORK_H,), 0, dict(
            novice=f"On a Monday at eight, all files have a strange ending, and nothing opens. Somebody calls the number in the plan. Two hours later there is a meeting, and {TO_HELPER_H} hours after "
                   f"that somebody is at work on it. In the two weeks that follow they use {a1} hours, drawn blue. Next door, with the same trouble, they are still looking for someone to call.",
            standard=f"Dell's targets are 2 hours to a meeting and 6 more until someone works from afar, so {first_helper()} from the call. They are averages and no promises. The work takes {ATTACK_WORK_H} hours and is "
                     f"counted as {a1}, in blocks of four. The company next door first has to find a team, agree a price and sign.",
            expert=f"MTT react 2 h, remote 6 h, objectives without SLA. {ATTACK_WORK_H} h worked, {a1} h charged."), when="month 5, a Monday",
              extra=(look("attack", f"{a1} hours", tone="second"), look("helper", f"after {first_helper()} hours", tone="second"), look("other-clock", "hours to days", tone="warn"), look("other-paper", "not signed", tone="warn")),
              lines=(line("glass", "attack", tone="second", weight=a1 / BOUGHT), line("helper", "attack", tone="second", weight=0.4)), hold=5),
        _step("The same attack flares up again", 6, (ATTACK_WORK_H, RETURN_WORK_H), 0, dict(
            novice=f"Three weeks later one more computer turns out to be infected. The same people deal with it in {RETURN_WORK_H} hours. The contract counts in blocks of four, so {a2} hours leave the glass.",
            standard=f"One more machine is found, and the same team goes on with the same case. {RETURN_WORK_H} hours of work are counted as two blocks of four, {a2} hours. A separate attack later in the year would "
                     "need Dell's agreement.",
            expert=f"Same engagement continues: {RETURN_WORK_H} h worked, {a2} h charged. Terms assume one continuous engagement."), when="month 6",
              extra=(look("attack", f"{a1 + a2} hours", tone="second"), look("helper", "same people", tone="second")), lines=(line("glass", "attack", tone="second", weight=0.1), line("helper", "attack", tone="second", weight=0.2))),
        _step("Somebody remembers the calendar", 11, (ATTACK_WORK_H, RETURN_WORK_H), ADVICE_H, dict(
            novice=f"There are 64 hours left and two months to go. Someone notices, and orders {ADVICE_H} hours of help with the weak places that the first week found. The copies of the data are "
                   "tested, and two of them turn out to be useless. Better to know now.",
            standard=f"Hours that no attack needed may be used for advice. {ADVICE_H} go into testing the backups and closing gaps from the first week's report, drawn green.",
            expert=f"{ADVICE_H} h converted to IR advisory: restore tests, readiness gaps."), when="month 11", extra=(look("advice", f"{ADVICE_H} hours", tone="good"), look("plan", "gaps closed", tone="good")),
              lines=(line("glass", "advice", tone="good", weight=ADVICE_H / BOUGHT),)),
        _step("The year is over", 13, (ATTACK_WORK_H, RETURN_WORK_H), ADVICE_H, dict(
            novice=f"The last leaf has fallen. {lapsed} hours were not used, and now they are gone. They are not paid back, and they do not count for next year. If nothing had happened and nobody had looked at "
                   "the calendar, all 120 would have gone this way.",
            standard=f"The remaining {lapsed} hours lapse, drawn orange. They are neither paid back nor carried over. In a year with no attack and no advice it would be all 120.",
            expert=f"Term ends: {lapsed} h forfeited. No refund, no rollover."), when="month 13", extra=(look("drain", f"{lapsed} hours", tone="warn"),),
              lines=(line("glass", "drain", tone="warn", weight=lapsed / BOUGHT), line("calendar", "drain", tone="warn", weight=0.1)), hold=4),
    ])


def _answer(bought: int, work: tuple[int, ...], advice: int):
    attack, advised, there, lapsed, beyond = split(bought, work, advice, TERM_MONTHS + 1)
    if beyond:
        said, tone = f"The attack takes {beyond} hours more than were bought, and they cost extra. Nothing is left to lapse.", "warn"
    elif lapsed == bought:
        said, tone = f"A quiet year in which nobody looked at the calendar: all {bought} hours lapse.", "warn"
    elif lapsed:
        said, tone = f"{lapsed} of the {bought} hours lapse at the end of the year, and {attack + advised} were used.", "second"
    else:
        said, tone = f"Every one of the {bought} hours was used, and nothing lapses.", "good"
    return book(attack, advised, there, lapsed), said, tone


WHAT_IF = what_if(
    "A year of your own",
    L(novice="Choose how many hours you buy, how much work an attack makes, and whether you use left-over hours for advice before the year ends. A quiet year is good luck. See what it "
             "costs if nobody remembers the calendar.",
      standard="Choose the hours bought, the work an attack makes and the hours of advice. Buying more helps in a bad year and lapses in a good one, unless somebody plans the rest.",
      expert="Tier, IR workload, advisory conversion. Watch forfeiture and overrun."),
    [("bought", "Hours bought", [(str(h), h) for h in HOURS_ON_SALE], 1),
     ("work", "Work that the attack makes", [("no attack", ()), ("10 hours", (10,)), (f"{ATTACK_WORK_H} hours, then {RETURN_WORK_H} more", (ATTACK_WORK_H, RETURN_WORK_H)), ("90 hours", (90,)), ("150 hours", (150,)), ("300 hours", (300,))], 0),
     ("advice", "Advice before the year ends", [("nobody remembers", 0), ("40 hours", 40), ("whatever is left", 240)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Hours in the glass, and months still to come",
    second="The attack, and the help against it",
    good="Advice, and the plan",
    warn="Lapsed, or help that comes late",
    off="Months gone by, or nothing there yet",
    ledger={"Spent on the attack": "second", "Spent on advice": "good", "Still in the glass": "on", "Lapsed": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
