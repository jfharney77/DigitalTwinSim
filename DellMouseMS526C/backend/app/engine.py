"""One hundred desks, a guard who asks for papers, and a mouse that has them.

A reader is two things: whether it carries a certificate, and whose fingers it
knows. What it sends over its cable is a yes or a no.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MOVERS, OWN_READERS, PEOPLE, PRICE
from .leveling import L

ACT_PHASE = "certificate"
ACT_TITLE = "Give a hundred people a way to sign in, and see how they really do it"
INTRO = L(
    novice="Windows has a strict way of signing in with a finger. For years it turned away every fingerprint reader that hung on a cable, because it couldn't know what was at the other end. This mouse is let in. "
           "Watch what it shows at the door, and what happens when somebody sits down at another desk.",
    standard="Enhanced Sign-in Security is Windows' strict way of signing in with a finger. It accepts only readers that compare the finger themselves and carry a certificate from the factory. "
             "This mouse is one that hangs on a cable and is still accepted. The finger it knows stays in this one mouse.",
    expert="External match-on-chip reader with a Microsoft-issued certificate: ESS on desktops. Templates don't roam.")


class Reader(NamedTuple):
    certificate: bool
    knows: frozenset[int]


def answer(reader: Reader, finger: int) -> str:
    """All that ever goes over the cable."""
    return "yes" if finger in reader.knows else "no"


def sign_in(reader: Reader | None, person: int, protection: bool) -> str:
    """How a person gets in: "protected", "open" (by finger, without the protection) or "pin"."""
    if reader is None or (protection and not reader.certificate) or answer(reader, person) == "no":
        return "pin"
    return "protected" if protection else "open"


def mouse(*knows: int) -> Reader:
    return Reader(True, frozenset(knows))


def old_reader(*knows: int) -> Reader:
    return Reader(False, frozenset(knows))


Desk = tuple[Reader | None, int, bool]


def tally(desks: list[Desk]) -> tuple[int, int, int]:
    ways = [sign_in(*d) for d in desks]
    return ways.count("protected"), ways.count("open"), ways.count("pin")


def office(mice: int, movers: int, then: str) -> list[Desk]:
    """``mice`` desks have the mouse. The movers come from every kind of desk alike, sit down at another one of the same kind, and do ``then`` there."""
    away = round(movers * mice / PEOPLE)
    desks: list[Desk] = [(mouse(p), p, True) for p in range(mice - away)] + [(None, p, True) for p in range(mice, PEOPLE - (movers - away))]
    for i, person in enumerate([*range(mice - away, mice), *range(PEOPLE - (movers - away), PEOPLE)]):
        found = mouse(1000 + person) if i < away else None
        if then == "old":
            desks.append((old_reader(person), person, False))
        elif then == "enroll" and found:
            desks.append((mouse(1000 + person, person), person, True))
        else:
            desks.append((found, person, True))
    return desks


NOBODY: list[Desk] = [(None, p, True) for p in range(PEOPLE)]
SOME: list[Desk] = [(old_reader(p), p, False) for p in range(OWN_READERS)] + NOBODY[OWN_READERS:]


def book(protected: int, open_: int, pin: int):
    return ledger("How the 100 people sign in", "people", [("By finger, protected", protected), ("By finger, protection off", open_), ("By typing a PIN", pin)], "People in the office", "arithmetic")


def _step(label: str, when: str, desks: list[Desk], prose: dict[str, str], *, way: str, has_mouse: bool, chip: tuple[str, str] = ("", "off"), guard: tuple[str, str], lit: list[str], hold: int = 3) -> dict:
    """``way`` is how the person at the desk on the map gets in."""
    safe, open_, pin = tally(desks)
    looks = [look("people", f"{open_} unprotected" if open_ else f"{pin} by PIN" if pin else "all by finger", tone="warn" if open_ else "second" if pin else "good",
                  cells=[("good", safe), ("warn", open_), ("second", pin)]),
             look("guard", *guard), look("room", "opened" if way == "protected" else "empty", tone="good" if way == "protected" else "off"),
             look("pin", "typed" if way == "pin" else "not needed", tone="second" if way == "pin" else "off"),
             look("account", "open", tone={"protected": "good", "open": "warn", "pin": "second"}[way]),
             look("old-reader", "in use" if way == "open" else "not here", tone="warn" if way == "open" else "off")]
    if has_mouse:
        looks += [look("sensor", "a finger" if way != "open" else "not used", tone="on" if way != "open" else "off"), look("chip", *chip)]
    else:
        looks += [look("sensor", "", tone="off"), look("chip", "not bought yet", tone="off"), *(look(b, "", tone="off") for b in ("button-left", "wheel", "button-right"))]
    lines = []
    if has_mouse and way != "open":
        lines += [line("sensor", "chip", weight=0.5), line("chip", "guard", label="yes" if way == "protected" else "no", tone="good" if way == "protected" else "off", weight=0.3)]
    if way == "protected":
        lines += [line("guard", "room", tone="good", weight=0.5), line("room", "account", tone="good", weight=0.5)]
    elif way == "open":
        lines += [line("old-reader", "guard", label="no papers", tone="warn", weight=0.4), line("guard", "account", tone="warn", weight=0.4)]
    else:
        lines += [line("pin", "account", tone="second", weight=0.5)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(safe, open_, pin),
                readouts=[readout("protected", f"{safe} of {PEOPLE}"), readout("the protection on this PC", "off" if way == "open" else "on")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A mouse that knows a finger", dict(
            novice="On the left is a mouse with a cable, seen from above. Behind the wheel is a small field that reads a fingerprint. Under it sits a tiny chip, and that chip does something unusual: it remembers the finger itself, "
                   "and compares it itself. The computer never gets to see a picture of the finger. It only hears \"yes\" or \"no\".",
            standard="A wired mouse with a fingerprint sensor behind the wheel. The chip under the sensor stores the fingerprint and makes the comparison. Over the cable goes only the answer, yes or no, in a "
                     "protected session.",
            expert="Wired USB mouse, match-on-chip sensor. Only match results cross the bus."),
             when="before anything happens", lit=["sensor", "chip", "wheel", "button-left", "button-right"],
             looks=[look("sensor", "reads", tone="on"), look("chip", "remembers it", tone="on")], lines=[line("sensor", "chip", weight=0.5)]),
        step(L, SETUP, "A strict way to sign in", dict(
            novice="On the right is the PC. Windows can be told to be strict about fingers. Then there is a guard at the door. A reader has to show papers that were put into it at the factory. Without them it "
                   "isn't even let into the building. Whoever has no reader types a PIN.",
            standard="Windows' strict sign-in keeps the check for fingers in a sealed part of the PC. It lets in only readers with a certificate from the factory. Anybody else types a PIN, which always works.",
            expert="ESS: VBS-isolated matching path, certificate-gated sensors, PIN fallback."),
             when="before anything happens", lit=["guard", "room", "account", "pin"],
             looks=[look("guard", "papers, please", tone="on"), look("room", "sealed", tone="good"), look("pin", "always works", tone="second")]),
        _step("Nobody has a reader", "January", NOBODY, dict(
            novice="An office with 100 desks. The protection is on, and no PC has a reader. So everybody types a PIN, many times a day. The small blue squares on the right are the people who type.",
            standard="100 desktop PCs with the protection on and no fingerprint reader. All 100 people sign in with a PIN. Blue stands for the PIN.",
            expert="100 desktops, ESS on, no sensors: 100 on PIN."),
              way="pin", has_mouse=False, guard=("nobody comes", "off"), lit=["pin", "account", "people"]),
        _step("Forty bring their own reader", "February", SOME, dict(
            novice="Forty people are tired of typing and plug in a reader they have bought. Windows ignores it. On a help page they find the way out: switch the protection off. Now the finger works, and the guard "
                   "has gone home. Orange stands for a finger without protection.",
            standard="Forty people plug in a reader without a certificate, and Windows doesn't show it. The help page tells them that the protection can be switched off. They do that, and the reader works, without the check. "
                     "Orange stands for these.",
            expert="40 non-ESS readers, ESS toggled off on 40 PCs. Biometric sign-in without isolation."),
              way="open", has_mouse=False, guard=("switched off", "off"), lit=["old-reader", "guard", "account", "people"]),
        _step("The mouse shows its papers", "March", office(PEOPLE, 0, ""), dict(
            novice=f"Everybody gets this mouse, for ${PRICE} each. The guard is back at the door and asks for papers. The mouse has them, burned in at the factory. Each person puts a finger on it once to set it up. "
                   "From then on the mouse says \"yes\", the guard knows that it comes from a reader that can be trusted, and the PC opens. The forty have to make their passkeys again, because the old ones were made without protection.",
            standard=f"100 mice for ${PRICE * PEOPLE:,}. The protection is on again. The mouse proves with its certificate that it is a reader of the right kind, and its \"yes\" is accepted. Everybody sets up a finger once. The forty lose "
                     "the fingers and passkeys they had made without protection and make them again.",
            expert="ESS back on, certificate validated, secure session. 100 enrollments. 40 non-ESS credentials purged and re-created."),
              way="protected", has_mouse=True, chip=("knows you", "on"), guard=("papers in order", "good"), lit=["sensor", "chip", "guard", "room", "account", "people"], hold=5),
        _step("Ten people change desks", "one week in April", office(PEOPLE, MOVERS, "pin"), dict(
            novice="This is the price. Ten people work at other desks for a week. There is a mouse at each of those desks too, but it knows somebody else's finger. It says \"no\", and the ten are back to typing. "
                   "Their own finger is in their own mouse. Taking that mouse along wouldn't help either, because each PC has to get to know a finger first.",
            standard="Ten people sit at other desks for a week. The mouse there knows only the finger of the person who usually sits there, so the ten type their PIN. Fingerprints don't travel, neither over a network nor with the "
                     "person. They could set up their finger at the new desk, which takes a minute.",
            expert="10 roamers, not enrolled there: PIN. Templates and keys are device bound."),
              way="pin", has_mouse=True, chip=("knows another", "second"), guard=("papers in order", "good"), lit=["sensor", "chip", "pin", "account", "people"], hold=4),
        _step("A small nuisance undoes it", "the Friday of that week", office(PEOPLE, MOVERS, "old"), dict(
            novice="The ten are annoyed. They remember the readers in their drawers, switch the protection off and plug them in. It works. But the setting counts for the whole PC. The colleague who "
                   "usually sits there comes back on Monday to a PC without a guard, and the finger they had set up is gone.",
            standard="The ten fetch old readers and switch the protection off. It is a setting for the whole PC, so it is off for everybody who uses it, and Windows deletes the fingers and passkeys that were made with it. "
                     "An administrator can keep people from switching it off.",
            expert="ESS disabled on 10 shared PCs: system-wide, ESS enrollments removed. Lock the setting by policy."),
              way="open", has_mouse=True, chip=("forgotten here", "off"), guard=("switched off", "off"), lit=["old-reader", "guard", "account", "people"], hold=4),
    ])


def _people(n: int) -> str:
    return "1 person" if n == 1 else f"{n} people"


def _answer(mice: int, movers: int, then: str):
    safe, open_, pin = tally(office(mice, movers, then))
    cost = f"{mice} mice cost ${mice * PRICE:,}. " if mice else "No mice, no cost. "
    if open_:
        said, tone = f"{cost}{_people(safe)} sign{'s' if safe == 1 else ''} in protected, and the protection is off on {open_} PCs, for everybody who uses them.", "warn"
    elif pin == 0:
        said, tone = f"{cost}Everybody signs in with a finger, and the protection is on everywhere.", "good"
    else:
        said, tone = f"{cost}{_people(safe)} sign{'s' if safe == 1 else ''} in with a finger and {_people(pin)} with a PIN. The protection is on everywhere.", "on" if safe else "second"
    return book(safe, open_, pin), said, tone


WHAT_IF = what_if(
    "Equip your own office",
    L(novice="Choose how many desks get the mouse, how many people change desks, and what they do there. Watch what the last choice does to the first one.",
      standard="Choose how many desks get the mouse, how many people work at another desk, and what those people do. The money is spent with the first choice, and the last one decides whether it was worth it.",
      expert="Coverage, roaming, and user behavior at the other desk."),
    [("mice", "Desks with the mouse", [("none", 0), ("40", 40), ("70", 70), ("all 100", 100)], 3),
     ("movers", "People at another desk", [(str(n), n) for n in (0, 10, 30, 60)], 1),
     ("then", "What they do there", [("type the PIN", "pin"), ("set up a finger if there is a mouse", "enroll"), ("old reader, protection off", "old")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A finger being read, or a check of papers",
    second="A PIN, or a finger the mouse doesn't know",
    good="By finger, with the protection on",
    warn="By finger, with the protection off",
    off="Not used, not there, or switched off",
    ledger={"By finger, protected": "good", "By finger, protection off": "warn", "By typing a PIN": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
