"""A thousand mailboxes, a hundred leavers, and which copy of their mail is still there.

The ledger puts every mailbox in one of four places. The rule that empties the
first cloud is a number of days without a licence; the rule that empties the
second is whether anybody still pays for it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FETCH_DAYS, HOLD_DAYS, LEAVERS, PEOPLE, PER_CELL, RETURNERS
from .leveling import L

ACT_PHASE = "leave"
ACT_TITLE = "A hundred people leave, and a clock starts on their mail"
INTRO = L(
    novice="A company's mail lies in Microsoft's data centres. When somebody leaves the company, the company stops paying for that person, and 30 days later Microsoft "
           "deletes the mailbox. That is the agreed rule. This twin follows a hundred such mailboxes and the copies of them that a second service keeps somewhere else.",
    standard="Microsoft 365 deletes a leaver's mailbox 30 days after the licence is withdrawn. PowerProtect Backup Services holds a copy in another cloud, where nobody "
             "asks about that licence. The copy has a contract of its own, though, and follows its rules.",
    expert="M365 purges 30 days after licence removal. The backup outlives it, for as long as the backup subscription does.")


def fate(days: int, keep_days: int | None, contract_end: int | None = None) -> str:
    """Where a leaver's mail is ``days`` after the licence went: ``held``, ``copy`` or ``gone``.

    ``keep_days`` is the customer's keeping rule (None for no backup at all) and
    ``contract_end`` the day the backup contract ran out, if it did."""
    if days <= HOLD_DAYS:
        return "held"
    if keep_days is None or days > keep_days:
        return "gone"
    if contract_end is not None and days > contract_end + FETCH_DAYS:
        return "gone"
    return "copy"


def shelves(leavers: int, days: int, keep_days: int | None, contract_end: int | None = None, back: int = 0) -> tuple[int, int, int, int]:
    """Mailboxes in use, held for 30 days, kept only as a copy, and gone."""
    where = fate(days, keep_days, contract_end)
    left = leavers - back
    return (PEOPLE - left, *(left if where == w else 0 for w in ("held", "copy", "gone")))


def book(use: int, held: int, copy: int, gone: int):
    return ledger("Where the mail of 1,000 people is", "mailboxes",
                  [("In use at Microsoft", use), ("Held by Microsoft for 30 days", held), ("Only a copy is left", copy), ("Gone for good", gone)],
                  "Everybody the company had", "arithmetic")


_YEARS = 365
KEEP = 10 * _YEARS
#: The day in the story on which the backup contract ran out.
CONTRACT_END = 3 * _YEARS


def _step(label: str, when: str, shelf: tuple[int, int, int, int], prose: dict[str, str], *, clock: str, paid: int, contract: bool = True,
          lit: list[str], lines: list, hold: int = 3) -> dict:
    use, held, copy, gone = shelf
    n = PER_CELL
    copies = PEOPLE if contract else 0
    looks = [
        look("mailboxes", f"{use + held:,} there", tone="warn" if held else "good", cells=[("good", use // n), ("warn", held // n), ("off", (copy + gone) // n)]),
        look("licences", f"{paid:,} paid", tone="good" if paid == PEOPLE else "second"),
        look("sand-glass", clock, tone="warn" if held else "off", fill=1.0 if held else 0),
        look("copies", f"{copies:,} there" if copies else "empty", tone="on" if copy else ("good" if copies else "off"),
             cells=[("good", (PEOPLE - copy) // n), ("on", copy // n)] if contract else [("off", PEOPLE // n)]),
        look("contract", "paid" if contract else "ended", tone="good" if contract else "warn"),
        look("keeping-rule", "10 years" if contract else "void", tone="second" if contract else "off"),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*shelf),
                readouts=[readout("people who have left", str(held + copy + gone)), readout("of them, mail still to be had", str(held + copy))])


def simulate() -> list[IdeaState]:
    copying = line("mailboxes", "copies", "a copy a day", tone="second", weight=0.5)
    n = PEOPLE // PER_CELL
    return number([
        step(L, SETUP, "The mail lives with Microsoft", dict(
            novice="The company has a thousand employees and rents a mailbox for each of them. Every square on the left stands for ten mailboxes. They lie in Microsoft's "
                   "data centres, and Microsoft makes sure that a broken disk never costs anybody a letter. The company pays for each person separately. That payment is "
                   "called a licence.",
            standard="A thousand mailboxes, ten to a square, in Microsoft's cloud. Each is there because a licence is paid for its owner. Microsoft guards them well against "
                     "broken hardware.",
            expert="1,000 Exchange Online mailboxes, one licence each. Durability is not the issue."),
             when="any working day", lit=["mailboxes", "licences"],
             looks=[look("mailboxes", "1,000 there", tone="good", cells=[("good", n)]), look("licences", "1,000 paid", tone="good")],
             lines=[line("office", "licences", tone="good", weight=0.4)]),
        step(L, SETUP, "A second firm makes copies", dict(
            novice="The company also pays for a backup service. Once a day it reads every mailbox and writes a copy into a cloud that has nothing to do with Microsoft. Nobody "
                   "installs anything. There is one contract for all the copies together, and the company sets a rule for how long they are kept.",
            standard="Once a day the service copies every mailbox to its own platform in Amazon's cloud. Mail that comes and goes between two copies is missed. One contract covers "
                     "all copies, and the company's own rule says how long to keep them. Here it is ten years.",
            expert="Cloud to cloud, daily by default, onto Druva's platform on AWS. Customer-set retention, one subscription."),
             when="every night", lit=["copies", "contract", "keeping-rule"],
             looks=[look("mailboxes", "1,000 there", tone="good", cells=[("good", n)]), look("copies", "1,000 there", tone="good", cells=[("good", n)]),
                    look("contract", "paid", tone="good"), look("keeping-rule", "10 years", tone="second")],
             lines=[copying, line("office", "contract", tone="good", weight=0.4)]),
        _step("Everybody works", "Monday", shelves(0, 0, KEEP), dict(
            novice="All thousand people are at work, and every mailbox has its copy on the right. If you asked on a day like this what the copies are good for, it would be hard "
                  "to say.",
            standard="1,000 mailboxes in use, 1,000 copies beside them. Nothing on the right is needed today.",
            expert="Steady state: 1,000 live, 1,000 protected."),
              clock="not running", paid=PEOPLE, lit=["mailboxes", "copies"], lines=[copying]),
        _step("A branch closes, and the sand runs", "Friday, day 0", shelves(LEAVERS, 0, KEEP), dict(
            novice="One branch closes and a hundred people leave. On their last day the company cancels their hundred licences, because a licence for nobody costs money. "
                   "Microsoft doesn't delete the mailboxes at once. It holds them for 30 days in case somebody made a mistake. In the orange row that time is running.",
            standard="100 licences are withdrawn. Microsoft holds those mailboxes for 30 days, in orange, and then deletes them. The service marks the hundred as people who have "
                     "left and keeps what it has copied.",
            expert="100 licences removed, 30-day hold starts. Users go to preserved on the backup side."),
              clock="30 days left", paid=PEOPLE - LEAVERS, lit=["mailboxes", "licences", "sand-glass"],
              lines=[line("office", "licences", tone="warn", weight=0.4), copying], hold=4),
        _step("Day 31", "five weeks later", shelves(LEAVERS, HOLD_DAYS + 1, KEEP), dict(
            novice="The 30 days are over. Microsoft deletes the hundred mailboxes for good, as it said it would. Nothing broke and nobody made a mistake. On the right the same "
                   "hundred are still there, in yellow. That cloud never asked who has a licence at Microsoft, so nothing changed for it.",
            standard="Microsoft deletes the 100 mailboxes as announced. The copies, in yellow, are untouched, because their cloud doesn't look at Microsoft's licences. Without "
                     "them all 100 would be gone today.",
            expert="Purge on schedule. 100 survive only as preserved users. Without backup: 100 lost."),
              clock="run out", paid=PEOPLE - LEAVERS, lit=["mailboxes", "copies", "sand-glass"], lines=[], hold=5),
        _step("Ten come back", "two years later", shelves(LEAVERS, 2 * _YEARS, KEEP, back=RETURNERS), dict(
            novice="Two years on, the company hires ten of the hundred again. It buys ten new licences, and the service puts the old letters into the new mailboxes. For the other "
                   "ninety the copy on the right is still the only one in the world.",
            standard="10 people return. They get new licences, and their old mail is written back from the copy. 90 are still kept only on the right.",
            expert="10 rehired: new licences, restore from preserved. 90 remain copy-only."),
              clock="run out", paid=PEOPLE - LEAVERS + RETURNERS, lit=["mailboxes", "copies", "licences"],
              lines=[line("copies", "mailboxes", "10 restored", tone="on", weight=0.3)]),
        _step("The contract for the copies ends", "a year after that", shelves(LEAVERS, CONTRACT_END + FETCH_DAYS + 1, KEEP, CONTRACT_END, RETURNERS), dict(
            novice="To save money, the company doesn't renew the backup service. It has 30 days in which it may fetch its copies free of charge, and nobody does. Then they are "
                   "deleted, and the last ninety go with them. The rule of ten years doesn't help, because it was part of the contract. The copies were rented, just as "
                   "the mailboxes were.",
            standard="The backup contract is not renewed. Dell's terms leave 30 days to fetch the copies for free, and 30 more for a price. Here nobody does. The copies are deleted, "
                     "and 90 people's mail is gone, ten-year rule or not.",
            expert="Subscription lapses, 30-day retrieval window missed, data deleted. Retention policy dies with the contract; 90 lost."),
              clock="run out", paid=PEOPLE - LEAVERS + RETURNERS, contract=False, lit=["copies", "contract", "keeping-rule"],
              lines=[line("office", "contract", tone="warn", weight=0.4)], hold=5),
    ])


def _answer(leavers: int, days: int, backup: tuple[int | None, int | None]):
    keep, end = backup
    shelf = shelves(leavers, days, keep, end)
    where = fate(days, keep, end)
    if where == "held":
        said, tone = (f"Microsoft still holds all {leavers} mailboxes. The last day for that is day {HOLD_DAYS}.", "warn")
    elif where == "copy":
        said, tone = f"Microsoft has deleted the {leavers} mailboxes, and the copies are all there.", "good"
    elif keep is None:
        said, tone = f"The mail of {leavers} people is gone. Microsoft deleted it on day {HOLD_DAYS + 1}, and there was no copy.", "off"
    elif days > keep:
        said, tone = f"The mail of {leavers} people is gone. The copies were deleted by the company's own keeping rule.", "off"
    else:
        said, tone = f"The mail of {leavers} people is gone. The copies went {FETCH_DAYS} days after their contract ended.", "off"
    return book(*shelf), said, tone


def _one(leavers: int, ledger_, said: str, tone):
    """The same sentence for a single leaver."""
    if leavers == 1:
        for many, one in (("all 1 mailboxes", "the one mailbox"), ("the 1 mailboxes, and the copies are all there", "the one mailbox, and the copy is there"),
                          ("1 people", "1 person")):
            said = said.replace(many, one)
    return ledger_, said, tone


WHAT_IF = what_if(
    "Look for a leaver's mail",
    L(novice="Choose how many people left, how long ago, and what kind of backup the company had. Move the time from 30 to 31 days first: that is where a backup begins to matter. "
             "Then look for the ways in which even a copy gets lost.",
      standard="How many left, how long ago, and what backup there was. The first turning point is day 31. After that only the keeping rule and the contract count.",
      expert="Leavers, days since licence removal, backup retention and subscription."),
    [("leavers", "People who left", [(str(n), n) for n in (1, 20, 100, 400)], 2),
     ("days", "Time since the licence was withdrawn", [("10 days", 10), ("30 days", 30), ("31 days", 31), ("2 years", 2 * _YEARS), ("12 years", 12 * _YEARS)], 2),
     ("backup", "The backup", [("None", (None, None)), ("Copies kept 1 year", (_YEARS, None)), ("Copies kept 10 years", (KEEP, None)),
                               ("Copies kept 20 years", (20 * _YEARS, None)), ("Kept 20 years, contract ended after 1", (20 * _YEARS, _YEARS))], 0)],
    lambda leavers, days, backup: _one(leavers, *_answer(leavers, days, backup)))


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Only a copy is left",
    second="Rules and licences that go on",
    good="In use, paid, or there twice",
    warn="A clock is running, or a contract has ended",
    off="Gone, or no longer counting",
    ledger={"In use at Microsoft": "good", "Held by Microsoft for 30 days": "warn", "Only a copy is left": "on", "Gone for good": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
