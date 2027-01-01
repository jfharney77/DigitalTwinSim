"""One working day at a desk, cut into squares of ten minutes: who could use the PC.

The ledger splits the 480 minutes into those with the owner at the desk, those
with the PC locked, and those with the owner away and the PC open.
"""

from __future__ import annotations

from itertools import groupby

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AWAY_MIN, BY_HAND, DAY_MIN, OUTINGS, SPARE_WAIT_MIN, SQUARE_MIN
from .leveling import L

ACT_PHASE = "badge"
ACT_TITLE = "Follow one badge through one working day"
INTRO = L(
    novice="People forget to lock their PC when they go for coffee. This keyboard has a slot for the badge they need at every door. Watch one day at one desk, and count the "
           "minutes in which anybody could sit down and use the PC.",
    standard="The KB813 is a keyboard with a slot for a smart card. If that card is also the badge that opens the doors, nobody leaves without it, and the PC can lock "
             "each time it is pulled out. Whether it does is decided by a setting in Windows.",
    expert="KB813 plus a converged badge: lock on card removal, if the Windows policy is set. The default is No Action.")

ALL = frozenset(name for name, _, _ in OUTINGS)
NOTHING, LOCK, SIGN_OFF = "nothing", "lock", "sign-off"


def day(rule: str, taken: frozenset[str] = ALL, by_hand: frozenset[str] = frozenset(), shut_out: int = 0) -> list[str]:
    """The day in squares: "desk", "locked", "open", or "shut out" while the owner waits for a spare badge.

    ``taken`` are the outings on which the badge is pulled out and taken along.
    """
    squares = ["desk"] * (DAY_MIN // SQUARE_MIN)
    for name, start, length in OUTINGS:
        safe = name in by_hand or (rule != NOTHING and name in taken)
        for i in range(start // SQUARE_MIN, (start + length) // SQUARE_MIN):
            squares[i] = "locked" if safe else "open"
    for i in range(shut_out // SQUARE_MIN):
        squares[i] = "shut out"
    return squares


def minutes(squares: list[str], *kinds: str) -> int:
    return SQUARE_MIN * sum(squares.count(k) for k in kinds)


def book(squares: list[str]):
    return ledger("One working day at this PC", "min",
                  [("Owner at the desk", minutes(squares, "desk")), ("PC locked", minutes(squares, "locked", "shut out")),
                   ("Owner away, PC open", minutes(squares, "open"))], "8:00 to 16:00", "arithmetic")


_TONE = {"desk": "second", "locked": "good", "open": "warn", "shut out": "off"}


def _step(label: str, when: str, squares: list[str], prose: dict[str, str], *, rule: str | None, badge: str, slot: str, pc: str, along: bool = True, trouble: bool = False,
          spare: str = "", hold: int = 3) -> dict:
    """``rule`` is None on the step that still uses the old keyboard."""
    gap, shut = minutes(squares, "open"), minutes(squares, "shut out")
    chosen = {NOTHING: "set-nothing", LOCK: "set-lock"}.get(rule or "")
    works = rule == LOCK
    looks = [
        look("badge", badge, tone="warn" if trouble else "on"),
        look("slot", slot, tone="off" if rule is None or shut else "warn" if trouble else "on"),
        look("pc", pc, tone="warn" if gap else "on" if shut else "good"),
        look("service", "running" if works else "not looked at" if rule else "no use yet", tone="good" if works else "off"),
        look("spare", spare or "not needed", tone="on" if spare else "off"),
        look("day", f"{gap} minutes open to anybody" if gap else f"never open, and {shut} minutes of work lost" if shut else "never open to anybody",
             tone="warn" if gap else "on" if shut else "good",
             cells=[(_TONE[k], len(list(run))) for k, run in groupby(squares)]),
        *[look(s, "now set" if s == chosen else "", tone=("good" if works else "warn") if s == chosen else "off") for s in ("set-nothing", "set-lock", "set-sign-off")],
    ]
    lines = []
    if along:
        lines += [line("badge", place, weight=0.25) for place in ("door", "canteen", "printer")]
    if spare:
        lines.append(line("spare", "badge", weight=0.4))
    if rule == NOTHING:
        lines.append(line("keyboard", "set-nothing", tone="warn", weight=0.3))
    if works and not trouble:
        lines += [line("keyboard", "set-lock", tone="good", weight=0.3), line("set-lock", "pc", tone="good", weight=0.3)]
    if trouble:
        lines.append(line("badge", "keyboard", tone="warn", weight=0.4))
    lit = ["badge", "pc", "day", *(["door", "canteen", "printer"] if along else []), *(["slot", chosen] if chosen else []),
           *(["service"] if works else []), *(["spare"] if spare else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(squares),
                readouts=[readout("minutes open to anybody", f"{gap} of {DAY_MIN}"), readout("the badge is", badge)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A keyboard with a slot", dict(
            novice="This is an ordinary office keyboard with one extra: a slot that takes a plastic card with a chip on it. The PC reads the chip, asks for a short secret number, "
                   "and opens. No password is typed.",
            standard="The KB813 is a wired keyboard with a card reader built in. Someone puts in a card with a chip, types its PIN, and Windows opens. Pull the card out, and the "
                     "keyboard tells Windows that it is gone.",
            expert="Wired USB keyboard, ISO 7816-3 reader. Card plus PIN signs in; removal raises an event."),
             when="8:00", lit=["keyboard", "slot", "pin", "pc"], looks=[look("slot", "card goes in"), look("pin", "typed in"), look("pc", "opens", tone="second")]),
        step(L, SETUP, "The same card opens the doors", dict(
            novice="The card is also the badge that this company's people wear. Without it the corridor door stays shut, the canteen won't let them in and the printer won't "
                   "print. The strip below is one working day. Each square is ten minutes, and blue means that the owner is at the desk.",
            standard="In this company the card is also the badge for the corridor door, the canteen and the printer. The strip below shows the day from 8:00 to 16:00 in squares of "
                     "ten minutes. Blue is time at the desk. The gaps are five outings, 90 minutes together.",
            expert="One converged badge: door, canteen, pull printing, logon. 480 min day, 90 away in five outings."),
             when="any day", lit=["badge", "door", "canteen", "printer", "day"],
             looks=[look("badge", "one card"), look("day", f"{len(OUTINGS)} outings, {AWAY_MIN} minutes",
                                                    cells=[("second" if k == "desk" else "off", len(list(run))) for k, run in groupby(day(NOTHING))])],
             lines=[line("badge", p, weight=0.25) for p in ("door", "canteen", "printer")]),
        _step("Good intentions", "a Monday in March", day(NOTHING, by_hand=BY_HAND), dict(
            novice="First a day with the old keyboard and a password. Everybody has been asked to lock the PC when they go. The owner of this one does it before lunch, drawn in "
                   "green, and forgets the four short trips. Those are the orange squares: 60 minutes in which anybody could sit down here.",
            standard="The old keyboard, a password, and a poster asking people to lock their PC. It happens before lunch, the green squares, and not on the four other outings. For "
                     "60 of the 90 minutes away the PC stands open, in orange.",
            expert="Password logon and an awareness poster: 60 of 90 min away unlocked."),
              rule=None, badge="in the pocket", slot="old keyboard", pc="open 60 min"),
        _step("New keyboard, same day", "a Monday in April", day(NOTHING, by_hand=BY_HAND), dict(
            novice="Now the new keyboard is there. The owner puts the badge in each morning and pulls it out on every trip, because of the doors. The orange squares are all still "
                   "there. Windows notices that the card has gone, and it has been told to do nothing about it. Nobody told it that. It came that way.",
            standard="The badge now goes along on every outing, and not one minute is gained. Pulling the card sends a message to Windows, and there the setting for it "
                     "stands on \"no action\" until an administrator changes it.",
            expert="Card pulled five times, policy at its default of No Action: still 60 min."),
              rule=NOTHING, badge="taken along", slot="pulled 5 times", pc="open 60 min", hold=4),
        _step("The setting is changed to lock", "a Monday in May", day(LOCK), dict(
            novice="Somebody in the computer department changes one setting from \"nothing\" to \"lock\" and switches on the small program that watches the slot. Now each trip to a door "
                   "locks the PC. The orange is gone, and nobody had to remember anything. The door does the reminding.",
            standard="The setting is on \"lock\" and the Windows service behind it is running. The five outings are the same as before, and all 90 minutes are locked. Nobody has become "
                     "more careful. They can't get through the door without the badge.",
            expert="Lock Workstation plus ScPolicySvc running: 90 of 90 min locked."),
              rule=LOCK, badge="taken along", slot="pulled 5 times", pc="locked each time", hold=5),
        _step("A colleague holds the door", "a Tuesday in June", day(LOCK, taken=ALL - {"tea"}), dict(
            novice="At two o'clock a friendly colleague holds the door open. No badge is needed, so it stays in the slot, and the PC stays open for ten minutes. The keyboard can't "
                   "tell that the chair is empty. It only knows whether a card is in the slot.",
            standard="A colleague holds the door at 14:00, so the badge stays in the slot and the PC is open for ten minutes. The keyboard knows nothing about people. The "
                     "protection is as good as the reason to take the badge along.",
            expert="Tailgating removes the incentive: card in reader, 10 min exposed."),
              rule=LOCK, badge="left behind", slot="card inside", pc="open 10 min", along=False, trouble=True),
        _step("The badge is at home", "a Wednesday in July", day(LOCK, shut_out=SPARE_WAIT_MIN), dict(
            novice="Today the badge lies on the kitchen table. The PC treats its owner like a stranger. Reception has to make a spare, and an hour of work is gone: the six dark squares. "
                   "After that the day runs as usual.",
            standard="Without the badge nobody gets in, and that includes the owner. Reception makes out a spare, and it takes the dark hour from 8:00 to 9:00. The PC was "
                     "never open to anybody, and 60 minutes of work are gone.",
            expert="Forgotten token: 60 min lost until a temporary badge is issued. 330 / 150 / 0."),
              rule=LOCK, badge="at home", slot="empty until 9:00", pc="shut until 9:00", along=False, spare="takes an hour", hold=4),
    ])


_PLACES = [("Every door on the way", ALL), ("Only canteen and meeting room", frozenset({"lunch", "meeting"})), ("None, all doors are open", frozenset())]
_HANDS = [("Never", frozenset()), ("Only before lunch", BY_HAND), ("Always", ALL)]


def _answer(rule: str, taken: frozenset[str], by_hand: frozenset[str]):
    squares = day(rule, taken=taken, by_hand=by_hand)
    gap = minutes(squares, "open")
    if gap:
        why = ("Windows does nothing when the card is pulled." if rule == NOTHING else
               "The badge stays in the slot whenever no door asks for it." if taken else "No door asks for the badge, so it stays in the slot all day.")
        return book(squares), f"The PC is open to anybody for {'all' if gap == AWAY_MIN else f'{gap} of the'} {AWAY_MIN} minutes its owner is away. {why}", "warn"
    if by_hand == ALL:
        return book(squares), f"All {AWAY_MIN} minutes are locked, because the owner never forgets. The badge adds nothing here.", "good"
    price = "The owner has to start every program again after each outing." if rule == SIGN_OFF else "Nobody had to remember it."
    return book(squares), f"All {AWAY_MIN} minutes away are locked. {price}", "good"


WHAT_IF = what_if(
    "Set up your own office",
    L(novice="Choose what Windows does when the card is pulled, which doors ask for the badge, and how good the owner's memory is. Look for the two things that both have to be right "
             "before the minutes go away for someone who never remembers.",
      standard="Choose the Windows setting, the doors that ask for the badge and the owner's memory. For an owner who never remembers, only a changed setting and a badge that is "
               "needed everywhere bring the open minutes to zero.",
      expert="Policy × badge coverage × user discipline. Zero exposure needs policy and coverage, or perfect users."),
    [("rule", "When the card is pulled, Windows will", [("do nothing", NOTHING), ("lock the PC", LOCK), ("sign the user off", SIGN_OFF)], 0),
     ("doors", "Doors that ask for the badge", _PLACES, 0),
     ("memory", "The owner locks the PC by hand", _HANDS, 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The badge, its slot and the PIN",
    second="The owner at the desk",
    good="The PC is locked, or set to lock",
    warn="The PC is open to anybody, and why",
    off="Not in use, or nobody can work",
    ledger={"Owner at the desk": "second", "PC locked": "good", "Owner away, PC open": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
