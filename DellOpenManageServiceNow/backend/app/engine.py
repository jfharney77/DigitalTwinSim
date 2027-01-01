"""40 faults in a month, three lists of them, and how many read the same on every list.

The ledger splits the 40 into faults on which the lists agree, faults whose ticket
says something else, and faults the help desk has no ticket for.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AFTER_PASSWORD, AT_DELL, CLOSED_EARLY, FAULTS, STILL_TRUE, SYNC_MINUTES, TYPED
from .leveling import L

ACT_PHASE = "agree"
ACT_TITLE = "One month of faults on three lists"
INTRO = L(
    novice="When a disk in a server fails, three groups of people write it down: those who watch the servers, the firm's help desk, and Dell. That makes three lists about one disk, and they soon "
           "tell different stories. This program ties the lists together. Watch how many of 40 faults read the same everywhere, and what happens when the tie breaks without a sound.",
    standard="A fault stands in the server console, in the help desk's tickets and, for some, in a case at Dell. The OpenManage Integration with ServiceNow copies the first and the third into the second. "
             "The twin counts how many of 40 faults read the same on every list.",
    expert="OME alerts and Dell support cases synced into ServiceNow incidents every 15 minutes. 40 faults, by whether the lists agree.")

LINKS = ("none", "console", "both")


def lists(link: str, closed_early: int = 0, after_password: int = 0) -> tuple[int, int, int]:
    """Faults on which the lists agree, on which they don't, and without a ticket."""
    if link == "none":
        early = min(closed_early, STILL_TRUE)
        return STILL_TRUE - early, TYPED - STILL_TRUE + early, FAULTS - TYPED
    missing = after_password
    unlinked = AT_DELL if link == "console" else 0
    wrong = min(FAULTS - missing, unlinked + closed_early)
    return FAULTS - missing - wrong, wrong, missing


def book(agree: int, wrong: int, missing: int):
    return ledger("The 40 faults of a month", "faults",
                  [("All lists say the same", agree), ("The ticket says something else", wrong), ("No ticket at all", missing)], "Faults in the month", "illustrative")


def _boards(agree: int, wrong: int, missing: int):
    tone = "good" if agree == FAULTS else "warn"
    return [look("console", f"{FAULTS} faults", cells=[("on", FAULTS)]),
            look("help-desk", f"{agree} of {FAULTS} agree", tone=tone, cells=[("good", agree), ("warn", wrong), ("off", missing)])]


def _month(label: str, when: str, link: str, prose: dict[str, str], *, early: int = 0, late: int = 0, hold: int = 3) -> dict:
    agree, wrong, missing = lists(link, early, late)
    looks = _boards(agree, wrong, missing)
    lit, lines = ["console", "help-desk"], [line("help-desk", "technician", tone="good" if agree == FAULTS else "warn", weight=0.4)]
    looks.append(look("technician", "to the right disk" if agree == FAULTS else f"{late} disks missed" if late else "to a wrong one?", tone="good" if agree == FAULTS else "warn"))
    if link == "none":
        lit += ["typist", "technician"]
        looks += [look("typist", f"{TYPED} typed", tone="warn"), look("dell-cases", f"{AT_DELL} cases", tone="second", cells=[("second", AT_DELL)])]
        lines += [line("console", "typist", tone="warn", weight=0.3), line("typist", "help-desk", tone="warn", weight=0.3)]
    else:
        lit += ["link", "clock", "password"]
        expired = late > 0
        looks += [look("clock", f"{SYNC_MINUTES} min", tone="on"), look("password", "expired" if expired else "valid", tone="warn" if expired else "good"), look("typist", "0 typed", tone="off")]
        lines += [line("console", "link", tone="warn" if expired else "on", weight=0.7, moving=not expired), line("link", "help-desk", tone="on", weight=0.7, moving=not expired)]
        looks.append(look("dell-cases", f"{AT_DELL} cases" if link == "both" else "not linked", tone="second", cells=[("second", AT_DELL)]))
        if link == "both":
            lit.append("dell-cases")
            lines.append(line("dell-cases", "link", tone="second", weight=0.4))
        if early:
            lit.append("way-back")
            looks.append(look("way-back", "none known", tone="off"))
            lines += [line("help-desk", "way-back", tone="warn", weight=0.2, moving=False), line("way-back", "console", tone="warn", weight=0.2, moving=False)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(agree, wrong, missing),
                readouts=[readout("lists agree", f"{agree} of {FAULTS}"), readout("faults with no ticket", str(missing))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One disk begins to fail", dict(
            novice="A disk in a server starts to make mistakes. The server notices and tells the console, which is a program that watches all the servers of the firm. The console puts a red line on its "
                   "list. The people who look after servers see it. Nobody else does.",
            standard="A server reports a failing disk to OpenManage Enterprise, the console for all of the firm's servers. The console lists it as an alert. Only the server team looks there.",
            expert="iDRAC to OpenManage Enterprise: one critical alert."),
             when="Monday, 08:00", lit=["server", "console"], lines=[line("server", "console", tone="on", weight=0.4)],
             looks=[look("server", "one bad disk", tone="warn"), look("console", "1 fault", cells=[("on", 1)])]),
        step(L, SETUP, "Three lists about one disk", dict(
            novice="The help desk sends people out to fix things, and it works only from tickets. A ticket is a note that says what is broken. Dell is sending a new disk and has a note of its own, called a case. "
                   "So there are three lists about this one disk. On the map each small square is a fault, and the same place on the first two lists means the same fault.",
            standard="The help desk works from tickets in ServiceNow, and Dell keeps a case for the replacement. That makes three lists for one fault. A square is a fault, and it has the same place on the "
                     "console's list and on the help desk's.",
            expert="Three records of one fault: OME alert, ServiceNow incident, Dell support case."),
             when="Monday, 09:00", lit=["console", "help-desk", "dell-cases", "technician"],
             looks=[look("console", "1 fault", cells=[("on", 1)]), look("help-desk", "no ticket yet", tone="off", cells=[("off", 1)]), look("dell-cases", "1 case", tone="second", cells=[("second", 1)])]),
        _month("Tickets typed in by hand", "first month", "none", dict(
            novice="In the first month there is no link. Somebody reads the console and types a ticket when they think of it. Of 40 faults, 22 get a ticket. Twelve of those soon say something old, for example that a "
                   "disk is broken when it has been changed. Eighteen faults have no ticket. Green squares are the ten that are still right, orange ones say something wrong, and dark ones are missing.",
            standard="Without a link, 22 of the month's 40 faults get a ticket by hand. Ten still say what the console says, in green. Twelve don't, in orange. Eighteen have no ticket and stay dark.",
            expert="Manual entry: 10 agree, 12 stale, 18 missing.")),
        _month("The console is linked to the help desk", "second month", "console", dict(
            novice="Now the program is installed and connected to the console. It looks there every 15 minutes, and each red line becomes a ticket by itself. No fault is without a ticket any more. But twelve "
                   "tickets are still orange. Dell has a case for those twelve, and the help desk doesn't know it.",
            standard="The link fetches alerts every 15 minutes and opens a ticket for each critical one and each warning. All 40 have a ticket. Twelve still don't tell the whole story, because Dell has a case for "
                     "them and that list isn't linked.",
            expert="OME profile only: 40 incidents, 12 of them without their Dell case.")),
        _month("Dell's cases come along", "third month", "both", dict(
            novice="The link is given a second connection, to Dell's list. When Dell writes that a new disk has been sent, the ticket says so within 15 minutes. All 40 squares are green. Nobody typed "
                   "anything, and whoever opens any of the lists reads the same story.",
            standard="With Dell's cases fetched as well, a changed case shows up in the help desk within 15 minutes. All 40 faults read the same on every list, and nothing was typed.",
            expert="Services Connection cases synced too: 40 of 40 consistent."), hold=5),
        _month("Four tickets closed too early", "fourth month", "both", dict(
            novice="People can still untie what the program has tied. Somebody at the help desk closes four tickets because nobody has complained lately. The parts are still broken. The console still shows them "
                   "in red, but Dell's guide doesn't say that closing a ticket changes anything there, so nobody at the help desk hears of it. The way back is drawn dotted for that reason.",
            standard="Closing a ticket is a person's job, and four are closed while the part is still broken. The guide doesn't say that this reaches the console, so the twin assumes that it doesn't. Four "
                     "squares turn orange.",
            expert="Four incidents closed by hand with the fault still open. No documented write-back to OME beyond the acknowledgment."), early=CLOSED_EARLY),
        _month("The password runs out", "fifth month", "both", dict(
            novice="The link signs in to the console with a password, and one day the password is no longer good. From then on no new ticket is written. Nine faults come up after that day and the help desk has none of "
                   "them. By now everybody trusts the list and nobody types anything in. An empty list looks just like a good week.",
            standard="The password of the link's account runs out, and the nine faults after that get no ticket. Nobody types them in, because nobody has for months. The help desk sees a quiet week. The link needs "
                     "somebody who checks it.",
            expert="Service account expired: sync stops, 9 faults without an incident. Monitor the integration itself."), late=AFTER_PASSWORD, hold=4),
    ])


def _answer(link: str, closed: int, late: int):
    agree, wrong, missing = lists(link, closed, late)
    if agree == FAULTS:
        said = "All 40 faults read the same on every list."
    else:
        parts = [f"{wrong} tickets say something else" if wrong else "", f"{missing} faults have no ticket" if missing else ""]
        start = "No fault reads" if agree == 0 else f"{agree} of {FAULTS} faults read"
        said = f"{start} the same everywhere. {' and '.join(p for p in parts if p)}."
        if link == "none" and late:
            said += " Without a link there is no password that could run out."
    return book(agree, wrong, missing), said, "good" if agree == FAULTS else "warn" if missing else "on"


WHAT_IF = what_if(
    "Tie the lists together yourself",
    L(novice="Choose which lists are linked, how many tickets people close too early, and how many faults come up after the password has run out. Only one setting makes all 40 agree. See which mistakes the "
             "link can't prevent.",
      standard="Choose what is linked, how many tickets are closed too early and how many faults come after the password has run out. All 40 agree in only one case.",
      expert="Link scope, premature closures, faults after credential expiry."),
    [("link", "What is linked", [("nothing", "none"), ("the console", "console"), ("the console and Dell's cases", "both")], 1),
     ("closed", "Tickets closed too early", [(str(n), n) for n in (0, 2, 4, 8)], 0),
     ("late", "Faults after the password ran out", [(str(n), n) for n in (0, 3, 9, 20)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The console's list, and the link",
    second="Dell's list of cases",
    good="All lists agree, or in order",
    warn="A wrong ticket, or something has failed",
    off="No ticket, or not in use",
    ledger={"All lists say the same": "good", "The ticket says something else": "warn", "No ticket at all": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert sum(lists("none")) == FAULTS == 40
