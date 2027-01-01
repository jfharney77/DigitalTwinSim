"""100 TB of store, a strict lock, and one wrong word in a date.

The ledger splits the store into what is locked as was meant, what is locked by a
slip, what is not locked and what is free.
Nothing that a person does makes the locked part smaller; only time does.
"""

from __future__ import annotations

from dataclasses import dataclass

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BACKUPS_TB, LONGEST_YEARS, NEW_LOCKED_TB, NEW_WAITING_TB, SHORTEST_HOURS, STORE_TB, TEST_TB, WEEKS_PER_YEAR
from .leveling import L

ACT_PHASE = "lock"
ACT_TITLE = "Lock a store of backups, and see who can still empty it"
INTRO = L(
    novice="A backup store keeps copies of a company's data for bad days. Thieves know this and try to delete the copies first. So this store has a lock with no key at all, only "
           "a date. Until that date nobody can delete the copy. Watch the lock stop a thief, and then watch it stop its own owner, who typed the wrong word.",
    standard="Retention Lock puts a date on a backup, and until then nobody deletes it, whatever password they have. That stops a thief. It also stops the owner who locked "
             "50 TB of test data for seven years and meant seven weeks.",
    expert="DD Retention Lock, compliance mode: no revert for anyone, including after a mis-set retention period.")

_SHORTEST_WEEKS = SHORTEST_HOURS / 24 / 7
MEANT_WEEKS = 7.0
TYPED_WEEKS = 7 * WEEKS_PER_YEAR


@dataclass(frozen=True)
class Pile:
    tb: float
    #: Weeks until the lock runs out; None where there is no lock.
    weeks: float | None = None
    #: Whether the date was typed wrong.
    slip: bool = False


def allowed(weeks: float, longest: float) -> bool:
    """Whether a folder tree whose longest period is ``longest`` weeks takes a lock of ``weeks``."""
    return _SHORTEST_WEEKS <= weeks <= min(longest, LONGEST_YEARS * WEEKS_PER_YEAR)


def move_date(pile: Pile, weeks: float, longest: float) -> Pile:
    """A new date for a pile that is already locked: later is taken, earlier is refused."""
    return Pile(pile.tb, weeks) if pile.weeks is not None and weeks > pile.weeks and allowed(weeks, longest) else pile


def count(piles: list[Pile], week: float = 0) -> tuple[float, float, float]:
    """TB locked, not locked and free, ``week`` weeks from now."""
    locked = sum(p.tb for p in piles if p.weeks is not None and p.weeks > week)
    loose = sum(p.tb for p in piles) - locked
    return locked, loose, STORE_TB - locked - loose


def could_free(piles: list[Pile], strict: bool = True) -> float:
    """What someone with the administrator's rights can delete today. In the mild kind they can take the locks off first."""
    locked, loose, _ = count(piles)
    return loose if strict else loose + locked


def book(piles: list[Pile]):
    locked, loose, free = count(piles)
    wrong = sum(p.tb for p in piles if p.slip and p.weeks is not None)
    return ledger("What the store holds", "TB", [("Locked as was meant", locked - wrong), ("Locked for the wrong time", wrong), ("Not locked", loose), ("Free", free)], "The whole store", "arithmetic")


BEFORE = [Pile(BACKUPS_TB)]
LOCKED = [Pile(BACKUPS_TB, WEEKS_PER_YEAR)]
SLIPPED = [*LOCKED, Pile(TEST_TB, TYPED_WEEKS, slip=True)]
FULL = [*SLIPPED, Pile(NEW_LOCKED_TB, WEEKS_PER_YEAR), Pile(NEW_WAITING_TB)]


def _step(label: str, when: str, prose: dict[str, str], piles: list[Pile], *, backups: str, test: str, asks: dict[str, str], lines, extra=(), lit=(), hold: int = 3) -> dict:
    """``asks`` says which people ask for something, and what they are told."""
    locked, loose, free = count(piles)
    test_tb = TEST_TB if len(piles) > 1 else 0
    can = could_free(piles)
    looks = [
        look("store", f"{locked:.0f} TB locked" if locked else "nothing locked", tone="warn" if not free else "on" if locked else "second",
             cells=[("on", int(locked - test_tb)), ("warn", test_tb), ("second", int(loose)), ("off", int(free))]),
        look("can-free", f"{can:.0f} TB", tone="second" if can else "off", fill=can / STORE_TB),
        look("backup-lock", backups, tone="on" if locked else "off"),
        look("test-lock", test, tone="warn" if test_tb else "off"),
        *[look(who, told, tone="second") for who, told in asks.items()],
        *extra,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["store", "can-free", "backup-lock", *(["test-lock"] if test_tb else []), *asks, *lit], looks=looks, lines=lines,
                hold=hold, book=book(piles),
                readouts=[readout("the administrator could free", f"{can:.0f} TB"), readout("still free", f"{free:.0f} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A store that holds only backups", dict(
            novice="This is a Data Domain, a machine that keeps backups. A backup is a copy of a company's data, kept for the day the original is lost. The grid in the "
                   "middle is its space: 100 small squares, one for each terabyte. A terabyte is about what a laptop holds.",
            standard="A Data Domain store with room for 100 TB, drawn as 100 squares. The backup program on the right fills it every night.",
            expert="Data Domain, 100 TB, one square per TB."),
             when="the first day", lit=["store", "backup-program"], lines=[line("backup-program", "store")]),
        step(L, SETUP, "A lock with a date and no key", dict(
            novice="The store can put a lock on a file. The lock has no key and no password. It has a date, and it opens on that date. The date can be made later, never earlier. "
                   "Two clocks watch each other, so that nobody can cheat by setting the store's clock forward.",
            standard="A lock is a date and nothing else. It can be moved to a later day and never to an earlier one. A second clock checks the first, and if they drift "
                     "two weeks apart within a year, the store switches its file system off.",
            expert="Compliance mode: extend only. The security clock disables DDFS at two weeks of skew a year."),
             when="the same day", lit=["backup-lock", "test-lock", "clock", "second-clock"], lines=[line("clock", "second-clock", moving=False)]),
        _step("40 TB of backups, and no lock", "Monday", dict(
            novice="The store holds 40 terabytes of backups, in blue. None of it is locked. The bar at the bottom shows what the administrator could delete with one command: all "
                   "of it. So could anyone who has the administrator's password.",
            standard="40 TB of backups, not locked. The administrator could delete all of it, and so could anyone with their password.",
            expert="40 TB, no lock. One credential deletes everything."),
              BEFORE, backups="none yet", test="none yet", asks={}, lines=[line("backup-program", "store", tone="second", weight=0.4)], lit=["backup-program"]),
        _step("Locked for a year", "Tuesday", dict(
            novice="Now the backups get a lock of the strict kind, for one year. The squares turn yellow. The bar at the bottom drops to nothing. The administrator has just taken a "
                   "right away from everyone, and from themselves too.",
            standard="The 40 TB are locked for a year, in the strict way that Dell calls compliance. What the administrator could delete falls from 40 TB to nothing.",
            expert="Compliance lock, one year, on 40 TB. Deletable: 0."),
              LOCKED, backups="1 year", test="none yet", asks={}, lines=[line("backup-program", "store", weight=0.4)], lit=["backup-program"]),
        _step("A thief has the password", "the next month", dict(
            novice="A thief has got hold of the administrator's password and gives the order to delete every backup. The store refuses. Look at the numbers: not one of them has "
                   "changed since the last step, and that is the whole proof.",
            standard="A thief with the administrator's password orders everything deleted. The store refuses, and the row of numbers is the same as before.",
            expert="Deletes with stolen admin credentials are refused. The ledger doesn't move."),
              LOCKED, backups="1 year", test="none yet", asks={"thief": "refused"}, lines=[line("thief", "backup-lock", tone="second", weight=0.5)], hold=4),
        _step("Seven years, and seven weeks were meant", "in spring", dict(
            novice="Someone needs 50 terabytes of test data kept for seven weeks. They type a seven and pick the wrong word: years. The squares turn orange. The honest administrator asks "
                   "for it back and is refused like the thief. Dell's support is asked and can't open it either. Nobody can.",
            standard="50 TB of test data are locked for seven years where seven weeks were meant, 52 times as long. The administrator is refused exactly as the thief was, and "
                     "Dell's support has no way in either.",
            expert="50 TB at seven years, not weeks. No revert in compliance mode: not for the admin, not for Dell support."),
              SLIPPED, backups="1 year", test="7 years", asks={"administrator": "refused", "support": "can't help"},
              lines=[line("test-script", "store", tone="warn", weight=0.5), line("administrator", "test-lock", tone="second", weight=0.5),
                     line("support", "test-lock", tone="second", weight=0.5)],
              extra=[look("test-script", "7 years", tone="warn"), look("longest-period", "10 years", tone="off")], lit=["test-script"], hold=5),
        _step("The store is full", "five weeks later", dict(
            novice="New backups have filled the last free squares. 98 of the 100 terabytes are locked. Only 2 terabytes, which came in today and aren't locked yet, could be deleted. "
                   "Half of the store holds test data that nobody needs. The owner can wait, buy more disks, or erase the whole store.",
            standard="98 TB are locked and 2 TB are still in their waiting time. The administrator can free those 2. Beyond that there are three ways: wait, add storage, or "
                     "reinstall the system and lose everything.",
            expert="98 TB locked, 2 TB in the automatic-lock delay. Wait, add shelves, or reinstall from USB."),
              FULL, backups="1 year", test="7 years", asks={"administrator": "2 TB at most"},
              lines=[line("backup-program", "store", tone="warn", weight=0.15)],
              extra=[look("backup-program", "no room", tone="warn"), look("more-disks", "one way out", tone="good")], lit=["backup-program", "more-disks"], hold=4),
        _step("The next slip is refused", "the same week", dict(
            novice="The lock can't be undone, but the next mistake can be stopped. The test data get a new folder of their own, and it takes no lock longer than 90 days. Someone types "
                   "seven years again. This time the store says no at once, while it is still only a typing error.",
            standard="Every folder tree has a longest period. The old one allowed ten years. A new tree for test data allows 90 days, so the same slip is refused on the spot. The 50 "
                     "TB stay where they are.",
            expert="New test MTree with a 90-day max-retention-period: the same request is denied. The existing 50 TB stay locked."),
              FULL, backups="1 year", test="7 years", asks={}, lines=[line("test-script", "longest-period", tone="warn", weight=0.4)],
              extra=[look("test-script", "7 years?", tone="warn"), look("longest-period", "90 days: no", tone="good"), look("backup-program", "no room", tone="warn")],
              lit=["test-script", "longest-period"]),
    ])


def _weeks(n: float) -> str:
    return f"{n:.0f} week" + ("" if round(n) == 1 else "s")


def _answer(weeks: float, longest: float, strict: bool):
    if not allowed(weeks, longest):
        piles = [*LOCKED, Pile(TEST_TB)]
        said = f"Refused: {_weeks(weeks)} is more than the {_weeks(longest)} this folder allows. The test data stay unlocked, and the administrator can delete them."
        return book(piles), said, "good"
    piles = [*LOCKED, Pile(TEST_TB, weeks, slip=weeks != MEANT_WEEKS)]
    if not strict:
        return book(piles), "Locked, but the lock can be taken off. That helps the administrator after a slip, and it helps a thief who has the right password.", "second"
    if weeks < MEANT_WEEKS:
        return book(piles), f"Locked, for {_weeks(weeks)} only. A lock can be made longer, so this slip is easily put right.", "second"
    if weeks == MEANT_WEEKS:
        return book(piles), f"Locked. Nobody can delete the test data for {_weeks(weeks)}, and that was the plan.", "good"
    return book(piles), f"Locked. Nobody can delete the test data for {_weeks(weeks)}, and seven were meant.", "warn"


WHAT_IF = what_if(
    "Type the date yourself",
    L(novice="Fifty terabytes of test data should be kept for seven weeks. Choose the word after the seven, the longest period the folder allows, and the kind of lock. Find the "
             "limit that catches the slip and still lets the right date through.",
      standard="Seven weeks are meant. Choose the unit that is typed, the folder tree's longest period and the kind of lock, and look for the limit that catches the slip.",
      expert="Requested period against the MTree's max-retention-period, compliance or governance."),
    [("typed", "What is typed", [("7 days", 1.0), ("7 weeks", 7.0), ("7 months", 7 * WEEKS_PER_YEAR / 12), ("7 years", TYPED_WEEKS)], 3),
     ("longest", "Longest period allowed", [("30 days", 30 / 7), ("90 days", 90 / 7), ("1 year", WEEKS_PER_YEAR), ("10 years", 10 * WEEKS_PER_YEAR)], 3),
     ("strict", "Kind of lock", [("Strict (compliance)", True), ("Mild (governance)", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Locked as was meant",
    second="Not locked, or somebody who wants to delete",
    good="A way out, or a limit that helps",
    warn="Locked for the wrong time, or no room left",
    off="Free, or not there",
    ledger={"Locked as was meant": "on", "Locked for the wrong time": "warn", "Not locked": "second", "Free": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
