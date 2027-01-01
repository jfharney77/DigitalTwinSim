"""The retainer's tour: a bad Monday for two companies, and the end of the year for one."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-had-to-be-found"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one year of two companies. One has bought help in advance, and the other hasn't.",
            standard="Seven stops through a year with 120 prepaid hours: the plan, the attack, the advice and what lapses.", expert="IR retainer: response, conversion, forfeiture."),
    beats=[
        beat("a-glass-of-hours", "Hours in a glass", "A glass of hours and a calendar", ["glass", "calendar"], dict(
            novice="The grid on the left is a glass, and each yellow square in it is one hour of an expert's time. There are 120. The company has paid for them, and nothing has happened yet. The "
                   "calendar says how long they are good for.",
            standard="120 hours of an incident team, bought in advance, one square each. The calendar has twelve leaves, because the contract runs for a year.", expert="120 h prepaid, 12 months."), ms=20_000),
        beat("the-one-without", "The company next door", "The company next door has none", ["other-company"], dict(
            novice="The company on the right has no glass. There is a contract on a desk that nobody has signed. Today that makes no difference at all.",
            standard="For comparison there is a company without a contract. On an ordinary day it has saved money.", expert="No retainer: cheaper until it isn't."), whole=True, ms=18_000),
        beat("a-week-of-questions", "A week of questions", "The first week goes into a plan", ["plan", "glass"], dict(
            novice="The first week is for questions. Where are the copies? Who may switch things off? How does the network hang together? The answers go into a folder. Now imagine a Monday at "
                   "eight, four months later. Every file has a strange ending, and somebody calls the number in the folder.",
            standard="Dell spends the first week on plans, backups and the network, and these hours don't come out of the glass. Four months later, on a Monday at eight, every file is locked, and "
                     "somebody calls.",
            expert="Upfront assessment, separate hours. Then month 5: ransomware, 08:00."), whole=True, ms=26_000,
             question=question(L, dict(novice="They call at eight in the morning. When, by Dell's own targets, is the first expert at work on it?",
                                       standard="The call is made at 08:00. When does the first helper start to work, by Dell's targets?", expert="Call at 08:00: remote response starts when?"),
                               [(dict(novice="At ten, two hours later", standard="At 10:00", expert="10:00"), False),
                                (dict(novice="In the afternoon, at four", standard="At 16:00", expert="16:00"), True),
                                (dict(novice="A few days later, when the papers are signed", standard="After some days, once the terms are agreed", expert="Days, after contracting"), False)],
                               dict(novice="Two hours to a first meeting, and six more until somebody works on it. The papers were signed months ago.",
                                    standard="2 hours to the first meeting and 6 more to the first work from afar make 8. Ten o'clock is only the meeting.", expert="2 h react + 6 h remote = 8 h."))),
        beat(SIGNATURE_STEP_ID, "Nobody had to be found", "The files are locked, and help comes the same day", ["attack", "helper", "other-company"], dict(
            novice="It is the same Monday for both companies. On the left, somebody is at work by the afternoon, with a folder that says where everything is. Nobody had to be found, and nothing had to be "
                   "signed. On the right they are asking around for a name, then for a price, and then for a lawyer. That takes hours or days, and their files stay locked all the while. "
                   "Forty-eight squares have turned blue. That is what the help has cost.",
            standard="By Dell's targets someone works on it eight hours after the call, and already has the plan. The company next door is looking for a team and a price, for hours or for days. The attack "
                     "takes 48 of the 120 hours, in blue. Mind that the targets are averages, with no penalty behind them.",
            expert="8 h to remote response against hours to days on demand. 48 h charged. Objectives only, no SLA."), whole=True, ms=38_000),
        beat("in-blocks-of-four", "Five hours count as eight", "The same attack flares up again", ["glass", "attack"], dict(
            novice="Three weeks later a last infected computer is found. It is five hours of work, and eight squares turn blue, because the hours are counted in blocks of four.",
            standard="Five more hours of work are counted as two blocks of four. The terms assume one continuous case, so a new attack next month would have to be discussed.",
            expert="5 h worked, 8 h charged; single engagement assumed."), whole=True, ms=20_000),
        beat("a-good-use-for-the-rest", "Somebody looks at the calendar", "Somebody remembers the calendar", ["glass", "advice", "calendar"], dict(
            novice="In the eleventh month somebody looks at the calendar and orders forty hours of tests, in green. They find two copies of the data that can't be read. It is the best thing that can "
                   "be done with hours that no attack has needed.",
            standard="Forty hours go into testing backups before the year ends. That only happens because somebody remembered.", expert="40 h converted to advisory in month 11."), whole=True, ms=22_000),
        beat("the-last-leaf", "The price of a quiet year", "The year is over", ["glass", "drain", "calendar"], dict(
            novice="The year is over, and 24 hours that nobody used are gone, in orange. They are not paid back, and they don't count for the next year. The luckier the year, the more is lost this way. Try "
                   "a year without an attack under the map on the first page.",
            standard="24 hours lapse, with no refund and no carrying over. The quieter the year, the larger this number, up to all 120. A date in the diary for month nine is the cheapest part of the contract.",
            expert="24 h forfeited; worst case is the full tier in a quiet year."), whole=True, ms=28_000),
    ],
)
