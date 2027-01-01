"""Four hundred drives on a company's own list, and what becomes of each.

The ledger splits the 400 into those shredded with a number, those shredded
without one, and those not shredded. The 400 comes from the company's list and
never from Dell's.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import A_DAY, DRIVES, FOUND_LATER, MIN_PIECES, NO_NUMBER, NO_NUMBER_DAY_1, NOT_BROUGHT, REPORT_DAYS
from .leveling import L

ACT_PHASE = "shred"
ACT_TITLE = "Shred a room full of drives, and lay two lists side by side"
INTRO = L(
    novice="A company closes a server room and wants all the old drives destroyed, so that nobody can ever read them. Dell comes with a shredder and hands over a list of everything it destroyed. "
           "Watch what that list can prove, and what it can't.",
    standard="Dell's service shreds drives at the customer's place and reports the serial numbers. The report proves what became of the drives that were brought. It can't mention one that nobody "
             "brought.",
    expert="Onsite shred with serialized report. Completeness is only provable against the customer's own inventory.")


def fate(brought: int, no_number: int, total: int = DRIVES) -> tuple[int, int, int]:
    """Shredded with a number, shredded without one, and not shredded."""
    return brought - no_number, no_number, total - brought


def dells_count(parts: tuple[int, int, int]) -> int:
    """All that Dell's paper can know: the pieces that went into the shredder."""
    return parts[0] + parts[1]


def open_lines(parts: tuple[int, int, int]) -> int:
    """Lines of the company's list that find no number in Dell's report."""
    return parts[1] + parts[2]


def book(parts: tuple[int, int, int]):
    return ledger("The drives on the company's own list", "drives",
                  [("Shredded, with a number", parts[0]), ("Shredded, number unreadable", parts[1]), ("Not shredded", parts[2])], "All that the company owned", "arithmetic")


def _step(label: str, when: str, parts: tuple[int, int, int], prose: dict[str, str], *, table: str, shredding: str = "", compared: bool = False, report: tuple[str, str] = ("not yet", "off"),
          drawer: tuple[str, str] = ("nobody looks", "off"), desk: tuple[str, str] = ("nobody looks", "off"), extra: tuple[str, ...] = (), hold: int = 3) -> dict:
    named, nameless, _ = parts
    pieces, gaps = dells_count(parts), open_lines(parts)
    looks = [
        look("own-list", f"{gaps} without a tick" if compared else f"{DRIVES} lines", tone="warn" if compared and gaps else "on",
             cells=[("good", DRIVES - gaps), ("warn", gaps)] if compared else [("on", DRIVES)]),
        look("table", table, tone="on" if shredding else "off"),
        look("shredder", shredding or "stands still", tone="on" if shredding else "off"),
        look("dell-list", f"{pieces} pieces" if pieces else "empty", tone="good" if pieces else "off", cells=[("good", named), ("second", nameless), ("off", DRIVES - pieces)]),
        look("compare", f"{DRIVES} less {pieces}: {DRIVES - pieces} missing" if compared else "nobody has yet", tone="warn" if compared else "off"),
        look("signature", f"{pieces} pieces" if pieces else "nothing yet", tone="good" if pieces else "off"),
        look("report", report[0], tone=report[1]),
        look("drawer", drawer[0], tone=drawer[1]), look("under-desk", desk[0], tone=desk[1]),
    ]
    lines = []
    if shredding:
        lines += [line("table", "shredder", weight=0.6), line("shredder", "dell-list", tone="good", weight=0.4)]
    if compared:
        lines += [line("own-list", "compare", tone="warn", weight=0.3), line("dell-list", "compare", tone="good", weight=0.3)]
    lit = ["own-list", *(["table", "shredder", "dell-list", "signature"] if shredding else []), *(["compare", "dell-list"] if compared else []), *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=list(dict.fromkeys(lit)), looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("Dell's paper says", f"{pieces} pieces destroyed" if pieces else "nothing yet"), readout("the company knows of missing drives", str(DRIVES - pieces) if compared else "none")])


def simulate() -> list[IdeaState]:
    brought = DRIVES - NOT_BROUGHT
    day_1, day_2 = fate(A_DAY, NO_NUMBER_DAY_1), fate(brought, NO_NUMBER)
    later = fate(brought + FOUND_LATER, NO_NUMBER)
    return number([
        step(L, SETUP, "A room is closed", dict(
            novice="A company shuts down a server room. On the drives are twenty years of customers: names, addresses, bills. Deleting files isn't enough for its auditor, the person who checks that "
                   "rules are kept. The drives themselves have to go, for good.",
            standard="A server room is closed, and its drives hold twenty years of customer data. The auditor wants proof that none of it can be read again. So the drives are to be destroyed.",
            expert="Decommissioning: customer data on every drive, and proof of destruction wanted."),
             when="March", lit=["table"], looks=[look("table", "old drives")]),
        step(L, SETUP, "The shredder comes to the drives", dict(
            novice="Dell sends people with a shredder to the company. It chews up drives, working or broken, of any make. For each one they write down the serial number, if it can still be read. "
                   "In the end the company signs for how many it was.",
            standard="Dell shreds at the customer's place, broken drives and other makers' included. For each piece the serial number is noted where it can be seen. Somebody from the company has to be "
                     "there and signs for the count.",
            expert="Onsite shred, any vendor, non-working included. Serials where visible, count signed by the site representative."),
             when="April", lit=["table", "shredder", "dell-list", "signature"], looks=[look("shredder", "metal chips"), look("dell-list", "the numbers", tone="good"), look("signature", "the count")],
             lines=[line("table", "shredder", weight=0.6), line("shredder", "dell-list", tone="good", weight=0.4)]),
        _step("The company writes its own list", "the week before", fate(0, 0), dict(
            novice="Before the first drive is pulled out, somebody writes down every drive the company owns, with its number. That takes days and nobody enjoys it. It makes 400 lines, one square for "
                   "each.",
            standard="Before anything is taken apart, the company lists its drives by serial number: 400 lines. Dell didn't ask for this. It is only asked to destroy what it is shown.",
            expert="Own inventory by serial, frozen before teardown: 400."), table="empty"),
        _step("First day at the shredder", "Monday", day_1, dict(
            novice="Two hundred drives go through on the first day. Dell's list on the right grows. Green squares have a number. The blue ones are drives whose label was torn or burned, so they are only "
                   "counted.",
            standard="200 drives are shredded. 197 have a number on Dell's list, in green. On three the label can't be read, in blue, and they count as pieces without a number.",
            expert="200 pieces: 197 serialized, 3 without a readable label."), table="200 drives", shredding="200 today"),
        _step("The table is empty", "Tuesday", day_2, dict(
            novice="On the second day the rest is done, and the table is empty. Dell's list has 397 pieces, all destroyed. The company signs, and everybody goes home pleased.",
            standard="The table is empty at the end of the second day. Dell's paper says 397 pieces, all destroyed, and somebody from the company signs for it. Each word of that is true.",
            expert="397 pieces shredded and signed for: 390 serialized, 7 not."), table="197, then empty", shredding="197 today", hold=4),
        _step("The two lists side by side", "five weeks later", day_2, dict(
            novice="The report arrives. Somebody lays it beside the company's own list and ticks off number after number. Ten lines get no tick. Seven of those drives were shredded without a number. "
                   "That leaves three that never lay on the table. The shredder didn't miss them. It had never heard of them.",
            standard=f"The report comes within {REPORT_DAYS} business days, and somebody compares it with the company's own list. Ten lines find no number. Seven pieces had none, so three drives were never "
                     "brought. Dell's paper can't say so, because it lists what was on the table. Which three of the ten it is, neither paper says.",
            expert="400 inventoried, 397 shredded: 3 never presented. 10 serials unmatched, 7 explained by unreadable labels."), table="empty", compared=True, report=("397, all destroyed", "good"),
              extra=("report",), hold=5),
        _step("Two turn up in a drawer", "in summer", later, dict(
            novice="Now that they know, they look. Two of the drives lie in a drawer. Dell has to come again for these two, and below 200 pieces that costs extra. The third is in a server that was "
                   "once lent to another department. It stands under a desk and still runs. Nobody has found it yet, but the list still has a line for it.",
            standard=f"The search finds two drives in a drawer. A second visit for two pieces costs additional fees, since the service is made for {MIN_PIECES} and more. One is still missing. It runs in a "
                     "server that was lent to another department years ago, and its line stays open.",
            expert=f"Second visit for 2 pieces, below the {MIN_PIECES} minimum. One drive outstanding, in a lent-out server."),
              table="2 drives", shredding="2 today", compared=True, report=("399, all destroyed", "good"), drawer=("2 were here", "on"), desk=("1, still running", "warn"),
              extra=("drawer", "under-desk", "report"), hold=4),
    ])


_OWN = [("Yes, written before", True), ("No", False)]


def _drives(n: int) -> str:
    return f"{n} drive{'' if n == 1 else 's'}"


def _answer(own: bool, missing: int, unreadable: int):
    parts = fate(DRIVES - missing, unreadable)
    pieces = dells_count(parts)
    if not own:
        if missing:
            return book(parts), f"Dell's paper says {pieces} pieces, all destroyed. That is true, and nobody will ask about the other {'one' if missing == 1 else missing}.", "warn"
        return book(parts), f"Dell's paper says {pieces} pieces, all destroyed. Nothing is missing, and nobody can prove it.", "off"
    if missing:
        left = open_lines(parts)
        one = missing == 1
        which = (f"{'That is the missing one' if one else 'Those are the missing ones'}, by number." if not unreadable else
                 f"The {unreadable} without a number hide which {'one it is' if one else 'ones they are'}.")
        return book(parts), f"The company sees that {_drives(missing)} {'was' if missing == 1 else 'were'} never brought. {left} line{'' if left == 1 else 's'} of its list {'is' if left == 1 else 'are'} open. {which}", "good"
    if unreadable:
        return book(parts), f"{unreadable} lines stay open, and the count says {pieces} of {DRIVES}. So they were shredded without a number, and nothing is missing.", "good"
    return book(parts), f"Every line has its tick: {DRIVES} drives, {DRIVES} numbers.", "good"


WHAT_IF = what_if(
    "Lose some drives of your own",
    L(novice="Choose whether the company wrote a list, how many drives nobody brought, and how many had no readable number. Dell's paper is always true. See when it is also enough.",
      standard="Choose whether there is a list, how many drives were not brought and how many numbers can't be read. Without a list the answer is the same sentence, however many are missing.",
      expert="Own inventory × missing × unlabeled. Without the inventory, no loss is ever visible."),
    [("own", "A list of its own", _OWN, 1), ("missing", "Drives nobody brought", [(str(n), n) for n in (0, 1, 3, 12, 40)], 2),
     ("unreadable", "Numbers that can't be read", [(str(n), n) for n in (0, 7, 25)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="On the company's list, or being dealt with",
    second="Shredded, but its number can't be read",
    good="Shredded, with its number on paper",
    warn="A line without a tick, or a drive still about",
    off="Not shredded, or nobody has looked",
    ledger={"Shredded, with a number": "good", "Shredded, number unreadable": "second", "Not shredded": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
