"""One box, filled with tall sleds or flat ones: what the site has, and what is left when one stops.

The ledger counts the four places in the box. Servers and card slots are counted
from the sleds that are in it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, look, number, readout, step, what_if

from .facts import CARD_W, CORES, PLACES, SLED_PLACES, SLED_SLOTS
from .leveling import L

ACT_PHASE = "sleds"
ACT_TITLE = "Fill the box twice, and stop one server each time"
INTRO = L(
    novice="At the foot of a radio mast there is room for one small metal box. Servers slide into it like drawers. There are tall drawers and flat ones. Watch what the site gets from each kind, "
           "and what is left when one of them stops working.",
    standard="The XR8000r is a 2U box for servers on sleds. Two tall sleds fill it, or four flat ones. The flat XR8610t has the same processor socket and memory as the tall sled, and one card slot in place of three.",
    expert="XR8000r: 2 × XR8620t or 4 × XR8610t. Twice the sockets and DIMMs, 4 slots against 6.")


def places_used(sleds: tuple[str, ...]) -> int:
    return sum(SLED_PLACES[s] for s in sleds)


def slots(sleds: tuple[str, ...]) -> int:
    return sum(SLED_SLOTS[s] for s in sleds)


def book(running: tuple[str, ...], stopped: tuple[str, ...]):
    up, down = places_used(running), places_used(stopped)
    return ledger("Four places in the box", "places", [("Working", up), ("Stopped", down), ("Empty", PLACES - up - down)], "In the box", "arithmetic")


_SPOTS = ["place-1", "place-2", "place-3", "place-4"]
_PARTS = ["button", "idrac", "handle", "network", "slot-1", "processor", "memory", "boot", "fans"]


def _box(sleds: tuple[str, ...], stopped: int | None) -> list:
    """The four places, coloured by the sled that covers them. ``stopped`` is the index of the sled that is down."""
    looks, at = [], 0
    for i, sled in enumerate(sleds):
        for half in range(SLED_PLACES[sled]):
            text = "stopped" if i == stopped else sled if sled == "flat" else f"tall, {'upper' if half == 0 else 'lower'} half"
            looks.append(look(_SPOTS[at], text, tone="warn" if i == stopped else "on" if sled == "flat" else "second"))
            at += 1
    return looks + [look(spot, "empty", tone="off") for spot in _SPOTS[at:]]


def _step(label: str, when: str, sleds: tuple[str, ...], stopped: int | None, prose: dict[str, str], *, lit: list[str], hold: int = 3) -> dict:
    down = (sleds[stopped],) if stopped is not None else ()
    up = tuple(s for i, s in enumerate(sleds) if i != stopped)
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, lit=[*_SPOTS, "servers", "slots", *lit], book=book(up, down),
                looks=[*_box(sleds, stopped),
                       look("servers", f"{len(up)} of {len(sleds)}" if down else f"{len(sleds)} servers", tone="warn" if down else "good",
                            cells=[("good", len(up)), ("warn", len(down))]),
                       look("slots", f"{slots(up)} of {slots(sleds)}" if down else f"{slots(sleds)} slots", tone="warn" if down else "good",
                            cells=[("good", slots(up)), ("warn", slots(down))]),
                       look("extra-slots", tone="second" if "tall" in sleds else "off")],
                readouts=[readout("cores at work", str(CORES * len(up))), readout("card slots at work", str(slots(up)))])


TALL = ("tall", "tall")
FLAT = ("flat", "flat", "flat", "flat")
MIXED = ("tall", "flat", "flat")


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A box for servers that slide in", dict(
            novice="This is a metal box, as tall as two shelves of a rack and not very deep. It has no computer of its own. It has four places for servers and two power supplies that feed them all.",
            standard="The XR8000r from the front: 2U high and 430 mm deep, with four places and two power supplies. The supplies are all that the servers in it share.",
            expert="XR8000r, 2U, 430 mm: four half-width 1U positions, shared 1+1 supplies."),
             when="at the depot", lit=[*_SPOTS, "psu-1", "psu-2"]),
        step(L, SETUP, "A sled is a whole server", dict(
            novice="A sled is a server that slides into the box like a drawer. Here one is opened. It has a processor, memory, small drives to start from, fans and a slot for an extra card. The tall kind is the same "
                   "server with two more slots on top. It takes two places, one above the other.",
            standard="Every sled is a complete server: processor, eight memory slots, start-up drives, fans, network. The flat one has one card slot. The tall one has the same parts and two more slots, and covers "
                     "two places.",
            expert="XR8610t: 1S, 8 DIMMs, BOSS-N1, 1 × x16. XR8620t adds 2 × x16 and 1U."),
             when="at the depot", lit=["sled", "extra-slots", *_PARTS], looks=[look("extra-slots", tone="second")]),
        _step("Two tall sleds", "first way to fill it", TALL, None, dict(
            novice="Two tall sleds, in blue, fill the box. That makes two servers. Each has three slots, so six cards fit in the box.",
            standard="Two tall sleds cover all four places: two servers, 64 cores and six card slots.",
            expert="2 × XR8620t: 2 servers, 64 cores, 6 slots."), lit=["sled", "extra-slots", "slot-1"]),
        _step("One of the two stops", "Sunday, 03:00", TALL, 1, dict(
            novice="In the night one of the two servers stops. Half of everything the site does stops with it, until somebody drives out there.",
            standard="One tall sled fails. The site is down to one server and three slots. Half is gone.",
            expert="1 of 2 down: 50% lost."), lit=[]),
        _step("Four flat sleds", "second way to fill it", FLAT, None, dict(
            novice="The same box with four flat sleds, in yellow. Now there are four servers in it and not two. Each has the same processor and the same memory as a tall one. What they gave up are slots. Each has "
                   "one, and that makes four in the box, where there were six.",
            standard="Four flat sleds in the same four places: four servers, 128 cores and twice the memory. Card slots go from six to four, one to each server. That is what the height was for.",
            expert="4 × XR8610t: 4 servers, 128 cores, 2 TB, 4 slots against 6."), lit=["sled", "slot-1", "processor", "memory"], hold=5),
        _step("One of the four stops", "Sunday, 03:00", FLAT, 3, dict(
            novice="One of the four stops in the night. The other three don't notice. Three quarters of the site go on, and the drive out can wait until Monday.",
            standard="One flat sled fails, and three go on with 96 cores. The loss is a quarter and not half. As many slots are left as after the fault in the other box, three.",
            expert="1 of 4 down: 25% lost, 3 slots left, as before."), lit=[]),
        _step("One tall and two flat", "for another site", MIXED, None, dict(
            novice="Another site needs three cards that work together in one server. A flat sled can't do that, however many there are, because it has a single slot, and only for a card of up to 45 watts. So one tall sled goes in, "
                   "and two flat ones beside it.",
            standard=f"This site needs three cards in one server. No number of flat sleds gives that: each has one slot, for a card of up to {CARD_W} W. One tall and two flat sleds fill the box, with three servers and five slots.",
            expert="Three cards in one host needs an XR8620t. 1 tall + 2 flat: 3 servers, 5 slots."), lit=["sled", "extra-slots", "slot-1"], hold=4),
    ])


FILLINGS = [("two tall", TALL), ("one tall, two flat", MIXED), ("four flat", FLAT), ("one tall, one flat", ("tall", "flat")), ("three flat", ("flat",) * 3), ("two flat", ("flat",) * 2),
            ("one tall", ("tall",))]


def _answer(sleds: tuple[str, ...], stops: int, cards: int):
    # The sled that stops is the largest one in the box, the worst case.
    down = tuple(sorted(sleds, key=lambda s: -SLED_PLACES[s])[:stops])
    left = list(sleds)
    for s in down:
        left.remove(s)
    up = tuple(left)
    count = f"{len(up)} server{'' if len(up) == 1 else 's'} at work with {slots(up)} card slot{'' if slots(up) == 1 else 's'}"
    if not up:
        return book(up, down), "Nothing is left at work: the only server has stopped.", "warn"
    if any(SLED_SLOTS[s] >= cards for s in up):
        return book(up, down), f"This does it: {count}, and one of them has room for {cards} card{'' if cards == 1 else 's'}.", "good"
    return book(up, down), f"This falls short: {count}, but none of them has {cards} slots of its own.", "warn"


WHAT_IF = what_if(
    "Fill the box your way",
    L(novice="Choose the sleds, whether the largest one stops, and how many cards your most demanding job needs in one server. Look for a filling that still does the job after one has stopped.",
      standard="Choose a filling, a fault and the number of cards that must sit in one server. Up to one card, four flat sleds do best. From two on it takes a tall one, and to survive a fault it takes two.",
      expert="Filling, worst-case sled fault, cards per host. More than one card per host rules out XR8610t."),
    [("filling", "Sleds in the box", FILLINGS, 2),
     ("stops", "What stops", [("nothing", 0), ("the largest sled", 1)], 0),
     ("cards", "Cards that must share a server", [(str(n), n) for n in (1, 2, 3)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A flat sled",
    second="A tall sled",
    good="Working",
    warn="Stopped",
    ledger={"Working": "good", "Stopped": "warn", "Empty": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
