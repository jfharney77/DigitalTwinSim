"""Ten thousand servers and one plan: a repair that is made on the server alone is undone by the next round.

The ledger sorts the servers into those that are as planned and work, those that
differ and those that are as planned and down. The total never moves.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LATER, NEW_VALUE, ODD, OLD_VALUE, SERVERS
from .leveling import L

ACT_PHASE = "plan"
ACT_TITLE = "Mend one server by hand, and see what is left of it after the next round"
INTRO = L(
    novice="A mobile phone network has a mast in every valley, and at the foot of each mast stands a small server, which is a computer without a screen. Nobody can look after ten thousand of them one by one. So "
           "somebody writes down once how such a server should be set up, and a program makes sure that all of them are. Watch what happens when one of them is repaired by hand in the night.",
    standard="The suite keeps the servers of a mobile network as one written plan says. It finds any server that differs and can put it back. It doesn't know why a server differs, and so it also puts back the one "
             "that somebody repaired last night.",
    expert="Declared state over 10,000 sites: remediation reverts an out-of-band fix unless the source of truth changes too.")


class Fleet(NamedTuple):
    fine: int       #: as planned, and the mast works
    odd: int        #: different for no good reason; the mast works
    mended: int     #: different because somebody repaired it; the mast works because of that
    down: int       #: as planned, and the mast is dark

    @property
    def different(self) -> int:
        return self.odd + self.mended


def fail(f: Fleet, masts: int = 1) -> Fleet:
    return f._replace(fine=f.fine - masts, down=f.down + masts)


def mend_by_hand(f: Fleet) -> Fleet:
    """Every dark mast gets the new value on its own server. The plan is not touched."""
    return f._replace(mended=f.mended + f.down, down=0)


def go_round(f: Fleet) -> Fleet:
    """Everything that differs is put back to the plan, and whatever that repaired is broken again."""
    return Fleet(f.fine + f.odd, 0, 0, f.down + f.mended)


def change_plan(f: Fleet) -> Fleet:
    """The plan carries the new value now, and a round has taken it everywhere."""
    return Fleet(sum(f), 0, 0, 0)


def drift(f: Fleet, servers: int) -> Fleet:
    return f._replace(fine=f.fine - servers, odd=f.odd + servers)


def book(fine: int, different: int, down: int):
    return ledger(f"Where the {SERVERS:,} servers stand", "servers", [("As planned, and working", fine), ("Different from the plan", different), ("As planned, and down", down)],
                  "Every server in the network", "arithmetic")


START = Fleet(SERVERS - ODD, ODD, 0, 0)


def _step(label: str, when: str, f: Fleet, prose: dict[str, str], *, plan: int = OLD_VALUE, here: int = OLD_VALUE, looked: bool = False, put: int = 0, carried: bool = False, report: bool = False,
          person: str = "", pencil: bool = False, hold: int = 3) -> dict:
    dark, differs = f.down > 0, here != plan
    odd = f.odd
    looks = [
        look("wait", f"{plan} seconds", "good" if plan == NEW_VALUE else "on"),
        look("compare", f"{SERVERS if carried else put or f.different:,} differ" if looked else "next: the 1st", "on" if looked else "off"),
        look("put-back", "switched off" if report else ("to all of them" if carried else (f"{put} put back" if put else "waiting")), "on" if put or carried else "off"),
        look("others", "9,960 as planned", "good"),
        look("odd", f"{odd} differ" if odd else "all as planned", "warn" if odd else "good", cells=[("warn", odd), ("good", ODD - odd)]),
        look("night-server", f"{here} seconds", "warn" if differs else "good"),
        look("mast", "dark" if dark else "works", "off" if dark else "good"),
    ]
    if person:
        looks.append(look("night-shift", person, "on"))
    lines = []
    if looked:
        lines.append(line("plan", "compare", weight=0.3))
    if put or carried:
        lines += [line("compare", "put-back", weight=0.3), line("put-back", "odd", weight=0.3), line("put-back", "night-server", weight=0.3)]
    if carried:
        lines.append(line("put-back", "others", weight=0.7))
    if person:
        lines.append(line("night-shift", "plan" if pencil else "night-server", tone="on", weight=0.4))
    if not dark:
        lines.append(line("night-server", "mast", tone="good", weight=0.3))
    lit = ["wait", "night-server", "mast", *(["odd"] if odd or put else []), *(["compare"] if looked else []), *(["put-back"] if put or carried else []), *(["others"] if carried else []),
           *(["night-shift"] if person else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(f.fine, f.different, f.down),
                readouts=[readout("what the plan says", f"{plan} seconds"), readout("dark masts", str(f.down))])


def simulate() -> list[IdeaState]:
    ill = fail(START)
    mended = mend_by_hand(ill)
    morning = go_round(mended)
    right = change_plan(morning)
    month = drift(right, LATER)
    return number([
        step(L, SETUP, "One plan above ten thousand servers", dict(
            novice="At the top is a written plan. It says how a server at the foot of a mast should be set up. At the bottom are the servers. Most of them, 9,960, are drawn as one block. Forty are drawn one by one, because "
                   "something will happen to them.",
            standard="The plan is at the top and the servers of 10,000 masts are at the bottom. Forty of them are drawn one by one: the grid of 39, and the one at the mast in the valley.",
            expert="One declared state, 10,000 far-edge hosts. 39 + 1 drawn singly."),
             when="spring", lit=["plan", "others", "odd", "night-server", "mast"],
             looks=[look("others", "9,960", "good"), look("odd", "39", cells=[("good", ODD)], tone="good"), look("night-server", "1", "good"), look("mast", "works", "good")]),
        step(L, SETUP, "A program goes round and compares", dict(
            novice="Between them is the program. On the first day of every month it compares each server with the plan and puts back whatever is different. By hand, five minutes a server would come to 833 hours. The program "
                   "asks only whether a server is different. It never asks why.",
            standard="In this network the program goes round on the 1st of each month. It compares every server with the plan and puts back what differs. A person with five minutes for each would need 833 hours. It sees that "
                     "a server differs and not why.",
            expert="Monthly reconcile: diff, then remediate. No notion of intent behind a diff."),
             when="spring", lit=["plan", "compare", "put-back"],
             looks=[look("compare", "looks at all", "on"), look("put-back", "makes them alike", "on"), look("wait", f"{OLD_VALUE} seconds", "on")],
             lines=[line("plan", "compare", weight=0.3), line("compare", "put-back", weight=0.3)]),
        _step("Thirty-nine have been changed by hand", "the 28th", START, dict(
            novice="Since the last round people have been to some of the masts and changed this or that. Thirty-nine servers, in orange, are no longer as the plan says. All masts work. Nobody has a list of these changes.",
            standard=f"In the past weeks {ODD} servers were changed by hand for one reason or another. They are orange. Every mast works, and nobody has written the changes down.",
            expert=f"{ODD} drifted hosts, all in service, undocumented.")),
        _step("A mast goes dark in the night", "the 30th, 02:00", ill, dict(
            novice=f"The mast in the valley stops working. Its server gives up when an answer takes longer than {OLD_VALUE} seconds, and tonight answers take longer, because the line to this valley is long and busy. The server is exactly as "
                   "the plan says. It is the plan that doesn't suit this place.",
            standard=f"The mast in the valley goes dark. Its server waits {OLD_VALUE} seconds for an answer, as planned, and on this long, busy line that is no longer enough. Server and plan agree, and the mast is down.",
            expert=f"Outage on a compliant host: {OLD_VALUE} s timeout too short for the backhaul.")),
        _step("Somebody mends it on the spot", "the 30th, 03:10", mended, dict(
            novice=f"Somebody gets up, finds the setting and changes it on this server to {NEW_VALUE} seconds. The mast works again. It was the right thing to do. The server is orange now, because it is no longer as the plan says, "
                   "just like the other 39.",
            standard=f"The night shift sets the waiting time on this one server to {NEW_VALUE} seconds, and the mast works. The repair is right. In the program's eyes it is the fortieth server that differs.",
            expert=f"Out-of-band fix to {NEW_VALUE} s. Service restored, drift count 40."), here=NEW_VALUE, person="mends it", hold=4),
        _step("The round puts all forty back", "the 1st, 06:00", morning, dict(
            novice=f"The program goes round. It finds forty servers that differ and puts all forty back, which is its job. Thirty-nine of the changes were not worth keeping. The fortieth was the repair. The server in the valley waits "
                   f"{OLD_VALUE} seconds again, everything is green and as planned, and the mast is dark.",
            standard=f"All forty go back to the plan. For 39 of them that is what everybody wanted. The fortieth was a repair, and it is undone: the server is as planned again, and the mast is dark again.",
            expert="40 remediated: 39 drifts and one fix. Zero drift, one outage."), looked=True, put=mended.different, hold=5),
        _step("The value is changed in the plan", "the 1st, 08:30", right, dict(
            novice=f"Now somebody changes one line of the plan: {NEW_VALUE} seconds in place of {OLD_VALUE}. The program takes it to every server. The mast works again, and this time the repair stays, because the program is on its "
                   "side now. The next valley with a long line is helped before anybody is woken up.",
            standard=f"One line of the plan now says {NEW_VALUE} seconds, and the program takes it to all {SERVERS:,} servers. The mast works, and from now on every round protects the repair that the last one undid.",
            expert=f"Source of truth updated to {NEW_VALUE} s, rolled out to all. Remediation now defends the fix."), plan=NEW_VALUE, here=NEW_VALUE, looked=True, carried=True, person="edits the plan", pencil=True, hold=5),
        _step("The other way: report and put nothing back", "a month later", month, dict(
            novice=f"The program can also be told to look and only report. Then no repair is ever undone. But nothing else is put back either. A month later {LATER} servers are different again, and a person has to look at each and "
                   "say whether it was a repair or an accident.",
            standard=f"Told to report only, the program undoes no repair and puts nothing else back. After a month {LATER} servers differ, and a person has to decide about each one.",
            expert=f"Detect only: fixes survive, so does drift. {LATER} open diffs for a human to triage."), plan=NEW_VALUE, here=NEW_VALUE, looked=True, report=True, hold=4),
    ])


def _masts(n: int) -> str:
    return "1 mast" if n == 1 else f"{n} masts"


def _answer(where: str, back: bool, masts: int):
    f = mend_by_hand(fail(START, masts))
    if where == "server":
        if back:
            f = go_round(f)
            return book(f.fine, f.different, f.down), f"The round undoes the {'repair' if masts == 1 else 'repairs'}, and {_masts(masts)} {'is' if masts == 1 else 'are'} dark again.", "warn"
        return (book(f.fine, f.different, f.down),
                f"All masts work. {f.different} servers stay different, and somebody has to know which {'one was' if masts == 1 else 'of them were'} repaired.", "on")
    if back:
        f = change_plan(f)
        return book(f.fine, f.different, f.down), "Every server gets the new value, and the repair is part of the plan.", "good"
    # The plan has moved and nobody carries it out: only the repaired servers match it.
    return (book(masts, SERVERS - masts, 0),
            f"The plan is right and only the {'one repaired server matches' if masts == 1 else f'{masts} repaired servers match'} it. The other {SERVERS - masts:,} wait for somebody to carry it out.", "second")


WHAT_IF = what_if(
    "Mend it your way",
    L(novice="Choose where the repair is made, what the program may do when it finds a difference, and how many masts failed in the night. The count is taken after the next round. Only one pair of choices leaves every server in the "
             "first row.",
      standard="Choose where the repair is made, what the program does about a difference, and how many masts failed. The ledger is taken after the next round. Changing the plan helps only if something carries it out.",
      expert="Fix location × remediation mode × outage size, after the next reconcile."),
    [("where", "The repair is made", [("On the server only", "server"), ("In the plan as well", "plan")], 0),
     ("back", "A server that differs is", [("Put back", True), ("Only reported", False)], 0),
     ("masts", "Masts that failed", [(str(n), n) for n in (1, 5, 20, 100)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The program, the plan and the night shift",
    good="As planned, and working",
    warn="Different from the plan",
    off="Down, waiting or switched off",
    ledger={"As planned, and working": "good", "Different from the plan": "warn", "As planned, and down": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
