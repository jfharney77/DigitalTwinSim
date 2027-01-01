"""Twenty faults in a year: how many find their part on the shelf, and how many wait for a van.

The ledger splits the 20 faults by where the part was. The hours follow from
that split: one hour from the shelf, five by van.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COMPARTMENTS, FAULTS, FIRST_LIST, HOURS_BY_VAN, HOURS_FROM_SHELF, NEW_LIST, REPLACED, UNSCANNED
from .leveling import L

ACT_PHASE = "shelf"
ACT_TITLE = "One year, twenty faults, and where the part was"
INTRO = L(
    novice="When a part in a server breaks, putting in a new one is quick. Getting the new one is slow. This service keeps a cupboard of spare parts in the customer's own "
           "building, so the new part is already there. Follow one year with twenty faults, and see what it takes for the cupboard to keep working.",
    standard="Dell's Logistics Online Inventory Solution keeps spare parts on the customer's site and refills them by itself. The repair no longer waits for a van. The shelf does. "
             "It works for as long as the cupboard and the list say the same.",
    expert="LOIS: customer-site spares, scan-driven replenishment. The failure mode is inventory drift.")


def covered(listed: int, replaced: int) -> int:
    """Faults whose part the cupboard is meant to hold, once ``replaced`` of every 20 servers are of another kind."""
    return int(listed * (COMPARTMENTS - replaced) / COMPARTMENTS + 0.5)


def split(listed: int, unscanned: int, replaced: int) -> tuple[int, int, int]:
    """The year's faults: part on the shelf, never meant to be there, meant to be there and gone."""
    meant = covered(listed, replaced)
    gone = min(unscanned, meant)
    return meant - gone, FAULTS - meant, gone


def hours(on_shelf: int) -> int:
    return on_shelf * HOURS_FROM_SHELF + (FAULTS - on_shelf) * HOURS_BY_VAN


NO_SHELF_HOURS = hours(0)


def book(on_shelf: int, never: int, gone: int):
    return ledger("Where the part was when it was needed", "faults",
                  [("On the shelf", on_shelf), ("Never kept there", never), ("Should have been there, and wasn't", gone)], "Faults in the year", "illustrative")


def _step(label: str, when: str, listed: int, unscanned: int, replaced: int, prose: dict[str, str], hold: int = 3) -> dict:
    shelf, never, gone = split(listed, unscanned, replaced)
    spent = hours(shelf)
    kept = listed > 0
    empty = unscanned if kept else 0
    fits = COMPARTMENTS - replaced - empty
    lit = ["servers", "van", "depot", "faults", "hours", *(["cupboard", "scanner", "screen"] if kept else [])]
    looks = [
        look("servers", f"{replaced} of 20 are new" if replaced else "same as the list" if kept else "wait for the van", tone="warn" if replaced else "on",
             cells=[("on", COMPARTMENTS - replaced), ("warn", replaced)]),
        look("faults", f"{shelf} from the shelf" if kept else "all wait for the van", tone="good" if shelf > FAULTS / 2 else "second",
             cells=[("good", shelf), ("second", never), ("warn", gone)]),
        look("hours", f"{spent} hours", tone="good" if spent <= NO_SHELF_HOURS / 2 else "warn", fill=spent / NO_SHELF_HOURS),
        look("van", "to the server" if not kept else f"{empty} never sent" if empty else "mostly to servers" if replaced else "to the cupboard", tone="warn" if empty else "second"),
    ]
    if not kept:
        looks += [look("cupboard", "none yet", tone="off", cells=[("off", COMPARTMENTS)]), look("screen", "none yet", tone="off", cells=[("off", COMPARTMENTS)]),
                  look("scanner", tone="off")]
        return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, hold=hold, book=book(shelf, never, gone),
                    lines=[line("depot", "van", tone="second", weight=0.5), line("van", "servers", tone="second", weight=0.9)],
                    readouts=[readout("hours of waiting and fitting", str(spent))])
    looks += [
        look("cupboard", f"{empty} empty" if empty else f"{replaced} fit nothing" if replaced else "all fit", tone="warn" if empty or replaced else "good",
             cells=[("good", fits), ("warn", replaced), ("off", empty)]),
        look("screen", "all 20 there", tone="second", cells=[("second", COMPARTMENTS)]),
        look("scanner", "passed by" if empty else "each time", tone="warn" if empty else "on"),
    ]
    by_van = (FAULTS - shelf) / FAULTS
    lines = [line("cupboard", "servers", tone="good", weight=shelf / FAULTS)]
    if empty:
        # What this step is about is the scan that did not happen, so nothing runs along the refill's way.
        lines += [line("cupboard", "scanner", tone="off", moving=False), line("scanner", "screen", tone="off", moving=False),
                  line("screen", "depot", tone="off", moving=False), line("depot", "van", tone="second", weight=by_van), line("van", "servers", tone="second", weight=by_van)]
    else:
        refill = shelf / FAULTS
        lines += [line("cupboard", "scanner", weight=refill), line("scanner", "screen", weight=refill), line("screen", "depot", tone="second", weight=refill),
                  line("depot", "van", tone="second", weight=0.6), line("van", "cupboard", tone="second", weight=refill)]
        if replaced:
            lines.append(line("van", "servers", tone="second", weight=by_van))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(shelf, never, gone),
                readouts=[readout("hours of waiting and fitting", str(spent)), readout("saved against no cupboard", f"{NO_SHELF_HOURS - spent} hours")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A part breaks, and the next one is far away", dict(
            novice="A firm has a room full of servers, the computers that do its work. Now and then a part in one of them breaks: a power supply, a drive, a fan. "
                   "Putting in a new one takes about an hour. The new one has to come from Dell first, and that takes hours more.",
            standard="Parts in servers fail: supplies, drives, fans. In this story a repair takes an hour of work, and four hours of waiting come before it, for the van "
                     "with the part.",
            expert="Baseline: 1 h fit, 4 h parts lead time (illustrative)."),
             when="an ordinary Tuesday", lit=["servers", "van", "depot"],
             looks=[look("servers", "1 is down", tone="warn", cells=[("on", 7), ("warn", 1), ("on", 12)]), look("van", "4 hours away", tone="second")],
             lines=[line("depot", "van", tone="second"), line("van", "servers", tone="second")]),
        step(L, SETUP, "A cupboard, a list and one link", dict(
            novice="Now the firm sets up a cupboard with twenty compartments and a spare part in each. A web page shows the same twenty compartments, so that Dell knows what is there. "
                   "The page can't look into the cupboard. It only knows what somebody has told it by holding a scanner to a part.",
            standard="Dell recommends which parts to keep and helps to set the store up. A web page lists what is in it. The only thing that joins the cupboard to its list is a "
                     "scanner in somebody's hand.",
            expert="On-site depot plus cloud inventory. The scan event is the only coupling."),
             when="the plan", lit=["cupboard", "scanner", "screen"],
             looks=[look("cupboard", "20 parts", tone="good", cells=[("good", COMPARTMENTS)]), look("scanner", "the link"),
                    look("screen", "20 on the list", tone="second", cells=[("second", COMPARTMENTS)])],
             lines=[line("cupboard", "scanner"), line("scanner", "screen")]),
        _step("A year without the cupboard", "year one", 0, 0, 0, dict(
            novice="First the year without it. Twenty parts break, and each time the server waits until the van has come. Four hours of waiting and one of work, twenty times. "
                   "That makes a hundred hours.",
            standard="No spares on site. All 20 parts come by van, at five hours a time: 100 hours of waiting and fitting.",
            expert="No depot: 20 × 5 h = 100 h."), hold=3),
        _step("A year with it: the van drives to the cupboard", "year two", FIRST_LIST, 0, 0, dict(
            novice="Now the cupboard holds the kinds of part that break most often. Somebody takes the spare out, scans it and puts it in within the hour. The scan tells Dell that a "
                   "compartment is empty, and another part is sent. The van still needs its hours. But it drives to the cupboard now, and nobody stands waiting for it. "
                   "That works for fifteen of the twenty faults, and the year costs forty hours.",
            standard="The cupboard covers 15 of the 20 faults. Each is scanned out and fitted within the hour, and the scan sets off the refill. No part travels faster than before. The "
                     "shelf does the waiting. The other five still come by van: 15 + 25 = 40 hours, 60 fewer than without.",
            expert="15 hits × 1 h + 5 misses × 5 h = 40 h. Lead time moved from MTTR to restock."), hold=5),
        _step("A year in a hurry", "year three", FIRST_LIST, UNSCANNED, 0, dict(
            novice="It is night, a server is down, and somebody takes a part and leaves the scanner on its hook. The web page still shows a full cupboard, so Dell sends nothing. "
                   "That happens four times in this year. Each time the gap is found by the next person who needs that part and opens an empty compartment.",
            standard="Four parts are taken without a scan. The list still says 20, so nothing is sent, and four later repairs find an empty compartment and wait for the van. "
                     "11 + 45 = 56 hours. The sheet doesn't say whether the broken part that goes back to Dell would give the gap away.",
            expert="4 unscanned picks: no replenishment, 4 stock-outs. 11 × 1 + 9 × 5 = 56 h.")),
        _step("The servers changed, the cupboard didn't", "year five", FIRST_LIST, 0, REPLACED, dict(
            novice="Two years on, fifteen of every twenty servers have been replaced by newer ones. Nobody thought of the cupboard. It is full, every part is on the list, and most of them "
                   "fit nothing in the room any more. The room looks just as tidy as in the good year.",
            standard="Three quarters of the servers are new models. The cupboard is full and the list is right, and 15 of its 20 parts fit nothing. It covers 4 of the 20 faults: 84 hours.",
            expert="75% of the fleet refreshed, stock list not: 4 hits, 84 h. Inventory accurate, assortment stale.")),
        _step("The list is made again", "year six", NEW_LIST, 0, 0, dict(
            novice="The firm sits down with Dell and makes the list again, for the servers that are there now. The old parts go, the right ones come. This is work, and it comes round "
                   "each time the servers change. The year after it costs thirty-six hours.",
            standard="The list is made anew for the servers in the room. It covers 16 of the 20 faults: 36 hours. The work is due again at the next change of servers, and "
                     "the sheet doesn't say who pays for the parts that are left over.",
            expert="Assortment reset to the current fleet: 16 hits, 36 h. Redo at every refresh."), hold=4),
    ])


def _answer(listed: int, unscanned: int, replaced: int):
    shelf, never, gone = split(listed, unscanned, replaced)
    spent = hours(shelf)
    saved = NO_SHELF_HOURS - spent
    if not shelf:
        return book(shelf, never, gone), f"The cupboard never had the right part, so the year takes {spent} hours, the same as with no cupboard.", "warn"
    said = f"{shelf} of the {FAULTS} faults {'finds its' if shelf == 1 else 'find their'} part on the shelf, and the year takes {spent} hours, {saved} fewer than with no cupboard."
    return book(shelf, never, gone), said, "good" if saved >= NO_SHELF_HOURS / 2 else "second" if saved >= 25 else "warn"


WHAT_IF = what_if(
    "Keep the cupboard your way",
    L(novice="Choose how good the list is, how often somebody forgets the scanner, and how many servers have been replaced since the list was made. Look for the point where a full "
             "cupboard helps no more than an empty one.",
      standard="Choose how many of the year's 20 faults the list covers, how many parts are taken without a scan, and how many servers were replaced since. A long list with old "
               "servers behind it is worth less than a short one that is kept up.",
      expert="Hit rate as a function of assortment, scan discipline and fleet refresh."),
    [("listed", "Faults the list was made to cover", [(f"{n} of 20", n) for n in (5, 10, 15, 18)], 2),
     ("unscanned", "Parts taken without a scan", [(str(n), n) for n in (0, 2, 4, 8)], 0),
     ("replaced", "Servers replaced since", [("none", 0), ("5 of 20", 5), ("10 of 20", 10), ("15 of 20", 15), ("all", 20)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Servers that match the list, or a scan",
    second="By van, or on Dell's list",
    good="From the shelf, or little waiting",
    warn="Missing, doesn't fit, or long waiting",
    off="Empty, or nothing passed on",
    ledger={"On the shelf": "good", "Never kept there": "second", "Should have been there, and wasn't": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
